"""Quota schedules for a precommitted, three-snapshot witness search.

Run python snapshot_threshold.py.  The replay executor sees lengths only
as it traverses.  Its schedule is an independent generator of group sizes.
"""
from dataclasses import dataclass
from itertools import repeat
from random import Random

from snapshot_scale import WeightedReplay, common_probe, lengths, levels


def shifted(size, positive):
    """One randomly shifted initial quota and a constant tail."""
    yield size//2 + (1 if positive else -1)*(3*size//256)
    yield from repeat(size//2)


def interval_quotas(group_log, largest_log, rng):
    """One law for all allowed exponents in [group_log, largest_log]."""
    if group_log < 9 or largest_log < group_log:
        raise ValueError('invalid range')
    size = 1 << group_log
    if rng.randrange(1 << (16+largest_log-group_log)) == 0:
        return repeat(size)
    return shifted(size, rng.randrange(64) < 33)


@dataclass(frozen=True)
class PublicTest:
    """Public coins for one comparison bit reused across all group ranks."""
    shift: int
    orientation: int
    mask: int

    def sign(self, value):
        prefix = value >> (self.shift+1)
        return (-1)**((prefix & self.mask).bit_count())

    def bit(self, value):
        return (value >> self.shift) & 1

    def send(self, exponent, private_sign):
        x = 2*exponent
        return self.sign(x) if self.bit(x) == self.orientation else private_sign

    def predict(self, message, threshold, private_sign):
        y = 2*threshold+1
        if self.bit(y) == self.orientation:
            return private_sign
        return (1-2*self.orientation)*message*self.sign(y)


def parameters(depth):
    """Width is a power of two. The first large size meets s*rho^2 >= 2^20."""
    width = 1 << ((2*depth+7).bit_length()-1).bit_length()
    minimum_log = 20+2*width.bit_length()
    group_log = next((i for i in levels(depth) if i >= minimum_log), None)
    return width, group_log


def public_test(width, shared):
    shift = shared.randrange(width)
    return PublicTest(shift, shared.randrange(2), shared.randrange(1 << (width-shift-1)))


def comparison_quotas(group_log, width, test, message, private):
    """Large-size mode. No tree exponent is passed to the receiver."""
    size = 1 << group_log
    step = size//(256*width)
    if not step or size % (256*width):
        raise ValueError('size must be divisible by 256 times width')
    rank = 1
    while True:
        threshold = (8*size*rank).bit_length()-1
        yield size//2 + step*test.predict(message, threshold, private.choice((-1, 1)))
        rank += 1


@dataclass(frozen=True)
class SharedMode:
    """Common knowledge before sending one bit. One field is populated."""
    test: PublicTest = None
    guess: int = None


def choose_mode(depth, shared):
    width, group_log = parameters(depth)
    small = [x for x in levels(depth) if group_log is None or x < group_log]
    if group_log is not None and shared.randrange(32*len(small)) == 0:
        return SharedMode(test=public_test(width, shared))
    return SharedMode(guess=shared.choice(small))


def send_bit(exponent, mode, private):
    """Encode a sign as the two possible messages."""
    if mode.test is None:
        return 1 if mode.guess == exponent else -1
    return mode.test.send(exponent, private.choice((-1, 1)))


def receive(depth, mode, message, private):
    """Produce the group exponent and quota stream without the true exponent.

    In comparison mode small inputs may have a block smaller than the
    proposed group. The executor can revisit blocks in this case.
    """
    if mode.test is not None:
        width, group_log = parameters(depth)
        return group_log, comparison_quotas(group_log, width, mode.test, message, private)
    if message > 0:
        return mode.guess, repeat(3*(1 << mode.guess)//5)
    return 9, interval_quotas(9, levels(depth)[-1], private)


if __name__ == '__main__':
    depth = 16
    for positive in (False, True):
        for exponent in levels(depth):
            sim = WeightedReplay(lengths(depth, exponent))
            trace = list(common_probe(sim, depth, 9, Random(17), shifted(512, positive)))
            print(f'block={1 << exponent}  first={262 if positive else 250}  '
                  f'probes={len(trace)}  slots={sim.peak}  work={sim.steps}')
    # Demonstrate the large-size mode without traversing an enormous tree.
    depth = 128
    width, group_log = parameters(depth)
    test = public_test(width, Random(13))
    message = test.send(51, Random(7).choice((-1, 1)))
    quotas = comparison_quotas(group_log, width, test, message, Random(19))
    print(f'width={width}  group=2^{group_log}  bit={int(message>0)}  '
          f'first quotas={[next(quotas) for _ in range(8)]}')
