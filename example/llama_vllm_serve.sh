export ASCEND_RT_VISIBLE_DEVICES=0
export VLLM_USE_V1=1
export VLLM_VERSION=0.9.1


vllm serve /mnt/deepseek/llama2_7b/llama2_7b \
--port 8200 \
--disable-log-requests \
--served-model-name auto \
--trust-remote-code \
--max-num-seqs 24 \
--max-model-len 1024 \
--max-num-batched-tokens 1024 \
--block-size 128 \
--no-enable-prefix-caching \
--data-parallel-size 1 \
--tensor-parallel-size 1 \
--enforce-eager \
