"""Lab 96: Meridian Bank and Lumen Bank train one fraud model together (NVIDIA FLARE 2.9.1, FedAvg).

Run from this folder on sovereign-01:
    cd training/federated
    uv run --with nvflare==2.9.1 --with torch==2.15.0 --with numpy==2.3.5 \
        --index https://download.pytorch.org/whl/cpu python job.py

PocEnv starts a FLARE server and one client per bank as separate processes on this machine,
the way a real deployment runs them in separate organisations. Afterwards we compare the
federated model with a model Meridian could train alone.
"""
from pathlib import Path

import torch
import torch.nn.functional as F
from model import FraudNet, fraud_caught, make_data
from nvflare.app_opt.pt.recipes.fedavg import FedAvgRecipe
from nvflare.recipe import PocEnv

ROUNDS = 5


def meridian_alone() -> FraudNet:
    """The same training, but on Meridian's data only (what the bank could do without partners)."""
    x, y = make_data("meridian", 4000, 11)
    model = FraudNet()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.05, momentum=0.9)
    for _ in range(ROUNDS * 2):
        for i in range(0, len(x), 128):
            loss = F.binary_cross_entropy_with_logits(model(x[i:i + 128]), y[i:i + 128])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    return model


def main() -> None:
    recipe = FedAvgRecipe(
        name="fraud-fedavg",
        min_clients=2,
        num_rounds=ROUNDS,
        model=FraudNet(),
        train_script="client.py",
        train_args="--epochs 2",
    )
    run = recipe.execute(env=PocEnv(clients=["meridian", "lumen"]))
    print(f"job status: {run.get_status()}")
    result = Path(run.get_result())
    print(f"results in: {result}")

    # The server keeps the final global model; load it and test it on fraud of both kinds
    # weights_only=True: read tensors and plain data only, never run code from the file
    saved = torch.load(next(result.rglob("FL_global_model.pt")), weights_only=True)
    federated = FraudNet()
    federated.load_state_dict(saved.get("model", saved))
    alone = meridian_alone()
    print("share of fraud caught (fresh test transactions):")
    print(f"  {'model':22s} {'card-not-present':>17s} {'account takeover':>17s}")
    for name, model in (("Meridian alone", alone), ("federated (both banks)", federated)):
        cnp = fraud_caught(model, *make_data("meridian", 4000, 99))
        ato = fraud_caught(model, *make_data("lumen", 4000, 98))
        print(f"  {name:22s} {cnp:17.0%} {ato:17.0%}")


if __name__ == "__main__":
    main()
