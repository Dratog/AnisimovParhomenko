"""Create local MinIO credentials outside the checkout; never overwrite them."""

import os
import secrets
from pathlib import Path


def main():
    directory = Path.home() / ".local/state/anisimov-stage3"
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / "state.env"
    if not path.exists():
        password = secrets.token_urlsafe(36)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(
                f"MINIO_ROOT_USER=praktikum\nMINIO_ROOT_PASSWORD={password}\n"
                f"AWS_ACCESS_KEY_ID=praktikum\nAWS_SECRET_ACCESS_KEY={password}\n"
            )
    print(f"Credentials file (values hidden): {path}")


if __name__ == "__main__":
    main()
