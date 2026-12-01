"""Bounded computation-tree controls for known Levin/slenderness priorities.

Node visits are the theorem's metric, not Python time. Child generation,
decoding, state copies, and heap operations are separate costs. Only the VM's
EqualityVerifier is supported. No state merging, pruning, or memory cap is used.
"""
from copy import deepcopy
from dataclasses import dataclass
import heapq
from itertools import count

from vm import CHOOSE, DecodeError, Machine, binary, decode_program, encode_program


@dataclass
class Node:
    program_code: str
    depth: int
    inverse_mass: int
    slender_cost: int
    machine: Machine | None

    def priority(self, ordering):
        if ordering == 'levin':
            return 1 + self.depth * self.inverse_mass
        return self.slender_cost


def search(x, max_visits=10000, ordering='slender', program=None):
    """Search a program-bit trie, or one supplied program's computation tree.

    A supplied program is a conditional, mass-one root; its code length is NOT
    charged in this mode. In trie mode every program bit splits mass in half.
    A VM CHOOSE splits mass in half; other VM steps preserve it. Failed parsing
    keeps extending the prefix (including dead syntax), which is inefficient
    but never discards a valid program. Stop on popping a verified goal.
    """
    binary(x)
    if type(max_visits) is not int or max_visits < 0:
        raise ValueError('max_visits must be a nonnegative integer')
    if ordering not in ('levin', 'slender'):
        raise ValueError('Unknown ordering')
    stats = dict(visits=0, generated_nodes=1, program_bit_edges=0,
                 parse_calls=0, initializations=0, vm_transitions=0,
                 state_copies=0, peak_frontier_nodes=1, frontier_nodes=1)
    if program is None:
        root = Node('', 0, 1, 1, None)
        mode = 'program_trie'
    else:
        code = encode_program(program)  # validate and canonicalize
        root = Node(code, 0, 1, 1, Machine(decode_program(code), '', x))
        stats['parse_calls'] = 1
        stats['initializations'] = 1
        mode = 'fixed_program'
    sequence = count()
    queue = [(root.priority(ordering), next(sequence), root)]

    def push(parent, code, machine, inverse_mass):
        child = Node(code, parent.depth + 1, inverse_mass,
                     parent.slender_cost + inverse_mass, machine)
        heapq.heappush(queue, (child.priority(ordering), next(sequence), child))
        stats['generated_nodes'] += 1

    def result(status, node=None):
        stats['frontier_nodes'] = len(queue)
        output = dict(status=status, mode=mode, ordering=ordering, stats=stats)
        if node is not None:
            machine = node.machine
            output.update(program_code=node.program_code, choices=machine.choices,
                          witness=''.join(machine.output), depth=node.depth,
                          inverse_mass=node.inverse_mass,
                          goal_priority=node.priority(ordering),
                          levin_bound=node.priority('levin'),
                          slender_bound=node.slender_cost,
                          witness_transitions=machine.program_steps + machine.verifier_steps)
        return output

    while queue and stats['visits'] < max_visits:
        _, _, node = heapq.heappop(queue)
        stats['visits'] += 1
        machine = node.machine
        if machine is None:
            for bit in '01':
                code = node.program_code + bit
                stats['program_bit_edges'] += 1
                stats['parse_calls'] += 1
                try:
                    decoded = decode_program(code)
                except DecodeError:
                    child_machine = None
                else:
                    child_machine = Machine(decoded, '', x)
                    stats['initializations'] += 1
                push(node, code, child_machine, 2 * node.inverse_mass)
        elif machine.status == 'accept':
            return result('accepted', node)
        elif machine.status == 'running':
            branching = (machine.phase == 'program'
                         and 0 <= machine.pc < len(machine.program)
                         and machine.program[machine.pc].opcode == CHOOSE)
            for bit in ('0', '1') if branching else ('',):
                child_machine = deepcopy(machine)
                stats['state_copies'] += 1
                child_machine.choices += bit
                child_machine.step()
                stats['vm_transitions'] += 1
                push(node, node.program_code, child_machine,
                     node.inverse_mass * (2 if branching else 1))
        stats['peak_frontier_nodes'] = max(stats['peak_frontier_nodes'], len(queue))
    # Even a completely exhausted fixed-program tree is not relation-wide UNSAT.
    return result('tree_exhausted' if not queue else 'budget_exhausted')
