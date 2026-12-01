"""Lab 96: what runs inside each bank (an NVIDIA FLARE client, Client API).

Every round: receive the global model, check it on our own data, train it on our own data,
send the new weights back. The transactions never leave this process.
"""
import argparse

import nvflare.client as flare
import torch
import torch.nn.functional as F
from model import FraudNet, fraud_caught, make_data

SEEDS = {"meridian": 11, "lumen": 22}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--lr", type=float, default=0.05)
    args = parser.parse_args()

    flare.init()
    site = flare.get_site_name()  # "meridian" or "lumen"
    x, y = make_data(site, 4000, SEEDS[site])
    model = FraudNet()

    while flare.is_running():
        global_model = flare.receive()
        model.load_state_dict(global_model.params)
        before = fraud_caught(model, x, y)

        optimizer = torch.optim.SGD(model.parameters(), lr=args.lr, momentum=0.9)
        steps = 0
        for _ in range(args.epochs):
            for i in range(0, len(x), 128):
                loss = F.binary_cross_entropy_with_logits(model(x[i:i + 128]), y[i:i + 128])
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                steps += 1

        print(
            f"site {site} round {global_model.current_round}: global model catches {before:.0%} of my fraud, "
            f"after local training {fraud_caught(model, x, y):.0%}",
            flush=True,
        )
        flare.send(
            flare.FLModel(
                params=model.state_dict(),
                metrics={"fraud_caught": before},
                meta={"NUM_STEPS_CURRENT_ROUND": steps},
            )
        )


if __name__ == "__main__":
    main()
