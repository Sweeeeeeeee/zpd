"""Renew an expired ZPD worker session for direct HTTPS on a private IPv4 LAN.

Run with the coordinator stopped or with only expired listeners running. The
operator starts the LAN listener with the generated certificate and key. Each
worker gets its own replacement worker.json, with its checkpoint directory
and training bundle unchanged.
"""

import argparse
from contextlib import ExitStack
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import tempfile
import time
from zipfile import ZIP_DEFLATED, ZipFile


def renew(root, address, network, port, hours):
    ip = ipaddress.IPv4Address(address)
    subnet = ipaddress.IPv4Network(network)
    if not (subnet.is_private and ip in subnet and ip.is_private and not (ip.is_loopback or ip.is_link_local or ip.is_unspecified)):
        raise ValueError("Use the coordinator's private IPv4 address and LAN subnet.")
    if not 1024 <= port <= 65535 or not 0 < hours <= 24:
        raise ValueError("Use an unprivileged port and a lifetime of at most 24 hours.")
    session_file = root / "session.json"
    previous = json.loads(session_file.read_bytes())
    now = int(time.time())
    if previous["expires"] > now:
        raise ValueError("This session is still active.")
    slots = sorted(previous["tokens"], key=lambda slot: int(slot[2:]))
    if not slots or any(not re.fullmatch(r"pc[1-9][0-9]?", slot) or not (root / slot).is_dir() for slot in slots):
        raise ValueError("The session contains an invalid worker slot.")
    archive_path = root / "windows-lan-renewal.zip"
    cert_path = root / "lan-renewal-cert.pem"
    key_path = root / "lan-renewal-key.pem"
    backup_path = root / "session-before-lan-renewal.json"
    outputs = (archive_path, cert_path, key_path, backup_path)
    if any(path.exists() for path in outputs):
        raise FileExistsError("A LAN renewal already exists in this session directory.")

    with ZipFile(root / "windows.zip") as old:
        configs = {slot: json.loads(old.read(f"{slot.upper()}/worker.json")) for slot in slots}
    for slot, config in configs.items():
        if (config["slot"] != slot or config["session"] != root.name
                or config.get("updatePublicKey", "") != previous.get("updatePublicKey", "")):
            raise ValueError("The Windows kit has a different slot, session, or update key.")
    session = {**previous, "expires": now + int(hours * 3600),
               "tokens": {slot: secrets.token_hex(32) for slot in slots}}
    url = f"https://{ip}:{port}"
    with tempfile.TemporaryDirectory(dir=root) as work:
        stage = Path(work)
        cert, key = stage / "cert.pem", stage / "key.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes", "-days", "3",
                        "-subj", "/CN=ZPD worker coordinator", "-addext", f"subjectAltName=IP:{ip}",
                        "-addext", "extendedKeyUsage=serverAuth", "-out", str(cert), "-keyout", str(key)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text(encoding="ascii"))).hexdigest()
        archive = stage / "renewal.zip"
        with ZipFile(archive, "w", ZIP_DEFLATED) as kit:
            kit.writestr("READ-ME.txt", "Extract this ZIP. Copy worker.json from the matching PC folder into the original folder beside START-BACKGROUND.exe.\r\n"
                         "Allow an expired worker to exit before starting it again. Keep the original kit's training.zip and Python installer.\r\n"
                         "Start START-BACKGROUND.exe on the same Wi-Fi as the coordinator. Keep these enrollment files private.\r\n")
            for slot, config in configs.items():
                config.update(url=url, token=session["tokens"][slot], expires=session["expires"], tlsCertSHA256=pin)
                kit.writestr(f"{slot.upper()}/worker.json", json.dumps(config, indent=2) + "\n")
        current = stage / "session.json"
        current.write_text(json.dumps(session, indent=2) + "\n", encoding="utf-8")
        for path in (archive, cert, key, current):
            path.chmod(0o600)
        with ExitStack() as rollback:
            for source, target in zip((archive, cert, key, session_file), outputs, strict=True):
                os.link(source, target)
                rollback.callback(target.unlink)
            current.replace(session_file)
            rollback.pop_all()
    return archive_path, len(slots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True, type=Path)
    parser.add_argument("--address", required=True)
    parser.add_argument("--network", required=True)
    parser.add_argument("--port", type=int, default=18769)
    parser.add_argument("--hours", type=float, default=24)
    args = parser.parse_args()
    try:
        archive, slots = renew(args.session, args.address, args.network, args.port, args.hours)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Renewed {slots} enrollments in {archive}")


if __name__ == "__main__":
    main()
