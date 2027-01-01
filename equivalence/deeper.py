"""Check the fixed-h lower bound with full branching after the source cutoff."""
from math import comb
import json
from equivalence.skew import score


def build(h, tail, double):
    e = h + 1 + tail
    tree = [[]]

    def edge(v):
        tree[v].append(len(tree))
        tree.append([])
        return len(tree)-1

    def binary(v, k):
        if k:
            binary(edge(v), k-1)
            binary(edge(v), k-1)

    v = edge(0)
    early = edge(0)
    for _ in range(e-1):
        early = edge(early)
    binary(early, tail)
    for _ in range(h):
        edge(v)  # terminate the predicted sibling
        v = edge(v)
    for _ in range(tail * (2 if double else 1)):
        v = edge(v)
    return tree


def check(h, tail):
    e = h + 1 + tail
    before = score(build(h, tail, False), e)
    after = score(build(h, tail, True), e+tail)
    lower = (1 + comb(tail, h-1)) * (e+tail-h)
    assert before == 2*e and after >= lower
    return dict(h=h, tail=tail, before=before, after=after, lower=lower)


if __name__ == "__main__":
    print(json.dumps([check(h,t) for h in range(2,7) for t in (6,8,10,12)], indent=2))
