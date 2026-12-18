#!/bin/sh
# Default only verifies archived public packet; explicit legacy O2 route remains gated.
set -eu
here="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" -eq 0 ]; then
    exec python3 "$here/readiness.py" --platform linux
fi
exec python3 "$here/operator_kit.py" "$@"
