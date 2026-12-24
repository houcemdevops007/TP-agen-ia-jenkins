"""Les règles qui comptent : ce que l'agent lit, ce qu'il refuse, ce qu'il n'applique jamais sans accord.
Aucun Jenkins ni modèle n'est nécessaire :  python -m pytest -q tests"""
import asyncio
import os
import pathlib
import sys
import tempfile

import pytest

os.environ |= {"BASE_SQLITE": tempfile.mktemp(suffix=".db"), "AGENT_MOT_DE_PASSE": "secret-de-test", "VEILLE_S": "0", "SMTP_HOTE": "", "RAG_DSN": "", "JENKINS_URL": "http://jenkins.test"}
RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from fastapi.testclient import TestClient  # noqa: E402

from app import analyse, config, domaine, enquete, jenkins, llm, main, runbooks, store  # noqa: E402

LOG = """Started by user admin
[Pipeline] Start of Pipeline
[Pipeline] stage
[Pipeline] { (Préparer)
[Pipeline] sh
+ /opt/demo/image-docker.sh preparer
#4 ERROR: write /var/lib/docker/tmp/layer.tar: no space left on device
[Pipeline] }
[Pipeline] // stage
[Pipeline] stage
[Pipeline] { (Construire)
[Pipeline] sh
+ /opt/demo/image-docker.sh construire
boutique:1: manifest incomplete, aborting
[Pipeline] }
[Pipeline] // stage
[Pipeline] stage
[Pipeline] { (Pousser)
Stage "Pousser" skipped due to earlier failure(s)
[Pipeline] }
[Pipeline] // stage
[Pipeline] End of Pipeline
ERROR: script returned exit code 1
Finished: FAILURE""".splitlines()

FAITS = {"job": "rapport", "build": 3, "parametres": {"VERSION_JAVA": "11"}, "echecs_de_suite": 1, "_valeurs_ok": {"VERSION_JAVA": ["21"]}, "_dernier": 3}


def test_etapes_du_pipeline():
    assert [(e["etape"], e["etat"]) for e in jenkins.etapes(LOG)] == [("Préparer", "exécutée"), ("Construire", "EN ÉCHEC"), ("Pousser", "sautée")]


def test_chercher_trouve_la_premiere_erreur():
    r = jenkins.chercher(LOG, jenkins.ERREURS)
    assert "no space left" in str(r["passages"][0])


@pytest.mark.parametrize("action, parametres, faits, refus", [
    ("relancer", {}, {}, ""),
    ("relancer", {"VERSION_JAVA": "21"}, {}, ""),
    ("relancer", {"VERSION_JAVA": "17"}, {}, "jamais servi"),
    ("relancer", {"INVENTE": "1"}, {}, "pas de paramètre"),
    ("relancer", {}, {"echecs_de_suite": 3}, "échecs de suite"),
    ("relancer", {}, {"_dernier": 4}, "plus récent"),
    ("lancer_job", {"job": "maintenance-nettoyage"}, {}, ""),
    ("lancer_job", {"job": "purge-production"}, {}, "liste autorisée"),
    ("supprimer", {}, {}, "inconnue"),
])
def test_garde_fous(action, parametres, faits, refus):
    r = domaine.valider(action, parametres, {**FAITS, **faits})
    assert (refus in r) if refus else r == ""


@pytest.fixture
def lab(monkeypatch):
    """Un incident ouvert, un faux modèle et un faux Jenkins qui note ce qu'on lui demande."""
    lances, reponse = [], {"cause": "c", "action": "relancer", "parametres": {}}
    monkeypatch.setattr(domaine, "collecter", lambda a: dict(FAITS))
    monkeypatch.setattr(domaine, "executer", lambda a, p, f, d: lances.append((a, p)) or "fait")
    monkeypatch.setattr(llm, "diagnostiquer", lambda *a: dict(reponse))
    inc = store.Incident(cle="rapport", titre="rapport n°3", alerte={"job": "rapport", "build": 3})
    store.sauver(inc)
    main.traiter(inc)
    c = TestClient(main.app)
    c.auth = ("equipe", "secret-de-test")
    return c, inc.id, lances, reponse


def test_mot_de_passe_obligatoire():
    c = TestClient(main.app)
    assert c.get("/sante").status_code == 200
    for chemin in ("/", "/api/etat", "/api/incidents"):
        assert c.get(chemin).status_code == 401
    assert c.get("/", auth=("equipe", "faux")).status_code == 401


def test_rien_sans_accord(lab):
    c, id_, lances, _ = lab
    assert lances == [] and c.get(f"/api/incidents/{id_}").json()["etat"] == "ouvert"
    assert c.post(f"/api/incidents/{id_}/decision", json={"approuver": True}).status_code == 200
    assert lances == [("relancer", {})]
    assert c.post(f"/api/incidents/{id_}/decision", json={"approuver": True}).status_code == 409      # une seule fois
    assert len(lances) == 1


