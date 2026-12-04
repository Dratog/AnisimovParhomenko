"""Reject tags that do not identify the exact configured orders version."""

import re
import sys
import tomllib
from pathlib import Path


def check(tag: str) -> str:
    root = Path(__file__).resolve().parents[1]
    version = tomllib.loads((root / "services/orders/pyproject.toml").read_text())["project"][
        "version"
    ]
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag) or tag != f"v{version}":
        raise ValueError(f"Tag {tag!r} does not match orders version {version!r}")
    return version


if __name__ == "__main__":
    print(check(sys.argv[1]))
