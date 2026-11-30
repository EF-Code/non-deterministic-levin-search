"""Deterministic encoded-pair control with a separately written transition evaluator.
Uses the same parser, code length, verifier, and scheduler as branch execution.
This is a wrapper representation, not an optimizing native-code compiler.
"""
from vm import EqualityVerifier, binary, gamma

class CompiledPair:
    def __init__(self,program,choices,x,verifier_factory=EqualityVerifier):
        binary(x); binary(choices)
        self.operations=tuple((op.opcode,op.target) for op in program)
        self.constants=tuple(int(bit) for bit in choices)
        self.x=x
        self.tape={i for i,v in enumerate(gamma(len(x)+1)+x) if v=='1'}
        self.pc=self.head=self.choice_cursor=0
        self.output=[]; self.phase='program'; self.status='running'
        self.program_steps=self.verifier_steps=0
        self.factory=verifier_factory; self.verifier=None
    def step(self):
        if self.status!='running': raise RuntimeError('Terminal machine cannot step')
        if self.phase=='verifier':
            self.verifier_steps+=1
            self.status=self.verifier.step()
            if self.status not in ('running','accept','reject'): raise ValueError('Invalid verifier status')
            return self.status
        self.program_steps+=1
        if self.pc<0 or self.pc>=len(self.operations):
            self.status='reject'; return self.status
        opcode,arg=self.operations[self.pc]
        next_pc=self.pc+1
        match opcode:
            case 0: self.head-=1
            case 1: self.head+=1
            case 2: self.tape.discard(self.head)
            case 3: self.tape.add(self.head)
            case 4:
                if self.head not in self.tape: next_pc=arg
            case 5:
                if self.choice_cursor>=len(self.constants): self.status='reject'
                else:
                    value=self.constants[self.choice_cursor]; self.choice_cursor+=1
                    if value==0: self.tape.discard(self.head)
                    else: self.tape.add(self.head)
            case 6: next_pc=arg
            case 7: self.output.append('0')
            case 8: self.output.append('1')
            case 9:
                self.phase='verifier'; self.verifier=self.factory(self.x,''.join(self.output))
            case _: raise ValueError('Malformed decoded instruction')
        self.pc=next_pc
        return self.status
    def snapshot(self):
        return (self.pc,self.head,self.choice_cursor,tuple(sorted(self.tape)),''.join(self.output),
                self.phase,self.status,self.program_steps,self.verifier_steps)
