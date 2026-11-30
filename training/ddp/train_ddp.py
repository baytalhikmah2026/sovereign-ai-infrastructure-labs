"""Train Meridian Bank's fraud model on two nodes with DistributedDataParallel (Labs 37-38).

Every process keeps a full copy of the model, trains on its own transactions, and after
each step the processes average their gradients, so all copies stay the same.
"""

import os
import socket

import torch
import torch.distributed as dist
import torch.nn.functional as F
from torch import nn
from torch.nn.parallel import DistributedDataParallel as DDP

STEPS = 60


def main():
    dist.init_process_group("gloo")  # reads rank, world size and master address from the environment
    rank, world = dist.get_rank(), dist.get_world_size()
    print(f"rank {rank} of {world} on {socket.gethostname()} (node rank {os.environ.get('GROUP_RANK', '?')})", flush=True)

    torch.manual_seed(0)
    model = DDP(nn.Sequential(nn.Linear(8, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)))
    optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
    data = torch.Generator().manual_seed(1000 + rank)

    for step in range(1, STEPS + 1):
        x = torch.randn(512, 8, generator=data)
        y = ((x[:, 0] > 1.0) & (x[:, 7] > 0)).float().unsqueeze(1)
        loss = F.binary_cross_entropy_with_logits(model(x), y)
        optimizer.zero_grad()
        loss.backward()  # DDP averages the gradients across all processes here
        optimizer.step()
        if step % 20 == 0 and rank == 0:
            print(f"step {step}  loss {loss.item():.4f}", flush=True)

    # Proof that the copies agree: every rank prints the same fingerprint of its weights
    fingerprint = sum(p.detach().sum().item() for p in model.parameters())
    print(f"rank {rank} weight fingerprint {fingerprint:.6f}", flush=True)
    dist.destroy_process_group()


if __name__ == "__main__":
    main()
