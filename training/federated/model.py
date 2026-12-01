"""Lab 96: the fraud model both banks train together, and each bank's own (invented) data.

Each bank sees a different kind of fraud in its transactions:
  meridian: card-not-present fraud (feature 0 high and feature 7 positive);
  lumen:    account-takeover fraud (feature 3 high and feature 5 negative).
Neither bank ever shows its transactions to the other; only model weights travel.
"""
import torch
from torch import nn

FEATURES = 8


class FraudNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(FEATURES, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, x):
        return self.layers(x)


def make_data(pattern: str, n: int, seed: int):
    """n invented transactions with fraud labels for 'meridian', 'lumen' or 'both' kinds of fraud."""
    x = torch.randn(n, FEATURES, generator=torch.Generator().manual_seed(seed))
    card_not_present = (x[:, 0] > 1.0) & (x[:, 7] > 0)
    account_takeover = (x[:, 3] > 1.0) & (x[:, 5] < 0)
    fraud = {"meridian": card_not_present, "lumen": account_takeover, "both": card_not_present | account_takeover}
    return x, fraud[pattern].float().unsqueeze(1)


def fraud_caught(model: nn.Module, x: torch.Tensor, y: torch.Tensor) -> float:
    """Share of the real fraud cases the model flags (recall at a 0.5 threshold)."""
    with torch.no_grad():
        flagged = torch.sigmoid(model(x)) > 0.5
    real = y.bool()
    return (flagged & real).sum().item() / max(real.sum().item(), 1)
