"""Send the local DB password to encrypted Actions Secrets via gh stdin."""

import json
import subprocess
from pathlib import Path


def main():
    account = subprocess.check_output(["gh", "api", "user", "--jq", ".login"], text=True).strip()
    if account != "Dratog":
        raise RuntimeError(
            "Run the initial CI secret setup as the existing repository owner Dratog"
        )
    repository = "Dratog/AnisimovParhomenko"
    response = subprocess.check_output(
        ["gh", "api", f"repos/{repository}/actions/secrets"], text=True
    )
    if any(item["name"] == "STAGE3_DB_PASSWORD" for item in json.loads(response)["secrets"]):
        raise RuntimeError(
            "Secret already exists; do not overwrite existing credentials automatically"
        )
    path = Path.home() / ".local/state/anisimov-stage3/state.env"
    values = dict(line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)
    subprocess.run(
        ["gh", "secret", "set", "STAGE3_DB_PASSWORD", "--repo", repository],
        input=values["TF_VAR_db_password"],
        text=True,
        check=True,
    )
    print("Encrypted Actions secret STAGE3_DB_PASSWORD created; value not logged")


if __name__ == "__main__":
    main()
