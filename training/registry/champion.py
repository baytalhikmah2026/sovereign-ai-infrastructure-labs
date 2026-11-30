"""Load whatever version is the champion right now, the way a serving app would (Lab 44)."""

import mlflow
import numpy as np
from mlflow import MlflowClient
from onnx.reference import ReferenceEvaluator

version = MlflowClient().get_model_version_by_alias("fraud-scorer", "champion")
model = mlflow.onnx.load_model("models:/fraud-scorer@champion")
payment = np.array([[0.95, 0.1, 1.0, 1.0, 0.2, 0.3, 0.5, 0.4]], dtype=np.float32)
risk = ReferenceEvaluator(model).run(None, {"transaction": payment})[0][0, 0]
print(f"champion is version {version.version} (threshold {version.tags['threshold']}); "
      f"risk for a large foreign night payment on a new device: {risk:.2f}")
