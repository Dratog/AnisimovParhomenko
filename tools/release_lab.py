"""Build from committed sources and test real deploys through a local HTTP fixture.

No tags, GitHub Releases, credentials or state are created by this tool.
Artifacts/provenance and unredacted operational logs remain outside the checkout.
"""

import argparse
import functools
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import tomllib
import urllib.request
import zipfile
from email.parser import BytesParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = Path.home() / ".local/state/anisimov-stage4"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(ref, version):
    commit = subprocess.check_output(
        ["git", "rev-parse", f"{ref}^{{commit}}"], cwd=ROOT, text=True
    ).strip()
    target = LAB / "artifacts" / f"v{version}"
    target.mkdir(parents=True, exist_ok=True)
    wheel = target / f"orders-{version}-py3-none-any.whl"
    provenance = target / "provenance.json"
    if provenance.exists():
        record = json.loads(provenance.read_text())
        if record["commit"] != commit or record["sha256"] != sha256(wheel):
            raise ValueError("An existing lab artifact is immutable; choose a fresh lab directory")
        print(json.dumps(record))
        return
    archive = subprocess.check_output(["git", "archive", commit, "services/orders"], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="orders-source-") as temporary:
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            source.extractall(temporary, filter="data")
        package = Path(temporary) / "services/orders"
        config = tomllib.loads((package / "pyproject.toml").read_text())
        if config["project"]["version"] != version:
            raise ValueError("The source commit must actually declare the requested version")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "build",
                "--wheel",
                "--no-isolation",
                "--outdir",
                str(target),
                str(package),
            ],
            check=True,
        )
    with zipfile.ZipFile(wheel) as package:
        metadata = next(name for name in package.namelist() if name.endswith(".dist-info/METADATA"))
        if BytesParser().parsebytes(package.read(metadata))["Version"] != version:
            raise ValueError("Wheel metadata does not match the selected source")
    record = {"commit": commit, "version": version, "sha256": sha256(wheel), "lab_only": True}
    provenance.write_text(json.dumps(record, indent=2) + "\n")
    (target / "SHA256SUMS").write_text(f"{record['sha256']}  {wheel.name}\n")
    print(json.dumps(record))


def health():
    result = {}
    for port in (8101, 8102):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=4) as response:
                result[str(port)] = json.load(response)
        except (OSError, ValueError) as error:
            result[str(port)] = {"error": str(error)}
    return result


def diagnostics():
    result = {}
    for port in (2201, 2202):
        process = subprocess.run(
            [
                "ssh",
                "-i",
                str(Path.home() / ".ssh/id_ed25519"),
                "-o",
                "StrictHostKeyChecking=accept-new",
                "-o",
                "UserKnownHostsFile=/dev/null",
                "-p",
                str(port),
                "deploy@127.0.0.1",
                "sudo supervisorctl status orders; readlink /opt/orders/current; "
                "tail -12 /opt/orders/orders-error.log",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        result[str(port)] = process.stdout
    return result


def deploy(args):
    record = json.loads((LAB / "artifacts" / f"v{args.version}" / "provenance.json").read_text())
    requests = []

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, fmt, *values):
            requests.append(fmt % values)

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=str(LAB / "artifacts"))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    ansible = Path(sys.executable).with_name("ansible-playbook")
    command = [
        str(ansible) if ansible.is_file() else "ansible-playbook",
        "-i",
        "infra/ansible/inventory.ini",
        "infra/ansible/site.yml",
        "-e",
        f"version=v{args.version}",
        "-e",
        f"release_base_url=http://127.0.0.1:{server.server_port}",
    ]
    if not args.cached:
        command += ["-e", f"release_checksum=sha256:{args.checksum or record['sha256']}"]
    if args.limit:
        command += ["--limit", args.limit]
    for value in args.extra:
        command += ["-e", value]
    environment = dict(os.environ, ANSIBLE_CONFIG=str(ROOT / "infra/ansible/ansible.cfg"))
    before = health()
    started = time.monotonic()
    log = LAB / f"{args.label}.log"
    try:
        with log.open("w") as stream:
            process = subprocess.run(
                command, cwd=ROOT, env=environment, stdout=stream, stderr=subprocess.STDOUT
            )
        elapsed = time.monotonic() - started
        report = {
            "lab_only": True,
            "source": record,
            "returncode": process.returncode,
            "elapsed_seconds": round(elapsed, 3),
            "http_requests": len(requests),
            "before": before,
            "after": health(),
            "diagnostics": diagnostics(),
            "log": str(log),
        }
        (LAB / f"{args.label}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    finally:
        server.shutdown()
        server.server_close()
    raise SystemExit(process.returncode)


def main():
    os.umask(0o077)
    LAB.mkdir(parents=True, exist_ok=True, mode=0o700)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("ref")
    builder.add_argument("version")
    installer = sub.add_parser("deploy")
    installer.add_argument("version")
    installer.add_argument("--label", required=True)
    installer.add_argument("--cached", action="store_true")
    installer.add_argument("--checksum")
    installer.add_argument("--extra", action="append", default=[])
    installer.add_argument("--limit")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("Expected numeric semantic version")
    if args.action == "build":
        build(args.ref, args.version)
    else:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", args.label):
            parser.error("Unsafe log label")
        deploy(args)


if __name__ == "__main__":
    main()
