"""Specialize a finite choice tape into CHOOSE-free VM instructions.

This is bytecode generation for the existing VM, not machine-code compilation.
It trades control-state duplication for at most two target steps per successful
source program step. It makes no optimal-description-length claim.
"""
from vm import Instruction as I, CHOOSE, WRITE0, WRITE1, JZ, JUMP, binary, encode_program


def compile_path(program, choices):
    """Return a CHOOSE-free program. Entry(pc,k)=2*(k*m+pc).

    k counts consumed source choices. A final WRITE0/fallthrough block rejects.
    That block may erase the current cell on a rejecting run; accepted runs
    preserve tape/head/output at corresponding source-step boundaries.
    """
    encode_program(program)  # validate opcodes, operands, and nonempty source
    binary(choices)
    m = len(program)
    b = len(choices)
    reject = 2*m*(b+1)

    def entry(pc, k):
        return reject if pc == m else 2*(k*m+pc)

    target = []
    for k in range(b+1):
        for pc, op in enumerate(program):
            next_entry = entry(pc+1, k)
            if op.opcode == CHOOSE:
                if k == b:
                    first = I(JUMP, reject)
                else:
                    first = I(WRITE1 if choices[k] == '1' else WRITE0)
                    next_entry = entry(pc+1, k+1)
            elif op.opcode in (JZ, JUMP):
                first = I(op.opcode, entry(op.target, k))
            else:
                first = op
            target.extend((first, I(JUMP, next_entry)))
    target.append(I(WRITE0))
    return tuple(target)


def path_description_bound(m, b):
    """Encoded bit bound for m source instructions and b supplied choice bits."""
    if type(m) is not int or m < 1 or type(b) is not int or b < 0:
        raise ValueError('Expected positive instruction count and nonnegative choice count')
    size = 2*m*(b+1)+1
    return (2*((size+1).bit_length()-1)+1 + 4*size
            + (size-1)*(2*(size.bit_length()-1)+1))
