"""Compress changes of the timing offset at second-error forks only.

A single selector bit distinguishes an exact list of shifts from the
general scheme. The latter keeps all but one of the specified bits.
"""
from multi_horizon import _History
from ranked_snapshots import Phase
from .search import encode, phase


def gamma(x):
    assert x > 0
    return '0'*(x.bit_length()-1) + bin(x)[2:]


def exact(rows, positions):
    if len(rows) != len(positions):
        raise ValueError("skeletons differ")
    index = previous = 0
    changes = []
    for i,(logical,physical) in enumerate(zip(rows,positions),1):
        if len(logical) != len(physical):
            raise ValueError("skeletons differ")
        if not physical:
            continue
        shift = physical[0]-logical[0]
        if shift < 0:
            raise ValueError("negative delay")
        if any(p-l != shift for p,l in zip(physical,logical)):
            return None
        if shift != previous:
            changes.append(gamma(i-index)+gamma(shift+1))
            index, previous = i,shift
    return '1'+gamma(1+len(changes))+''.join(changes)


def pack(rows,positions,B,bits):
    if not bits:
        return 0
    stream = exact(rows,positions)
    if stream is not None and len(stream) <= bits:
        return int(stream,2) << (bits-len(stream))
    return encode(rows,B,bits-1)


def decode_changes(message,bits):
    stream = iter(bin(message)[3:])

    def number():
        zeros = 0
        while next(stream) == '0':
            zeros += 1
        return int('1'+''.join([next(stream) for _ in range(zeros)]),2)

    changes = {}
    index = 0
    try:
        for _ in range(number()-1):
            index += number()
            changes[index] = number()-1
    except StopIteration as e:
        raise ValueError("short shift code") from e
    return changes


def run(sim,B,bits,message,padding=None):
    if message < 0 or message.bit_length() > bits:
        raise ValueError("invalid advice")
    if not bits or message.bit_length() < bits:
        return phase(sim,B,max(0,bits-1),message,padding)
    changes = decode_changes(message,bits)
    if padding is None:
        padding = 3*B
    if B < 1 or padding < 0:
        raise ValueError("invalid limits")

    history = _History(4*B)
    work = [0,0,0]
    runs = [1,0,0]
    shift = 0

    def cap(t):
        return t+min(padding,t)

    def visit(level,base,fuel):
        nonlocal shift
        spent = 0
        while spent < fuel and not sim.accepted() and sim.arity():
            forced = level > 0 and spent == 0
            if level < 2 and not forced and sim.arity() == 2:
                depth = base+spent
                if level == 0:
                    i = runs[1]+1
                    allowance = B//i
                    shift = changes.get(i,shift)
                else:
                    # Fork timing is known. No child duration is known.
                    # Compute the largest locally eligible source need.
                    a = depth+1-shift
                    if not 1 <= a <= 4*B:
                        raise ValueError("bad shift at observed fork")
                    lo,hi = 0,B
                    while lo < hi:
                        t = (lo+hi+1)//2
                        rank = history.prefix(min(a+t-1,4*B))[0]+1
                        if rank*t <= B:
                            lo = t
                        else:
                            hi = t-1
                    history.record(a,1)
                    allowance = lo
                if allowance:
                    sim.save(level)
                    runs[level+1] += 1
                    hit = visit(level+1,depth,cap(allowance))
                    if not hit:
                        sim.restart(level+1)
                    sim.drop(level)
                    if hit:
                        return True
            sim.step(int(forced))
            work[level] += 1
            spent += 1
        return sim.accepted()

    return Phase(visit(0,0,cap(B)),tuple(runs),tuple(work))
