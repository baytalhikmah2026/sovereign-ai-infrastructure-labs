#!/usr/bin/env bash
# Time one "copy-heavy" answer: the model rewrites a list it was given (Lab 48).
# Usage: bash scripts/copy-test.sh [api base URL]
set -eu
BASE=${1:-http://localhost:18001}
LIST=$(for i in $(seq 1 20); do printf 'TX-%04d  card ****%04d  %d.%02d EUR  approved\n' "$i" $((1000 + i * 37)) $((i * 13)) $((i * 7 % 100)); done)

START=$(date +%s.%N)
TOKENS=$(jq -n --arg l "$LIST" '{
  model: "qwen3-0.6b",
  max_tokens: 700,
  temperature: 0,
  messages: [{role: "user", content: ("Copy this transaction list exactly, line by line, with nothing else:\n" + $l)}],
  chat_template_kwargs: {enable_thinking: false}
}' | curl -s "$BASE/v1/chat/completions" -H "Content-Type: application/json" -d @- | jq '.usage.completion_tokens')
END=$(date +%s.%N)

awk -v t="$TOKENS" -v s="$START" -v e="$END" 'BEGIN { printf "%d tokens in %.1f s = %.1f tokens/s\n", t, e - s, t / (e - s) }'
