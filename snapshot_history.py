"""Replay with charged word changes on publicly known unary/binary trees.

The oracle is separate from the searcher's register file. The simulator uses
a repeatable test stream, while the theorem quantifies over arbitrary labels.
Run python snapshot_history.py for full rejection traces.
"""
from random import Random


def family(m, levels, scale=1):
    """Nested stems scaled by 'scale', with scale-1 private steps per leaf."""
    if m < 2 or m & (m-1) or levels < 1 or scale < 1:
        raise ValueError('invalid tree parameters')
    nodes = [[]]
    forks = set()

    def add(parent):
        nodes[parent].append(len(nodes))
        nodes.append([])
        return len(nodes)-1

    def build(v, level):
        for _ in range(scale*m**level):
            v = add(v)
        forks.add(v)
        tips = [v]
        while len(tips) < m:
            tips = [add(x) for x in tips for _ in range(2)]
        for tip in tips:
            if level > 1:
                build(tip, level-1)
            else:
                for _ in range(scale-1):
                    tip = add(tip)
    build(0, levels)
    return nodes, forks


class Topology:
    """Read-only tree data. Vertices are numbered in topological order."""
    def __init__(self, nodes):
        self.children = nodes
        self.parent = [-1]*len(nodes)
        self.depth = [0]*len(nodes)
        self.splits = [0]*len(nodes)
        self.cost = [1]*len(nodes)
        for v, children in enumerate(nodes):
            if len(children) > 2 or (v and self.parent[v] < 0):
                raise ValueError('expected a rooted unary/binary tree')
            for child in children:
                if child <= v or self.parent[child] >= 0:
                    raise ValueError('invalid edge')
                self.parent[child] = v
                self.depth[child] = self.depth[v]+1
                self.splits[child] = self.splits[v]+(len(children) == 2)
                self.cost[child] = self.cost[v]+(1 << self.splits[child])
        self.limit = max(self.cost)
        self.leaves = [v for v, children in enumerate(nodes) if not children]

    def route(self, start, end):
        """The unique path, excluding start. Computable from vertex names."""
        path = []
        while end != start:
            if end <= 0:
                raise ValueError('not a descendant')
            path.append(end)
            end = self.parent[end]
        return reversed(path)


class Oracle:
    """A probe authenticates the complete input vector before any response."""
    def __init__(self, tree, size, bits, mark=None, seed=0):
        if size < 1 or bits < 1:
            raise ValueError('invalid word dimensions')
        self.tree, self.size, self.mark = tree, size, mark
        self.bits = bits
        rng = Random(seed)
        self._tokens = [(0,)*size]
        for v in range(1, len(tree.children)):
            token = list(self._tokens[tree.parent[v]])
            token[(tree.depth[v]-1) % size] = rng.getrandbits(bits)
            self._tokens.append(tuple(token))
        self.calls = self.tests = 0

    def query(self, v, token, child=None):
        self.calls += 1
        if not 0 <= v < len(self._tokens) or tuple(token) != self._tokens[v]:
            return None
        if child is None:
            if self.tree.children[v]:
                return None
            self.tests += 1
            return v == self.mark
        if child not in self.tree.children[v]:
            return None
        return self._tokens[child][self.tree.depth[v] % self.size]


