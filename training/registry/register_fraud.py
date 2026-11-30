"""Register Meridian Bank's fraud scorer in MLflow, twice, and crown a champion (Lab 44).

Version 1 and version 2 are the same ONNX model from Lab 41 with two different alarm thresholds.
Both are scored on fresh made-up payments; the one that catches more fraud gets the alias "champion".
"""

import os

import mlflow
import numpy as np
import onnx
import s3fs
from mlflow import MlflowClient
from onnx.reference import ReferenceEvaluator

MODEL_NAME = "fraud-scorer"
S3 = dict(
    endpoint_url=os.environ["S3_ENDPOINT"],
    client_kwargs={"region_name": "us-east-1"},
    config_kwargs={"s3": {"addressing_style": "path"}},
)


def test_payments(n=2000):
    """Fresh made-up payments with the same fraud rule as the training data in Lab 41."""
    rng = np.random.default_rng(44)
    x = rng.random((n, 8), dtype=np.float32)
    score = 2.5 * x[:, 0] + 1.5 * x[:, 2] + 1.5 * x[:, 3] + 1.0 * (x[:, 1] < 0.25)
    return x, (score > 3.2)


def scores(model, threshold):
    x, is_fraud = test_payments()
    risk = ReferenceEvaluator(model).run(None, {"transaction": x})[0][:, 0]
    alarm = risk > threshold
    caught = (alarm & is_fraud).sum()
    return {
        "recall": float(caught / is_fraud.sum()),  # share of real fraud that raised an alarm
        "precision": float(caught / max(alarm.sum(), 1)),  # share of alarms that were real fraud
    }


def main():
    # The bucket for MLflow's model files; the training keys may create it
    fs = s3fs.S3FileSystem(**S3)
    if not fs.exists("mlflow"):
        fs.mkdir("mlflow")
    model = onnx.load_from_string(fs.cat("models/triton/fraud_onnx/1/model.onnx"))

    mlflow.set_experiment("fraud-scorer")
    client = MlflowClient()
    results = {}
    for threshold in (0.5, 0.35):
        with mlflow.start_run(run_name=f"threshold-{threshold}"):
            metrics = scores(model, threshold)
            mlflow.log_param("threshold", threshold)
            mlflow.log_metrics(metrics)
            info = mlflow.onnx.log_model(model, name="model", registered_model_name=MODEL_NAME)
            version = info.registered_model_version
            client.set_model_version_tag(MODEL_NAME, version, "threshold", str(threshold))
            results[version] = metrics
            print(f"version {version}: threshold {threshold}, "
                  f"recall {metrics['recall']:.1%}, precision {metrics['precision']:.1%}", flush=True)

    # The bank's rule: catch as much fraud as possible
    best = max(results, key=lambda v: results[v]["recall"])
    client.set_registered_model_alias(MODEL_NAME, "champion", best)
    print(f"champion: version {best}", flush=True)


if __name__ == "__main__":
    main()
