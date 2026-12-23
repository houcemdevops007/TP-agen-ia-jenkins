"""Serveur MCP « jenkins » : des outils pour enquêter sur un build, tous en LECTURE SEULE.

Il se connecte avec le compte Jenkins « lecteur » : même détourné, il ne peut rien lancer."""
import json
import os

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from app import jenkins

HOTES = [h for h in os.environ.get("MCP_HOTES_AUTORISES", "mcp:8080,localhost:*,127.0.0.1:*").split(",") if h]
mcp = FastMCP("jenkins", host="0.0.0.0", port=int(os.environ.get("PORT", "8080")), stateless_http=True,
              instructions="Outils pour enquêter sur un build Jenkins en échec. Commencez par decrire_build, puis chercher_dans_log.",
              transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=HOTES,
                                                           allowed_origins=[f"http://{h}" for h in HOTES]))
LECTURE = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


def outil(f):
    """Un outil MCP : la réponse part en JSON compact, et une erreur Jenkins devient un message que le modèle comprend."""
    import functools

    @functools.wraps(f)
    def enveloppe(*a, **k) -> str:
        try:
            r = f(*a, **k)
        except httpx.HTTPStatusError as e:
            return f"Jenkins répond {e.response.status_code} : job ou build introuvable, ou accès refusé au compte lecteur"
        except (httpx.HTTPError, ValueError) as e:
            return f"{type(e).__name__} : {e}"
        return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False, default=str)
    enveloppe.__annotations__ = {**f.__annotations__, "return": str}
    return mcp.tool(annotations=LECTURE)(enveloppe)


@outil
def lister_jobs() -> str:
    """Tous les jobs, avec le numéro et le résultat de leur dernier build terminé."""
    return [{"job": j["name"], "dernier": (j.get("lastCompletedBuild") or {}).get("number"),
             "resultat": (j.get("lastCompletedBuild") or {}).get("result"), "dernier_reussi": (j.get("lastSuccessfulBuild") or {}).get("number")}
            for j in jenkins.Jenkins().jobs()]


@outil
def decrire_build(job: str, build: int = 0) -> str:
    """Un build : résultat, paramètres, cause du lancement, changements de code, et ses étapes avec celle qui a échoué.
    build = 0 : le dernier build terminé."""
    j = jenkins.Jenkins()
    b = j.build(job, build)
    log = j.log(job, b["build"])
    return {**b, "etapes": jenkins.etapes(log), "lignes_du_log": len(log)}


@outil
def lire_log(job: str, build: int, debut: int = 0, lignes: int = 60) -> str:
    """Un morceau du log, numéroté. debut = 0 : les dernières lignes ; sinon à partir de cette ligne (100 lignes au plus)."""
    log = jenkins.Jenkins().log(job, build)
    n = max(1, min(int(lignes), 100))
    a = max(0, len(log) - n) if debut <= 0 else debut - 1
    return "\n".join(f"{i + 1} {l[:300]}" for i, l in enumerate(log[a:a + n], a) if not jenkins.BRUIT.match(l)) or "aucune ligne"


@outil
def chercher_dans_log(job: str, build: int, motif: str = "") -> str:
    """Cherche dans TOUT le log d'un build et renvoie les passages avec leur numéro de ligne, du premier au dernier.
    motif : texte ou expression régulière ; vide = les mots habituels d'une erreur. La première erreur est souvent la cause."""
    return jenkins.chercher(jenkins.Jenkins().log(job, build), motif or jenkins.ERREURS)


@outil
def historique_job(job: str, nombre: int = 10) -> str:
    """Les derniers builds d'un job : résultat, date, durée, paramètres. Dit si l'échec est nouveau, intermittent ou installé."""
    return jenkins.Jenkins().historique(job, nombre)


@outil
def comparer_builds(job: str, build: int = 0) -> str:
    """Compare un build en échec au dernier build réussi avant lui : paramètres différents, changements de code, durée."""
    return jenkins.comparer(jenkins.Jenkins(), job, build)


@outil
def lire_jenkinsfile(job: str) -> str:
    """Le script du pipeline : ce que fait chaque étape."""
    return jenkins.Jenkins().jenkinsfile(job)[:6000]


@outil
def etat_machines() -> str:
    """Les machines qui exécutent les builds : en ligne ou non, disque libre."""
    return jenkins.Jenkins().machines()


@outil
def file_attente() -> str:
    """Les builds qui attendent, et pourquoi (pas de machine avec le bon label, exécuteurs occupés…)."""
    return jenkins.Jenkins().file_attente() or "aucun build en attente"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