class Search:
    """Reads are free. Count changed persistent words, including undo writes."""
    def __init__(self, oracle, vectors, extra):
        if vectors < 1 or not 0 <= extra < oracle.size:
            raise ValueError('invalid capacity')
        self.tree, self.size, self.query = oracle.tree, oracle.size, oracle.query
        self.active = [0]*oracle.size
        self.saved = [[0]*oracle.size for _ in range(vectors-1)]
        self.undo = [0]*extra
        self.writes = self.pops = 0

    def write(self, dest, index, value):
        self.writes += dest[index] != value
        dest[index] = value

    def copy(self, dest, source):
        for i, word in enumerate(source):
            self.write(dest, i, word)

    def descend(self, start, end):
        for child in self.tree.route(start, end):
            word = self.query(start, self.active, child)
            if word is None:
                raise AssertionError('invalid transition')
            self.write(self.active, self.tree.depth[start] % self.size, word)
            start = child

    def local(self, v, index=0):
        """Cover a terminal subtree by replacing one coordinate per rollback."""
        if not self.tree.children[v]:
            result = self.query(v, self.active)
            if result is None:
                raise AssertionError('invalid leaf')
            return result
        slot = self.tree.depth[v] % self.size
        for child in self.tree.children[v]:
            self.write(self.undo, index, self.active[slot])
            self.descend(v, child)
            if self.local(child, index+1):
                return True
            self.write(self.active, slot, self.undo[index])
            self.pops += 1
        return False

    def run(self, entries, ends):
        """Keep vector copies at entries and do local rollback from ends.

        The loops below implement a read-only itinerary. The next vertex
        can equally be obtained by rescanning the public topology.
        """
        def visit(anchor, slot):
            def frontier():
                pending = list(reversed(self.tree.children[anchor]))
                while pending:
                    v = pending.pop()
                    if v in ends or v in entries or not self.tree.children[v]:
                        yield v
                    else:
                        pending.extend(reversed(self.tree.children[v]))
            for v in frontier():
                self.copy(self.active, self.saved[slot] if slot >= 0 else [0]*self.size)
                self.descend(anchor, v)
                if v in ends or not self.tree.children[v]:
                    if self.local(v):
                        return True
                else:
                    self.copy(self.saved[slot+1], self.active)
                    if visit(v, slot+1):
                        return True
            return False
        if 0 in ends or not self.tree.children[0]:
            return self.local(0)
        return visit(0, -1)

    def bands(self):
        """Universal construction for a known tree, including the b=0 case."""
        tree = self.tree
        p = len(self.saved)+1
        h = ((tree.limit-1)//(len(self.undo)+1)).bit_length()
        if h == 0:
            return self.local(0)
        q = (h+p-1)//p
        entries, ends = set(), set()
        for v, splits in enumerate(tree.splits):
            if not v or splits == tree.splits[tree.parent[v]]:
                continue
            if splits == h:
                ends.add(v)
            elif splits < h and splits % q == 0:
                entries.add(v)
        return self.run(entries, ends)


def trial(m, levels, scale, size, extra, complete=False, generic=False):
    """Compare the same labelled tree at different storage budgets."""
    nodes, forks = family(m, levels, scale)
    tree = Topology(nodes)
    # Example values are large enough for the counting estimate.
    bits = 64*(levels+2)*size*(tree.limit+1).bit_length()
    oracle = Oracle(tree, size, bits)
    search = Search(oracle, levels+int(complete), extra)
    if generic:
        search.bands()
    elif complete:
        search.run(forks, set())
    else:
        # The lowest forks are replayed. On unpadded trees stop b splits early.
        bottom = len(tree.leaves).bit_length()-1
        stop = bottom-min(extra, m.bit_length()-1) if scale == 1 else bottom
        lowest = bottom-(m.bit_length()-1)
        entries = {v for v in forks if tree.splits[v] < lowest}
        ends = {v for v in range(1, len(nodes)) if tree.splits[v] == stop
                and (v in forks or (stop > lowest and tree.splits[tree.parent[v]] < stop))}
        if scale != 1:
            ends.clear()
        search.run(entries, ends)
    if oracle.tests != len(tree.leaves):
        raise AssertionError('incomplete pass')
    return oracle.calls, search.writes, search.pops


if __name__ == '__main__':
    print('m  scale  words  calls  writes  undos  total')
    for m in (4, 8, 16, 32):
        s = m.bit_length()-1
        for b in range(s):
            calls, writes, pops = trial(m, 2, 1, s, b)
            print(m, 1, 2*s+b, calls, writes, pops, calls+writes)
        for full in (False, True):
            b = 0 if full else s-1
            calls, writes, pops = trial(m, 2, s, s, b, complete=full)
            print(m, s, 3*s-1+int(full), calls, writes, pops, calls+writes)