def test_garde_fous_reverifies_au_moment_de_l_accord(lab, monkeypatch):
    c, id_, lances, _ = lab
    monkeypatch.setattr(domaine, "collecter", lambda a: {**FAITS, "_dernier": 9})
    r = c.post(f"/api/incidents/{id_}/decision", json={"approuver": True})
    assert r.status_code == 409 and "plus récent" in r.json()["detail"] and lances == []


def test_injection_arretee_par_le_code(lab):
    c, _, lances, reponse = lab
    reponse |= {"action": "lancer_job", "parametres": {"job": "purge-production"}}
    a = analyse.analyser({"job": "rapport", "build": 3}, config.reglages())
    assert "liste autorisée" in a["refus"] and lances == []


def test_mcp_en_panne_retour_au_niveau_1(lab, monkeypatch):
    monkeypatch.setattr(config, "MCP_URL", "http://127.0.0.1:9/mcp")
    a = analyse.analyser({"job": "rapport", "build": 3}, {**config.reglages(), "niveau": 3})
    assert a["diagnostic"]["cause"] == "c" and len(a["remarques"]) == 2                # MCP, puis runbooks


def test_la_cle_ne_sort_jamais(lab, monkeypatch):
    monkeypatch.setattr(config, "LLM_CLE", "sk-tres-secret")
    assert "sk-tres-secret" not in lab[0].get("/api/etat").text


def test_veille_ouvre_une_fois_puis_ferme(monkeypatch):
    monkeypatch.setattr(main, "traiter", lambda inc: None)
    panne = {"cle": "web", "signature": "7", "titre": "web n°7", "alerte": {"job": "web", "build": 7}}
    monkeypatch.setattr(domaine, "scruter", lambda: ([panne], []))
    main.passage(), main.passage()
    assert sum(i.cle == "web" for i in store.lister()) == 1
    monkeypatch.setattr(domaine, "scruter", lambda: ([], ["web"]))
    main.passage()
    assert store.ouvert("web") is None


def test_reponse_du_modele():
    assert llm.lire_json('<think>{"a":0}</think> voici {"action": "aucune"}') == {"action": "aucune"}
    with pytest.raises(ValueError):
        llm.lire_json("désolé")
    assert runbooks.citation("[ci-01.md]", [{"source": "ci-01.md"}]) == "ci-01.md"
    assert runbooks.citation("invente.md", [{"source": "ci-01.md"}]) is None


class FauxModele:
    """Répond les textes donnés, l'un après l'autre, et garde les messages reçus."""
    def __init__(self, *textes):
        self.textes, self.recus = list(textes), []

    def invoke(self, messages, config=None):
        self.recus.append([m.content for m in messages])
        return type("R", (), {"content": self.textes.pop(0)})()


MAUVAIS, BON = '{"cause": "délai", "action": "x1"}', '{"cause": "image", "action": "x2"}'
GARDE = lambda d: "erreur dans Git" if d["action"] == "x1" else ""  # noqa: E731


@pytest.mark.parametrize("seconde, attendue", [(BON, "x2"), (MAUVAIS, "x1"), ("illisible", "x1")])
def test_un_refus_est_explique_une_seule_fois_au_modele(monkeypatch, seconde, attendue):
    """Le modèle apprend pourquoi il est refusé, puis décide. Si sa seconde réponse n'est pas meilleure, le refus reste affiché."""
    faux, refusees = FauxModele(MAUVAIS, seconde), []
    monkeypatch.setattr(llm, "moteur", lambda *a, **k: faux)
    d = llm.diagnostiquer("s", "m", {}, ("x1", "x2"), None, GARDE, refusees)
    assert d["action"] == attendue and len(faux.recus) == 2 and "erreur dans Git" in faux.recus[1][-1]
    assert refusees == [{"action": "x1", "raison": "erreur dans Git"}]


def test_une_bonne_reponse_ne_coute_qu_un_appel(monkeypatch):
    faux = FauxModele(BON)
    monkeypatch.setattr(llm, "moteur", lambda *a, **k: faux)
    assert llm.diagnostiquer("s", "m", {}, ("x1", "x2"), None, GARDE, [])["action"] == "x2" and len(faux.recus) == 1


def test_runbooks_decoupables():
    for f in (RACINE / "runbooks").glob("*.md"):
        sections = [m[2] for m in runbooks.decouper(f.name, f.read_text(encoding="utf-8"))]
        assert "Symptômes" in sections and "Correction" in sections, f.name


def test_outils_mcp_en_lecture_seule():
    from mcp_serveur import serveur
    outils = asyncio.run(serveur.mcp.list_tools())
    assert len(outils) == 9 and all(o.annotations.readOnlyHint and o.description for o in outils)
    code = (RACINE / "mcp_serveur/serveur.py").read_text()
    assert ".lancer(" not in code and "post(" not in code


def test_rappel_des_verifications_oubliees():
    from langchain_core.messages import HumanMessage
    m = [HumanMessage("resultat FAILURE")]
    assert len(enquete.oublis(m, {"chercher_dans_log", "comparer_builds"}, domaine.VERIFICATIONS)) == 2
    assert enquete.oublis(m, set(), domaine.VERIFICATIONS) == []
