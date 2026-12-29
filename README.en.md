# OpenMicroDuck Lab

[简体中文](README.md) · English

**[▶ Eight skills in 32 seconds](media/ppo.mp4)** · [Full simulation clips](docs/gallery.md)

[![Three policies attempt to stand up in MuJoCo](media/cover.jpg)](media/ppo.mp4)

Watch the duck on the right stand while the others are still on the ground. Each row of three shows the first four seconds of a task at 100, 1,000 and 10,000 PPO updates. The clips are center-cropped and play at normal speed. “Replay ended” marks a shorter recording. Each clip represents a single rollout.

## Choose a starting point

The linked lessons are in Chinese. This page explains the main experiment in English.

| Goal | Reading order |
| --- | --- |
| Understand the experiment in a browser | [Watch the skills](docs/gallery.md) → [Explore PPO rewards](docs/ppo.md) → [Read the trajectories](docs/evaluation.md) |
| Train on an NVIDIA Linux machine | [Run five updates](docs/training.md) → [Compare eight tasks](docs/skills.md) |
| Investigate the physical robot | [Check the parts](docs/hardware.md) → [Read the bus](docs/board.md) → [Compare recorded joint angles](docs/calibration.md) |

## Walking experiment

Can a biped stay upright for ten seconds and still miss its target? In our MuJoCo test, all 32 environments survived with the 300-update policy. Median absolute heading change reached 100.7°.

[![Walking comparison, from left to right, 5 updates, 300 updates and the reference policy](runs/2026-11-28-a100-300/compare-preview.gif)](runs/2026-11-28-a100-300/compare.mp4)

## Explore without a GPU

The clip shows one rollout per policy. The table uses a separate ten-second evaluation with a 0.20 m/s forward command and zero yaw command. Click a policy to inspect its raw results.

| Policy | Survived | Median forward speed | Median absolute heading change |
| --- | ---: | ---: | ---: |
| [5 updates](runs/2026-11-28-a100-300/eval-5.json) | 17/32 | 0.00063 m/s | 10.0° |
| [300 updates](runs/2026-11-28-a100-300/eval-300.json) | 32/32 | 0.03380 m/s | 100.7° |
| [JoyandAI reference](runs/2026-11-28-a100-300/eval-official.json) | 32/32 | 0.11514 m/s | 31.8° |

Heading statistics include only survivors. Speed requires at least five seconds of observations. The early policy loses many trials, so its small heading change can mislead. The two training runs also used different numbers of parallel environments.

![Top-down trajectories across three trials](runs/2026-11-28-a100-300/walking-paths.png)

Each path starts at the origin. Arrows show body orientation and a cross marks an early fall. Compare the [eight simulated skills](docs/gallery.md) across training stages.

## Reproduce the plots

From the repository root, use a fresh Python environment with NumPy and Matplotlib installed.

~~~sh
python runs/2026-11-28-a100-300/plot_paths.py
~~~

This regenerates plots in the archive directory. For training, follow the [pinned environment](docs/training.md#environment), then the [five-update smoke test](docs/training.md#lessons-3). The training stack uses [JoyandAI microduck_rl](https://github.com/JoyandAI/microduck_rl) with MJLab and PPO. See [policy provenance](docs/gallery.md) for reference and community models.

## Physical robot

The Radxa ZERO 3W setup uses a Zero Robot HAT and HD-1910 servos. We observed supported stepping. A ground trial stopped during the rise after a forward tilt alert. Independent walking remains unverified. Start with the [bus checks](docs/board.md#hardware) and [recorded joint readings](docs/calibration.md#leg-check). Keep per-device offsets local to each robot.

[System diagram with Chinese labels](docs/architecture.md)

[Contribution guide and offline checks](CONTRIBUTING.md)
