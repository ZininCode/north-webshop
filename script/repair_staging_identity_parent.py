"""Operator-only targeted repair; no provisioning, helper install, deployment or service actions."""
import argparse
from pathlib import Path
import sys
from repair_staging_helper_permissions import run_remote


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--known-hosts',type=Path,default=Path.home()/'.ssh/northtrade-staging-known_hosts')
    args=parser.parse_args()
    source=Path(__file__).with_name('staging_identity_permissions.py').read_text()
    return run_remote(source,args.known_hosts)


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,RuntimeError,KeyboardInterrupt):
        print('FAIL identity-parent repair: administrative terminal/transport/host pin unavailable; no fallback',file=sys.stderr)
        raise SystemExit(1)
