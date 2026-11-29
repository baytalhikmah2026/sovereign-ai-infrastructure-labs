"""Measure all-reduce speed between the training processes (Lab 36).

all_reduce is the collective that sums every process's gradients and gives everyone
the result; it runs after every training step, so its speed limits training speed.
"""

import os
import socket
import time

import torch
import torch.distributed as dist


def main():
    dist.init_process_group("gloo")
    rank, world = dist.get_rank(), dist.get_world_size()
    lane = os.environ.get("GLOO_SOCKET_IFNAME", "(not set)")
    print(f"rank {rank} on {socket.gethostname()} uses interface {lane}", flush=True)

    for mb in (1, 4, 16, 64):
        tensor = torch.ones(mb * 1024 * 1024 // 4)  # float32: 4 bytes per number
        for _ in range(3):  # warm-up rounds, not timed
            dist.all_reduce(tensor)
        dist.barrier()
        start = time.perf_counter()
        for _ in range(10):
            dist.all_reduce(tensor)
        dist.barrier()
        seconds = (time.perf_counter() - start) / 10
        if rank == 0:
            algbw = mb / seconds
            busbw = algbw * 2 * (world - 1) / world  # the standard "bus bandwidth" formula
            print(f"{mb:3d} MB  {seconds * 1000:8.1f} ms  algbw {algbw:7.1f} MB/s  busbw {busbw:7.1f} MB/s", flush=True)

    dist.destroy_process_group()


if __name__ == "__main__":
    main()
