"""Choose truncation by rollback depth. Run python snapshot_depth_log.py."""
from math import isqrt

from snapshot_history import family, Oracle, Topology
from snapshot_packed import PackedSearch, ProfileSearch


def exponent_floor(s, bits, v=0, deficit=0):
    """Floor of the savings exponent with deficit words beyond the first missing."""
    if s < 1 or bits <= s or not 0 <= v <= s or not 0 <= deficit < s:
        raise ValueError('invalid dimensions')
    constant = max(0, s*s-(bits-s)*v-bits*deficit)
    return isqrt((bits+v)**2+2*constant)-(bits+v)


def proof_profile(s, bits, v=0, deficit=0):
    """Return u and the proof schedule. At u=0 replay to individual leaves."""
    u = max(0, exponent_floor(s, bits, v, deficit)-1)
    if not u:
        return 0, ()
    return u, tuple(s-min(j, u) for j in range(1, s+v+u))


def balanced(s, bits, u, v=0):
    """Minimize sum of multiplicity times 2**g at a given cluster size.

    Each omitted bit doubles that depth's contribution. A heap merges
    the nondecreasing lists of marginal costs, represented by exponents.
    """
    import heapq
    if s < 1 or bits < 1 or not 0 <= u <= s or not 0 <= v <= s:
        raise ValueError('invalid dimensions')
    g = [0]*(s+v-1+u)
    heap = [(min(i+1, u), i) for i in range(len(g))]
    for _ in range((v+u)*bits):
        power, i = heapq.heappop(heap)
        g[i] += 1
        if g[i] < bits:
            heapq.heappush(heap, (power+1, i))
    return tuple(g)


def trial(s, bits, u, levels=1, v=0, uniform=False):
    nodes, forks = family(1 << s, levels, s+v)
    oracle = Oracle(Topology(nodes), s, bits)
    if uniform:
        search = PackedSearch(oracle, levels, s+v-1+u)
    else:
        search = ProfileSearch(oracle, levels, balanced(s, bits, u, v))
    search.cover(forks)
    if oracle.tests != 1 << (levels*s):
        raise AssertionError('incomplete traversal')
    return search.omitted, search.failures, oracle.calls, search.writes


if __name__ == '__main__':
    print('s w u omitted failures calls writes total')
    for s, w, u in ((8, 12, 5), (9, 24, 4)):
        for uniform in (True, False):
            g, failures, calls, writes = trial(s, w, u, uniform=uniform)
            print(s, w, u, g, failures, calls, writes, calls+writes)
