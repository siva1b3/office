#!/usr/bin/env bash
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    exec "$(dirname "$0")/run-all.sh" "$0"
fi
RABBITMQ_SERVICE=${RABBITMQ_SERVICE:-rabbitmq}
targets+=("RabbitMQ Management" http "$RABBITMQ_SERVICE" 15672)
