#!/usr/bin/env bash
# show-agentic-setup — read-only inventory of local agentic tooling.
# Usage: scan.sh [--markdown] [--no-sizes] [--no-net]
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$DIR/scan.py" "$@"
