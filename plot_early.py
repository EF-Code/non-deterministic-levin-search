"""Illustrate the two-slot constrained mean, using the certified intervals."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from audit.verify_early import half_sweep, turning_points
from audit.verify_rates import verify
from audit.verify_price import price_bound


def midpoint(bounds):
    return float(sum(bounds) / 2)


def main():
    root = Path(__file__).resolve().parent
    full = json.loads((root / "audit/rate-certificates.json").read_text())
    half = json.loads((root / "audit/half-certificates.json").read_text())
    mean = verify(2, full["2"])
    peak, trough = turning_points(2, mean)
    sweep = half_sweep(2, half["2"])
    turn = midpoint(peak[0])
    start = midpoint(mean)

    # Convexity gives upper chords and lower extrapolations of adjacent chords.
    q = np.linspace(0, 1, 501)
    left = 1 + q * (turn - 1)
    upper = np.interp(q, [0, .5, 1], [float(i[1]) for i in (mean, sweep, peak[2])])
    margin = float(price_bound(2, full["2"], mean))
    lower = np.maximum(float(mean[0]) + q * margin, np.where(
        q <= .5,
        2 * (1-q) * float(sweep[0]) + (2*q-1) * float(peak[2][1]),
        2 * q * float(sweep[0]) + (1-2*q) * float(mean[1])))
    # Tangent at the complete sweep also controls the approach to the peak.
    slope = 2 * (float(peak[2][1]) - 1) - (float(peak[0][0]) - 1)
    lower = np.maximum(lower, float(peak[2][0]) - (1-q) * slope)
    assert np.all(lower <= upper)
    right = np.linspace(turn, 4.8, 401)
    miss = np.exp(2 - right)
    cost = 1 + (right-1) * (1+miss) / 2 + miss * (start-1)

    plt.rcParams.update({"font.size": 9, "pdf.fonttype": 42, "axes.titleweight": "bold"})
    fig, ax = plt.subplots(figsize=(7, 2.85), layout="constrained")
    blue, orange = "#14688B", "#AC4915"
    ax.spines[["top", "right"]].set_visible(False)
    ax.set(xlim=(1, 4.8), ylim=(2.885, 3.135), xlabel="Deadline in stem lengths",
           ylabel="Minimum mean in stem lengths")
    ax.grid(axis="y", color="#d9dfe3", linewidth=0.6)
    ax.axhline(start, color="#546574", linestyle="--", linewidth=1)
    ax.fill_between(left, lower, upper, color=blue, alpha=.28, label="Early deadline bounds")
    ax.plot(right, cost, color=orange, linewidth=1.7, label="Late deadline formula")
    ax.scatter([(1+turn)/2], [midpoint(sweep)], s=18, color=blue, zorder=4)
    for row, label, xytext in [(peak, "68.22% at 3.146", (2.61, 3.075)),
                               (trough, "81.84% at 3.706", (3.46, 3.012))]:
        x, y = midpoint(row[0]), midpoint(row[2])
        ax.scatter([x], [y], s=20, color=orange, zorder=4)
        ax.annotate(label, (x, y), xytext=xytext, fontsize=8,
                    arrowprops={"arrowstyle": "->", "linewidth": .8})
    ax.text(4.74, start + .006, "Unconstrained mean", ha="right", color="#41505e", fontsize=8)
    ax.legend(loc="upper left", fontsize=8, framealpha=1, edgecolor="white")
    fig.savefig(root / "outputs/early.pdf", metadata={"CreationDate": None})


if __name__ == "__main__":
    main()
