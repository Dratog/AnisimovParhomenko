"""Create local MinIO credentials outside the checkout; never overwrite them."""

import os
import secrets
from pathlib import Path


def main():
    directory = Path.home() / ".local/state/anisimov-stage3"
    if directory.is_symlink():
        raise RuntimeError("Credentials directory must not be a symbolic link")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    if directory.stat().st_mode & 0o777 != 0o700:
        raise RuntimeError("Credentials directory must have mode 700")
    path = directory / "state.env"
    if path.is_symlink() or (path.exists() and path.stat().st_mode & 0o777 != 0o600):
        raise RuntimeError("Credentials must be a regular private file with mode 600")
    if not path.exists():
        password = secrets.token_urlsafe(36)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(
                f"MINIO_ROOT_USER=praktikum\nMINIO_ROOT_PASSWORD={password}\n"
                f"AWS_ACCESS_KEY_ID=praktikum\nAWS_SECRET_ACCESS_KEY={password}\n"
            )
    if "\nTF_VAR_db_password=" not in "\n" + path.read_text():
        with path.open("a") as stream:
            stream.write(f"TF_VAR_db_password={secrets.token_urlsafe(36)}\n")
    print(f"Credentials file (values hidden): {path}")


if __name__ == "__main__":
    main()
