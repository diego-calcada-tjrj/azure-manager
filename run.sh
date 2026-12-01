#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 não encontrado. Instale Python 3 para iniciar o Azure Sprint Planner."
  exit 1
fi
exec python3 app.py
