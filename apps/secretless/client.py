"""RAG worker (Lab 54): every 20 seconds, fetch a model card from the model store over mTLS.

It checks the server's SPIFFE ID itself, because SPIFFE certificates carry a URI, not a host name.
"""
import http.client
import ssl
import time

CERTS = "/certs"
EXPECTED = "spiffe://sovereign.local/ns/ai-data/sa/model-store"


def fetch() -> str:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.load_verify_locations(f"{CERTS}/svid_bundle.pem")
    ctx.load_cert_chain(f"{CERTS}/svid.pem", f"{CERTS}/svid_key.pem")
    conn = http.client.HTTPSConnection("model-store.ai-data.svc.cluster.local", 8443, context=ctx, timeout=10)
    conn.connect()
    server_ids = [v for k, v in conn.sock.getpeercert().get("subjectAltName", ()) if k == "URI"]
    if EXPECTED not in server_ids:
        conn.close()
        return f"wrong server identity: {server_ids}"
    conn.request("GET", "/card")
    response = conn.getresponse()
    body = response.read().decode().strip()
    conn.close()
    return f"{response.status} {body}"


if __name__ == "__main__":
    while True:
        try:
            print(fetch(), flush=True)
        except OSError as err:
            print(f"failed: {err}", flush=True)
        time.sleep(20)
