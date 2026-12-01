"""Exact static checkpoint oracle for the restricted model in docs/checkpoints.md.

This prices reconstruction, not first-witness search or the offline planner.
Storage is a declared abstract execution-store ledger, not measured Python RAM.
"""
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Problem:
    parents: tuple[int, ...]
    edge_work: tuple[int, ...]
    state_bits: tuple[int, ...]
    requests: tuple[int, ...]
    scratch_bits: tuple[int, ...]
    candidates: tuple[int, ...]
    fixed_bits: int

    def __post_init__(self):
        n = len(self.parents)
        arrays = (self.parents, self.edge_work, self.state_bits, self.requests, self.scratch_bits)
        if not n or any(type(a) is not tuple or len(a) != n for a in arrays):
            raise ValueError('Tree arrays must be nonempty equal-length tuples')
        if any(type(v) is not int for a in arrays for v in a):
            raise ValueError('Tree entries must be integers')
        if self.parents[0] != -1 or any(not 0 <= self.parents[v] < v for v in range(1, n)):
            raise ValueError('Root must be 0; parents must precede children')
        if self.edge_work[0] != 0 or any(v < 1 for v in self.edge_work[1:]):
            raise ValueError('Nonroot edge work must be positive; root work is zero')
        if any(v < 1 for v in self.state_bits) or any(v < 0 for v in self.requests + self.scratch_bits):
            raise ValueError('Positive state sizes and nonnegative requests/scratch required')
        if (type(self.candidates) is not tuple
                or any(type(v) is not int or not 1 <= v < n for v in self.candidates)
                or len(set(self.candidates)) != len(self.candidates)):
            raise ValueError('Candidates must be distinct nonroot node IDs')
        if type(self.fixed_bits) is not int or self.fixed_bits < self.state_bits[0]:
            raise ValueError('Fixed reserve must at least include the immutable root')

    @property
    def id_bits(self):
        return max(1, (len(self.parents) - 1).bit_length())

    @property
    def active_bits(self):
        # Reserve both old and new state plus transition scratch, even when an
        # implementation might perform a particular transition in place.
        return max([self.state_bits[0]] + [self.state_bits[self.parents[v]]
                   + self.state_bits[v] + self.scratch_bits[v] for v in range(1, len(self.parents))])

    def distance(self, ancestor, target):
        work = 0
        while target != ancestor:
            if target == 0:
                return None
            work += self.edge_work[target]
            target = self.parents[target]
        return work


def subsets(candidates):
    for size in range(len(candidates) + 1):
        yield from combinations(sorted(candidates), size)


def evaluate(problem, checkpoints=()):
    """Build every checkpoint independently from root, then serve all requests.

    Every request starts by restoring a source; active state is not reused
    across requests. Select the cheapest source, including root as fallback.
    Source selection is offline; the resulting route table belongs in fixed_bits.
    """
    selected = tuple(sorted(checkpoints))
    if (len(set(selected)) != len(selected)
            or any(type(v) is not int or v not in problem.candidates for v in selected)):
        raise ValueError('Checkpoint set must be a subset of the candidate pool')
    iota = problem.id_bits
    copied = replayed = identifiers = 0
    for node in selected:
        copied += problem.state_bits[0] + problem.state_bits[node]
        replayed += problem.distance(0, node)
        identifiers += iota  # write its checkpoint ID
    setup = copied + replayed + identifiers
    routes = []
    for target, frequency in enumerate(problem.requests):
        options = []
        for source in (0,) + selected:
            distance = problem.distance(source, target)
            if distance is not None:
                options.append((problem.state_bits[source] + distance, source, distance))
        _, source, distance = min(options)
        routes.append(source)
        copied += frequency * problem.state_bits[source]
        replayed += frequency * distance
        identifiers += frequency * iota  # read source ID from the route table
    retained = sum(problem.state_bits[v] + iota for v in selected)
    total = copied + replayed + identifiers
    return dict(checkpoints=list(selected), routes=routes, setup_work=setup,
                service_work=total - setup, total_work=total,
                copied_bits=copied, replay_work=replayed, identifier_work=identifiers,
                fixed_bits=problem.fixed_bits, active_reserve_bits=problem.active_bits,
                checkpoint_bits=retained,
                reserved_bits=problem.fixed_bits + problem.active_bits + retained)


def optimum(problem, budget_bits):
    """Exhaustive static optimum; not a scalable or online scheduler.

    Tie-break by reserved bits, then checkpoint IDs. Reject inputs above the
    explicit 16-candidate limit rather than silently truncating the search.
    """
    if type(budget_bits) is not int or budget_bits < 0:
        raise ValueError('Budget must be a nonnegative integer')
    if len(problem.candidates) > 16:
        raise ValueError('Exact oracle supports at most 16 checkpoint candidates')
    if budget_bits < problem.fixed_bits + problem.active_bits:
        raise ValueError('Budget cannot fit fixed and active reserves')
    best = None
    for selected in subsets(problem.candidates):
        plan = evaluate(problem, selected)
        if plan['reserved_bits'] <= budget_bits:
            key = (plan['total_work'], plan['reserved_bits'], plan['checkpoints'])
            if best is None or key < best[0]:
                best = key, plan
    return best[1]
