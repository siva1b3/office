#!/usr/bin/env bash
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    exec "$(dirname "$0")/run-all.sh" "$0"
fi
NGINX_SERVICE=${NGINX_SERVICE:-nginx}
targets+=("Nginx" http "$NGINX_SERVICE" 80)
