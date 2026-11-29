"""Score Meridian Bank's loan applications in parallel with Ray tasks and an actor (Lab 32)."""

import random
import socket
import time

import ray

BATCHES = 8
BATCH_SIZE = 500


def make_applications(count, seed):
    """Invent loan applications: (yearly income, total debt, missed payments)."""
    rng = random.Random(seed)
    return [
        (rng.randint(20_000, 150_000), rng.randint(0, 120_000), rng.randint(0, 6))
        for _ in range(count)
    ]


@ray.remote(num_cpus=1)
def score_batch(batch_id, applications):
    """Give each application a risk score from 0 (safe) to 100 (risky)."""
    time.sleep(1)  # stands in for a heavier model
    scores = []
    for income, debt, missed_payments in applications:
        ratio = debt / max(income, 1)
        scores.append(min(100, int(ratio * 60 + missed_payments * 10)))
    return batch_id, socket.gethostname(), scores


@ray.remote
class RiskLedger:
    """One shared tally that every batch reports to (an actor keeps its state)."""

    def __init__(self):
        self.total = 0
        self.high_risk = 0

    def record(self, scores):
        self.total += len(scores)
        self.high_risk += sum(1 for s in scores if s >= 70)

    def summary(self):
        return self.total, self.high_risk


def main():
    ray.init()
    print("Cluster resources:", ray.cluster_resources())

    # Put each batch into Ray's object store once; tasks receive a reference, not a copy
    batches = [ray.put(make_applications(BATCH_SIZE, seed)) for seed in range(BATCHES)]
    ledger = RiskLedger.remote()

    start = time.perf_counter()
    pending = [score_batch.remote(i, batch) for i, batch in enumerate(batches)]
    while pending:
        done, pending = ray.wait(pending, num_returns=1)
        batch_id, host, scores = ray.get(done[0])
        ray.get(ledger.record.remote(scores))
        print(f"batch {batch_id} scored on {host}: average risk {sum(scores) / len(scores):.1f}")
    seconds = time.perf_counter() - start

    total, high_risk = ray.get(ledger.summary.remote())
    print(f"Scored {total} applications in {seconds:.1f} s; {high_risk} are high risk (70+)")


if __name__ == "__main__":
    main()
