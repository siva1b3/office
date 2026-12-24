#!/usr/bin/env bash
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    exec "$(dirname "$0")/run-all.sh" "$0"
fi
KASSANDRA_SERVICE=${KASSANDRA_SERVICE:-kassandra}
targets+=("Kassandra" http "$KASSANDRA_SERVICE" 8501 /api/health)
