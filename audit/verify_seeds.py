"""Exact certificate for all distinct pairs of comparison inputs.

Run python -m audit.verify_seeds from the repository root. Standard library only.
"""


def parity_sums(row, prefix_bits):
    """Integer Walsh transform of mask multiplicities, indexed by prefix XOR."""
    values = [0]*(1 << prefix_bits)
    for mask in row:
        values[mask] += 1
    half = 1
    while half < len(values):
        for base in range(0, len(values), 2*half):
            for i in range(base, base+half):
                a, b = values[i], values[i+half]
                values[i], values[i+half] = a+b, a-b
        half *= 2
    return values


def worst_tail(rows):
    """Sum absolute contributions below the highest differing bit.

    Extend each XOR prefix by zero or one. A zero adds nothing. A one
    contributes only if the previous prefix already contains a difference.
    """
    bounds = [0]
    for j in reversed(range(len(rows))):
        row = rows[j]
        scores = parity_sums(row, len(rows)-j-1)
        if scores[0] != len(row):
            raise ArithmeticError('bad constant coefficient')
        scores[0] = 0
        bounds = [x for prev, score in zip(bounds, scores)
                  for x in (prev, prev+abs(score))]
    return max(bounds), bounds.index(max(bounds))


def certify(table):
    tail, difference = worst_tail(table.rows)
    if 2*tail > len(table.rows[0]):
        raise ValueError(f'excess tail {tail} at XOR {difference}')
    return tail, difference


if __name__ == '__main__':
    from fractions import Fraction
    from snapshot_seeds import candidate
    from snapshot_threshold import parameters
    table = candidate(524284, 1024)
    width, group = parameters(table.depth)
    tail, difference = certify(table)
    print('depth', table.depth, 'input bits', len(table.rows), 'padded width', width)
    print('XOR differences checked', 2**len(table.rows)-1)
    print('maximum tail', tail, 'at XOR', difference, 'limit', len(table.rows[0])//2)
    print('public bits', table.public_bits, 'per run, plus one message bit')
    print('guaranteed excess', Fraction(1, (2*width)**2*128*8*table.mode_count))
