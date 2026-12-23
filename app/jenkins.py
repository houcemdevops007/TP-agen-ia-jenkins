"""Un petit client Jenkins, partagé par l'agent et par le serveur MCP. Chacun a son propre compte :
   lecteur (serveur MCP : lire) et agent (lire + lancer un build)."""
import os
import re
from datetime import datetime, timezone
from urllib.parse import quote

import httpx

URL = os.environ.get("JENKINS_URL", "http://jenkins:8080").rstrip("/")
IDENTIFIANTS = (os.environ.get("JENKINS_UTILISATEUR", "lecteur"), os.environ.get("JENKINS_MOT_DE_PASSE", ""))
LOG_MAX = 3_000_000        # octets lus au plus
BRUIT = re.compile(r"^\[Pipeline\]|^\s*$")
ERREURS = r"error|erreur|exception|failed|échec|fatal|denied|refus|timeout|no space|unauthorized|cannot|introuvable|killed"


class Jenkins:
    def __init__(self, url: str = URL, identifiants: tuple = IDENTIFIANTS):
        self.http = httpx.Client(base_url=url, auth=identifiants, timeout=20)      # garde le cookie de session (jeton anti-CSRF)

    def lire(self, chemin: str, **params) -> dict:
        r = self.http.get(f"{chemin}/api/json", params=params)
        r.raise_for_status()
        return r.json()

    @staticmethod
    def chemin(job: str) -> str:
        """« equipe/api » → /job/equipe/job/api (dossiers compris)."""
        if not re.fullmatch(r"[\w .%/-]{1,200}", job) or ".." in job:
            raise ValueError(f"nom de job invalide : {job!r}")
        return "".join(f"/job/{quote(p)}" for p in job.strip("/").split("/"))

    # ------------------------------------------------------------ lecture

    def jobs(self) -> list[dict]:
        champs = "number,result,building,timestamp"
        return self.lire("", tree=f"jobs[name,url,buildable,lastBuild[{champs}],lastCompletedBuild[{champs}],lastSuccessfulBuild[number]]")["jobs"]

    def build(self, job: str, numero: int | str = 0) -> dict:
        """numero = 0 : le dernier build terminé."""
        b = self.lire(f"{self.chemin(job)}/{int(numero) or 'lastCompletedBuild'}")
        actions = [a for a in b.get("actions") or [] if a]
        return {"job": job, "build": b["number"], "resultat": b.get("result") or "EN COURS", "duree_s": round(b.get("duration", 0) / 1000),
                "date": date(b["timestamp"]), "machine": b.get("builtOn") or "contrôleur",
                "cause": "; ".join(c.get("shortDescription", "") for a in actions for c in a.get("causes") or []),
                "parametres": {p["name"]: p.get("value") for a in actions for p in a.get("parameters") or []},
                "changements": [f"{c.get('author', {}).get('fullName', '?')} : {c.get('msg', '')}"
                                for s in b.get("changeSets") or [] for c in s.get("items") or []][:10], "url": b["url"]}

    def historique(self, job: str, nombre: int = 10) -> list[dict]:
        champs = "number,result,timestamp,duration,actions[parameters[name,value]]"
        builds = self.lire(self.chemin(job), tree=f"builds[{champs}]{{0,{min(int(nombre), 30)}}}")["builds"]
        return [{"build": b["number"], "resultat": b.get("result") or "EN COURS", "date": date(b["timestamp"]), "duree_s": round(b["duration"] / 1000),
                 "parametres": {p["name"]: p.get("value") for a in b.get("actions") or [] if a for p in a.get("parameters") or []}} for b in builds]

    def log(self, job: str, numero: int) -> list[str]:
        r = self.http.get(f"{self.chemin(job)}/{int(numero)}/consoleText")
        r.raise_for_status()
        return r.text[-LOG_MAX:].splitlines()

    def jenkinsfile(self, job: str) -> str:
        """Le script du pipeline (ou les commandes d'un job libre), lu dans la configuration du job."""
        import xml.etree.ElementTree as ET
        r = self.http.get(f"{self.chemin(job)}/config.xml")
        r.raise_for_status()
        racine = ET.fromstring(re.sub(r"^<\?xml[^>]*\?>", "", r.text))      # Jenkins écrit du XML 1.1, que Python refuse
        scripts = [e.text for e in racine.iter() if e.tag in ("script", "command", "scriptPath") and e.text]
        return "\n\n".join(scripts) or "aucun script dans la configuration de ce job"

    def machines(self) -> list[dict]:
        sortie = []
        for m in self.lire("/computer", depth=1)["computer"]:
            disque = ((m.get("monitorData") or {}).get("hudson.node_monitors.DiskSpaceMonitor") or {}).get("size")
            sortie.append({"machine": m["displayName"], "en_ligne": not m["offline"], "raison": m.get("offlineCauseReason") or "",
                           "executeurs": m["numExecutors"], "libre": m["idle"], "disque_libre_go": round(disque / 1e9, 1) if disque else None})
        return sortie

    def file_attente(self) -> list[dict]:
        return [{"job": (i.get("task") or {}).get("name", "?"), "pourquoi": i.get("why"), "depuis": date(i["inQueueSince"]), "bloque": i.get("stuck")}
                for i in self.lire("/queue")["items"]]

    # ------------------------------------------------------------ écriture (compte « agent » seulement)

    def lancer(self, job: str, parametres: dict | None = None) -> str:
        jeton = self.http.get("/crumbIssuer/api/json")
        entetes = {jeton.json()["crumbRequestField"]: jeton.json()["crumb"]} if jeton.status_code == 200 else {}
        r = self.http.post(f"{self.chemin(job)}/{'buildWithParameters' if parametres else 'build'}", headers=entetes, data=parametres or None)
        if r.status_code not in (200, 201, 302):
            raise RuntimeError(f"Jenkins répond {r.status_code} (droit Job/Build du compte agent ?)")
        return f"{job} lancé" + (f" avec {parametres}" if parametres else "")


