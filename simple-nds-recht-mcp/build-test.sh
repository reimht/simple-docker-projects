#!/bin/sh
set -eu
cd "$(dirname "$0")"

engine=${CONTAINER_ENGINE:-podman}
image=localhost/ni-recht-mcp
candidate="$image:test-$$"
"$engine" build --pull -t "$candidate" .
trap '"$engine" rmi "$candidate" >/dev/null' EXIT

"$engine" run --rm -v "$PWD/test_server.py:/app/test_server.py:ro" "$candidate" sh -ec '
    python -m pip install -q --disable-pip-version-check --no-cache-dir --target /tmp/tests pytest
    PYTHONPATH=/tmp/tests python -m pytest -q -p no:cacheprovider test_server.py
'
"$engine" tag "$candidate" "$image:latest"
