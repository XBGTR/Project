#!/bin/sh
# Kumanda Devresi Simulatoru - Linux/macOS baslatici
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
    echo "Python bulunamadi. Paket yoneticinizden python3 kurun." >&2
    exit 1
fi
exec "$PY" -m kumanda_sim.main "$@"
