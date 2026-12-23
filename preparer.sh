#!/usr/bin/env bash
# Crée .env avec des mots de passe aléatoires. Relançable : ce qui est déjà rempli n'est pas changé.
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || cp .env.exemple .env
for v in JENKINS_ADMIN_MDP JENKINS_AGENT_MDP JENKINS_LECTEUR_MDP AGENT_MOT_DE_PASSE RAG_MDP; do
  if grep -q "^$v=$" .env; then
    valeur=$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')
    awk -v v="$v" -v x="$valeur" '$0 == v"=" {print v"="x; next} {print}' .env > .env.tmp && mv .env.tmp .env
  fi
done
chmod 600 .env
echo "Identifiants (dans .env) :"
echo "  Jenkins      : admin  / $(grep ^JENKINS_ADMIN_MDP= .env | cut -d= -f2)"
echo "  Page agent   : equipe / $(grep ^AGENT_MOT_DE_PASSE= .env | cut -d= -f2)"
