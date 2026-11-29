"""Train a small fraud model with FSDP2 on CPU: each process keeps only a shard of the weights (Lab 34)."""

import torch
import torch.distributed as dist
import torch.nn.functional as F
from torch import nn
from torch.distributed.device_mesh import init_device_mesh
from torch.distributed.fsdp import fully_shard

STEPS = 50


def build_model():
    torch.manual_seed(0)  # every process starts from the same weights
    return nn.Sequential(
        nn.Linear(8, 1024), nn.ReLU(),
        nn.Linear(1024, 1024), nn.ReLU(),
        nn.Linear(1024, 1024), nn.ReLU(),
        nn.Linear(1024, 1),
    )


def main():
    # gloo is PyTorch's communication backend for CPUs (NCCL is the one for NVIDIA GPUs)
    dist.init_process_group("gloo")
    rank, world = dist.get_rank(), dist.get_world_size()
    mesh = init_device_mesh("cpu", (world,))

    model = build_model()
    full = sum(p.numel() for p in model.parameters())

    # Shard each layer, then the whole model: every process keeps 1/world of each weight
    for layer in model:
        if isinstance(layer, nn.Linear):
            fully_shard(layer, mesh=mesh)
    fully_shard(model, mesh=mesh)

    local = sum(p.to_local().numel() for p in model.parameters())
    print(f"rank {rank}: holds {local:,} of {full:,} parameters ({local / full:.0%})", flush=True)

    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    data = torch.Generator().manual_seed(100 + rank)  # each process sees different transactions
    for step in range(1, STEPS + 1):
        x = torch.randn(256, 8, generator=data)
        # The pattern to learn: a large amount (column 0) on an online payment (column 7)
        y = ((x[:, 0] > 1.0) & (x[:, 7] > 0)).float().unsqueeze(1)
        loss = F.binary_cross_entropy_with_logits(model(x), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if step % 10 == 0:
            avg = loss.detach().clone()
            dist.all_reduce(avg)
            if rank == 0:
                print(f"step {step:2d}  loss {avg.item() / world:.4f}", flush=True)

    dist.destroy_process_group()


if __name__ == "__main__":
    main()
