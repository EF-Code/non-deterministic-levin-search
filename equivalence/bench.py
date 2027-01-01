"""Matched first-witness trials. Python 3.10+, run with assertions enabled."""
import csv
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
import json
import platform
import random
from statistics import median
import sys
from time import perf_counter_ns

from multi_horizon import strict_phase
from snapshot_segments import phase as uniform_phase

WIDTH = 8
MASKS = (0, 255, 85, 170)
POLICIES = ("levin", "levin-skip", "uniform", "v3", "logical", "first", "equal", "pool", "v3-skip", "pool-skip", "equal-skip")
SEED = 71203


def tasks():
    rng = random.Random(SEED)
    for i in range(12):
        weights = tuple(rng.sample(range(3, 50), WIDTH))
        target = rng.randint(20, sum(weights) - 10) if i != 11 else sum(weights)+1
        yield "sum", i, (weights, target)
        edges = tuple((a,b) for a,b in combinations(range(WIDTH), 2)
                      if rng.random() < (0.35 + i % 4 * .13))
        yield "clique", i, edges
        tiles = tuple(rng.randint(1, 31) for _ in range(WIDTH))
        yield "cover", i, tiles


def verify(kind, data, word):
    chosen = [i for i in range(WIDTH) if (word >> i) & 1]
    if kind == "sum":
        return sum(data[0][i] for i in chosen) == data[1]
    if kind == "clique":
        return len(chosen) == 4 and all(e in data for e in combinations(chosen, 2))
    assert kind == "cover"
    return all(sum((data[i] >> j) & 1 for i in chosen) == 1 for j in range(5))


def truth(kind, data):
    # Separate bounded oracle, never passed to the searcher.
    result = set()
    for bits in range(256):
        idx = {j for j in range(8) if bits & (1 << j)}
        if kind == "sum":
            ok = sum(v for j,v in enumerate(data[0]) if j in idx) == data[1]
        elif kind == "clique":
            ok = len(idx) == 4 and len([1 for a,b in data if {a,b} <= idx]) == 6
        else:
            covered = 0
            for j in idx:
                if covered & data[j]:
                    break
                covered |= data[j]
            else:
                if covered == 31:
                    result.add(bits)
            continue
        if ok:
            result.add(bits)
    return result


@dataclass(frozen=True)
class Program:
    mask: int
    # Bits mark extra silent unary steps immediately after specified choices.
    padding: int


def menu(profile):
    counts = {"skew": (4,2,1,1), "balanced": (2,2,2,2), "unique": (1,1,1,1)}[profile]
    return tuple(Program(mask, pad) for mask,m in zip(MASKS, counts)
                 for pad in (255, 170, 85, 0)[-m:])


def allocate(programs, policy):
    """Return (program, slots of prior budget, checked proof work).

    This grammar only permits eight XOR choices plus finite silent steps.
    Equality of masks is decidable canonical-trace equivalence in this DSL.
    """
    if policy not in ("pool", "equal", "first"):
        return [(p, 1) for p in programs], 0
    groups = {}
    for p in programs:
        if type(p) is not Program or type(p.mask) is not int or type(p.padding) is not int:
            raise ValueError("unknown syntax")
        if not (0 <= p.mask < 256 and 0 <= p.padding < 256):
            raise ValueError("bad instruction")
        groups.setdefault(p.mask, []).append(p)
    rows = []
    for choices in groups.values():
        if policy == "first":
            rep = choices[0]
        else:
            rep = min(choices, key=lambda p: p.padding.bit_count())
        rows.append((rep, len(choices) if policy != "equal" else 1))
    return rows, len(programs)


class Exhausted(Exception):
    pass


class Meter:
    def __init__(self, limit):
        self.limit = limit
        self.used = self.verify = self.verify_ns = self.predict = self.saves = 0
        self.allocation = [0]*4

    def tick(self, idx):
        if self.used == self.limit:
            raise Exhausted
        self.used += 1
        self.allocation[idx] += 1


class Trial:
    """One charged prediction per fork if ranked, one charged verifier invocation.

    State is (prefix length, raw bits, pending prediction, pending pad, verified).
    Silent pads cannot observe, branch, fail or accept. Snapshot contents are immutable.
    """
    def __init__(self, task, program, meter, ranked=False, logical=False):
        self.task, self.program, self.meter = task, program, meter
        self.idx = MASKS.index(program.mask)
        self.ranked, self.logical = ranked, logical
        self.root = self.state = (0,0,ranked,False,None)
        self.saved = [None, None]

    def arity(self):
        i, _, pred, pad, done = self.state
        if done is not None:
            return 0
        return 1 if pred or pad or i == WIDTH else 2

    def accepted(self):
        return self.state[-1] is True

    def save(self, slot):
        assert self.saved[slot] is None
        self.saved[slot] = self.state
        self.meter.saves += 1

    def drop(self, slot):
        self.saved[slot] = None

    def restart(self, band):
        self.state = self.saved[band-1] if band else self.root
        assert self.state is not None

    def step(self, bit):
        m = self.meter
        m.tick(self.idx)
        i, bits, pred, pad, done = self.state
        assert done is None
        if pad:
            pad = False
        elif i == WIDTH:
            begin = perf_counter_ns()
            done = verify(*self.task, bits ^ self.program.mask)
            m.verify_ns += perf_counter_ns()-begin
            m.verify += 1
        elif pred:
            pred = False
            m.predict += 1
        else:
            pad = bool(self.program.padding & (1 << i))
            if self.logical and pad:
                m.tick(self.idx)
                pad = False
            bits = 2*bits + bit
            i += 1
            pred = self.ranked and i < WIDTH
        self.state = (i, bits, pred, pad, done)


