# Static checkpoint controls

Reproduce with `python checkpoint_validation.py`. These are exact costs in a declared abstract model, not measured speedups.

104 problems; 1290 checkpoint-set event checks; 3690 budget comparisons; 27260 submodularity inequalities. Zero mismatches.

| Control | Root replay | Build every candidate + cheapest restoration | Static optimum | Selected checkpoints |
|---|---:|---:|---:|---|
| single_request | 14 | 18 | 14 | [] |
| repeated_request | 140 | 54 | 54 | [1] |
| expensive_restore | 50 | 154 | 50 | [] |
| nearest_is_wrong | 150 | 178 | 64 | [1] |

All figures include the specified checkpoint-build, payload-copy, edge-work, and identifier charges. Offline planning cost is excluded. Fixed storage reserves are declared synthetic model inputs, not measured program footprints.

The nearest-is-wrong example restores the shallower state at cost 5 per request including routing, versus 103 for the deepest checkpoint. The exact planner may leave memory unused.

See [model, proof, restrictions, and prior-work comparison](../docs/checkpoints.md).
