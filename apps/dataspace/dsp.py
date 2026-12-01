"""Lab 93: the small toolbox every dataspace participant shares.

- did:web identifiers and their DID documents (who is who);
- signed tokens (compact JWS, EdDSA with Ed25519 keys): credentials, requests, agreements.
Only `cryptography` is needed; JSON Web Keys follow RFC 8037 (kty OKP, crv Ed25519).
"""
import base64
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64url(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def load_private_key(pem: bytes) -> Ed25519PrivateKey:
    return serialization.load_pem_private_key(pem, password=None)


def public_jwk(key: Ed25519PrivateKey) -> dict:
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return {"kty": "OKP", "crv": "Ed25519", "x": b64url(raw)}


def did_web(host: str) -> str:
    """did:web:<host>; the document lives at <host>/.well-known/did.json."""
    return f"did:web:{host}"


def did_document(did: str, key: Ed25519PrivateKey) -> dict:
    kid = f"{did}#key-1"
    return {
        "@context": ["https://www.w3.org/ns/did/v1", "https://w3id.org/security/suites/jws-2020/v1"],
        "id": did,
        "verificationMethod": [
            {"id": kid, "type": "JsonWebKey2020", "controller": did, "publicKeyJwk": public_jwk(key)}
        ],
        "authentication": [kid],
        "assertionMethod": [kid],
    }


def sign(key: Ed25519PrivateKey, kid: str, payload: dict, typ: str = "JWT") -> str:
    header = {"alg": "EdDSA", "typ": typ, "kid": kid}
    signing_input = b64url(json.dumps(header).encode()) + "." + b64url(json.dumps(payload).encode())
    return signing_input + "." + b64url(key.sign(signing_input.encode()))


def header_of(token: str) -> dict:
    return json.loads(unb64url(token.split(".")[0]))


def verify(token: str, jwk: dict) -> dict:
    """Return the payload if `token` was signed by the key in `jwk`; raise ValueError if not."""
    try:
        head, body, sig = token.split(".")
        if json.loads(unb64url(head)).get("alg") != "EdDSA" or jwk.get("crv") != "Ed25519":
            raise ValueError("only EdDSA with Ed25519 is accepted")
        Ed25519PublicKey.from_public_bytes(unb64url(jwk["x"])).verify(
            unb64url(sig), f"{head}.{body}".encode()
        )
    except (InvalidSignature, ValueError, KeyError) as err:
        raise ValueError(f"bad signature: {err or 'does not match the key'}") from None
    return json.loads(unb64url(body))
