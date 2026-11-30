#!/bin/bash
set -eu
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
export CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1
exec .venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD --env.scene.num-envs 1024 --agent.max-iterations 300 --agent.seed 42 --agent.save-interval 100 --agent.logger tensorboard --agent.run-name walk_a100_1024x300_s42
