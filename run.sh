#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -f config.json ]; then
  if [ ! -f config.json.example ]; then
    echo "Arquivo config.json.example não encontrado. Não foi possível preparar a configuração inicial."
    exit 1
  fi
  cp config.json.example config.json
  echo "Arquivo config.json criado a partir de config.json.example."
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 não encontrado. Instale Python 3 para iniciar o Azure Sprint Planner."
  exit 1
fi
exec python3 app.py
