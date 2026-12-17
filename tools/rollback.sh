#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
TIMEFORMAT='Rollback elapsed: %3R seconds'
# No checksum or download: only a previously verified retained environment works.
time bash "$root/tools/deploy.sh" "${1:?Usage: bash tools/rollback.sh v0.1.0}"
