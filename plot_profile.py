"""Plot the two-slot comparison. Use audit/verify_profile.py for rigorous bounds."""
import json
from math import exp, sqrt
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

from audit.verify_rates import CAP, STEP, verify
from snapshot_deadlines import allocation


def main():
    root = Path(__file__).resolve().parent
    paths = json.loads((root / "audit/rate-certificates.json").read_text())["2"]
    lo, hi = verify(2, paths)
    radius = sqrt(float(hi - lo) / 6) + exp(-CAP)
    total = sum(w for w, _ in paths)
    visits = []
    for w, path in paths:
        u = 0
        for v in path:
            h = exp(-u / STEP) - exp(-v / STEP)
            c = 1 + (v - u) / STEP
            visits.append((h / c, c * w / total, h * w / total))
            u = v
    _, work, hits = np.array(sorted(visits, reverse=True)).T
    times, cumulative = np.r_[0, work.cumsum()], np.r_[0, hits.cumsum()]
    t = np.unique(np.r_[np.linspace(0, 5, 501), times[times < 5]])
    curve = np.interp(t, times, cumulative)
    _, z = allocation(2, 0.5)
    best = np.where(t <= 1 + z, t * exp(-z), 1 - np.exp(1 - t))
    early = t <= 4
    target = (1 - exp(-3)) * t[early] / 4

    plt.rcParams.update({"font.size": 9, "pdf.fonttype": 42, "axes.titleweight": "bold"})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.05), layout="constrained")
    blue, orange = "#14688B", "#AC4915"
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#d9dfe3", linewidth=0.6)
        ax.set(xlim=(1, 6), xticks=range(1, 7), xlabel="Deadline in stem lengths")
        ax.axvline(5, color="#83888e", linewidth=0.8, linestyle=":")
    a.set_title("Success guarantee", loc="left")
    a.plot(t + 1, best, color="#242a32", lw=1.4, label="Optimize each deadline")
    a.fill_between(t + 1, curve - radius, curve + radius, color=blue, alpha=0.35)
    a.plot(t + 1, curve, color=blue, lw=1.5, linestyle="--", label="Minimize mean")
    a.plot(t[early] + 1, target, color=orange, lw=1.4, label="Optimize for 5 only")
    a.set_ylim(0, 1.03)
    a.yaxis.set_major_formatter(PercentFormatter(1))
    a.legend(loc="lower right", fontsize=8, frameon=True, framealpha=1, edgecolor="white")
    b.set_title("Cost of minimizing the mean", loc="left")
    gap = 100 * (best - curve)
    b.fill_between(t + 1, np.maximum(0, gap - 100 * radius), gap + 100 * radius,
                   color=blue, alpha=0.24)
    b.plot(t + 1, gap, color=blue, lw=1.3)
    b.set(ylim=(0, 5), ylabel="Success lost (percentage points)")
    b.annotate("3.8–4.5 points\nat 5 stem lengths", (5, np.interp(4, t, gap)),
               xytext=(1.25, 4.57), fontsize=8, arrowprops={"arrowstyle": "->"})
    fig.savefig(root / "outputs/profile.pdf", metadata={"CreationDate": None})


if __name__ == "__main__":
    main()
