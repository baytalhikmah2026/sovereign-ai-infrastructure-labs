"""Send fraud-scoring calls to Triton over gRPC and count which server answered them (Lab 49).

Round 1 goes through the normal Kubernetes Service, round 2 through Envoy.
The per-server counts come from each Triton's own Prometheus metrics on port 8002.
"""

import re
import socket
import urllib.request

import numpy as np
import tritonclient.grpc as grpcclient

HEADLESS = "triton-headless.ai-serving.svc.cluster.local"
CALLS = 200
SUCCESS = re.compile(r'^nv_inference_request_success\{[^}]*model="fraud_onnx"[^}]*\} (\d+)', re.M)


def answered_so_far():
    """Successful fraud_onnx calls per Triton Pod, read from each Pod's metrics page."""
    ips = sorted({info[4][0] for info in socket.getaddrinfo(HEADLESS, 8002, proto=socket.IPPROTO_TCP)})
    counts = {}
    for ip in ips:
        page = urllib.request.urlopen(f"http://{ip}:8002/metrics", timeout=5).read().decode()
        match = SUCCESS.search(page)
        counts[ip] = int(match.group(1)) if match else 0
    return counts


def round_of_calls(target):
    client = grpcclient.InferenceServerClient(target)  # one gRPC connection, reused for every call
    payment = np.random.default_rng(49).random((1, 8), dtype=np.float32)
    before = answered_so_far()
    for _ in range(CALLS):
        data = grpcclient.InferInput("transaction", list(payment.shape), "FP32")
        data.set_data_from_numpy(payment)
        client.infer("fraud_onnx", [data])
    after = answered_so_far()
    shares = ", ".join(f"{ip} answered {after[ip] - before.get(ip, 0)}" for ip in after)
    print(f"{CALLS} calls via {target}: {shares}", flush=True)


round_of_calls("triton.ai-serving.svc.cluster.local:8001")
round_of_calls("envoy.ai-serving.svc.cluster.local:9000")
