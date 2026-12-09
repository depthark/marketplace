#!/usr/bin/env bash
# show-agentic-setup — read-only inventory of local agentic tooling.
# Usage: scan.sh [--markdown] [--no-sizes] [--no-net]
# Works in any bash (macOS, Linux, Git Bash / WSL on Windows); scan.py itself also runs without bash.
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# python3 first; `python` and `py -3` cover Windows, where `python3` may be the Store stub.
for py in python3 python; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    exec "$py" "$DIR/scan.py" "$@"
  fi
done
if command -v py >/dev/null 2>&1; then
  exec py -3 "$DIR/scan.py" "$@"
fi
echo "show-agentic-setup: needs Python 3.8+ (python3, python or py -3 on PATH)" >&2
exit 1
