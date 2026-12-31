#!/bin/sh
set -eu
cd "$(dirname "$0")"
engine=${CONTAINER_ENGINE:-podman}
image=localhost/simple-mail-receiver
candidate="$image:check-$$"
"$engine" build --pull -t "$candidate" ./image
trap '"$engine" image rm "$candidate" >/dev/null' EXIT
python3 -B tests/smoke.py "$engine" "$candidate"
python3 -B tests/pipeline.py "$engine" "$candidate"
"$engine" tag "$candidate" "$image:latest"
printf 'OK %s\n' "$image:latest"
