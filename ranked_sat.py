"""Run the ranked scheduler on the archived planted SAT pilot, with full tapes."""
import csv
from itertools import combinations
import json
from pathlib import Path
import sys

from experiment import valid
from ranked_search import Attempt, Cost, Result, adaptive, bounded, search


def votes(clauses, n, limit):
    """Each signed tally update reads one literal. Stop before exceeding limit."""
    counts = [0] * n
    spent = 0
    for clause in clauses:
        for literal in clause:
            if spent == limit:
                return None, spent
            counts[abs(literal) - 1] += 1 if literal > 0 else -1
            spent += 1
    return counts, spent


def solve(item, mode):
    n, clauses = item["n"], item["clauses"]
    literals = sum(map(len, clauses))
    # A cached tally belongs to the input. Charge it once outside the stages.
    cached, setup = None, 0
    if mode in ("cached", "direct", "adaptive"):
        cached, setup = votes(clauses, n, literals)
    if mode == "free":
        cached, _ = votes(clauses, n, literals)

    def attempt(mask, limit):
        cost = Cost()
        counts = cached
        if mode == "fresh":
            counts, cost.predict = votes(clauses, n, limit)
            if counts is None:
                return Attempt(cost)
        assignment = []
        for i in range(n):
            if cost.total == limit:
                return Attempt(cost)
            if counts is not None and mode != "free":
                cost.predict += 1  # read tally and predict its sign
                if cost.total == limit:
                    return Attempt(cost)
            guess = counts is not None and counts[i] > 0
            assignment.append(guess ^ bool((mask >> i) & 1))
            cost.run += 1
        # No pruning during generation. Read all literals of a visited clause.
        for clause in clauses:
            satisfied = False
            for literal in clause:
                if cost.total == limit:
                    return Attempt(cost)
                cost.verify += 1
                satisfied |= assignment[abs(literal) - 1] == (literal > 0)
            if not satisfied:
                return Attempt(cost)
        return Attempt(cost, "".join("1" if bit else "0" for bit in assignment))

    def probes():
        if mode == "binary":
            for mask in range(1 << n):
                yield lambda limit, m=mask: attempt(m, limit)
        else:
            for size in range(n + 1):
                for positions in combinations(range(n), size):
                    mask = sum(1 << i for i in positions)
                    yield lambda limit, m=mask: attempt(m, limit)

    if mode == "direct":
        result = Result()
        for rank, probe in enumerate(probes(), 1):
            trial = probe(2 * n + literals)
            result.attempts += 1
            result.cost.add(trial.cost)
            if trial.witness is not None:
                result.witness, result.rank = trial.witness, rank
                break
    else:
        rule = adaptive if mode == "adaptive" else bounded(1)
        # One supplied program, hence the empty prefix code.
        result = search(lambda stage: [("", probes)], rule, 32)
    if result.witness is None or not valid(clauses, [v == "1" for v in result.witness]):
        raise ValueError(f"missing or invalid witness on {item['id']}, {mode}")
    return dict(instance=item["id"], n=n, policy=mode,
                stage="" if mode == "direct" else result.stage,
                rank=result.rank, attempts=result.attempts, setup=setup,
                predict=result.cost.predict, run=result.cost.run,
                verify=result.cost.verify, total=result.cost.total + setup,
                witness=result.witness)


def observations():
    items = json.loads((Path(__file__).parent / "outputs/instances.json").read_text())
    for item in items:
        if item["family"] == "planted_3sat":
            for mode in ("binary", "discrepancy", "free", "fresh",
                         "cached", "adaptive", "direct"):
                yield solve(item, mode)


if __name__ == "__main__":
    fields = ("instance", "n", "policy", "stage", "rank", "attempts", "setup",
              "predict", "run", "verify", "total", "witness")
    writer = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(observations())
