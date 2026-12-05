#!/usr/bin/env bash
set -euo pipefail
: "${MINIO_ROOT_USER:?Set MINIO_ROOT_USER outside Git}"
: "${MINIO_ROOT_PASSWORD:?Set MINIO_ROOT_PASSWORD outside Git}"
export MINIO_ROOT_USER MINIO_ROOT_PASSWORD
name=praktikum-state
volume=praktikum-state-data
label=anisimov-stage3
if docker container inspect "$name" >/dev/null 2>&1; then
  [[ $(docker inspect -f '{{index .Config.Labels "owner"}}' "$name") == "$label" ]] || { echo "Container name belongs to another owner" >&2; exit 1; }
  docker start "$name"
else
  if docker volume inspect "$volume" >/dev/null 2>&1; then
    [[ $(docker volume inspect -f '{{index .Labels "owner"}}' "$volume") == "$label" ]] || { echo "Volume belongs to another owner" >&2; exit 1; }
  else
    docker volume create --label "owner=$label" "$volume"
  fi
  docker run -d --name "$name" --label "owner=$label" --restart unless-stopped \
    -p 127.0.0.1:9000:9000 -p 127.0.0.1:9001:9001 \
    -e MINIO_ROOT_USER -e MINIO_ROOT_PASSWORD \
    -v "$volume:/data" praktikum-state:lesson7 server /data --console-address :9001
fi
