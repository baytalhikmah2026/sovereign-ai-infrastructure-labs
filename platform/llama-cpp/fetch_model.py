"""Download one GGUF model file from s3://models/gguf/ into /models before llama-server starts.

Lab 43 used s3fs, installed from the internet at every start. Lab 94 (air gap): only the Python
standard library, so nothing is downloaded from outside. The request is signed with AWS
Signature Version 4, the way every S3 server (our SeaweedFS too) checks who is asking.
"""
import hashlib
import hmac
import os
import shutil
import urllib.parse
import urllib.request
from datetime import datetime, timezone

REGION = "us-east-1"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


def _hmac(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()


def signed_get(endpoint: str, path: str, access_key: str, secret_key: str) -> urllib.request.Request:
    """A GET request for <endpoint><path>, signed with SigV4 (path-style, empty body)."""
    host = urllib.parse.urlsplit(endpoint).netloc
    now = datetime.now(timezone.utc)
    amz_date, day = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    uri = urllib.parse.quote(path, safe="/")
    headers = {"host": host, "x-amz-content-sha256": EMPTY_SHA256, "x-amz-date": amz_date}
    signed_headers = ";".join(sorted(headers))
    canonical = "\n".join(
        ["GET", uri, ""] + [f"{k}:{headers[k]}" for k in sorted(headers)] + ["", signed_headers, EMPTY_SHA256]
    )
    scope = f"{day}/{REGION}/s3/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])
    key = _hmac(_hmac(_hmac(_hmac(f"AWS4{secret_key}".encode(), day), REGION), "s3"), "aws4_request")
    signature = hmac.new(key, to_sign.encode(), hashlib.sha256).hexdigest()
    headers["authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return urllib.request.Request(endpoint.rstrip("/") + uri, headers=headers)


def main() -> None:
    name = os.environ["MODEL_FILE"]
    request = signed_get(
        os.environ["S3_ENDPOINT"],
        f"/models/gguf/{name}",
        os.environ["AWS_ACCESS_KEY_ID"],
        os.environ["AWS_SECRET_ACCESS_KEY"],
    )
    with urllib.request.urlopen(request, timeout=60) as response, open(f"/models/{name}", "wb") as out:
        shutil.copyfileobj(response, out, length=1024 * 1024)
    size_mb = os.path.getsize(f"/models/{name}") / 1_000_000
    print(f"fetched {name}: {size_mb:.0f} MB")


if __name__ == "__main__":
    main()
