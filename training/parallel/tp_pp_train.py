"""Train TinyGPT with tensor parallelism or pipeline parallelism on 2 CPU processes (Lab 40).

Run with: torchrun --nproc-per-node 2 tp_pp_train.py tp    (or: ... pp)
"""

import sys

import torch
import torch.distributed as dist
import torch.nn.functional as F
from tiny_gpt import BLOCKS, CONTEXT, DIM, VOCAB, TinyGPT, batches
from torch.distributed.device_mesh import init_device_mesh
from torch.distributed.tensor.parallel import (
    ColwiseParallel,
    RowwiseParallel,
    parallelize_module,
)

STEPS = 40


def tensor_parallel(rank, world):
    """Split every block's two big layers across the processes: w1 by columns, w2 by rows."""
    mesh = init_device_mesh("cpu", (world,))
    model = TinyGPT()
    for block in model.blocks:
        parallelize_module(block, mesh, {"w1": ColwiseParallel(), "w2": RowwiseParallel()})
    shard = tuple(model.blocks[0].w1.weight.to_local().shape)
    print(f"[tp] rank {rank}: holds w1 slice {shard} of the full (512, 128)", flush=True)

    # Some weights are now split (DTensors), the rest are ordinary tensors: update them one
    # by one (foreach=False) instead of in mixed groups
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-3, foreach=False)
    for step, (x, y) in enumerate(batches(STEPS), start=1):  # every rank sees the same batch
        loss = F.cross_entropy(model(x).reshape(-1, VOCAB), y.reshape(-1))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if step % 10 == 0 and rank == 0:
            print(f"[tp] step {step}  loss {loss.item():.3f}", flush=True)


def pipeline_parallel(rank, micro_batches=4):
    """Stage 0 (rank 0): embedding + first half of the blocks. Stage 1 (rank 1): the rest + head.
    Activations travel forward with send/recv, their gradients travel back the same way."""
    full = TinyGPT()
    half = BLOCKS // 2
    if rank == 0:
        stage = torch.nn.ModuleList([full.embed, *full.blocks[:half]])
    else:
        stage = torch.nn.ModuleList([*full.blocks[half:], full.head])
    print(f"[pp] rank {rank}: holds {sum(p.numel() for p in stage.parameters()):,} parameters", flush=True)

    optimizer = torch.optim.AdamW(stage.parameters(), lr=3e-3)
    for step, (x, y) in enumerate(batches(STEPS), start=1):
        xs, ys = x.chunk(micro_batches), y.chunk(micro_batches)
        optimizer.zero_grad()
        if rank == 0:
            outputs = []
            for mb in xs:  # all forward passes first...
                act = mb
                for layer in stage:
                    act = layer(act)
                dist.send(act.detach(), dst=1)
                outputs.append(act)
            for act in outputs:  # ...then all backward passes (the GPipe schedule)
                grad = torch.empty_like(act)
                dist.recv(grad, src=1)
                act.backward(grad)
        else:
            inputs, losses = [], []
            for mb_y in ys:
                act = torch.empty(mb_y.shape[0], CONTEXT, DIM)
                dist.recv(act, src=0)
                act.requires_grad_()
                out = act
                for layer in stage:
                    out = layer(out)
                loss = F.cross_entropy(out.reshape(-1, VOCAB), mb_y.reshape(-1)) / micro_batches
                inputs.append(act)
                losses.append(loss)
            for act, loss in zip(inputs, losses):
                loss.backward()
                dist.send(act.grad, dst=0)
            if step % 10 == 0:
                print(f"[pp] step {step}  loss {sum(l.item() for l in losses):.3f}", flush=True)
        optimizer.step()


def main():
    mode = sys.argv[1]
    dist.init_process_group("gloo")
    rank, world = dist.get_rank(), dist.get_world_size()
    if mode == "tp":
        tensor_parallel(rank, world)
    else:
        pipeline_parallel(rank)
    dist.destroy_process_group()


if __name__ == "__main__":
    main()
