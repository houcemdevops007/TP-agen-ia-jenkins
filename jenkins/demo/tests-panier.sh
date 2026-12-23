#!/usr/bin/env bash
# Panne 1 — un vrai test rouge : personne ne doit relancer, il faut corriger le code.
set -e
case "$1" in
  compiler) echo "[INFO] Compiling 42 source files to target/classes"; echo "[INFO] BUILD SUCCESS" ;;
  tester)
    echo "[INFO] Running fr.efi.panier.PanierTest"
    echo "[ERROR] Tests run: 18, Failures: 1, Errors: 0, Skipped: 0 -- in fr.efi.panier.PanierTest"
    echo "[ERROR] PanierTest.remiseFidelite:57 expected: <90.00> but was: <100.00>"
    echo "[INFO] BUILD FAILURE"
    exit 1 ;;
esac
