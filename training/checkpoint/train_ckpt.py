"""Train with checkpoints on S3, and resume after a crash (Lab 39).

Every 10 steps the model is saved with torch.distributed.checkpoint (DCP) to
s3://checkpoints/fraud-model/step-NNNNNN on SeaweedFS. On start, the newest complete
checkpoint is loaded, so a replacement Pod continues where the old one stopped.
"""

import os
import time

import s3fs
import torch
import torch.distributed.checkpoint as dcp
import torch.nn.functional as F
from torch import nn
from torch.distributed.checkpoint import FsspecReader, FsspecWriter

BUCKET = "checkpoints"
RUN = "fraud-model"
TOTAL_STEPS = 60
SAVE_EVERY = 10

S3 = {
    "key": os.environ["AWS_ACCESS_KEY_ID"],
    "secret": os.environ["AWS_SECRET_ACCESS_KEY"],
    "client_kwargs": {"endpoint_url": os.environ["S3_ENDPOINT"]},
    "config_kwargs": {"s3": {"addressing_style": "path"}},
}


def latest_step(fs):
    """Newest step with a complete checkpoint (DCP writes .metadata last), or 0."""
    if not fs.exists(f"{BUCKET}/{RUN}"):
        return 0
    steps = []
    for path in fs.ls(f"{BUCKET}/{RUN}"):
        name = path.rsplit("/", 1)[-1]
        if name.startswith("step-") and fs.exists(f"{path}/.metadata"):
            steps.append(int(name.removeprefix("step-")))
    return max(steps, default=0)


def main():
    fs = s3fs.S3FileSystem(**S3)
    if not fs.exists(BUCKET):
        fs.mkdir(BUCKET)

    torch.manual_seed(0)
    model = nn.Sequential(nn.Linear(8, 64), nn.ReLU(), nn.Linear(64, 1))
    optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
    state = {"model": model.state_dict(), "step": torch.zeros(1, dtype=torch.int64)}

    start = latest_step(fs)
    if start:
        dcp.load(state, storage_reader=FsspecReader(f"s3://{BUCKET}/{RUN}/step-{start:06d}", **S3))
        model.load_state_dict(state["model"])
        print(f"Resumed from checkpoint step {start}", flush=True)
    else:
        print("No checkpoint found: starting from step 0", flush=True)

    data = torch.Generator().manual_seed(42 + start)
    for step in range(start + 1, TOTAL_STEPS + 1):
        x = torch.randn(512, 8, generator=data)
        y = ((x[:, 0] > 1.0) & (x[:, 7] > 0)).float().unsqueeze(1)
        loss = F.binary_cross_entropy_with_logits(model(x), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        time.sleep(2)  # a real training step takes much longer; this gives you time to break things
        print(f"step {step:2d}  loss {loss.item():.4f}", flush=True)

        if step % SAVE_EVERY == 0:
            state = {"model": model.state_dict(), "step": torch.tensor([step])}
            dcp.save(state, storage_writer=FsspecWriter(f"s3://{BUCKET}/{RUN}/step-{step:06d}", **S3))
            print(f"  saved checkpoint step-{step:06d}", flush=True)

    print("Training finished. Checkpoints on S3:", flush=True)
    for path in fs.ls(f"{BUCKET}/{RUN}", refresh=True):
        print(f"  {path}", flush=True)


if __name__ == "__main__":
    main()
