"""Exact rollback with a packed, truncated log. Run python snapshot_packed.py.

The simulator counts persistent data changes and all probes. The public
itinerary and instrumentation are separate from the simulated registers.
"""
from snapshot_history import family, Oracle, Search, Topology


class ProfileSearch(Search):
    """A public tuple gives the omitted low-bit count at each stack depth."""
    def __init__(self, oracle, levels, omitted):
        super().__init__(oracle, levels, oracle.size-1)
        self.bits = oracle.bits
        self.omitted = tuple(omitted)
        self.height = len(self.omitted)
        self.offsets = []
        offset = 0
        for g in self.omitted:
            if not 0 <= g <= self.bits:
                raise ValueError('invalid truncation')
            self.offsets.append(offset)
            offset += self.bits-g
        if offset > len(self.undo)*self.bits:
            raise ValueError('packed log exceeds capacity')
        self.failures = 0

    def pieces(self, index):
        """Word, bit offset and length of each part, low bits first."""
        if not 0 <= index < self.height:
            raise IndexError(index)
        word, offset = divmod(self.offsets[index], self.bits)
        left = self.bits-self.omitted[index]
        while left:
            width = min(self.bits-offset, left)
            yield word, offset, width
            left -= width
            word += 1
            offset = 0

    def push(self, index, displaced):
        value = displaced >> self.omitted[index]
        for word, offset, width in self.pieces(index):
            mask = (1 << width)-1
            old = self.undo[word] & ~(mask << offset)
            self.write(self.undo, word, old | ((value & mask) << offset))
            value >>= width

    def prefix(self, index):
        value, shift = 0, self.omitted[index]
        for word, offset, width in self.pieces(index):
            value |= ((self.undo[word] >> offset) & ((1 << width)-1)) << shift
            shift += width
        return value

    def validate(self, v, child, slot, index, low):
        # The proposed vector is a transient function of the registers.
        candidate = self.active.copy()
        candidate[slot] = self.prefix(index) | low
        return self.query(v, candidate, child) is not None

    def restore(self, v, child, slot, index):
        for low in range(1 << self.omitted[index]):
            if not self.omitted[index] or self.validate(v, child, slot, index, low):
                self.write(self.active, slot, self.prefix(index) | low)
                self.pops += 1
                return
            self.failures += 1
        raise AssertionError('missing parent vector')

    def local(self, v, index=0):
        if not self.tree.children[v]:
            return super().local(v, index)
        slot = self.tree.depth[v] % self.size
        for child in self.tree.children[v]:
            self.push(index, self.active[slot])
            self.descend(v, child)
            if self.local(child, index+1):
                return True
            self.restore(v, child, slot, index)
        return False

    def cover(self, forks):
        """On a uniform family save upper forks and replay to cluster roots."""
        depth = self.tree.depth
        stop = depth[self.tree.leaves[0]]-self.height
        bottom = max(depth[v] for v in forks)
        if stop < bottom:
            raise ValueError('rollback crosses the bottom fork')
        entries = {v for v in forks if depth[v] < bottom}
        ends = {v for v, d in enumerate(depth) if d == stop}
        return self.run(entries, ends)


class PackedSearch(ProfileSearch):
    """Uniform truncation used in Theorem 33."""
    def __init__(self, oracle, levels, height):
        if height < 0:
            raise ValueError('negative rollback height')
        capacity = (oracle.size-1)*oracle.bits
        self.keep = min(oracle.bits, capacity//height) if height else oracle.bits
        self.guess = oracle.bits-self.keep
        super().__init__(oracle, levels, (self.guess,)*height)


def trial(m, levels, bits, u, padding=0):
    s = m.bit_length()-1
    if not 0 <= u <= s or padding < 0:
        raise ValueError('invalid cluster or padding')
    nodes, forks = family(m, levels, s+padding)
    oracle = Oracle(Topology(nodes), s, bits)
    search = PackedSearch(oracle, levels, s+padding-1+u)
    search.cover(forks)
    if oracle.tests != m**levels:
        raise AssertionError('incomplete traversal')
    return search.guess, search.failures, oracle.calls, search.writes


if __name__ == '__main__':
    print('m p w u guessed_bits failures calls writes total')
    for u in range(4):
        g, failed, calls, writes = trial(256, 1, 32, u)
        print(256, 1, 32, u, g, failed, calls, writes, calls+writes)
