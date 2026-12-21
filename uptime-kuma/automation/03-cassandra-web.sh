#!/usr/bin/env bash
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    exec "$(dirname "$0")/run-all.sh" "$0"
fi
CASSANDRA_WEB_SERVICE=${CASSANDRA_WEB_SERVICE:-cassandra-web}
targets+=("Cassandra Web" http "$CASSANDRA_WEB_SERVICE" 8083)
