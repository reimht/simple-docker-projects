#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$project_dir"

for command in docker python3 openssl; do
    if ! command -v "$command" >/dev/null 2>&1; then
        printf 'Erforderliches Programm fehlt: %s\n' "$command" >&2
        exit 1
    fi
done

docker compose version >/dev/null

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
    docker compose --env-file .env.test --profile test down --volumes --remove-orphans >/dev/null 2>&1 || true
    rm -rf "$buildx_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf '\nGo bauen und Unit-Tests ausführen\n'
docker run --pull always --rm -v "$project_dir/image:/src:ro" -w /src golang:1.26-alpine \
    sh -c 'go build -o /tmp/smtp-mcp . && go test ./...'

printf '\nTestzertifikat vorbereiten und Docker-Image bauen\n'
./tests/setup-test-tls.sh
docker compose --env-file .env.test --profile test build --pull --no-cache

printf '\nTestcontainer starten und Integrationstests ausführen\n'
docker compose --env-file .env.test --profile test up -d
python3 -m unittest discover -s tests -p '*test.py' -v

docker image tag "$SMTP_TEST_IMAGE" simple-mail-mcp:latest
docker image rm "$SMTP_TEST_IMAGE" >/dev/null
printf '\nGo-Build, Tests und Docker-Build erfolgreich. Image: simple-mail-mcp:latest\n'
