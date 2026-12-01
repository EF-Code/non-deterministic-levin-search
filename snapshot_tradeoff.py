"""Forward-transition experiments for docs/snapshot-tradeoff.md (Python 3.10+)."""
from collections import deque


class Simulator:
    """Tree positions are private. The scheduler can name only snapshot slots."""

    def __init__(self, children, slots, goal=None):
        self._children = children
        self._active = 0
        self._saved = [None] * slots
        self._goal = goal
        self.steps = self.saves = self.restores = self.resets = 0

    def arity(self):
        return len(self._children[self._active])

    def accepted(self):
        return self._active == self._goal

    def step(self, direction):
        self._active = self._children[self._active][direction]
        self.steps += 1

    def save(self, slot):
        assert self._saved[slot] is None
        self._saved[slot] = self._active
        self.saves += 1

    def drop(self, slot):
        self._saved[slot] = None

    def restart(self, band):
        if band == 0:
            self._active = 0
            self.resets += 1
        else:
            node = self._saved[band - 1]
            assert node is not None
            self._active = node
            self.restores += 1


def search_phase(sim, budget, slots):
    """Return True on acceptance. Replays never cross the slenderness budget."""
    if budget < 1 or slots < 0:
        raise ValueError("budget must be positive and slots nonnegative")
    height = budget.bit_length() - 1
    bands = min(height or 1, slots + 1)
    width = max(1, (height + bands - 1) // bands)

    def visit(band, entry_cost, entry_inverse_mass):
        tape = 0
        while tape < 1 << width:
            sim.restart(band)
            cost, inverse_mass = entry_cost, entry_inverse_mass
            used = 0
            while True:
                if sim.accepted():
                    return True
                arity = sim.arity()
                child_mass_inverse = inverse_mass * arity
                if not arity or cost + child_mass_inverse > budget:
                    break
                if arity == 2 and used == width:
                    # The next choice belongs to the next band. Unary edges
                    # following the last choice were already paid in this one.
                    assert band + 1 < bands
                    sim.save(band)
                    found = visit(band + 1, cost, inverse_mass)
                    sim.drop(band)
                    if found:
                        return True
                    break
                direction = 0
                if arity == 2:
                    used += 1
                    direction = (tape >> (width - used)) & 1
                sim.step(direction)
                inverse_mass = child_mass_inverse
                cost += inverse_mass
            # All tapes sharing the consumed prefix follow this same route.
            tape += 1 << (width - used)
        return False

    return visit(0, 1, 1)


def hard_tree(m, levels):
    """Nested common stems followed by m-way forks, each built of binary edges."""
    if m < 2 or m & (m - 1) or levels < 1:
        raise ValueError("m must be a power of two >= 2 and levels positive")
    nodes = [[]]

    def child(parent):
        index = len(nodes)
        nodes.append([])
        nodes[parent].append(index)
        return index

    def build(start, level):
        for _ in range(m ** level):
            start = child(start)
        tips = [start]
        while len(tips) < m:
            tips = [child(tip) for tip in tips for _ in range(2)]
        if level > 1:
            for tip in tips:
                build(tip, level - 1)

    build(0, levels)
    return nodes


def costs(nodes):
    """Independent topological calculation for parents numbered before children."""
    result = [1] * len(nodes)
    inverse = [1] * len(nodes)
    for parent, children in enumerate(nodes):
        for child in children:
            inverse[child] = inverse[parent] * len(children)
            result[child] = result[parent] + inverse[child]
    return result


def optimal_cover(nodes, slots, leaf_count=None):
    """Exact finite oracle by 0-1 BFS over active, saved set, visited leaf mask.

    Intended for tiny trees. Save/evict/reset/restore cost zero. Keeping two
    copies of the same state has no benefit when restore preserves a copy.
    """
    leaves = [i for i, children in enumerate(nodes) if not children]
    bit = {leaf: 1 << j for j, leaf in enumerate(leaves)}
    if leaf_count is None:
        leaf_count = len(leaves)
    if not 0 <= leaf_count <= len(leaves):
        raise ValueError("leaf_count outside the tree")
    initial = (0, frozenset(), bit.get(0, 0))
    distance = {initial: 0}
    queue = deque([(initial, 0)])
    while queue:
        state, work = queue.popleft()
        if distance[state] != work:
            continue
        active, saved, seen = state
        if seen.bit_count() >= leaf_count:
            return work
        moves = [((target, saved, seen), 0) for target in saved | {0}]
        moves.extend(((active, saved - {target}, seen), 0) for target in saved)
        if len(saved) < slots and active != 0:
            moves.append(((active, saved | {active}, seen), 0))
        moves.extend(((target, saved, seen | bit.get(target, 0)), 1)
                     for target in nodes[active])
        for next_state, charge in moves:
            new_work = work + charge
            if next_state not in distance or new_work < distance[next_state]:
                distance[next_state] = new_work
                if charge:
                    queue.append((next_state, new_work))
                else:
                    queue.appendleft((next_state, new_work))
    raise AssertionError("finite tree must be coverable")


if __name__ == "__main__":
    print("m levels slots leaves C lower optimal_cover band_cover")
    for m, levels in [(2, 1), (4, 1), (2, 2), (4, 2), (8, 2), (2, 3), (4, 3)]:
        tree = hard_tree(m, levels)
        slots = levels - 1
        leaf_cost = max(costs(tree))
        sim = Simulator(tree, slots)
        search_phase(sim, leaf_cost, slots)
        exact = optimal_cover(tree, slots) if len(tree) <= 17 else "-"
        print(m, levels, slots, m ** levels, leaf_cost, m ** (levels + 1),
              exact, sim.steps)
    nested = hard_tree(2, 2)
    print("Minimum steps for 1 to 4 distinct leaves (m=2, slots=1):",
          [optimal_cover(nested, 1, j) for j in range(1, 5)])
