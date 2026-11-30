"""Binary tape VM and prefix-free grammar specified in docs/interpreter-spec.md.
VM transitions are logical operations, not constant-time Python/Turing steps.
"""
from dataclasses import dataclass

LEFT, RIGHT, WRITE0, WRITE1, JZ, CHOOSE, JUMP, EMIT0, EMIT1, HALT = range(10)

class DecodeError(ValueError):
    pass


def binary(bits):
    if not isinstance(bits,str) or set(bits)-{'0','1'}:
        raise DecodeError('Expected a binary string')


def gamma(n):
    if type(n) is not int or n<1:
        raise ValueError('Gamma encodes positive integers')
    digits=bin(n)[2:]
    return '0'*(len(digits)-1)+digits


def read_gamma(bits,pos):
    start=pos
    while pos<len(bits) and bits[pos]=='0': pos+=1
    zeros=pos-start
    end=pos+zeros+1
    if pos==len(bits) or end>len(bits): raise DecodeError('Truncated gamma integer')
    return int(bits[pos:end],2),end

@dataclass(frozen=True)
class Instruction:
    opcode: int
    target: int | None = None


def encode_program(program):
    if not program: raise ValueError('Empty program')
    chunks=[gamma(len(program)+1)]
    for op in program:
        if type(op.opcode) is not int or not 0<=op.opcode<10:
            raise ValueError('Invalid opcode')
        chunks.append(f'{op.opcode:04b}')
        if op.opcode in (JZ,JUMP):
            if type(op.target) is not int or not 0<=op.target<len(program):
                raise ValueError('Invalid jump target')
            chunks.append(gamma(op.target+1))
        elif op.target is not None: raise ValueError('Unexpected operand')
    return ''.join(chunks)


def read_program(bits,pos=0):
    m,pos=read_gamma(bits,pos); m-=1
    # Reject enormous counts before iterating: every instruction needs four bits.
    if m<1 or m>(len(bits)-pos)//4: raise DecodeError('Invalid instruction count')
    program=[]
    for _ in range(m):
        if pos+4>len(bits): raise DecodeError('Truncated opcode')
        opcode=int(bits[pos:pos+4],2); pos+=4
        if opcode>=10: raise DecodeError('Invalid opcode')
        target=None
        if opcode in (JZ,JUMP):
            target,pos=read_gamma(bits,pos); target-=1
            if target>=m: raise DecodeError('Invalid jump target')
        program.append(Instruction(opcode,target))
    return tuple(program),pos


def decode_program(bits):
    binary(bits)
    program,end=read_program(bits)
    if end!=len(bits): raise DecodeError('Trailing program bits')
    return program


def encode_candidate(program,choices):
    binary(choices)
    return encode_program(program)+gamma(len(choices)+1)+choices


def decode_candidate(bits):
    binary(bits)
    program,pos=read_program(bits)
    n,pos=read_gamma(bits,pos); b=n-1
    if len(bits)-pos!=b: raise DecodeError('Incomplete tape or trailing candidate bits')
    return program,bits[pos:]


class EqualityVerifier:
    """V(x,y): x == y. One charged length check, then one per compared bit.
    Terminal status is returned on the completing transition.
    """
    def __init__(self,x,y):
        self.x=x; self.y=y; self.cursor=-1
    def step(self):
        if self.cursor<0:
            self.cursor=0
            if len(self.x)!=len(self.y): return 'reject'
            if not self.x: return 'accept'
            return 'running'
        i=self.cursor; self.cursor+=1
        if self.x[i]!=self.y[i]: return 'reject'
        return 'accept' if self.cursor==len(self.x) else 'running'


class Machine:
    """Explicit branch-tape execution. HALT starts, but never bypasses, verification."""
    def __init__(self,program,choices,x,verifier_factory=EqualityVerifier):
        binary(x); binary(choices)
        self.program=program; self.choices=choices; self.x=x
        self.tape={i:1 for i,v in enumerate(gamma(len(x)+1)+x) if v=='1'}
        self.pc=0; self.head=0; self.choice_cursor=0; self.output=[]
        self.status='running'; self.phase='program'; self.verifier=None
        self.verifier_factory=verifier_factory
        self.program_steps=0; self.verifier_steps=0
    def step(self):
        if self.status!='running': raise RuntimeError('Terminal machine cannot step')
        if self.phase=='verifier':
            self.verifier_steps+=1
            self.status=self.verifier.step()
            if self.status not in ('running','accept','reject'): raise ValueError('Invalid verifier status')
            return self.status
        self.program_steps+=1
        if not 0<=self.pc<len(self.program):
            self.status='reject'; return self.status
        op=self.program[self.pc]; self.pc+=1
        if op.opcode==LEFT: self.head-=1
        elif op.opcode==RIGHT: self.head+=1
        elif op.opcode in (WRITE0,WRITE1,CHOOSE):
            if op.opcode==CHOOSE:
                if self.choice_cursor==len(self.choices):
                    self.status='reject'; return self.status
                bit=int(self.choices[self.choice_cursor]); self.choice_cursor+=1
            else: bit=int(op.opcode==WRITE1)
            if bit: self.tape[self.head]=1
            else: self.tape.pop(self.head,None)
        elif op.opcode==JZ:
            if self.head not in self.tape: self.pc=op.target
        elif op.opcode==JUMP: self.pc=op.target
        elif op.opcode in (EMIT0,EMIT1): self.output.append(str(int(op.opcode==EMIT1)))
        elif op.opcode==HALT:
            self.phase='verifier'
            self.verifier=self.verifier_factory(self.x,''.join(self.output))
        else: raise ValueError('Malformed decoded instruction')
        return self.status
    def snapshot(self):
        return (self.pc,self.head,self.choice_cursor,tuple(sorted(self.tape)),''.join(self.output),
                self.phase,self.status,self.program_steps,self.verifier_steps)
