"""A tiny GPT-shaped language model (Lab 40): token embeddings, a stack of blocks, a prediction head.

It reads text byte by byte and learns to predict the next byte. Real GPTs add attention
inside each block; the parts that get split across devices (the big linear layers) are the same.
"""

import torch
from torch import nn

VOCAB = 256  # one token per byte
DIM = 128
HIDDEN = 512
BLOCKS = 4
CONTEXT = 32


class Block(nn.Module):
    """The feed-forward part of a transformer block: widen (w1), activate, narrow again (w2)."""

    def __init__(self):
        super().__init__()
        self.w1 = nn.Linear(DIM, HIDDEN)
        self.act = nn.GELU()
        self.w2 = nn.Linear(HIDDEN, DIM)

    def forward(self, x):
        return x + self.w2(self.act(self.w1(x)))


class TinyGPT(nn.Module):
    def __init__(self):
        super().__init__()
        torch.manual_seed(0)  # every process builds the same starting weights
        self.embed = nn.Embedding(VOCAB, DIM)
        self.blocks = nn.ModuleList(Block() for _ in range(BLOCKS))
        self.head = nn.Linear(DIM, VOCAB)

    def forward(self, tokens):
        x = self.embed(tokens)
        for block in self.blocks:
            x = block(x)
        return self.head(x)


def batches(steps, batch_size=16):
    """Pairs of (input bytes, next bytes) cut from a short bank text."""
    text = ("Meridian Bank keeps customer data in the EU and trains its own models. " * 50).encode()
    data = torch.tensor(list(text), dtype=torch.long)
    gen = torch.Generator().manual_seed(7)
    for _ in range(steps):
        starts = torch.randint(0, len(data) - CONTEXT - 1, (batch_size,), generator=gen)
        x = torch.stack([data[s : s + CONTEXT] for s in starts])
        y = torch.stack([data[s + 1 : s + CONTEXT + 1] for s in starts])
        yield x, y
