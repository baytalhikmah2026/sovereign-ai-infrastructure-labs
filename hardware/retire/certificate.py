"""Lab 98: a signed certificate that a server's data was destroyed, and a check of it.

Usage (on sovereign-01, from the project folder):
  uv run --with cryptography==50.0.2 python hardware/retire/certificate.py issue \
      --redfish http://127.0.0.1:8000 --system gpu-node-07 --disk ~/retire/disk.img \
      --header-before ~/retire/header-before.sha256 --out ~/retire/certificate.json
  uv run --with cryptography==50.0.2 python hardware/retire/certificate.py verify ~/retire/certificate.json

The certificate records what was retired (from the server's Redfish BMC), how its data was
destroyed (cryptographic erase of a LUKS2 volume), and evidence: the volume header's fingerprint
before and after, and that no key slot is left. It is signed with the platform team's Ed25519
key (~/.sovereign-retire/key.pem, made on first use); anyone with the public key can check it.
"""
import argparse
import base64
import getpass
import hashlib
import json
import socket
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

KEY = Path.home() / ".sovereign-retire" / "key.pem"
HEADER_BYTES = 16 * 1024 * 1024  # LUKS2 keeps its header and key slots in the first 16 MiB


def signing_key() -> Ed25519PrivateKey:
    if KEY.exists():
        return serialization.load_pem_private_key(KEY.read_bytes(), password=None)
    key = Ed25519PrivateKey.generate()
    KEY.parent.mkdir(mode=0o700, exist_ok=True)
    KEY.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
    KEY.chmod(0o600)
    return key


def canonical(doc: dict) -> bytes:
    """The exact bytes that are signed: sorted keys, no extra spaces."""
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()


def redfish_system(base: str, name: str) -> dict:
    members = json.load(urllib.request.urlopen(f"{base}/redfish/v1/Systems", timeout=5))["Members"]
    for member in members:
        system = json.load(urllib.request.urlopen(base + member["@odata.id"], timeout=5))
        if system.get("Name") == name:
            return system
    sys.exit(f"no Redfish system named {name}")


def header_sha256(disk: Path) -> str:
    with open(disk, "rb") as f:
        return hashlib.sha256(f.read(HEADER_BYTES)).hexdigest()


def keyslots_left(disk: Path) -> int:
    dump = subprocess.run(["sudo", "cryptsetup", "luksDump", "--dump-json-metadata", str(disk)],
                          capture_output=True, text=True, check=True).stdout
    return len(json.loads(dump).get("keyslots", {}))


def issue(args) -> None:
    disk = Path(args.disk).expanduser()
    system = redfish_system(args.redfish, args.system)
    before = Path(args.header_before).expanduser().read_text().split()[0]
    after, slots = header_sha256(disk), keyslots_left(disk)
    if slots != 0 or after == before:
        sys.exit(f"refusing to certify: {slots} key slot(s) left, header changed: {after != before}")
    key = signing_key()
    body = {
        "certificate": "Meridian Bank data destruction certificate",
        "asset": {"name": system["Name"], "uuid": system.get("UUID", system["Id"]),
                  "power_state": system.get("PowerState"), "source": f"{args.redfish}{system['@odata.id']}"},
        "media": {"file": str(disk), "type": "LUKS2 encrypted volume"},
        "method": "Cryptographic erase: all LUKS2 key slots destroyed (cryptsetup luksErase); "
                  "NIST SP 800-88 Purge by cryptographic erase",
        "evidence": {"header_sha256_before": before, "header_sha256_after": after, "keyslots_left": slots},
        "performed_by": f"{getpass.getuser()}@{socket.gethostname()}",
        "performed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    signature = key.sign(canonical(body))
    cert = {"body": body, "signature": {"alg": "Ed25519", "public_key": base64.b64encode(raw).decode(),
                                       "value": base64.b64encode(signature).decode()}}
    Path(args.out).expanduser().write_text(json.dumps(cert, indent=2) + "\n")
    print(f"certificate for {system['Name']} written to {args.out}")


def verify(args) -> None:
    cert = json.loads(Path(args.file).expanduser().read_text())
    public = Ed25519PublicKey.from_public_bytes(base64.b64decode(cert["signature"]["public_key"]))
    try:
        public.verify(base64.b64decode(cert["signature"]["value"]), canonical(cert["body"]))
    except InvalidSignature:
        sys.exit("INVALID: the certificate was changed after it was signed")
    body = cert["body"]
    print(f"VALID: {body['asset']['name']} erased at {body['performed_at']} by {body['performed_by']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("issue")
    p.add_argument("--redfish", required=True)
    p.add_argument("--system", required=True)
    p.add_argument("--disk", required=True)
    p.add_argument("--header-before", required=True)
    p.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("file")
    args = parser.parse_args()
    if args.cmd == "issue":
        issue(args)
    else:
        verify(args)


if __name__ == "__main__":
    main()
