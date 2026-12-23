#!/usr/bin/env bash
# Provoque les pannes du TP en lançant les jobs de démonstration.
#   ./pannes.sh                 la liste
#   ./pannes.sh image-docker    une panne
#   ./pannes.sh tout            les six, une par une
set -euo pipefail
cd "$(dirname "$0")"
URL=${JENKINS_URL_LOCALE:-http://localhost:8080}
MDP=${JENKINS_ADMIN_MDP:-$(grep ^JENKINS_ADMIN_MDP= .env | cut -d= -f2)}
PANNES="tests-panier dependances-web image-docker rapport-ventes deploy-recette avis-clients"
COOKIES=$(mktemp); trap 'rm -f "$COOKIES"' EXIT

api() { curl -fsS --noproxy '*' -u "admin:$MDP" -b "$COOKIES" -c "$COOKIES" "$@"; }
dernier() { api "$URL/job/$1/api/json?tree=lastCompletedBuild%5Bnumber%5D" | grep -o '"number":[0-9]*' | cut -d: -f2 || echo 0; }
lancer() {   # lancer JOB [PARAM=VALEUR] : lance et attend la fin
  local avant jeton chemin=build; avant=$(dernier "$1"); avant=${avant:-0}
  jeton=$(api "$URL/crumbIssuer/api/json" | sed 's/.*"crumb":"\([^"]*\)".*"crumbRequestField":"\([^"]*\)".*/\2: \1/')
  [ $# -gt 1 ] && chemin=buildWithParameters
  api -o /dev/null -X POST -H "$jeton" "$URL/job/$1/$chemin" ${2:+--data-urlencode "$2"}
  for _ in $(seq 60); do
    sleep 2; local n; n=$(dernier "$1"); [ "${n:-0}" -gt "$avant" ] && break
  done
  echo "$1 n°$(dernier "$1") : $(api "$URL/job/$1/lastCompletedBuild/api/json?tree=result" | grep -o '"result":"[A-Z]*"' | cut -d'"' -f4)"
}
panne() {
  case "$1" in
    rapport-ventes)            # d'abord un build réussi (Java 21), puis le mauvais paramètre
      lancer rapport-ventes VERSION_JAVA=21; lancer rapport-ventes VERSION_JAVA=11 ;;
    dependances-web)           # échoue aux builds impairs
      lancer dependances-web; n=$(dernier dependances-web); [ $((n % 2)) -eq 1 ] || lancer dependances-web ;;
    *) lancer "$1" ;;
  esac
}
case "${1:-}" in
  "") echo "Pannes : $PANNES"; echo "Usage : ./pannes.sh <nom> | tout" ;;
  tout) for p in $PANNES; do panne "$p"; done ;;
  *) case " $PANNES maintenance-nettoyage " in *" $1 "*) panne "$1" ;; *) echo "panne inconnue : $1"; exit 1 ;; esac ;;
esac
