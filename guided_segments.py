"""NLUS with a price for each consumed choice prefix. See docs/guided-search.md.

One price unit corresponds to inverse path mass. Prices need only be positive,
nondecreasing along extensions and repeatable. A price function may return
None to exclude an entire subtree. Program parsing, control and copying are
outside the VM transition count. This reference keeps replay directions in
ordinary metadata, never a second runnable VM outside the supplied slots.
"""
from fractions import Fraction
from math import comb

from snapshot_segments import programs
from snapshot_vm_study import VMReplay
from vm import binary


def volume(n, r):
    """Number of binary strings of length n with at most r ones."""
    return sum(comb(n, i) for i in range(min(n, r) + 1))


def uniform(errors):
    return 1 << len(errors)


def capped(horizon, mistakes, *, fallback=1):
    """Use actual error counts within the caps, then a fraction of fair mass.

    Zero excludes out-of-domain branches. With one allowed error, the
    largest fallback preserving the harmonic coefficient is Fraction(2, 3)
    for every horizon of at least two.
    """
    if horizon < 0 or mistakes < 0:
        raise ValueError("negative cap")
    fallback = Fraction(fallback)
    if not 0 <= fallback <= 1:
        raise ValueError("fallback weight must be between zero and one")

    def price(errors):
        n, r = len(errors), errors.count("1")
        if n <= horizon and r <= mistakes:
            return volume(n, r)
        if fallback == 1:
            return uniform(errors)
        return uniform(errors) / fallback if fallback else None

    return price


def open_ended(errors):
    """No supplied caps. The last error position is one-based."""
    r = errors.count("1")
    if not r:
        return 1
    last = errors.rindex("1") + 1
    i = last.bit_length()
    penalty = i * i.bit_length() ** 2
    return min(uniform(errors), (r + 1) ** 3 * volume(last, r) * penalty)


def predict_zero(choices):
    return 0


def phase(sim, budget, slots, price=open_ended, predict=predict_zero):
    """Stop on acceptance, or exhaust the guided segment sublevel set.

    predict receives only earlier actual choices. price receives the error
    string, with one marking a wrong prediction. Both must be deterministic.
    The next segment can start on just one of two outgoing edges. Process
    that edge while the parent is available, then resume the current route.
    """
    if budget < 1 or slots < 0:
        raise ValueError("invalid budget or slot count")

    def visit(level, initial):
        # A pending route contains the directions to the next fresh node
        # from this entry, and the histories after those directions.
        pending = [initial]
        while pending:
            route, choices, errors = pending.pop()
            sim.restart(level)
            for direction in route:
                sim.step(direction)
            path = list(route)
            while True:
                if sim.accepted():
                    return True
                arity = sim.arity()
                if not arity:
                    break
                if arity not in (1, 2):
                    raise ValueError("expected a unary or binary tree")
                guess = predict(choices) if arity == 2 else 0
                if guess not in (0, 1):
                    raise ValueError("prediction must be a bit")
                onward = []
                for direction in range(arity):
                    bits, misses = choices, errors
                    if arity == 2:
                        bits += str(direction)
                        misses += str(int(guess) ^ direction)
                    cost = price(misses)
                    if cost is None or cost > budget:
                        continue
                    if cost < 1:
                        raise ValueError("price must be at least one")
                    if (len(path) + 1) * cost <= budget:
                        onward.append((direction, bits, misses))
                    elif level < slots:
                        # Force the failing edge to start the next segment.
                        # On replay of this path we skip this dispatch.
                        sim.save(level)
                        found = visit(level + 1, ((direction,), bits, misses))
                        if not found:
                            sim.restart(level + 1)
                        sim.drop(level)
                        if found:
                            return True
                if not onward:
                    break
                if len(onward) == 2:
                    d, bits, misses = onward[1]
                    pending.append((tuple(path) + (d,), bits, misses))
                direction, choices, errors = onward[0]
                path.append(direction)
                sim.step(direction)
        return False

    return visit(0, ((), "", ""))


def search(target, slots, max_stage, language=programs, *,
           price=open_ended, predict=predict_zero):
    """Use a prefix language enumerating its programs through each stage."""
    binary(target)
    if slots < 0 or max_stage < 0:
        raise ValueError("negative slot count or stage cutoff")
    steps = attempts = written = read = 0
    for stage in range(max_stage + 1):
        for code, program in language(stage):
            sim = VMReplay(program, target, slots)
            found = phase(sim, 1 << (stage - len(code)), slots, price, predict)
            steps += sim.steps
            attempts += 1
            written += sim.written
            read += sim.read
            if found:
                return dict(code=code, choices=sim.machine.choices,
                            witness="".join(sim.machine.output), stage=stage,
                            steps=steps, attempts=attempts, written=written, read=read)
            del sim
    return dict(witness=None, stage=max_stage, steps=steps, attempts=attempts,
                written=written, read=read)
