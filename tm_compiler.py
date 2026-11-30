"""Compile binary single-tape transducers to NLUS VM instructions.

Source state n is the halt state. Every other state has actions for read bits 0/1.
This compiler proves a machine simulation bound, not optimal description length.
"""
from dataclasses import dataclass
from vm import Instruction, JZ, WRITE0, WRITE1, LEFT, RIGHT, JUMP, EMIT0, EMIT1, HALT


@dataclass(frozen=True)
class Action:
    write: int
    move: int
    target: int
    emit: int | None = None


def validate(table):
    n = len(table)
    for row in table:
        if len(row) != 2:
            raise ValueError('Each state needs actions for read bits 0 and 1')
        for action in row:
            if not isinstance(action, Action):
                raise ValueError('Expected Action')
            if type(action.write) is not int or action.write not in (0, 1):
                raise ValueError('Invalid write bit')
            if type(action.move) is not int or action.move not in (-1, 0, 1):
                raise ValueError('Invalid head move')
            if type(action.target) is not int or not 0 <= action.target <= n:
                raise ValueError('Invalid target state')
            if action.emit is not None and (type(action.emit) is not int or action.emit not in (0, 1)):
                raise ValueError('Invalid output bit')


def action_length(action):
    return 2 + (action.move != 0) + (action.emit is not None)


def compile_tm(table):
    """Return (program, state entry addresses), including the halt-state entry.

    A state dispatches on the tape bit; the read-1 action precedes read-0.
    Each action writes, optionally emits/moves, then jumps to the next state.
    """
    validate(table)
    entries = [0]
    for zero, one in table:
        entries.append(entries[-1] + 1 + action_length(one) + action_length(zero))
    program = []
    for state, (zero, one) in enumerate(table):
        program.append(Instruction(JZ, entries[state] + 1 + action_length(one)))
        for action in (one, zero):
            program.append(Instruction(WRITE1 if action.write else WRITE0))
            if action.emit is not None:
                program.append(Instruction(EMIT1 if action.emit else EMIT0))
            if action.move:
                program.append(Instruction(RIGHT if action.move == 1 else LEFT))
            program.append(Instruction(JUMP, entries[action.target]))
    program.append(Instruction(HALT))
    return tuple(program), tuple(entries)


def description_bound(n):
    """Upper bound on encoded bits; uses m <= 9n+1 and at most 3n jumps."""
    if type(n) is not int or n < 0:
        raise ValueError('State count must be a nonnegative integer')
    m = 9*n + 1
    return 2*((m+1).bit_length()-1)+1 + 4*m + 3*n*(2*(m.bit_length()-1)+1)
