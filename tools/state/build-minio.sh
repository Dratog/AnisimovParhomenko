#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
release=RELEASE.2025-09-07T16-13-09Z
archive="${XDG_CACHE_HOME:-$HOME/.cache}/anisimov/minio-$release.zip"
mkdir -p "$(dirname "$archive")"
if [[ ! -f "$archive" ]]; then
  curl -4 -fL --retry 3 --connect-timeout 10 --max-time 180 \
    "https://github.com/minio/minio/archive/refs/tags/$release.zip" -o "$archive"
fi
echo "91ff05ab9a16274ae07b364eb0f4e27a1bc904d4f45d7386d9910cbe8635875d  $archive" | sha256sum -c -
workdir=$(mktemp -d /tmp/anisimov-minio.XXXXXX)
trap 'rm -rf -- "$workdir"' EXIT
python3.12 -m zipfile -e "$archive" "$workdir"
docker build -f "$root/tools/state/Dockerfile" -t praktikum-state:lesson7 "$workdir/minio-$release"
