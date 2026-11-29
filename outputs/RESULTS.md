# Pilot results

120 instances, 600 runs; 375 correctness checks passed.

Budget: 200,000 counted work units per run. Counts include state visits and literal probes.
Budget exhaustion is not UNSAT. Timing is one observation per run, not a statistical timing study.

| Family | Method | Completed / total | Median work, completed only |
|---|---|---:|---:|
| easy_tautologies | padded_replay | 30 / 30 | 247.0 |
| easy_tautologies | prefix_skip_replay | 30 / 30 | 247.0 |
| easy_tautologies | shared_dfs | 30 / 30 | 247.0 |
| easy_tautologies | shared_reverse | 30 / 30 | 247.0 |
| easy_tautologies | finite_nlus_portfolio | 30 / 30 | 370.0 |
| planted_3sat | padded_replay | 17 / 30 | 22456 |
| planted_3sat | prefix_skip_replay | 24 / 30 | 8337.0 |
| planted_3sat | shared_dfs | 30 / 30 | 2739.5 |
| planted_3sat | shared_reverse | 30 / 30 | 4917.0 |
| planted_3sat | finite_nlus_portfolio | 30 / 30 | 3888.5 |
| root_contradiction | padded_replay | 30 / 30 | 4096.0 |
| root_contradiction | prefix_skip_replay | 30 / 30 | 1.0 |
| root_contradiction | shared_dfs | 30 / 30 | 1.0 |
| root_contradiction | shared_reverse | 30 / 30 | 1.0 |
| root_contradiction | finite_nlus_portfolio | 30 / 30 | 1.0 |
| unique_units | padded_replay | 20 / 30 | 14106.0 |
| unique_units | prefix_skip_replay | 30 / 30 | 734.5 |
| unique_units | shared_dfs | 30 / 30 | 214.5 |
| unique_units | shared_reverse | 30 / 30 | 214.5 |
| unique_units | finite_nlus_portfolio | 30 / 30 | 321.5 |

Medians conditioned on completion must not be used as an overall speed ranking.
See raw runs for paired instance comparisons, censoring, witnesses, and wall times.