@lru_cache(None)
def threshold(raw):
    b = 1
    while (b+1)**5 <= raw**4:
        b += 1
    return b


def search(kind, data, programs, policy, cap):
    begin = perf_counter_ns()
    skip = policy.endswith("-skip")
    policy = policy.removesuffix("-skip")
    plans, proof_steps = allocate(programs, policy)
    proof_ns = perf_counter_ns()-begin
    m = Meter(cap)
    m.used = proof_steps
    assert cap >= m.used
    denominator = sum(weight for _, weight in plans)
    assert denominator.bit_count() == 1
    logical = policy in ("logical","pool","first","equal")
    task = (kind, data)
    stage = denominator.bit_length()-max(w for _, w in plans).bit_length()
    if policy.startswith("levin"):
        stage += WIDTH
    witness = None
    try:
        while witness is None:
            for program, weight in plans:
                raw = (1 << stage)*weight//denominator
                if raw == 0:
                    continue
                if policy.startswith("levin"):
                    # Equal-length prefix codes for program and the eight-bit tape.
                    fuel = raw >> WIDTH
                    if skip and fuel < WIDTH+1+program.padding.bit_count():
                        continue
                    for tape in range(256):
                        sim = Trial(task, program, m)
                        for _ in range(fuel):
                            if not sim.arity():
                                break
                            i = sim.state[0]
                            sim.step((tape >> (7-i)) & 1 if sim.arity()==2 else 0)
                        if sim.accepted():
                            witness = tape ^ program.mask
                            break
                else:
                    # Every verified ranked path needs at least 17 logical
                    # steps. Two discrepancies permit at most 3B-2 steps.
                    extra = 0 if logical else program.padding.bit_count()
                    if policy != "uniform" and (not skip or 3*threshold(raw)-2 >= 17+extra):
                        sim = Trial(task, program, m, True, logical)
                        if strict_phase(sim, threshold(raw), 2, 2).found:
                            witness = sim.state[1] ^ program.mask
                            break
                    if skip and raw < (9+extra)*256:
                        continue
                    sim = Trial(task, program, m, False, logical)
                    if uniform_phase(sim, raw, 0):
                        witness = sim.state[1] ^ program.mask
                if witness is not None:
                    break
            if witness is None:
                stage += 1
    except Exhausted:
        pass
    wall = perf_counter_ns()-begin
    assert m.used == proof_steps + sum(m.allocation) <= cap
    return dict(steps=m.used, checks=m.verify, verify_ns=m.verify_ns, proof=proof_steps,
                plan_ns=proof_ns, predict=m.predict, saves=m.saves, wall_ns=wall, stage=stage,
                allocations="/".join(map(str,m.allocation)), witness=witness)


def run(repeats=3, cap=8192):
    rng = random.Random(SEED)
    for kind, i, data in tasks():
        answers = truth(kind, data)
        assert answers == {w for w in range(256) if verify(kind,data,w)}
        for profile in ("skew","balanced","unique"):
            programs = menu(profile)
            policies = list(POLICIES)
            for repeat in range(repeats):
                rng.shuffle(policies)
                for policy in policies:
                    stats = search(kind, data, programs, policy, cap)
                    assert stats['witness'] is None or stats['witness'] in answers
                    yield dict(task=kind, case=i, profile=profile, policy=policy,
                               repeat=repeat, solutions=len(answers), cap=cap, **stats)


def summarize(rows):
    by = {}
    for row in rows:
        key = row['profile'], row['policy'], row['task'], int(row['case'])
        by.setdefault(key, []).append(row)
    out = {}
    for (profile, policy, _, _), group in by.items():
        row = group[0]
        for r in group:
            assert all(r[k] == row[k] for k in row if k not in (
                "repeat", "verify_ns", "plan_ns", "wall_ns"))
        result = out.setdefault(profile, {}).setdefault(policy, dict(
            solved=0, feasible=0, steps=0, checks=0, wall_ns=0, verify_ns=0, plan_ns=0))
        result['solved'] += row['witness'] is not None
        result['feasible'] += bool(row['solutions'])
        for field in ("steps", "checks", "wall_ns", "verify_ns", "plan_ns"):
            result[field] += median([r[field] for r in group])
    return out


if __name__ == "__main__":
    rows = list(run(cap=int(sys.argv[2])))
    with open(sys.argv[1], "w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(python=sys.version, system=platform.platform(), seed=SEED,
                          summary=summarize(rows)), indent=2, sort_keys=True))
