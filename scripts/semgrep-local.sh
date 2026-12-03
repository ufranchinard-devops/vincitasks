#!/usr/bin/env bash
# Lance en local les mêmes règles Semgrep que le CI, AVANT d'ouvrir une PR.
# Évite de découvrir les remarques après coup (conversations à résoudre qui bloquent la fusion).
# Prérequis : Docker démarré. Usage : bash scripts/semgrep-local.sh
set -euo pipefail
# Git Bash (Windows) réécrit /src en C:/Program Files/Git/src : on l'en empêche
export MSYS_NO_PATHCONV=1
docker run --rm -v "$PWD:/src" -w /src semgrep/semgrep \
  semgrep scan --config p/python --config p/owasp-top-ten --config p/github-actions \
  --config semgrep-rules --exclude semgrep-rules --error
