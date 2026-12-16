"""Finite public tapes for the shared-bit NLUS search.

The comparison masks form a fixed table, chosen once and checked before use.
A fresh uniform integer indexes the public choices on each run. The sender
and the receiver still have independent private coins.
"""
from dataclasses import dataclass
from hashlib import shake_256

from snapshot_threshold import PublicTest, SharedMode, parameters


@dataclass(frozen=True)
class SeedTable:
    depth: int
    rows: tuple

    def __post_init__(self):
        _, group = parameters(self.depth)
        if group is None:
            raise ValueError('no large block sizes at this depth')
        if len(self.rows) != (2*self.depth+7).bit_length():
            raise ValueError('wrong comparison width')
        count = len(self.rows[0])
        if not count or count & (count-1):
            raise ValueError('row length must be a power of two')
        for j, row in enumerate(self.rows):
            bound = 1 << (len(self.rows)-j-1)
            if len(row) != count or any(x < 0 or x >= bound for x in row):
                raise ValueError('wrong row length or mask outside prefix')

    @property
    def small(self):
        _, group = parameters(self.depth)
        return range(9, group, 6)

    @property
    def mode_count(self):
        return 32 << (len(self.small)-1).bit_length()

    @property
    def public_bits(self):
        width, _ = parameters(self.depth)
        return (self.mode_count*2*width*len(self.rows[0])).bit_length()-1

    def select(self, seed):
        """Decode the public integer without consulting the actual block size."""
        if not 0 <= seed < 1 << self.public_bits:
            raise ValueError('public seed out of range')
        choice, mode = divmod(seed, self.mode_count)
        if mode:
            return SharedMode(guess=self.small[(mode-1) % len(self.small)])
        choice, orientation = divmod(choice, 2)
        shift, index = divmod(choice, len(self.rows[0]))
        mask = self.rows[shift][index] if shift < len(self.rows) else 0
        return SharedMode(test=PublicTest(shift, orientation, mask))


def candidate(depth, count, trial=0):
    """Reproducible table proposal. Only the exact bias check certifies it."""
    bits = (2*depth+7).bit_length()
    rows = []
    for j in range(bits):
        prefix = bits-j-1
        if (1 << prefix) <= count:
            rows.append(tuple(i % (1 << prefix) for i in range(count)))
        else:
            stride = (prefix+7)//8
            tag = f'nlus/{depth}/{count}/{trial}/{j}'.encode('ascii')
            data = shake_256(tag).digest(count*stride)
            rows.append(tuple(int.from_bytes(data[i:i+stride], 'little') % (1 << prefix)
                              for i in range(0, len(data), stride)))
    return SeedTable(depth, tuple(rows))


def occasional_mode(table, shared):
    """Use at most three expected shared flips. None means zero advice."""
    for _ in range((table.public_bits-1).bit_length()):
        if shared.getrandbits(1):
            return None
    return table.select(shared.getrandbits(table.public_bits))
