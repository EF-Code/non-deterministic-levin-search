"""Check clock transfer by literal truncation, independently of online admission."""
from collections import Counter
from math import isqrt
import json
from audit.ranked_snapshots import shapes, routes, scores
from audit.verify_segments import flatten


def expand(tree, mask):
    result = [[]]
    image = [0]
    # Preserve topological order, placing any padding immediately before its endpoint.
    for node in range(1, len(tree)):
        if mask >> (node-1) & 1:
            result.append([len(result)+1])
        image.append(len(result))
        result.append([])
    for node, children in enumerate(tree):
        result[image[node]] = [image[v] - ((mask >> (v-1)) & 1) for v in children]
    return result, image


def costs(tree):
    depth = [0] * len(tree)
    for u, row in enumerate(tree):
        for v in row:
            depth[v] = depth[u]+1
    answer = {}
    for end in {depth[u] for u,_ in routes(tree)}:
        cut = [row if depth[u] < end else [] for u,row in enumerate(tree)]
        for leaf, (level, price) in scores(cut, "1", 0).items():
            if not tree[leaf] and depth[leaf] == end and level <= 2:
                answer[leaf] = level, end, int(price)
    return answer


def audit():
    stats = Counter()
    for n in range(2, 9):
        for shape in shapes(n):
            stats["shapes"] += 1
            tree = flatten(shape)
            old = costs(tree)
            for mask in range(1 << (n-1)):
                result, image = expand(tree, mask)
                new = costs(result)
                stats["subdivisions"] += 1
                assert set(new) == {image[v] for v in old}
                for leaf, (level, end, b) in old.items():
                    h, u, score = new[image[leaf]]
                    assert level == h and end <= u <= 2*end
                    extra = u-end
                    assert score <= 2*b + b*extra + 6*b*min(b,extra*isqrt(b))
                    if level < 2 or mask == (1 << (n-1)) - 1:
                        assert score <= 2*b
                    if extra == 0:
                        assert score <= 2*b
                    stats["leaves"] += 1
                    stats["above_twice"] += int(score > 2*b)
    return stats


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
