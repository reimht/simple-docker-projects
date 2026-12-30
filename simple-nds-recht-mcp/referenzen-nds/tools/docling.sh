#!/bin/sh
# CPU-Konvertierung getrennt vom MCP-Dienst. Nur der Ausgabeordner ist beschreibbar.
set -eu
engine=${CONTAINER_ENGINE:-podman}
cd "$(dirname "$0")"
image=localhost/nds-docling:2.159.2-2
if ! "$engine" image inspect "$image" >/dev/null 2>&1; then
    "$engine" build -t "$image" docling-container
fi
cd ..
mkdir -p html
if [ "${engine##*/}" = podman ]; then
    set -- --userns=keep-id "$image" "$@"
else
    set -- --user "$(id -u):$(id -g)" "$image" "$@"
fi
exec "$engine" run --rm -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 --network=none --cap-drop=ALL \
    -w /sammlung/tools -v "$PWD/tools:/sammlung/tools:ro" -v "$PWD/html:/sammlung/html:rw" "$@"
