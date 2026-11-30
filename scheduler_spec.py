"""Executable finite-pool reference for the staged schedule in docs/research-note.md.
A Stepper.step() performs ONE charged transition and returns running/reject/accept.
This models verifier completion as a charged event and has no pilot cutoff ambiguity.
It is not yet a program enumerator or universal VM.
"""
from dataclasses import dataclass
from typing import Callable, Protocol

class Stepper(Protocol):
    def step(self) -> str: ...

@dataclass(frozen=True)
class Candidate:
    code: str
    start: Callable[[], Stepper]

@dataclass(frozen=True)
class Result:
    status: str
    code: str | None
    stage: int
    transitions: int
    allocations: tuple[int,...]


def staged_search(candidates: list[Candidate], max_stage: int) -> Result:
    """Restart each candidate each stage; budget exhaustion is inconclusive.
    Callers must include verification in step(), accepting only checked witnesses.
    allocations reports full stage allocations, even when success stops early.
    """
    if type(max_stage) is not int or max_stage < 0:
        raise ValueError('max_stage must be a nonnegative integer')
    codes=[c.code for c in candidates]
    if any(not code or set(code)-{'0','1'} for code in codes) or len(set(codes))!=len(codes):
        raise ValueError('Candidate codes must be unique nonempty binary strings')
    lexical=sorted(codes)
    if any(b.startswith(a) for a,b in zip(lexical,lexical[1:])):
        raise ValueError('Candidate codes must be prefix-free')
    ordered=sorted(candidates,key=lambda c:(len(c.code),c.code))
    total=0; allocations=[]
    for s in range(max_stage+1):
        active=[c for c in ordered if len(c.code)<=s]
        allocation=sum(1 << (s-len(c.code)) for c in active)
        allocations.append(allocation)
        for candidate in active:
            machine=candidate.start()
            for _ in range(1 << (s-len(candidate.code))):
                status=machine.step(); total+=1
                if status=='accept':
                    return Result('accepted',candidate.code,s,total,tuple(allocations))
                if status=='reject': break
                if status!='running': raise ValueError('Invalid stepper status')
    return Result('budget_exhausted',None,max_stage,total,tuple(allocations))
