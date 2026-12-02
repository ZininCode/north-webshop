#!/usr/bin/env bash
# Administrative provisioning must install this file as root-owned manage-config.
# Never permit sudo execution of a client-uploaded copy of this wrapper.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
exec /usr/bin/python3 -I -B /usr/local/libexec/northtrade/staging_config.py "$@"
