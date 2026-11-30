# Workspace-cap controls

Relation: equality on tiny inputs. The cap counts visited tape span plus output bits; it is not a process-memory limit.
4,760 differential cases; 27,684 permitted transitions matched; 544 transitions blocked; 1,700 initial configurations excluded. Zero mismatches.
44 bounded search runs agree in backend pairs. All eight uncapped runs preserve the archived logical counters and outcomes.

| Input | Workspace cap | Outcome | Executed transitions | Peak workspace | Candidate aborts |
|---|---:|---|---:|---:|---:|
| empty | none | accepted | 23 | 2 | 0 |
| empty | 0 | budget_exhausted | 0 | 0 | 0 |
| empty | 1 | accepted | 11 | 1 | 8 |
| empty | 5 | accepted | 23 | 2 | 0 |
| 0 | none | accepted | 872 | 6 | 0 |
| 0 | 0 | budget_exhausted | 0 | 0 | 0 |
| 0 | 3 | budget_exhausted | 0 | 0 | 0 |
| 0 | 4 | budget_exhausted | 668 | 4 | 181 |
| 0 | 5 | accepted | 851 | 5 | 15 |
| 0 | 9 | accepted | 872 | 6 | 0 |
| 1 | none | accepted | 896 | 6 | 0 |
| 1 | 0 | budget_exhausted | 0 | 0 | 0 |
| 1 | 3 | budget_exhausted | 0 | 0 | 0 |
| 1 | 4 | budget_exhausted | 668 | 4 | 181 |
| 1 | 5 | accepted | 869 | 5 | 18 |
| 1 | 9 | accepted | 896 | 6 | 0 |
| 01 | none | budget_exhausted | 992 | 7 | 0 |
| 01 | 0 | budget_exhausted | 0 | 0 | 0 |
| 01 | 4 | budget_exhausted | 0 | 0 | 0 |
| 01 | 5 | budget_exhausted | 668 | 5 | 181 |
| 01 | 7 | budget_exhausted | 992 | 7 | 0 |
| 01 | 11 | budget_exhausted | 992 | 7 | 0 |

The isolated output-loop probe uses EMIT0; JUMP 0 on input 1. At a quota of 65,536 transitions its uncapped workspace reaches 32,772 units. Cap 8 stops it before a ninth executed transition, at exactly 8 workspace units.
These 34 allocation probes exercise one candidate, not end-to-end universal search. Guard costs are separate from executed transitions. Fewer executed transitions after pruning do not establish a host-time speedup.
Stored wall times are single observations without memory profiling. No SAT benchmark, independent review, or novelty claim is made.
