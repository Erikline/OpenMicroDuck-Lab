"""Rebuild training-curves.png from the archived TensorBoard event file."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator


def main():
    folder = Path(__file__).resolve().parent
    event_file, = folder.glob("events.out.tfevents.*")
    events = EventAccumulator(str(event_file), size_guidance={"scalars": 0})
    events.Reload()
    panels = [
        ("Loss/surrogate", "Actor · PPO surrogate loss"),
        ("Loss/value", "Critic · value loss"),
        ("Train/mean_reward", "Mean episode reward"),
        ("Train/mean_episode_length", "Mean episode length (control steps)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.8), sharex=True)
    fig.subplots_adjust(top=.80, bottom=.10, hspace=.44, wspace=.22)
    fig.suptitle("OpenMicroDuck  /  PPO training", x=.085, y=.98,
                 ha="left", fontsize=22, fontweight="bold")
    fig.text(.085, .895, "1,024 environments   ·   300 updates   ·   seed 42",
             color="#405563", fontsize=12)
    window = 20
    for ax, (tag, title) in zip(axes.flat, panels):
        series = events.Scalars(tag)
        steps = np.array([event.step for event in series])
        values = np.array([event.value for event in series])
        assert np.array_equal(steps, np.arange(300)) and np.isfinite(values).all(), tag
        smooth = np.convolve(values, np.ones(window) / window, mode="valid")
        ax.plot(steps, values, color="#89b4c3", linewidth=1.1, label="Recorded")
        ax.plot(steps[window-1:], smooth, color="#005875", linewidth=2.2,
                label="20-update trailing mean")
        ax.set_title(title, loc="left", fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#dce5e8", linewidth=.7)
        ax.set_axisbelow(True)
        ax.set_xlim(0, 299)
        ax.set_xticks([0, 50, 100, 150, 200, 250, 299])
        print(tag, "first / last / last 20 mean:", values[0], values[-1], values[-20:].mean())
    axes[1, 0].set_xlabel("PPO update (zero-based)")
    axes[1, 1].set_xlabel("PPO update (zero-based)")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper right",
               bbox_to_anchor=(.98, .95), frameon=False)
    fig.savefig(folder / "training-curves.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    main()
