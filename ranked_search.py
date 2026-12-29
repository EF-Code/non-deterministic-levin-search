"""First-acceptance search over a restartable ranked list. See docs/ranked.md.

Each attempt starts from scratch. Only its actual charged duration updates
the running order statistic, even if it ran out of time. No estimate of the true
duration of any unfinished probe is needed.
"""
from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache
from heapq import heappush, heappushpop


@dataclass
class Cost:
    run: int = 0
    predict: int = 0
    verify: int = 0

    @property
    def total(self):
        return self.run + self.predict + self.verify

    def add(self, other):
        self.run += other.run
        self.predict += other.predict
        self.verify += other.verify


@dataclass
class Attempt:
    cost: Cost
    witness: str | None = None


@dataclass
class Result:
    cost: Cost = field(default_factory=Cost)
    attempts: int = 0
    stage: int = 0
    code: str | None = None
    rank: int | None = None
    witness: str | None = None


def bounded(ratio):
    """Hard ratio R. A rank gets floor(B/i) if its price can fit."""
    if type(ratio) is not int or ratio < 1:
        raise ValueError("expected a positive integer ratio")

    def allowance(budget, rank, longest):
        return budget // rank if rank * longest <= ratio * budget else 0

    return allowance


@lru_cache(maxsize=128)
def _pieces(bits):
    # G(u) = E[min(u,R)] for caps 1, 2, 4, 16, 256, ...
    # On [R_(j-1), R_j], G(u) = head + tail * u.
    cap, head, previous, j = 1, Fraction(0), Fraction(1), 1
    pieces = []
    while True:
        tail = Fraction(8, 3 * (1 << j) * j * (j + 1))
        head += cap * (previous - tail)
        cap = 1 << (1 << (j - 1))
        pieces.append((cap, head, tail))
        if cap.bit_length() > bits:
            return tuple(pieces)
        previous = tail
        j += 1


def adaptive(budget, rank, longest):
    """Invert the continuous piecewise-linear G exactly, with integer times."""
    if rank * longest <= budget:
        return budget // rank
    # When i*m > B, feasibility is G(m/t) >= i*m/B.
    need = Fraction(rank * longest, budget)
    for cap, head, tail in _pieces(longest.bit_length()):
        if head + cap * tail >= need:
            return (longest * tail) // (need - head)
        if cap >= longest:
            return 0
    return 0


def phase(probes, budget, allowance, result=None, *, ignore=0):
    """probes() yields functions limit -> Attempt, in the same order each time.

    Ignore the largest 'ignore' durations when computing the next allowance.
    All their work remains charged. A supplied result accumulates counters.
    A limit of zero ends the phase for the monotone policies here.
    """
    if type(budget) is not int or budget < 1:
        raise ValueError("expected a positive integer threshold")
    if result is None:
        result = Result()
    if type(ignore) is not int or ignore < 0:
        raise ValueError('expected a nonnegative exception count')
    top = []
    stream = iter(probes())
    for rank in range(1, budget + 1):
        longest = top[0] if len(top) > ignore else 0
        limit = allowance(budget, rank, longest)
        if not limit:
            break
        probe = next(stream, None)
        if probe is None:
            break
        observation = probe(limit)
        used = observation.cost.total
        if not 1 <= used <= limit:
            raise ValueError("probe violated transition budget")
        if len(top) <= ignore:
            heappush(top, used)
        else:
            heappushpop(top, used)
        result.cost.add(observation.cost)
        result.attempts += 1
        if observation.witness is not None:
            result.rank = rank
            result.witness = observation.witness
            break
    return result


def search(language, allowance, max_stage, fallback=None, *, ignore=0):
    """language(s) yields (prefix code, probes) through length s.

    Optional fallback(code, B) runs a separate complete phase costing at
    most B, e.g. uniform on-demand search without predictor evaluation.
    """
    if type(max_stage) is not int or max_stage < 0:
        raise ValueError("invalid stage cutoff")
    result = Result()
    for stage in range(max_stage + 1):
        result.stage = stage
        for code, probes in language(stage):
            budget = 1 << (stage - len(code))
            phase(probes, budget, allowance, result, ignore=ignore)
            if result.witness is None and fallback is not None:
                other = fallback(code, budget)
                if not 0 <= other.cost.total <= budget:
                    raise ValueError("fallback exceeded budget")
                result.attempts += 1
                result.cost.add(other.cost)
                result.witness = other.witness
            if result.witness is not None:
                result.code = code
                return result
    return result
