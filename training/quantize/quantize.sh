#!/usr/bin/env bash
# Lab 43: shrink Qwen3-0.6B with llama.cpp (runs in the llama.cpp "full" image).
# Download from Hugging Face -> GGUF f16 -> quantize to Q8_0 and Q4_K_M -> quick speed test.
set -eu
WORK=/work
MODEL=Qwen/Qwen3-0.6B

echo "== 1. Download $MODEL"
python3 -c "from huggingface_hub import snapshot_download; snapshot_download('$MODEL', local_dir='$WORK/hf')"

echo "== 2. Convert to one GGUF file in 16-bit numbers"
python3 /app/convert_hf_to_gguf.py "$WORK/hf" --outtype f16 --outfile "$WORK/qwen3-0.6b-f16.gguf"

echo "== 3. Quantize: 8 bits and about 4.5 bits per number"
/app/llama-quantize "$WORK/qwen3-0.6b-f16.gguf" "$WORK/qwen3-0.6b-Q8_0.gguf" Q8_0
/app/llama-quantize "$WORK/qwen3-0.6b-f16.gguf" "$WORK/qwen3-0.6b-Q4_K_M.gguf" Q4_K_M

echo "== 4. Sizes"
ls -lh "$WORK"/*.gguf

echo "== 5. Speed test: read 128 tokens, write 32 tokens, 2 threads"
for f in f16 Q8_0 Q4_K_M; do
  /app/llama-bench -m "$WORK/qwen3-0.6b-$f.gguf" -p 128 -n 32 -t 2 -r 2
done

# The upload container only needs the two shrunk files
rm -rf "$WORK/hf" "$WORK/.hf-cache" "$WORK/qwen3-0.6b-f16.gguf"
