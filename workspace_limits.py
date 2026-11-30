"""Logical tape-span + output cap; not an operating-system memory limit.

The guard is specific to the VM instruction set and equality verifier. It checks
before a transition, so a blocked move/output append never mutates the machine.
Program storage, interpreter bookkeeping, and Python overhead are separate.
"""
from vm import LEFT, RIGHT, EMIT0, EMIT1


def input_span(x):
    return 2*((len(x)+1).bit_length()-1)+1+len(x)


class WorkspaceGuard:
    def __init__(self, program, x, limit=None):
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ValueError('Workspace limit must be a nonnegative integer or None')
        self.program = program
        self.limit = limit
        self.left = 0
        self.right = input_span(x)-1
        self.used = self.right+1

    @property
    def fits_input(self):
        return self.limit is None or self.used <= self.limit

    def allow_step(self, machine):
        """Reserve the next step's workspace; call machine.step immediately if True.

        Only pass an unmodified Machine/CompiledPair with the default equality
        verifier, created from this guard's program and input. A false result
        leaves both the guard and machine state unchanged.
        """
        if machine.status != 'running':
            raise RuntimeError('Cannot guard a terminal machine')
        left, right = self.left, self.right
        output_bits = len(machine.output)
        if machine.phase == 'program' and 0 <= machine.pc < len(self.program):
            opcode = self.program[machine.pc].opcode
            head = machine.head + (opcode == RIGHT) - (opcode == LEFT)
            left, right = min(left, head), max(right, head)
            output_bits += opcode in (EMIT0, EMIT1)
        used = right-left+1+output_bits
        if self.limit is not None and used > self.limit:
            return False
        self.left, self.right, self.used = left, right, used
        return True
