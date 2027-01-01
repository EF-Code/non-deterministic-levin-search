"""Exact integer certificates in one fixed binary code space. No oracle queries."""
from itertools import permutations
from collections import Counter
import json


def kraft_units(words, depth):
    """Union of cylinders in units of 2**-depth, allowing overlap and repetition."""
    clean = set()
    for word in sorted(set(words), key=len):
        if len(word) > depth or set(word) - set("01"):
            raise ValueError("invalid cylinder")
        if not any(word.startswith(q) for q in clean):
            clean.add(word)
    return sum(1 << (depth - len(q)) for q in clean)


def closure(seed, rules):
    """Definite Horn rules (antecedent mask, consequent mask)."""
    while True:
        old = seed
        for condition, forced in rules:
            if seed & condition == condition:
                seed |= forced
        if old == seed:
            return seed


def classify(known, query, rules, weights, upper, forbidden=0):
    """Masks denote fixed, disjoint positive-mass atoms. Upper and weights share units."""
    rules = tuple(rules)
    if type(upper) is not int or upper < 0 or any(type(w) is not int or w <= 0 for w in weights):
        raise ValueError("invalid weight")
    universe = (1 << len(weights)) - 1
    if any(x & ~universe for x in (known, query, forbidden, *(m for pair in rules for m in pair))):
        raise ValueError("unknown atom")

    def impossible(initial):
        forced = closure(initial, rules)
        return bool(forced & forbidden) or sum(
            w for i, w in enumerate(weights) if forced >> i & 1) > upper

    if impossible(known):
        return "inconsistent"
    return "excluded" if impossible(known | query) else "open"


def audit():
    words = ["0", "10", "110", "111"]
    weights = [kraft_units([w], 3) for w in words]
    assert kraft_units(["0", "00", "00", "10"], 3) == 6
    assert classify(1, 3, (), weights, 6) == "open"  # equality and overlap
    assert classify(1, 2, [(3, 4)], weights, 6) == "excluded"
    assert classify(1, 2, [(3, 4)], weights, 8, forbidden=4) == "excluded"
    assert classify(1, 2, [(1, 8)], weights, 4) == "inconsistent"
    assert classify(1, 2, iter([(6, 8), (3, 4)]), weights, 7) == "excluded"
    # All directed graphs on four atoms. Oracle enumerates every possible halting set.
    edges = list(permutations(range(4), 2))
    costs = [sum(w for i, w in enumerate(weights) if m >> i & 1) for m in range(16)]
    counts = Counter()
    for graph in range(1 << len(edges)):
        pairs = [e for j, e in enumerate(edges) if graph >> j & 1]
        rules = [(1 << i, 1 << j) for i, j in pairs]
        worlds = [m for m in range(16) if all(
            not (m >> i & 1) or m >> j & 1 for i, j in pairs)]
        for known in range(16):
            valid = [m for m in worlds if m & known == known]
            base = min(costs[m] for m in valid)
            for q in (1, 2, 4, 8):
                least = min(costs[m] for m in valid if m & q)
                for upper in range(9):
                    actual = classify(known, q, rules, weights, upper)
                    expected = ("inconsistent" if upper < base else
                                "excluded" if upper < least else "open")
                    assert actual == expected
                    counts[actual] += 1
    return dict(counts=counts, decisions=sum(counts.values()), graphs=4096, weights=weights)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
