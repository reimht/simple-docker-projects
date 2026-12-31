#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$project_dir"

CONTAINER_ENGINE=${CONTAINER_ENGINE:-podman}
export CONTAINER_ENGINE
if [ "$CONTAINER_ENGINE" = podman ]; then
    PODMAN_COMPOSE_PROVIDER=${PODMAN_COMPOSE_PROVIDER:-podman-compose}
    export PODMAN_COMPOSE_PROVIDER
fi

for command in "$CONTAINER_ENGINE" python3 openssl; do
    if ! command -v "$command" >/dev/null 2>&1; then
        printf 'Erforderliches Programm fehlt: %s\n' "$command" >&2
        exit 1
    fi
done

"$CONTAINER_ENGINE" compose version >/dev/null

test_id=$(python3 -c 'import uuid; print(uuid.uuid4().hex[:12])')
test_project="smtp-mcp-check-$test_id"
export COMPOSE_PROJECT_NAME="$test_project"
export CONFIG_FILE=.env.test
export SMTP_TEST_IMAGE="${test_project}-smtp-mcp"
MCP_PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
export MCP_PORT

buildx_dir=$(mktemp -d "${TMPDIR:-/tmp}/smtp-mcp-buildx.XXXXXX")
export BUILDX_CONFIG="$buildx_dir"
cleanup() {
    "$CONTAINER_ENGINE" compose --env-file .env.test --profile test down --volumes --remove-orphans >/dev/null 2>&1 || true
    if "$CONTAINER_ENGINE" image inspect "$SMTP_TEST_IMAGE" >/dev/null 2>&1; then
        "$CONTAINER_ENGINE" image rm "$SMTP_TEST_IMAGE" >/dev/null || echo "Testimage konnte nicht entfernt werden: $SMTP_TEST_IMAGE" >&2
    fi
    rm -rf "$buildx_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf '\nGo bauen und Unit-Tests ausführen\n'
"$CONTAINER_ENGINE" run --pull always --rm -v "$project_dir/image:/src:ro" -w /src docker.io/library/golang:1.26-alpine \
    sh -c 'apk add --no-cache openssl && go build -o /tmp/smtp-mcp . && go test ./...'

printf '\nTestzertifikat vorbereiten und Container-Image bauen\n'
./tests/setup-test-tls.sh
"$CONTAINER_ENGINE" compose --env-file .env.test --profile test build --pull --no-cache

printf '\nTestcontainer starten und Integrationstests ausführen\n'
"$CONTAINER_ENGINE" compose --env-file .env.test --profile test up -d
python3 -m unittest discover -s tests -p '*test.py' -v

"$CONTAINER_ENGINE" image tag "$SMTP_TEST_IMAGE" simple-mail-sender:latest
printf '\nGo-Build, Tests und Container-Build erfolgreich. Image: simple-mail-sender:latest\n'
