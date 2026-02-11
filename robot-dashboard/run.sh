#!/bin/bash
# Lance le dashboard et ouvre Chrome (si tu es sous WSL, Chrome sur Windows s'ouvrira).
cd "$(dirname "$0")"
echo "Démarrage du dashboard sur http://localhost:8000"
echo "Ouvre Chrome sur http://localhost:8000 si besoin."
# Ouvrir Chrome (Windows) depuis WSL après 2 s
(sleep 2 && cmd.exe /c start chrome "http://localhost:8000" 2>/dev/null) &
uvicorn main:app --reload --host 0.0.0.0 --port 8000
