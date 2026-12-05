"""Hold an actual apply prompt, prove contention, cancel and prove unlock."""

import os
import subprocess
import tempfile
import time
from pathlib import Path

from botocore.exceptions import ClientError
from init_bucket import client


def main():
    root = Path(__file__).resolve().parents[2]
    directory = root / "infra/terraform"
    probe = directory / "zz_stage3_lock_probe.tf"
    # Exclusive creation protects any pre-existing user file.
    descriptor = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        stream.write('output "stage3_lock_probe" { value = "temporary-lock-probe" }\n')
    environment = {
        key: value for key, value in os.environ.items() if not key.startswith("TF_CLI_ARGS")
    }
    args = ["-var", f"db_port={os.getenv('DB_PORT', '15433')}", "-no-color"]
    process = None
    s3 = client()
    try:
        with tempfile.TemporaryFile(mode="w+") as log:
            process = subprocess.Popen(
                ["tofu", "apply", "-input=true", *args],
                cwd=directory,
                env=environment,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
            )
            deadline = time.monotonic() + 60
            while True:
                try:
                    s3.head_object(Bucket="praktikum-state", Key="stand/terraform.tfstate.tflock")
                    break
                except ClientError as error:
                    if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                        raise
                if process.poll() is not None or time.monotonic() > deadline:
                    log.flush()
                    log.seek(0)
                    raise RuntimeError(
                        "Apply did not acquire the expected lock:\n" + log.read()[-3000:]
                    )
                time.sleep(0.5)
            blocked = subprocess.run(
                ["tofu", "plan", "-input=false", "-lock-timeout=5s", *args],
                cwd=directory,
                env=environment,
                capture_output=True,
                text=True,
                timeout=45,
            )
            assert (
                blocked.returncode != 0
                and "state lock" in (blocked.stdout + blocked.stderr).lower()
            )
            print("Concurrent plan rejected by the real S3 state lock")
            process.communicate("no\n", timeout=30)
            log.flush()
            log.seek(0)
            assert "Apply cancelled" in log.read(), "First apply must be explicitly cancelled"
        probe.unlink()
        unlocked = subprocess.run(
            ["tofu", "plan", "-input=false", "-detailed-exitcode", *args],
            cwd=directory,
            env=environment,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert unlocked.returncode == 0, "Plan after cancellation must have no changes"
        print("Apply cancelled; subsequent plan succeeds with no changes")
    finally:
        if process is not None and process.poll() is None:
            try:
                process.communicate("no\n", timeout=30)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=30)
        probe.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
