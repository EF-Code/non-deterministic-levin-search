"""One randomized probe per block on a level-symmetric binary replay tree.

The caller supplies a fresh snapshot_tradeoff.Simulator and a source of
uniform randrange draws. Stop on acceptance or truncate at any deadline.
The schedule itself never needs to know the deadline.
"""
from random import Random

from snapshot_tradeoff import Simulator, hard_tree


def block_probes(sim, depth, marks, rng):
    """Yield (leaf number, elapsed steps) at each inspection in the first pass.

    The depth counts binary choices. The common stem and all unary chains
    are traversed via the simulator. The caller can resume ordinary complete
    enumeration from the root after this pass if no mark was found.
    """
    if depth < 0 or not 1 <= marks <= 1 << depth:
        raise ValueError("expected between one and 2**depth marks")
    suffix = (marks - 1).bit_length()
    levels = depth - suffix
    flip = rng.randrange(1 << levels)

    def descend():
        while sim.arity() == 1:
            sim.step(0)

    descend()
    for index in range(1 << levels):
        # Restore the fork at the most significant bit that changed.
        start = 0
        if index:
            start = levels - (index ^ (index-1)).bit_length()
            sim.restart(start + 1)
            sim.drop(start)
        block = index ^ flip
        leaf = (block << suffix) | rng.randrange(1 << suffix)
        for level in range(start, depth):
            if level < levels and ((index >> (levels-1-level)) & 1) == 0:
                sim.save(level)
            sim.step((leaf >> (depth-1-level)) & 1)
            descend()
        yield leaf, sim.steps


if __name__ == '__main__':
    for depth in range(3, 7):
        tree = hard_tree(2, depth)
        sim = Simulator(tree, depth-1)
        probes = list(block_probes(sim, depth, 2, Random(0)))
        print(f'H_{depth}(2)   slots={depth-1}   pairs={len(probes)}'
              f'   first={probes[0][1]}   last={probes[-1][1]}')
