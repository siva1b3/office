#!/usr/bin/env bash
set -euo pipefail
dir=$(dirname "$0")
targets=()
mode=interactive
if [[ $# == 0 || ${1:-} == --create-page ]]; then
    mode=batch
    if [[ ${1:-} == --create-page ]]; then mode=page; fi
    set -- "$dir"/[0-9][0-9]-*.sh
fi
if [[ $1 != --existing ]]; then
    for module in "$@"; do
        source "$module"
    done
fi
service=${KUMA_SERVICE:-uptime-kuma}
container=$(docker ps -q --filter "label=com.docker.compose.service=$service")
if [[ -z $container || $container == *$'\n'* ]]; then
    echo "Expected one running Compose service named $service" >&2
    exit 1
fi
credentials=()
env_file="$dir/../.env"
if [[ -r $env_file ]]; then
    # Pass only login fields through a pipe, never as command-line arguments.
    exec 3< <(grep -E '^ADMIN_(USERNAME|PASSWORD)=' "$env_file")
    credentials=(--env-file /dev/fd/3)
fi
exec docker exec -it "${credentials[@]}" "$container" node -e "$(cat "$dir/common.js")" -- "$mode" "${targets[@]}"
