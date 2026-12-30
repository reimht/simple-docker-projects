#!/bin/sh
set -eu
unset LD_PRELOAD NSS_WRAPPER_PASSWD NSS_WRAPPER_GROUP
uid=$(id -u)
gid=$(id -g)
if [ "$uid" = 0 ]; then
  echo 'Run this container with a non-root user ID.' >&2
  exit 1
fi
nss_dir=/tmp/opencode-nss
mkdir -p "$nss_dir"
printf 'opencode:x:%s:%s:OpenCode:%s:/bin/bash\n' "$uid" "$gid" "$HOME" > "$nss_dir/passwd"
cat /etc/passwd >> "$nss_dir/passwd"
printf 'opencode:x:%s:\n' "$gid" > "$nss_dir/group"
cat /etc/group >> "$nss_dir/group"
export NSS_WRAPPER_PASSWD="$nss_dir/passwd" NSS_WRAPPER_GROUP="$nss_dir/group"
export LD_PRELOAD=/usr/local/lib/libnss_wrapper.so
exec "$@"
