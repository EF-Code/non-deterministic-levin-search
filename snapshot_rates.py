"""Propose visit mixtures for audit/verify_rates.py using NumPy and SciPy.

Use OPENBLAS_NUM_THREADS=1 python snapshot_rates.py > proposed.json.
The restricted search speeds up discovery only. The verifier checks the
lower bound against all paths, including edges omitted here.
"""
import json

import numpy as np
from scipy.optimize import nnls

from audit.verify_rates import CAP, STEP


def shortest_path(price, starts, end, n):
    future = np.zeros(n + 1)
    choice = np.zeros(n, dtype=int)
    for i in reversed(range(n)):
        edges = slice(starts[i], starts[i + 1])
        values = price[edges] + future[end[edges]]
        a = values.argmin()
        future[i] = values[a]
        choice[i] = starts[i] + a
    path = []
    i = 0
    while i < n:
        path.append(choice[i])
        i = end[choice[i]]
    return np.array(path), future[0]


def fit_weights(gram):
    # Minimize x'Gx/2 - sum(x) on the nonnegative orthant, then normalize.
    # Along each ray the best value is lowest for the smallest simplex energy.
    factor = np.linalg.cholesky(gram + np.eye(len(gram)) * 1e-10)
    x, _ = nnls(factor.T, np.linalg.solve(factor, np.ones(len(gram))), maxiter=1000)
    keep = x > 1e-10
    return keep, x[keep] / x[keep].sum()


def propose(k, second_scale=None):
    """Optionally include an equal-sized class with discounted hit masses."""
    n = STEP * CAP
    u, v = np.triu_indices(n + 1, 1)
    use = (v - u <= 6 * STEP) & ((v - u >= STEP) | (v == n))
    u, v = u[use], v[use]
    survival = np.exp(-np.arange(n + 1) / STEP)
    cost = k - 1 + (v - u) / STEP
    hit = survival[u] - survival[v]
    width = len(cost)
    if second_scale is not None:
        cost = np.tile(cost / 2, 2)
        hit = np.r_[hit / 2, second_scale * hit / 2]
    rate = hit / cost
    starts = np.searchsorted(u, np.arange(n + 1))
    gram = np.empty((0, 0))
    paths = []
    prob = np.array([])
    for _ in range(330):
        idx = np.concatenate(paths) if paths else np.array([], dtype=int)
        if paths:
            # Evaluate the pairwise minimum using prefix and suffix sums.
            pos = np.argsort(rate[idx])
            w = np.repeat(prob, list(map(len, paths)))[pos]
            ix = idx[pos]
            split = np.searchsorted(rate[ix], rate)
            length = np.r_[np.cumsum((cost[ix] * w)[::-1])[::-1], 0]
            total = np.r_[0, np.cumsum(hit[ix] * w)]
            price = total[split] * cost + length[split] * hit
        else:
            price = cost * np.resize(np.exp(-u / STEP), cost.shape)
        path, value = shortest_path(price, starts, v, n)
        if second_scale is not None:
            other, extra = shortest_path(price[width:], starts, v, n)
            path = np.r_[path, width + other]
            value += extra
        if paths and prob @ gram @ prob - value < 1e-6:
            break

        # Add one column of inner products, refit, and drop inactive paths.
        j = np.r_[idx, path]
        column = np.minimum(cost[path, None] * hit[j], hit[path, None] * cost[j]).sum(axis=0)
        column = np.add.reduceat(column, np.cumsum([0] + list(map(len, paths))))
        gram = np.pad(gram, ((0, 1), (0, 1)))
        gram[-1, :] = gram[:, -1] = column
        paths.append(path)
        keep, prob = fit_weights(gram)
        paths = [p for i, p in enumerate(paths) if keep[i]]
        gram = gram[keep, :][:, keep]
    def levels(path):
        return list(map(int, v[path]))

    weights = [round(float(w) * 10**12) for w in prob]
    if second_scale is not None:
        return [(w, levels(p[p < width]), levels(p[p >= width] - width))
                for w, p in zip(weights, paths)]
    return [(w, levels(p)) for w, p in zip(weights, paths)]


if __name__ == "__main__":
    import argparse
    from math import exp
    from snapshot_deadlines import allocation

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--half", action="store_true",
                        help="fit continuations after a half sweep at effort z")
    args = parser.parse_args()
    print(json.dumps({k: propose(k, exp(-allocation(k, 0.1)[1]) if args.half else None)
                      for k in (2, 3, 4)}))
