"""Write the non-secret OpenTofu inventory output atomically as UTF-8."""

import os
import subprocess
import tempfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        ["tofu", "output", "-raw", "ansible_inventory"],
        cwd=root / "infra/terraform",
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if not result.stdout.startswith("[app]\n"):
        raise ValueError("OpenTofu did not return an app inventory")
    target = root / "infra/ansible/inventory.ini"
    descriptor, temporary = tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(result.stdout)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print(f"Inventory written: {target}")


if __name__ == "__main__":
    main()
