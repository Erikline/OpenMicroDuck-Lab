set -euo pipefail
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
export CUDA_VISIBLE_DEVICES=0
export OMP_NUM_THREADS=4
export PYTHONUNBUFFERED=1
r=$(mktemp -d ../receipts-smoke.XXXXXXXX)
nvidia-smi > "$r/pretrain-gpu.txt"
test -z "$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader)"
.venv/bin/python -c 'import torch; print(torch.ones(1,device="cuda"),torch.cuda.get_device_name())'
.venv/bin/python scripts/check_openmd_training.py --registered-task Mjlab-Velocity-Flat-Backlash-OpenMD > "$r/task-check.txt"
../bootstrap-tools/bin/uv pip freeze --python .venv/bin/python > "$r/packages.txt"
nvidia-smi -i 0 --query-gpu=timestamp,index,utilization.gpu,memory.used,temperature.gpu --format=csv -l 1 > "$r/gpu.csv" &
monitor=$!
trap 'kill "$monitor" 2>/dev/null || true' EXIT
date -Is > "$r/start.txt"
set +e
.venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD --env.scene.num-envs 64 --agent.max-iterations 5 --agent.seed 42 --agent.logger tensorboard --agent.run-name smoke_a100_64x5_s42 > "$r/train.log" 2>&1
rc=$?
date -Is > "$r/end.txt"
echo "$rc" > "$r/exit.txt"
tail -25 "$r/train.log"
exit "$rc"
