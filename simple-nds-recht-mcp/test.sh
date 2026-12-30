#!/bin/sh
set -eu
cd "$(dirname "$0")"

if podman container exists ni-recht-mcp; then
    project=$(podman inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' ni-recht-mcp)
    if [ "$project" != "$(pwd -P)" ]; then
        echo "Der Name ni-recht-mcp gehört zu einem anderen Dienst." >&2
        exit 1
    fi
    if [ "$(podman inspect -f '{{.State.Running}}' ni-recht-mcp)" != true ]; then
        podman start ni-recht-mcp >/dev/null
    fi
else
    status=$?
    [ "$status" -eq 1 ] || exit "$status"
    mkdir -p -m 700 data/lesefassungen
    podman-compose --env-file data/config/.env -f compose.yaml -f compose.podman.yaml up -d
fi

curl -fsS --retry 5 --retry-connrefused --retry-delay 1 --max-time 4 http://127.0.0.1:8000/gesund
printf '\n'
zugang=$(podman exec ni-recht-mcp python -c '
from server import TOKEN, browser_code
print(TOKEN)
print(browser_code("login", 300))
')
passwort=$(printf '%s\n' "$zugang" | sed -n '1p')
code=$(printf '%s\n' "$zugang" | sed -n '2p')
printf 'Benutzername: ni-recht\nPasswort: %s\n' "$passwort"
printf 'Direktanmeldung (5 Minuten gültig): http://127.0.0.1:8000/login#%s\n' "$code"
