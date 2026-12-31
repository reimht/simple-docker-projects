#!/bin/sh
set -eu
cd "$(dirname "$0")"
CONTAINER_ENGINE=${CONTAINER_ENGINE:-podman}
export CONTAINER_ENGINE
make test
"$CONTAINER_ENGINE" build --pull -t simple-opencode2-cli:latest .
"$CONTAINER_ENGINE" run --rm --user 12345:12345 simple-opencode2-cli:latest sh -ec '
  test "$(id -u)" = 12345
  test "$(id -g)" = 12345
  python3 --version
  python3 -m pip --version
  getent passwd "$(id -u)"
  ssh -G example.com >/dev/null
  ssh -V
  git --version
  gh --version
  make --version
  cc --version
  for tool in wget curl zip unzip ftp lftp ping traceroute nslookup dig nano; do
    command -v "$tool"
  done
  # Rootless Podman may disallow ICMP for the test user.
  ping -V
  printf "archive test\n" > /tmp/opencode-archive-test
  (cd /tmp && zip -q opencode-archive-test.zip opencode-archive-test)
  unzip -p /tmp/opencode-archive-test.zip opencode-archive-test | grep -q "archive test"
  python3 -c "import serial"
  command -v ffmpeg
  command -v v4l2-ctl
  command -v pybadge-photo
  test -r /opt/pybadge/example/code.py
  python3 -c "import ast; ast.parse(open(\"/opt/pybadge/example/code.py\").read()); ast.parse(open(\"/opt/pybadge/example/game.py\").read())"
  ffmpeg -hide_banner -loglevel error -f lavfi -i color=c=red:s=32x32 -frames:v 1 -threads 1 -update 1 -y /tmp/camera-test.jpg
  test -s /tmp/camera-test.jpg
  for cli in opencode opencode2; do
    version=$("$cli" --version)
    echo "$version"
    test "$version" = "opencode v$OPENCODE_VERSION"
  done
'
