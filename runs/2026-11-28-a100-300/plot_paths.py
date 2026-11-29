"""Plot archived 50 Hz base poses and the separate 32-environment endpoints."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent
POLICIES = [
    ("5 updates", "*smoke_a100*-4-*", "5", "#ae5015"),
    ("300 updates", "*1024x300*-299-*", "300", "#126995"),
    ("JoyandAI m9999", "official-walk-m9999", "official", "#297455"),
]


def coordinates(q):
    w, x, y, z = q[:, 3:7].T
    yaw = np.unwrap(np.arctan2(2*(w*z+x*y), 1-2*(y*y+z*z)))
    forward = np.array([np.cos(yaw[0]), np.sin(yaw[0])])
    left = np.array([-forward[1], forward[0]])
    xy = (q[:, :2] - q[0, :2]) @ np.column_stack((forward, left))
    return xy, yaw-yaw[0]


def axes_style(ax):
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color="#e1e7e9", lw=.7)
    ax.axhline(0, ls="--", lw=1, color="#48545b")
    ax.set_axisbelow(True)
    ax.spines[["top","right"]].set_visible(False)


def main():
    fig, panels = plt.subplots(3, 1, figsize=(6.6, 9.3), sharex=True, sharey=True)
    fig.subplots_adjust(top=.86, bottom=.09, left=.12, right=.96, hspace=.16)
    fig.suptitle("Walking paths from above", y=.985, fontsize=21, weight="bold")
    legends = [Line2D([], [], color=color, label=name, lw=3) for name, _, _, color in POLICIES]
    fig.legend(handles=legends, loc="upper center", bbox_to_anchor=(.5,.947), ncol=3, frameon=False)
    fig.text(.5,.883,"Arrows: body heading at 1 s intervals   /   × fall   /   ○ end of 4 s", ha="center")
    for episode, ax in enumerate(panels, 1):
        axes_style(ax)
        for _, pattern, _, color in POLICIES:
            folder, = (ROOT/"gallery").glob(pattern)
            row = json.loads((folder/"results.json").read_text())[episode-1]
            q = np.load(folder/f"episode-{episode}.npy").astype(float)
            xy, a = coordinates(q)
            assert np.isclose((len(q)-1)/50, row["seconds"])
            assert np.isclose(xy[-1,0], row["forward_m"], atol=1e-5)
            ax.plot(*xy.T, color=color, lw=2)
            steps=np.arange(50,len(q),50)
            ax.quiver(*xy[steps].T, np.cos(a[steps]), np.sin(a[steps]),
                      angles="xy", scale_units="xy", scale=24, color=color, width=.0045, zorder=4)
            fall="fell_over" in row["end"]
            ax.plot(*xy[-1], marker="x" if fall else "o", color=color, mfc="white", ms=6, mew=1.5)
        ax.plot(0,0,"o",ms=4,color="#20282b")
        ax.set_title(f"Trial {episode}",loc="left",weight="bold",fontsize=11,pad=0)
        ax.set(xlim=(-.035,.72),ylim=(-.29,.085),ylabel="Left (+) / right (−), m")
    panels[-1].set_xlabel("Forward from the starting pose, m")
    fig.savefig(ROOT/"walking-paths.png",dpi=160)
    plt.close(fig)

    fig, panels=plt.subplots(1,3,figsize=(12,4.8),sharex=True,sharey=True,layout="constrained")
    fig.suptitle("10-second test  /  final recorded positions",weight="bold",fontsize=18)
    for ax,(label,_,key,color) in zip(panels,POLICIES):
        axes_style(ax)
        rows=json.loads((ROOT/f"eval-{key}.json").read_text())["per_env"]
        for r in rows:
            ax.plot(r["forward_m"], r["lateral_m"], "o" if r["survived"] else "x",
                    ms=5,alpha=.8,color=color)
        ax.plot(0,0,"+",ms=11,color="black")
        ax.set_title(f"{label}   ·   {sum(r['survived'] for r in rows)}/32 lasted 10 s",fontsize=11)
        ax.set_xlabel("Forward, m")
    panels[0].set_ylabel("Left (+) / right (−), m")
    fig.supxlabel("+ start     ○ lasted 10 s     × terminated early (last valid position)",fontsize=10)
    fig.savefig(ROOT/"walking-endpoints.png",dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
