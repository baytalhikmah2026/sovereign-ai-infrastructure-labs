"""Lab 93: the dataspace authority issues an identity and a participant credential.

Run on sovereign-01, from the project folder:
    uv run --with cryptography==50.0.2 python apps/dataspace/issue.py \
        <name> "<legal name>" <country code> <region>
Example:
    uv run --with cryptography==50.0.2 python apps/dataspace/issue.py meridian "Meridian Bank" DE eu

- The authority's own key is made once, in ~/.dataspace/authority.pem, and never leaves this machine.
  Its public key goes to apps/dataspace/trust-anchor.json (public, safe for Git): every connector
  trusts credentials signed by it, like a browser trusts a root certificate.
- The participant gets ~/.dataspace/<name>/key.pem (its own private key) and credential.jwt
  (a verifiable credential saying who it is, signed by the authority, valid for 90 days).
"""
import json
import sys
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).parent))
import dsp  # noqa: E402

HOME = Path.home() / ".dataspace"
AUTHORITY_DID = "did:web:authority.dataspace.meridian.local"
NAMESPACE = "dataspace"


def private_key(path: Path) -> Ed25519PrivateKey:
    if path.exists():
        return dsp.load_private_key(path.read_bytes())
    key = Ed25519PrivateKey.generate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    path.chmod(0o600)
    return key


def main() -> None:
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    name, legal_name, country, region = sys.argv[1:]
    authority = private_key(HOME / "authority.pem")
    anchor = {"issuer": AUTHORITY_DID, "kid": f"{AUTHORITY_DID}#key-1", "publicKeyJwk": dsp.public_jwk(authority)}
    Path(__file__).with_name("trust-anchor.json").write_text(json.dumps(anchor, indent=2) + "\n")

    private_key(HOME / name / "key.pem")  # the participant's own key, made once
    holder = dsp.did_web(f"{name}-connector.{NAMESPACE}.svc.cluster.local")
    now = int(time.time())
    credential = dsp.sign(
        authority,
        anchor["kid"],
        {
            "iss": AUTHORITY_DID,
            "sub": holder,
            "nbf": now,
            "exp": now + 90 * 24 * 3600,
            "vc": {
                "@context": ["https://www.w3.org/2018/credentials/v1"],
                "type": ["VerifiableCredential", "DataspaceParticipantCredential"],
                "credentialSubject": {
                    "id": holder,
                    "legalName": legal_name,
                    "countryCode": country,
                    "region": region,
                },
            },
        },
    )
    (HOME / name / "credential.jwt").write_text(credential + "\n")
    print(f"{name}: {holder}")
    print(f"  key and credential in {HOME / name}")
    print(f"  load them with: kubectl create secret generic {name}-identity -n {NAMESPACE} "
          f"--from-file={HOME / name}/key.pem --from-file={HOME / name}/credential.jwt")


if __name__ == "__main__":
    main()
