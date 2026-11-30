#!/bin/bash
set -eu
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
export CUDA_VISIBLE_DEVICES=1 OMP_NUM_THREADS=2
exec .venv/bin/python scripts/eval_straightness.py --task Mjlab-Velocity-Flat-Backlash-OpenMD --onnx "$1" --lin-vel-x 0.2 --lin-vel-y 0 --ang-vel-z 0 --freeze-pose-cmd --seed 42 --num-envs 32 --warmup 0 --seconds 10 --json "$2"
