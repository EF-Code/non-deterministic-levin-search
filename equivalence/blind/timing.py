"""Instrumented CPU-host wall times for the finite two-slot separation cases."""
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns

from multi_horizon import strict_phase
from snapshot_tradeoff import Simulator
from ..skew import instance, Logical
from .search import adaptive_phase, blind_phase


def run():
    rng = Random(31003)
    names = ["strict","double","blind","adaptive","labelled"]
    data = []
    for n in (4,8,12,16,24,32):
        for g in (1,n//2,n):
            tree = instance(n,g,g)
            b = (n+1)*(2*n+1)
            times = {name:[] for name in names}
            seen = {}
            for _ in range(5):
                rng.shuffle(names)
                for name in names:
                    sim = (Logical(tree,len(tree)-n-g,g) if name=="labelled"
                           else Simulator(tree,2,len(tree)-1))
                    start = perf_counter_ns()
                    if name == "adaptive":
                        out = adaptive_phase(sim,b)[-1][1]
                    elif name == "blind":
                        out = blind_phase(sim,b,g)
                    elif name == "double":
                        out = blind_phase(sim,2*b,0)
                    else:
                        out = strict_phase(sim,b)
                    times[name].append(perf_counter_ns()-start)
                    stats = dict(hit=out.found, steps=sim.steps, saves=sim.saves,
                                 restores=sim.restores, resets=sim.resets)
                    assert seen.setdefault(name,stats) == stats and out.found == sim.accepted()
                    if name not in ("double","strict"):
                        assert out.found
            data.append(dict(n=n,g=g,threshold=b,stats=seen,wall_ns=times))
    totals = {name:dict(hits=sum(row["stats"][name]["hit"] for row in data),
                        steps=sum(row["stats"][name]["steps"] for row in data),
                        wall_ns=sum(median(row["wall_ns"][name]) for row in data))
              for name in names}
    return dict(python=platform.python_version(),platform=platform.platform(),
                seed=31003,totals=totals,trials=data)


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
