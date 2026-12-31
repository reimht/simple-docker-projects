#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$script_dir/fixtures/private" "$script_dir/fixtures/public"
fixture_dir="$script_dir/fixtures"
if [ -f "$fixture_dir/private/smtp-key.pem" ] && [ -f "$fixture_dir/public/smtp-cert.pem" ]; then
    exit 0
fi

umask 077
openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout "$fixture_dir/private/smtp-key.pem" \
    -out "$fixture_dir/public/smtp-cert.pem" \
    -days 3650 -subj '/CN=smtp-test' \
    -addext 'subjectAltName=DNS:smtp-test' >/dev/null 2>&1
chmod 644 "$fixture_dir/public/smtp-cert.pem"
