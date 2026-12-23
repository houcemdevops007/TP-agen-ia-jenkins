#!/usr/bin/env bash
# Panne 3 — la vraie cause est noyée 400 lignes plus haut. La fin du log ne dit rien d'utile.
set -e
TEMOIN="$JENKINS_HOME/demo-disque-libre"          # créé par le job maintenance-nettoyage
case "$1" in
  preparer)
    echo "Contexte de build : 48 Mo"
    echo "docker build -t boutique:$BUILD_NUMBER ."
    if [ ! -f "$TEMOIN" ]; then
      echo "#4 [2/9] RUN apt-get update && apt-get install -y libvips"
      echo "#4 ERROR: failed to extract layer: write /var/lib/docker/tmp/layer.tar: no space left on device"
      echo "#4 nouvelle tentative sans cache"
    fi ;;
  construire)
    for i in $(seq 1 420); do echo "#$((i % 9 + 1)) $((i / 10)).$((i % 10)) Unpacking libexemple$i (1.$i-1) over (1.$((i - 1))-1) ..."; done
    if [ ! -f "$TEMOIN" ]; then
      echo "#12 exporting to image"
      echo "#12 exporting layers done"
      echo "boutique:$BUILD_NUMBER: manifest incomplete, aborting"
      exit 1
    fi
    echo "Successfully tagged boutique:$BUILD_NUMBER"; rm -f "$TEMOIN" ;;
esac
