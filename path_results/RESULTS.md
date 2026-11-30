# Fixed-path bytecode compilation controls

1,310 bounded cases; 16,091 corresponding boundaries; zero mismatches.
16,091 source transitions and 21,684 target transitions. Source traces are capped at 40; running outcomes do not certify divergence.
Targets contain no CHOOSE instruction and receive an empty choice tape. Successful paths satisfy the 2t-1 transition bound and preserve logical tape-span-plus-output workspace.

| Echo bits | Supplied choice bits | Source program bits | Target program bits | Source transitions | Target transitions |
|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 57 | 395 | 4 | 5 |
| 1 | 3 | 57 | 855 | 11 | 16 |
| 2 | 5 | 57 | 1341 | 18 | 28 |
| 4 | 9 | 57 | 2403 | 32 | 51 |
| 8 | 17 | 57 | 4675 | 60 | 97 |
| 16 | 33 | 57 | 9575 | 116 | 189 |
| 32 | 65 | 57 | 20145 | 228 | 373 |

Echo uses a constant branching program with a flag/data choice protocol. Input equals its expected output, so this is a semantic control, not a hard search benchmark.
Code growth is a property of this simple compiler, not a lower bound on all compilers. Code generation, parsing, and host work are outside the simulated runtime count.
Program specialization is established prior art. No independent proof review or novelty claim is made.