def date(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def etapes(log: list[str]) -> list[dict]:
    """Les étapes (stages) d'un pipeline, retrouvées dans son log : nom, première ligne, état."""
    trouvees, sautees = [], set()
    for n, l in enumerate(log, 1):
        if m := re.match(r"\[Pipeline\] \{ \((.+)\)", l):
            if not m.group(1).startswith("Declarative: "):
                trouvees.append({"etape": m.group(1), "ligne": n})
        elif m := re.match(r'Stage "(.+)" skipped due to', l):
            sautees.add(m.group(1))
    for e in trouvees:
        e["etat"] = "sautée" if e["etape"] in sautees else "exécutée"
    executees = [e for e in trouvees if e["etat"] == "exécutée"]
    if executees and any(l.startswith("Finished: ") and "SUCCESS" not in l for l in log[-3:]):
        executees[-1]["etat"] = "EN ÉCHEC"
    return trouvees


def sans_bruit(log: list[str]) -> list[str]:
    return [l[:400] for l in log if not BRUIT.match(l)]


def chercher(log: list[str], motif: str, contexte: int = 2, maximum: int = 12) -> dict:
    """Les lignes qui correspondent au motif, avec leur numéro et quelques lignes autour."""
    try:
        r = re.compile(motif, re.I)
    except re.error:
        r = re.compile(re.escape(motif), re.I)
    touches = [i for i, l in enumerate(log) if not BRUIT.match(l) and r.search(l[:2000])]
    passages, fin = [], -1
    for i in touches[:maximum]:
        a, b = max(i - contexte, fin + 1), min(i + contexte + 1, len(log))
        if a < b:
            passages.append("\n".join(f"{n + 1}{'>' if n in touches else ' '} {log[n][:300]}" for n in range(a, b) if not BRUIT.match(log[n])))
            fin = b - 1
    return {"lignes_du_log": len(log), "correspondances": len(touches), "passages": passages}


def comparer(j: Jenkins, job: str, numero: int = 0) -> dict:
    """Le build en échec face au dernier build réussi AVANT lui : qu'est-ce qui a changé ?"""
    actuel = j.build(job, numero)
    reussi = next((b for b in j.historique(job, 30) if b["resultat"] == "SUCCESS" and b["build"] < actuel["build"]), None)
    if reussi is None:
        return {"build": actuel["build"], "reference": None, "remarque": "ce job n'a jamais réussi avant ce build"}
    a, b = actuel["parametres"], reussi["parametres"]
    return {"build": actuel["build"], "resultat": actuel["resultat"], "reference": reussi["build"], "date_reference": reussi["date"],
            "parametres_differents": {k: {"reussi": b.get(k), "en_echec": a.get(k)} for k in sorted({*a, *b}) if a.get(k) != b.get(k)},
            "duree_s": {"reussi": reussi["duree_s"], "en_echec": actuel["duree_s"]}, "changements_de_code": actuel["changements"]}
