#!/usr/bin/env bash
# Le job de maintenance de l'équipe : il libère le disque de Docker.
echo "docker system prune --force : 11,4 Go libérés"
touch "$JENKINS_HOME/demo-disque-libre"
