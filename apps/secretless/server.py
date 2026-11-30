"""Model store (Lab 54): answers only callers that prove the SPIFFE ID of the RAG worker.

No password, no API key: each side shows the X.509 identity SPIRE gave its Pod.
The certificate files are read again for every connection, so renewed ones are used at once.
"""
import http.server
import ssl

CERTS = "/certs"
ALLOWED = {"spiffe://sovereign.local/ns/ai-data/sa/rag-worker"}


def make_context() -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(f"{CERTS}/svid.pem", f"{CERTS}/svid_key.pem")
    ctx.load_verify_locations(f"{CERTS}/svid_bundle.pem")
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx


def spiffe_ids(cert: dict) -> list:
    return [value for kind, value in cert.get("subjectAltName", ()) if kind == "URI"]


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        caller = spiffe_ids(self.connection.getpeercert())
        allowed = any(i in ALLOWED for i in caller)
        self.send_response(200 if allowed else 403)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        if allowed:
            self.wfile.write(b"model card: fraud-scorer v2, owner risk-team, region eu\n")
        else:
            self.wfile.write(f"refused: {caller}\n".encode())

    def log_message(self, fmt, *args):
        print(f"{self.client_address[0]} {fmt % args}", flush=True)


class MTLSServer(http.server.ThreadingHTTPServer):
    def get_request(self):
        sock, addr = super().get_request()
        # A failed handshake raises ssl.SSLError (an OSError), and the server skips that caller
        return make_context().wrap_socket(sock, server_side=True), addr


if __name__ == "__main__":
    print("model-store listening on :8443 (mTLS, SPIFFE IDs)", flush=True)
    MTLSServer(("0.0.0.0", 8443), Handler).serve_forever()
