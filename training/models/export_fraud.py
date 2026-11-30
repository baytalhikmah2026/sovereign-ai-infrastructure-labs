"""Train Meridian Bank's tiny fraud scorer and publish it for Triton in two formats (Lab 41).

The same model is saved as ONNX and as TorchScript, each with its Triton config, under
s3://models/triton/<model name>/ on the bank's own S3 storage.
"""

import io
import os

import s3fs
import torch
from torch import nn

FEATURES = 8  # amount, hour, foreign card, new device, purchases last hour, ...


class FraudScorer(nn.Module):
    """Eight numbers about a card payment in, a fraud risk between 0 and 1 out."""

    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(FEATURES, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, transaction):
        return torch.sigmoid(self.net(transaction))


def training_data(n=4096):
    """Made-up payments: risky when large, foreign, at night and on a new device."""
    gen = torch.Generator().manual_seed(41)
    x = torch.rand(n, FEATURES, generator=gen)
    score = 2.5 * x[:, 0] + 1.5 * x[:, 2] + 1.5 * x[:, 3] + 1.0 * (x[:, 1] < 0.25).float()
    y = (score > 3.2).float().unsqueeze(1)
    return x, y


def train():
    torch.manual_seed(41)
    model = FraudScorer()
    x, y = training_data()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    for _ in range(300):
        loss = nn.functional.binary_cross_entropy(model(x), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    accuracy = ((model(x) > 0.5).float() == y).float().mean().item()
    print(f"trained: loss {loss.item():.3f}, accuracy {accuracy:.1%}", flush=True)
    return model.eval()


def config(name, platform, input_name, output_name):
    """Triton's description of a model: its format, inputs, outputs, and where it runs."""
    return f"""name: "{name}"
platform: "{platform}"
max_batch_size: 32
input [ {{ name: "{input_name}", data_type: TYPE_FP32, dims: [ {FEATURES} ] }} ]
output [ {{ name: "{output_name}", data_type: TYPE_FP32, dims: [ 1 ] }} ]
instance_group [ {{ kind: KIND_CPU, count: 1 }} ]
"""


def main():
    model = train()
    example = torch.rand(4, FEATURES)

    # Format 1: ONNX, an open format many engines can read
    onnx_file = "/tmp/model.onnx"
    batch = torch.export.Dim("batch", min=1, max=32)
    torch.onnx.export(
        model,
        (example,),
        onnx_file,
        input_names=["transaction"],
        output_names=["risk"],
        dynamic_shapes={"transaction": {0: batch}},
        dynamo=True,
    )

    # Format 2: TorchScript, the saved form of a PyTorch model that Triton's PyTorch engine reads
    torch_buffer = io.BytesIO()
    torch.jit.save(torch.jit.trace(model, example), torch_buffer)

    s3 = s3fs.S3FileSystem(client_kwargs={"endpoint_url": os.environ["S3_ENDPOINT"]})
    if not s3.exists("models"):
        s3.mkdir("models")
    with open(onnx_file, "rb") as f:
        s3.pipe("models/triton/fraud_onnx/1/model.onnx", f.read())
    s3.pipe("models/triton/fraud_onnx/config.pbtxt",
            config("fraud_onnx", "onnxruntime_onnx", "transaction", "risk").encode())
    s3.pipe("models/triton/fraud_torch/1/model.pt", torch_buffer.getvalue())
    s3.pipe("models/triton/fraud_torch/config.pbtxt",
            config("fraud_torch", "pytorch_libtorch", "INPUT__0", "OUTPUT__0").encode())

    for path in sorted(s3.find("models/triton")):
        print(f"published s3://{path}  ({s3.size(path):,} bytes)", flush=True)


if __name__ == "__main__":
    main()
