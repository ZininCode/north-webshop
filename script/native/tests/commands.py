#!/usr/bin/env python3
"""Local test boundary doubles. Filesystem, archives, hashing, locks and shell run for real."""
import os
from pathlib import Path
import shutil
import sys

command = Path(sys.argv[0]).name
args = sys.argv[1:]
root = Path(os.environ['NATIVE_TEST_ROOT'])
with (root / 'commands.log').open('a') as log:
    log.write(command + ' ' + ' '.join(args) + '\n')
if command == 'runuser':
    os.execv('/usr/bin/head', ['head', *args[4:]])
elif command == 'chown':
    pass
elif command == 'install':
    args = [value for i, value in enumerate(args) if i not in (0, 1, 2, 3)]
    os.execv('/usr/bin/install', ['install', *args])
elif command == 'sleep':
    pass
elif command == 'mysql':
    if (root / 'history-error').exists():
        sys.exit(1)
    print((root / 'database-history').read_text(), end='')
elif command == 'mysqldump':
    if (root / 'backup-error').exists():
        sys.exit(1)
    print('-- Synthetic isolated backup')
elif command == 'systemctl':
    if (root / 'state').exists():
        current = (root / 'current').resolve().name
        (root / 'running').write_text(current)
        if (root / 'change-history').exists():
            (root / 'database-history').write_text('2\t2\tV2__change.sql\t456\t1\n')
elif command == 'curl':
    running = (root / 'running').read_text().strip() if (root / 'running').exists() else ''
    if running and (root / 'unhealthy').exists() and running == (root / 'unhealthy').read_text().strip():
        sys.exit(22)
    if (root / 'frontend-public.html').exists() and '/index.html?' in args[-1]:
        sys.stdout.buffer.write((root / 'frontend-public.html').read_bytes())
    else:
        print('{"status":"UP"}')
elif command == 'aws':
    if (root / 'aws-error').exists():
        sys.exit(1)
    if args[:2] == ['cloudfront', 'create-invalidation']:
        print('TEST-INVALIDATION')
elif command == 'gh':
    if args[0] == 'api':
        print((root / 'run-metadata').read_text().strip())
    else:
        name = args[args.index('--name') + 1]
        target = args[args.index('--dir') + 1]
        kind = 'backend' if name.startswith('backend-') else 'frontend'
        shutil.copytree(root / 'download' / kind, target)
elif command in ('ssh', 'sftp'):
    if (root / 'transport-error').exists():
        sys.exit(1)
elif command == 'sudo':
    pass
else:
    raise SystemExit('Unknown local test double: ' + command)
