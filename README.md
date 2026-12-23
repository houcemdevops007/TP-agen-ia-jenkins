# Un agent IA pour Jenkins, en trois niveaux

Projet de synthèse des TP 1, 2 et 3 : le même agent, sans MCP, puis avec MCP, puis avec le RAG.

**Énoncé détaillé : ouvrir `index.html`** (régénération : `python3 tp/build.py`).

```bash
git clone https://github.com/houcemdevops007/TP-agen-ia-jenkins.git && cd TP-agen-ia-jenkins
./preparer.sh                               # crée .env et ses mots de passe ; y mettre l'adresse d'Ollama
docker compose up -d --build                # niveau 1 : Jenkins :8080, agent :8090, emails :8025
docker compose --profile mcp up -d          # niveau 2 : + serveur MCP
docker compose --profile rag up -d          # niveau 3 : + pgvector
docker compose exec agent python -m app.runbooks indexer runbooks/
./pannes.sh                                 # la liste des six pannes
```

![Les trois niveaux](assets/trois-niveaux.svg)

| Dossier | Contenu |
|---|---|
| `app/` | L'agent : `domaine.py` (propre à Jenkins), `enquete.py` (boucle LangGraph), `runbooks.py` (RAG), `analyse.py` (les trois niveaux), page web |
| `mcp_serveur/` | Le serveur MCP : 9 outils en lecture seule, avec le compte Jenkins `lecteur` |
| `jenkins/` | L'image Jenkins : comptes, droits, jobs, scripts des pannes |
| `runbooks/` | Les règles de l'équipe |
| `tests/` | `pip install -r requirements.txt -r requirements-dev.txt && python -m pytest -q tests` |
| `tp/` | Source de l'énoncé |

Khlifi Houcem — Lead DevSecOps & Cloud
