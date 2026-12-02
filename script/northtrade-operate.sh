#!/bin/sh
# The ONLY passwordless sudo command. No arguments accepted; request arrives through stdin.
[ "$#" -eq 0 ] || exit 126
umask 077
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
exec /usr/bin/env -i PATH="$PATH" SUDO_USER="${SUDO_USER-}" SUDO_UID="${SUDO_UID-}" /usr/bin/python3 -I -B /usr/local/libexec/northtrade/privileged_deployment.py
