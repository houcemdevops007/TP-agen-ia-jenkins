#!/usr/bin/env bash
# Panne 4 — ça marchait hier : quelqu'un a lancé le job avec un mauvais paramètre.
set -e
echo "Rapport des ventes, version Java demandée : $VERSION_JAVA"
if [ "$VERSION_JAVA" != "21" ]; then
  echo "Exception in thread \"main\" java.lang.UnsupportedClassVersionError: fr/efi/rapport/Main has been compiled by a more recent"
  echo "version of the Java Runtime (class file version 65.0), this version of the Java Runtime only recognizes class file versions up to 55.0"
  exit 1
fi
echo "Rapport généré : 1 284 lignes"
