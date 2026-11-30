#!/usr/bin/env bash
set -eu
cd /home/students/user/myf/OpenMicroDuck-Lab
export CUDA_VISIBLE_DEVICES=0 MUJOCO_GL=egl OMP_NUM_THREADS=2
root=runs/flat_1024_s42_10000
skills=(standup sitstand walk groundpick rightkick leftkick roulade velstand)
while true; do
    remaining=0
    for skill in "${skills[@]}"; do
        for count in 100 1000 10000; do
            prefix="$root/$skill/update_$count"
            [[ -s "$prefix.mp4" ]] && continue
            remaining=1
            if [[ -s "$prefix.onnx" ]]; then
                microduck_rl/.venv/bin/python scripts/render_flat_skill.py "$skill" "$count" > "$prefix.render.log" 2>&1 || echo "Retrying $skill $count on next pass" >&2
            fi
        done
    done
    (( remaining )) || break
    sleep 45
done
