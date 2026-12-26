"""Collect first-witness work on a three-program language, in CSV format."""
import csv
import sys
from fractions import Fraction
from math import comb

from first_witness_study import echo_program
from guided_segments import capped, open_ended, search, uniform
from vm import EMIT0, EMIT1, HALT, JUMP, Instruction


def laplace_mix(errors):
    """Reciprocal of the equal mixture of fair and Laplace path laws."""
    n = len(errors)
    a = 1 << n
    b = (n + 1) * comb(n, errors.count("1"))
    return Fraction(2 * a * b, a + b)


def known_horizon(width):
    """Mix fair choices equally with a uniform tape of at most one error.

    After the supplied horizon the latter law also makes fair choices.
    """
    def price(errors):
        n = len(errors)
        j = errors[:width].count("1")
        remaining = max(width - n, 0)
        matches = (remaining + 1) if j == 0 else int(j == 1)
        sparse = Fraction(matches, (width + 1) << max(n - width, 0))
        return 2 / (Fraction(1, 1 << n) + sparse)

    return price


def observations(width=10, delay=32):
    prefix = echo_program(delay, width)[:-1]

    def language(stage):
        if stage >= 1:
            yield "0", (Instruction(JUMP, 0),)
        if stage >= 2:
            for code, op in (("10", EMIT0), ("11", EMIT1)):
                yield code, prefix + (Instruction(op), Instruction(HALT))

    policies = (("uniform", uniform), ("one", capped(width, 1)),
                ("open", open_ended), ("laplace", laplace_mix),
                ("known", known_horizon(width)),
                ("protected", capped(width, 1, fallback=Fraction(2, 3))))
    masks = [0] + [1 << i for i in range(width)]
    masks += [sum(1 << i for i in range(0, width, 2)), (1 << width) - 1]
    for mask in masks:
        for suffix in "01":
            target = format(mask, f"0{width}b") + suffix
            for slots in range(3):
                for policy, price in policies:
                    result = search(target, slots, 22, language, price=price)
                    yield dict(target=target, mistakes=mask.bit_count(),
                               slots=slots, policy=policy, **result)


if __name__ == "__main__":
    fields = ("target", "mistakes", "slots", "policy", "code", "choices",
              "witness", "stage", "steps", "attempts", "written", "read")
    writer = csv.DictWriter(sys.stdout, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(observations())
