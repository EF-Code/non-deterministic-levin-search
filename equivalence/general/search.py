"""Fixed-length, mark-independent advice for hidden two-error search.

The encoder sees source start times on a finite skeleton. Only the integer
message goes to the forward decoder. Bits, B and the delay bound are public.
"""
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush, heapify

from multi_horizon import _History
from ranked_snapshots import Phase


def powers(limit):
    return [1 << i for i in range(limit.bit_length())]


def band(i):
    return 1 << (i.bit_length()-1)


@dataclass(frozen=True)
class Cell:
    m: int
    length: int
    width: int
    offset: int
    size: int


@lru_cache(maxsize=64)
def layout(B, bits):
    """Merge nonincreasing priority lists, independently of the tree."""
    if type(B) is not int or B < 1 or type(bits) is not int or bits < 0:
        raise ValueError("positive threshold and nonnegative advice length required")
    specs = []
    for m in powers(B):
        w = 2*(B//m)
        p = min(m, w+1)
        for length in powers(min(B,w)):
            for width in powers(min(B//length,w)):
                a = p*length*width
                c = Fraction(p*B*w, max(length,width))
                specs.append((m,length,width,p,c,Fraction(a*a,1)/c))
    queue = [(-min(c,limit),i) for i,(_,_,_,_,c,limit) in enumerate(specs)]
    heapify(queue)
    sizes = [0]*len(specs)
    for _ in range(bits):
        if not queue:
            break
        _,i = heappop(queue)
        sizes[i] += 1
        _,_,_,p,c,limit = specs[i]
        if sizes[i] < p:
            heappush(queue,(-min(c/(sizes[i]+1)**2,limit),i))
    cells = []
    start = 0
    for (m,length,width,*_),size in zip(specs,sizes):
        cells.append(Cell(m,length,width,start,size))
        start += size
    return tuple(cells)


def skeleton(tree, source_depth, B):
    """Finite physical adjacency list with source depths at fork vertices.

    Only the main run and first-error runs are examined. source_depth[v]
    is needed only at physical forks, which are always source boundaries.
    """
    result = []
    v = 0
    for _ in range(2*B):
        if not tree[v]:
            break
        if len(tree[v]) == 2:
            i = len(result)+1
            if i > B:
                break
            starts = []
            u = tree[v][1]
            for _ in range(2*(B//i)-1):
                if not tree[u]:
                    break
                if len(tree[u]) == 2:
                    starts.append(source_depth[u]+1)
                u = tree[u][0]
            result.append(tuple(starts))
        v = tree[v][0]
    return result


def prefixes(rows, B):
    """For each parent and fuel scale, find the last admissible sibling.

    The rank test ignores durations. Even a short or unvisited sibling
    counts. Entries are one-based source starts, ordered within each row.
    """
    for m in powers(min(B,len(rows))):
        prior = _History(4*B)
        for i in range(m,min(2*m,len(rows)+1)):
            row = rows[i-1]
            for length in powers(min(B,2*(B//m))):
                lo,hi = 0,min(len(row),B//length)
                while lo < hi:
                    j = (lo+hi+1)//2
                    cutoff = row[j-1]+length-1
                    if j+prior.prefix(min(cutoff,4*B))[0] <= B//length:
                        lo = j
                    else:
                        hi = j-1
                if lo:
                    yield m,i,length,lo
            for a in row:
                if not 1 <= a <= 4*B:
                    raise ValueError("invalid start")
                prior.record(a,1)


def encode(rows,B,bits):
    plan = {(c.m,c.length,c.width):c for c in layout(B,bits)}
    message = 0
    for m,i,length,count in prefixes(rows,B):
        c = plan[m,length,band(count)]
        if c.size:
            message |= 1 << (c.offset+i%c.size)
    return message


def phase(sim,B,bits,message,padding=None,*,_ranges=()):
    """Two saved states. No tree, source times or encoder state are passed."""
    cells = layout(B,bits)
    if type(message) is not int or message < 0 or message.bit_length() > bits:
        raise ValueError("message does not fit")
    if padding is None:
        padding = 3*B
    if type(padding) is not int or padding < 0:
        raise ValueError("invalid path padding bound")

    def cap(r):
        f = B//r
        return f + min(f,padding)

    plans = {m:[] for m in powers(B)}
    for c in cells:
        plans[c.m].append(c)
    history = _History(6*B)
    work = [0,0,0]
    runs = [1,0,0]

    band_count = 0
    pivots = {}
    scales = powers(B)

    def visit(level,limit,base,local_rank=0):
        nonlocal band_count
        pending = []
        if level == 1:
            i = runs[1]
            m = band(i)
            ceiling = min((t for a,b,t in _ranges if a <= i <= b),default=B)
            if i == m:
                band_count = 0
                pivots.clear()
            active = [c for c in plans[m] if not c.size or
                      (message >> (c.offset+i%c.size)) & 1]
        spent = 0
        while spent < limit and not sim.accepted():
            arity = sim.arity()
            if not arity:
                break
            if arity not in (1,2):
                raise ValueError("unary/binary tree required")
            u = base+spent+1
            forced = level > 0 and spent == 0
            if level == 2:
                rank = local_rank+history.prefix(u)[0]
                if spent+1 > cap(rank):
                    break
            if arity == 2 and not forced and level < 2:
                if level == 0:
                    fuel = cap(runs[1]+1)
                else:
                    # j is local, g counts every visible skeleton fork in
                    # this index band, even if its child is never stepped.
                    j = len(pending)+1
                    band_count += 1
                    g = band_count
                    pending.append(u+min(padding,spent))
                    fuel = cap(g)
                    for length in scales:
                        if g == B//length:
                            pivots[length] = i
                    for c in active:
                        if j >= 2*c.width or g <= B//c.length:
                            continue
                        if i <= pivots[c.length]+2*(B//m):
                            bound = min(B,2*c.length-1)
                            fuel = max(fuel,bound + min(padding,bound))
                    fuel = min(fuel,cap(j),ceiling+min(ceiling,padding))
                if fuel:
                    sim.save(level)
                    runs[level+1] += 1
                    hit = visit(level+1,fuel,u-1,len(pending))
                    if not hit:
                        sim.restart(level+1)
                    sim.drop(level)
                    if hit:
                        return True
            sim.step(int(forced))
            work[level] += 1
            spent += 1
        for key in pending:
            history.record(key,1)
        return sim.accepted()

    return Phase(visit(0,cap(1),0),tuple(runs),tuple(work))
