#!/bin/bash
REQ_RATE=6
MAX_CON=300
NUM_PROMPT=1
PORT=${1:-8200}
RES_DIR="./benmark_result"

mkdir -p "${RES_DIR}"

python /mnt/deepseek/zzh/codeBase/dev-604/vllm/benchmarks/benchmark_serving.py \
--backend vllm --dataset-name random \
--trust-remote-code \
--model /mnt/deepseek/llama2_7b/llama2_7b \
--served-model-name auto \
--random-input-len 2 \
--random-output-len 2 \
--num-prompts ${NUM_PROMPT} \
--max-concurrency ${MAX_CON} \
--request-rate ${REQ_RATE} \
--save-result \
--result-dir "${RES_DIR}" \
--metric-percentiles "50,90,99" \
--base-url http://localhost:${PORT} \
--temperature 0.6 \
--profile

