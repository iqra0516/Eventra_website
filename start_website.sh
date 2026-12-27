#!/bin/sh
cd "$(dirname "$0")"
echo "Starting Eventra at http://localhost:8080 (press Ctrl+C to stop)"
(sleep 1; (open http://localhost:8080/index.html || xdg-open http://localhost:8080/index.html) >/dev/null 2>&1) &
python3 server.py
