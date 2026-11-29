#!/usr/bin/env bash
# Ask Meridian Bank's private model one question.
# Usage: bash scripts/ask.sh "your question" [api base URL]
set -eu
QUESTION=${1:-"In one sentence, what is a sovereign AI platform?"}
BASE=${2:-http://localhost:8000}
# Optional extra curl options, for example client certificates (Lab 17)
EXTRA=${ASK_CURL_OPTS:-}
jq -n --arg q "$QUESTION" '{
  model: "qwen3-0.6b",
  messages: [
    {role: "system", content: "You are the private AI assistant of Meridian Bank. Answer briefly."},
    {role: "user", content: $q}
  ],
  max_tokens: 200,
  chat_template_kwargs: {enable_thinking: false}
}' | curl -s $EXTRA "$BASE/v1/chat/completions" -H "Content-Type: application/json" -d @- \
  | jq -r '.choices[0].message.content'
