# Bounded VM control study

Relation: exact binary-string equality. Inputs and output lengths are tiny. This is a correctness/control harness, not a hard search benchmark.
Both backends use the same grammar, code lengths, verifier, and scheduler; their program transition evaluators are separately written.

Checked 32,767 raw strings through length 14: 142 program codes and 170 candidate codes.
Compared 510 paired traces (cap 20 transitions each), totaling 3202 paired transitions, with zero mismatches.

| Input | Outcome | Stage | Raw code attempts | VM/verifier transitions | Winning choice bits |
|---|---|---:|---:|---:|---:|
| empty | accepted | 9 | 1352 | 23 | 0 |
| 0 | accepted | 14 | 38627 | 872 | 0 |
| 1 | accepted | 14 | 38659 | 896 | 0 |
| 01 | budget_exhausted | 14 | 65519 | 992 | n/a |

All eight searches used max_stage=14, max_raw_codes=200000, and max_transitions=100000. Paired searches matched every deterministic statistic and acceptance point. The input 01 has a witness; budget exhaustion is not UNSAT.
Accepted examples used zero choice bits; branch instructions are exercised in the trace and semantic checks. No branch-dependent speedup is demonstrated.
Each run records a single instrumented wall time and peak tracemalloc Python allocation count. These are descriptive and not a performance comparison. parse_input_bits counts supplied code lengths, not exact parser operations; nonzero-cell and output-bit peaks are logical occupancy metrics, not total memory.
The full grammar has not received a Turing-universality proof. No independent expert review or general runtime equivalence proof is claimed.
