#!/bin/sh
# Default is public, model-free readiness only. No implicit build or run.
exec python3 "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/operator_kit.py" "$@"
