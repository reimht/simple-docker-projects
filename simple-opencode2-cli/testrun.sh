#!/bin/sh
set -eu

umask 077
test_dir="$HOME/.local/share/simple-opencode2-cli-test"
mkdir -p "$test_dir/home" "$test_dir/project"

case "${1:-}" in
    --vllm)
        if [ "$#" -ne 3 ]; then
            echo "Usage: $0 --vllm http://HOST:PORT/v1 MODEL_ID" >&2
            exit 2
        fi
        template=$(CDPATH= cd -- "$(dirname "$0")" && pwd)/opencode.vllm.json.example
        set -- --env "VLLM_BASE_URL=${2%/}" --env "VLLM_MODEL_ID=$3" \
            --volume "$template:/projects/test/.opencode/opencode.json:ro"
        ;;
    "") set -- ;;
    *) echo "Usage: $0 [--vllm http://HOST:PORT/v1 MODEL_ID]" >&2; exit 2 ;;
esac

exec podman run --rm -it \
    "$@" \
    --pull=never \
    --userns=keep-id \
    --user "$(id -u):$(id -g)" \
    --volume "$test_dir/home:/home/opencode" \
    --volume "$test_dir/project:/projects/test" \
    --workdir /projects/test \
    localhost/simple-opencode2-cli:latest opencode
