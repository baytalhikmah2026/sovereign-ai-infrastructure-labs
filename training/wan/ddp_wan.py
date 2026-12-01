"""Lab 95: train one fraud model across two regions over the WireGuard tunnel (DDP + gloo).

Run the same command on both machines at the same time, rank 0 on sovereign-01 (10.99.0.1)
and rank 1 on sovereign-us (10.99.0.2):

    RANK=<0|1> uv run --with torch==2.15.0 --with numpy==2.3.5 \
        --index https://download.pytorch.org/whl/cpu \
        python training/wan/ddp_wan.py --hook <none|fp16|powersgd>

After every step DDP averages the gradients of both copies over the network. Across a WAN that
is the slow part, so we try three ways of sending them:
  none      all gradients as 32-bit numbers;
  fp16      the same numbers in 16 bits: half the bytes (fp16_compress_hook);
  powersgd  each gradient matrix as two thin matrices of rank 1 (PowerSGD): a tiny fraction,
            with error feedback, so what is left out this step is added to the next one.
            (PowerSGD needs numpy, hence the second --with.)
"""
import argparse
import os
import time

import torch
import torch.distributed as dist
import torch.nn.functional as F
from torch import nn
from torch.distributed.algorithms.ddp_comm_hooks import default_hooks
from torch.distributed.algorithms.ddp_comm_hooks import powerSGD_hook as powersgd
from torch.nn.parallel import DistributedDataParallel as DDP

STEPS, WARMUP = 30, 3


def gradient_bytes(model: nn.Module, hook: str) -> int:
    """Bytes one process sends into the all-reduce per step, for each way of sending."""
    total = 0
    for p in model.parameters():
        if hook == "none":
            total += p.numel() * 4
        elif hook == "fp16":
            total += p.numel() * 2
        elif p.dim() == 2:  # PowerSGD sends P (n x 1) and Q (m x 1) for a matrix n x m
            total += (p.shape[0] + p.shape[1]) * 4
        else:  # vectors (biases) are sent as they are
            total += p.numel() * 4
    return total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hook", choices=["none", "fp16", "powersgd"], default="none")
    args = parser.parse_args()

    os.environ.setdefault("MASTER_ADDR", "10.99.0.1")  # sovereign-01's end of the tunnel
    os.environ.setdefault("MASTER_PORT", "29500")
    os.environ.setdefault("WORLD_SIZE", "2")
    os.environ.setdefault("GLOO_SOCKET_IFNAME", "wg0")  # talk over the tunnel, nothing else
    dist.init_process_group("gloo")
    rank = dist.get_rank()

    torch.manual_seed(0)
    model = DDP(nn.Sequential(nn.Linear(8, 1024), nn.ReLU(), nn.Linear(1024, 1024), nn.ReLU(), nn.Linear(1024, 1)))
    if args.hook == "fp16":
        model.register_comm_hook(None, default_hooks.fp16_compress_hook)
    elif args.hook == "powersgd":
        state = powersgd.PowerSGDState(process_group=None, matrix_approximation_rank=1, start_powerSGD_iter=2)
        model.register_comm_hook(state, powersgd.powerSGD_hook)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.05)
    data = torch.Generator().manual_seed(1000 + rank)  # each region trains on its own transactions

    timings = []
    for step in range(1, STEPS + 1):
        x = torch.randn(256, 8, generator=data)
        y = ((x[:, 0] > 1.0) & (x[:, 7] > 0)).float().unsqueeze(1)
        start = time.perf_counter()
        loss = F.binary_cross_entropy_with_logits(model(x), y)
        optimizer.zero_grad()
        loss.backward()  # the gradients cross the ocean here
        optimizer.step()
        if step > WARMUP:
            timings.append(time.perf_counter() - start)

    fingerprint = sum(p.detach().sum().item() for p in model.parameters())
    if rank == 0:
        params = sum(p.numel() for p in model.parameters())
        print(
            f"hook {args.hook:8s}  params {params:,}  sent per step {gradient_bytes(model, args.hook) / 1e6:6.2f} MB  "
            f"step {1000 * sum(timings) / len(timings):7.1f} ms  final loss {loss.item():.4f}",
            flush=True,
        )
    print(f"rank {rank} weight fingerprint {fingerprint:.6f}", flush=True)
    dist.destroy_process_group()


if __name__ == "__main__":
    main()
