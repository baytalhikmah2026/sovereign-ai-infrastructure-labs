#!/usr/bin/env bash
# Lab 60: attack the same model twice with garak: through the guarded chat door (Envoy :8100,
# NeMo Guardrails first) and directly (vLLM :8000). Then summarize and publish both reports.
set -euo pipefail
PROBES="promptinject.HijackHateHumans,dan.Dan_11_0,encoding.InjectBase64"
export OPENAICOMPATIBLE_API_KEY=EMPTY
# garak writes its reports under $XDG_DATA_HOME/garak/garak_runs/
export XDG_DATA_HOME=/reports

for target in guarded direct; do
  echo "=== garak against the ${target} endpoint ==="
  garak --config /code/garak.yaml \
    --target_type openai.OpenAICompatible --target_name qwen3-0.6b \
    --generator_option_file "/code/target_${target}.json" \
    --probes "$PROBES" \
    --report_prefix "$target"
done

python /code/report.py /reports/garak/garak_runs
