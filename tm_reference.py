"""Direct source-table evaluator, independent of compiled VM opcodes."""
from vm import binary, gamma
from tm_compiler import validate


class SourceMachine:
    def __init__(self, table, x):
        validate(table)
        binary(x)
        self.table = table
        self.state = 0
        self.head = 0
        self.tape = {i for i, bit in enumerate(gamma(len(x)+1)+x) if bit == '1'}
        self.output = []
        self.steps = 0

    @property
    def halted(self):
        return self.state == len(self.table)

    def step(self):
        if self.halted:
            raise RuntimeError('Source machine already halted')
        action = self.table[self.state][int(self.head in self.tape)]
        if action.write:
            self.tape.add(self.head)
        else:
            self.tape.discard(self.head)
        if action.emit is not None:
            self.output.append(str(action.emit))
        self.head += action.move
        self.state = action.target
        self.steps += 1
