#!/usr/bin/env bash
# Panne 2 — un dépôt npm indisponible une fois sur deux : la relance suffit.
set -e
echo "npm ci --registry http://npm.lab.local"
if [ $((BUILD_NUMBER % 2)) -eq 1 ]; then
  echo "npm warn attempt 1 failed with 503 Service Unavailable"
  echo "npm warn attempt 2 failed with 503 Service Unavailable"
  echo "npm error code E503"
  echo "npm error 503 Service Unavailable - GET http://npm.lab.local/react - upstream connect error"
  exit 1
fi
echo "added 812 packages in 14s"
