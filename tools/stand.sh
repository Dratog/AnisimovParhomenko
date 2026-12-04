#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
export PATH="$HOME/.local/share/anisimov-stage3-venv/bin:$PATH"
export ANSIBLE_CONFIG="$root/infra/ansible/ansible.cfg"
secret_file="${STAND_SECRETS_FILE:-$HOME/.local/state/anisimov-stage3/state.env}"
if [[ -f "$secret_file" ]]; then
  [[ $(stat -c %a "$secret_file") == 600 ]] || { echo "Secrets file must have mode 600" >&2; exit 1; }
  set -a
  source "$secret_file"
  set +a
fi
: "${TF_VAR_db_password:?Load the private credentials file first}"
plugin_args=()
if [[ -n ${TOFU_PLUGIN_DIR:-} ]]; then plugin_args=(-plugin-dir="$TOFU_PLUGIN_DIR"); fi
case "${1:-up}" in
  up)
    tofu -chdir=infra/terraform init -input=false "${plugin_args[@]}"
    tofu -chdir=infra/terraform apply -var="db_port=${DB_PORT:-15433}" -auto-approve
    python3.12 scripts/write_inventory.py
    python -m build --wheel --no-isolation --outdir dist services/orders
    extra=()
    if [[ -f infra/ansible/local.yml ]]; then extra=(-e @infra/ansible/local.yml); fi
    ansible-playbook -i infra/ansible/inventory.ini infra/ansible/site.yml "${extra[@]}"
    ;;
  destroy)
    # Interactive confirmation; only resources belonging to this state.
    tofu -chdir=infra/terraform destroy -var="db_port=${DB_PORT:-15433}"
    ;;
  *) echo "Usage: bash tools/stand.sh {up|destroy}" >&2; exit 2 ;;
esac
