"""Optional mark-independent interval caps with an exact fixed bit budget."""
from .search import phase, encode
from multi_horizon import _History


def parent_caps(rows,B):
    # For any sibling and a fixed source duration, its rank is at least
    # the first sibling's rank evaluated at that same relative duration.
    history = _History(4*B)
    for row in rows:
        if not row:
            yield B
            continue
        lo, hi = 0,B
        while lo < hi:
            t = (lo+hi+1)//2
            rank = history.prefix(min(4*B,row[0]+t-1))[0]+1
            if t*rank <= B:
                lo = t
            else:
                hi = t-1
        yield lo
        for a in row:
            history.record(a,1)


def best(caps,left,right):
    # Largest length/(1+maximum cap) interval via the histogram stack.
    stack = []
    best_ratio = (0,1)
    answer = None
    for stop in range(left,right+1):
        value = caps[stop] if stop<right else max(caps[left:right])+1
        start = stop
        while stack and stack[-1][1] <= value:
            start,prev = stack.pop()
            if (stop-start)*best_ratio[1] > best_ratio[0]*(1+prev):
                answer = (start,stop,prev)
                best_ratio = (stop-start,1+prev)
        stack.append((start,value))
    return answer


def partition(B,bits):
    unit = B.bit_length()
    slots = min(B,(bits-bits//8)//(3*unit))
    return unit,slots,bits-3*unit*slots


def encode_capped(rows,B,bits):
    unit,slots,base = partition(B,bits)
    code = encode(rows,B,base)
    if slots and rows:
        caps = list(parent_caps(rows,B))
        parts = [(0,len(caps))]
        offset = base
        for _ in range(slots):
            if not parts:
                break
            l,r = parts.pop()
            i,j,t = best(caps,l,r)
            # Encode inclusive one-based endpoints. Zero triple is unused.
            for number in (i+1,j,t):
                code |= number << offset
                offset += unit
            if j<r:
                parts.append((j,r))
            if l<i:
                parts.append((l,i))
    return code


def phase_capped(sim,B,bits,message,padding=None):
    if type(message) is not int or message < 0 or message.bit_length() > bits:
        raise ValueError("message does not fit")
    unit,slots,base = partition(B,bits)
    high = message >> base
    mask = (1 << unit)-1
    ranges = []
    for _ in range(slots):
        i,j,t = (high >> (s*unit) & mask for s in range(3))
        high >>= 3*unit
        if i:
            ranges.append((i,j,t))
    return phase(sim,B,base,message & ((1 << base)-1),padding,_ranges=ranges)
