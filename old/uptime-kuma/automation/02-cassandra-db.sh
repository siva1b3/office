#!/usr/bin/env bash
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    exec "$(dirname "$0")/run-all.sh" "$0"
fi
CASSANDRA_SERVICE=${CASSANDRA_SERVICE:-cassandra}
targets+=("Cassandra DB" port "$CASSANDRA_SERVICE" 9042)
