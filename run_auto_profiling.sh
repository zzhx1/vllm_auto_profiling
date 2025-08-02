#!/bin/bash

server_script="./example/llama_vllm_serve.sh"
bench_script="./example/run_bench.sh"
profile_script="./example/profile_bench.sh"
running_req_threshold=5


python /mnt/deepseek/zzh/auto_profiling.py \
  --auto-server \
  --enable-profiling \
  --bench-script ${bench_script} \
  --server-script ${server_script} \
  --profile-script ${profile_script} \
  --threshold ${running_req_threshold} \
  --log-file ./output.log \
  --server-log ./server.log \
  --server-log-output-to-console \

# --nohup-server：如果你的server_script自带 nohup 输出日志，请开启 

#--log-file： 执行此python程序输出的log地址。

#--server-log： vllm服务输出的log地址
#如果在关闭auto-server和开启--nohup-server的时候，
#请配置好正确的--server-log

