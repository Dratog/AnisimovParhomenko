#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
export PATH="$HOME/.local/share/anisimov-stage3-venv/bin:$PATH"
export ANSIBLE_CONFIG="$root/infra/ansible/ansible.cfg"
version=${1:?Usage: bash tools/deploy.sh v0.1.0 [sha256:digest]}
args=(-e "version=$version")
if [[ -n ${2:-} ]]; then args+=(-e "release_checksum=$2"); fi
if [[ -f infra/ansible/local.yml ]]; then args+=(-e @infra/ansible/local.yml); fi
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/site.yml "${args[@]}"
