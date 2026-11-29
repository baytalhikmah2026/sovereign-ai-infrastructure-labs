"""Meridian Bank hello service.

Answers every web request with a greeting and the name of the machine (or Pod) that served it.
Every request is logged as one line of JSON, so log tools can read the fields later.
"""
import json
import os
import socket
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "8080"))
GREETING = os.environ.get("GREETING", "Hello from Meridian Bank")


def log(level: str, message: str, **fields) -> None:
    record = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "level": level,
        "service": "hello",
        "host": socket.gethostname(),
        "message": message,
        **fields,
    }
    print(json.dumps(record), flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = f"{GREETING} | served by {socket.gethostname()}\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        status = args[1] if len(args) > 1 else ""
        log("info", "request", path=self.path, status=status, client=self.client_address[0])


if __name__ == "__main__":
    log("info", "starting", port=PORT)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
