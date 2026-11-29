#!/bin/sh
set -eu
project_dir=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
(cd "$project_dir/frontend" && npm test && npm run build)
(cd "$project_dir/backend" && ./gradlew test bootJar)
printf '%s\n' 'Local unit tests and separate frontend/backend builds passed.'
printf '%s\n' 'Run ./gradlew integrationTest separately with an isolated MySQL test database.'
