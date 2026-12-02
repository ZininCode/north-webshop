#!/bin/sh
# Installed as both gateway and the dedicated accounts' login shell. Ignore shell arguments.
exec /usr/bin/python3 -I -B /usr/local/libexec/northtrade/ssh_gateway.py
