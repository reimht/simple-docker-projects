#!/bin/sh
set -eu

engine=${CONTAINER_ENGINE:-podman}
port=${PORT:-8001}
project_dir=$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)
data_dir=${NI_RECHT_TEST_DATEN:-"$project_dir/data/nds-recht-test"}
mkdir -p -m 700 "$data_dir"
if [ -z "${TOKEN:-}" ]; then
    TOKEN=$(openssl rand -hex 32)
    printf 'Test-Token: %s\n' "$TOKEN"
fi
export TOKEN
set -- --user "$(id -u):$(id -g)"
if [ "$engine" = podman ]; then
    set -- --network=slirp4netns --userns=keep-id:uid=1000,gid=1000 --user 1000:1000
fi
printf 'MCP: http://127.0.0.1:%s/mcp | Stoppen: Strg+C\n' "$port"
exec "$engine" run --rm --pull=never --env-file "$project_dir/data/config/.env" -e TOKEN "$@" \
    -v "$data_dir:/daten/recht" \
    -p "127.0.0.1:$port:8000" --read-only --tmpfs /tmp \
    --cap-drop=ALL --security-opt=no-new-privileges --memory=512m \
    localhost/ni-recht-mcp:latest
