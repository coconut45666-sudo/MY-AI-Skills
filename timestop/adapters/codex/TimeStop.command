#!/bin/sh
# Launch the local installer. Opening this file alone does not apply a change.
cd "$(dirname "$0")/../.." || exit 1
if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' 'Python 3.9+ required / 需要 Python 3.9 或更高版本'
    exit 1
fi
exec python3 -B -E -s scripts/setup_codex.py "$@"
