#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 não encontrado. Instale Python 3 para iniciar o Azure Sprint Planner."
  exit 1
fi
if ! command -v npm >/dev/null 2>&1; then
  echo "Node.js e npm não encontrados. Instale Node.js e execute npm install nesta pasta."
  exit 1
fi
npm run build
exec python3 app.py
