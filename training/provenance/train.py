"""Lab 66: a tiny credit model, trained only on the approved dataset (checked before it starts)."""
import csv
import io
import os

import merkle


def main():
    rows = []
    for data in merkle.read_dataset().values():
        rows += list(csv.DictReader(io.StringIO(data.decode())))

    def correct(ratio):
        return sum(
            (int(r["loan_eur"]) < int(r["income_eur"]) * ratio and int(r["missed_payments"]) < 2)
            == bool(int(r["approved"]))
            for r in rows
        )

    # "Training": find the loan-to-income limit that best matches the past decisions
    ratio = max((t / 100 for t in range(10, 100, 5)), key=correct)
    print(f"trained on {len(rows)} rows of {merkle.DATASET} (root {os.environ['DATASET_ROOT'][:12]}...)")
    print(f"rule: approve when loan < {ratio:.2f} x income and missed payments < 2 "
          f"(matches {correct(ratio) / len(rows):.1%} of past decisions)")


if __name__ == "__main__":
    main()
