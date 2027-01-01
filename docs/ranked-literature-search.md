# How to retrace the ranked NLUS literature review

[Findings and comparisons](ranked-prior-art.md) · [NLUS revision reviewed](https://github.com/EF-Code/non-deterministic-levin-search/tree/32de910aa359a6e9dcbd96678889710a6a0a8cf7)

This targeted search was conducted on 1 January 2027. The inclusion test was whether a source could supply a prior theorem, expose a mismatch in the resource model or provide a measurable control for program search with costly returns. The review prioritized December 2026 publications and followed citations back to earlier work. Publication dates do not establish discovery priority.

## arXiv

The 23 completed searches below returned 382 first-page entries and 373 distinct identifiers after deduplication. Counts describe retrieval. The review used title filtering and then inspected relevant parts of selected papers. It did not review 373 full papers. The links search all fields in descending announcement order, up to 50 results each. Live results change. Later queries were rate-limited and are excluded from the counts. Empty searches provide no evidence of absence.

| Query | Entries retrieved |
| --- | ---: |
| [Levin tree search](https://arxiv.org/search/?query=Levin+tree+search&searchtype=all&order=-announced_date_first&size=50) | 6 |
| [universal search Levin](https://arxiv.org/search/?query=universal+search+Levin&searchtype=all&order=-announced_date_first&size=50) | 7 |
| ["universal search"](https://arxiv.org/search/?query=%22universal+search%22&searchtype=all&order=-announced_date_first&size=50) | 19 |
| ["tree traversal" "memory"](https://arxiv.org/search/?query=%22tree+traversal%22+%22memory%22&searchtype=all&order=-announced_date_first&size=50) | 37 |
| ["limited discrepancy search"](https://arxiv.org/search/?query=%22limited+discrepancy+search%22&searchtype=all&order=-announced_date_first&size=50) | 12 |
| ["contract scheduling"](https://arxiv.org/search/?query=%22contract+scheduling%22&searchtype=all&order=-announced_date_first&size=50) | 10 |
| ["restart strategies" algorithms](https://arxiv.org/search/?query=%22restart+strategies%22+algorithms&searchtype=all&order=-announced_date_first&size=50) | 50 |
| ["optimal restart" schedule](https://arxiv.org/search/?query=%22optimal+restart%22+schedule&searchtype=all&order=-announced_date_first&size=50) | 2 |
| ["tree exploration" advice](https://arxiv.org/search/?query=%22tree+exploration%22+advice&searchtype=all&order=-announced_date_first&size=50) | 0 |
| ["checkpointing" "tree"](https://arxiv.org/search/?query=%22checkpointing%22+%22tree%22&searchtype=all&order=-announced_date_first&size=50) | 50 |
| ["bounded nondeterminism"](https://arxiv.org/search/?query=%22bounded+nondeterminism%22&searchtype=all&order=-announced_date_first&size=50) | 7 |
| ["pebbling" "checkpointing"](https://arxiv.org/search/?query=%22pebbling%22+%22checkpointing%22&searchtype=all&order=-announced_date_first&size=50) | 1 |
| ["Levin complexity"](https://arxiv.org/search/?query=%22Levin+complexity%22&searchtype=all&order=-announced_date_first&size=50) | 3 |
| ["nondeterministic Kolmogorov"](https://arxiv.org/search/?query=%22nondeterministic+Kolmogorov%22&searchtype=all&order=-announced_date_first&size=50) | 0 |
| ["test-time compute" "search"](https://arxiv.org/search/?query=%22test-time+compute%22+%22search%22&searchtype=all&order=-announced_date_first&size=50) | 50 |
| ["time space" "tree evaluation"](https://arxiv.org/search/?query=%22time+space%22+%22tree+evaluation%22&searchtype=all&order=-announced_date_first&size=50) | 0 |
| ["prefix caching" "reasoning"](https://arxiv.org/search/?query=%22prefix+caching%22+%22reasoning%22&searchtype=all&order=-announced_date_first&size=50) | 39 |
| ["universal restart"](https://arxiv.org/search/?query=%22universal+restart%22&searchtype=all&order=-announced_date_first&size=50) | 3 |
| ["algorithm portfolios" schedule](https://arxiv.org/search/?query=%22algorithm+portfolios%22+schedule&searchtype=all&order=-announced_date_first&size=50) | 1 |
| ["search with predictions"](https://arxiv.org/search/?query=%22search+with+predictions%22&searchtype=all&order=-announced_date_first&size=50) | 50 |
| ["Levin" "rerooting"](https://arxiv.org/search/?query=%22Levin%22+%22rerooting%22&searchtype=all&order=-announced_date_first&size=50) | 3 |
| ["program enumeration" "Levin"](https://arxiv.org/search/?query=%22program+enumeration%22+%22Levin%22&searchtype=all&order=-announced_date_first&size=50) | 0 |
| ["tree search" "backtracking"](https://arxiv.org/search/?query=%22tree+search%22+%22backtracking%22&searchtype=all&order=-announced_date_first&size=50) | 32 |

## alphaXiv

The keyword route did not return results. The review instead followed related-paper links on public abstracts. These are examples of the paths used. The linked arXiv PDFs supply the evidence for paper claims.

| Starting page | Candidate surfaced | Reason to inspect |
| --- | --- | --- |
| [BONUS](https://www.alphaxiv.org/abs/2612.37003) | [Policy-guided thought search](https://arxiv.org/abs/2601.03606v1) | Check the pruned-tree assumption. |
| [Randomized contracts](https://www.alphaxiv.org/abs/2612.43210) | [Non-clairvoyant scheduling with predictions](https://arxiv.org/abs/2610.32503v2) | Separate a prediction of job order from an interruption forecast. |
| [Where to Recompute](https://www.alphaxiv.org/abs/2612.30824) | [Compute allocation by difficulty](https://arxiv.org/abs/2408.03314v1) | Compare reopening a prefix with allocating more work to a whole instance. |
| [SpliceServe](https://www.alphaxiv.org/abs/2612.45125) | [Premix](https://arxiv.org/abs/2612.17776v1) | Identify complete restore points. |
| [Premix](https://www.alphaxiv.org/abs/2612.17776) | [TOPAS](https://arxiv.org/abs/2608.25523v2) | Examine how a workflow trades prefix retention against capacity. |
| [Formalising Computability and Complexity Theory](https://www.alphaxiv.org/abs/2612.18470) | [Lean Meets Theoretical Computer Science](https://arxiv.org/abs/2508.15878v2) | Distinguish a formal challenge statement from an operational cost proof. |

## Citation tracing and primary sources

- The [OpenAlex restart search](https://api.openalex.org/works?search=universal%20restart%20schedule%20Las%20Vegas&per-page=8) led to Schubr. Following the references to [Kirkpatrick](https://doi.org/10.1007/978-3-642-04128-0_46) and the [works citing that chapter](https://api.openalex.org/works?filter=cites:W4249302711&per-page=100) also surfaced Acharya. Both Zenodo PDFs were available. Kirkpatrick's publisher preview covers only the opening two pages. Checking the original full chapter remains the largest source gap.
- The [December search on checkpoint replay](https://api.openalex.org/works?filter=from_publication_date:2026-12-01,to_publication_date:2026-12-31&search=checkpoint%20replay%20search&per-page=10) led to Zong. The [Levin search query](https://api.openalex.org/works?search=universal%20search%20Levin%20tree%20search%20optimality&per-page=15) led to Li's survey. The review excluded the NLUS preprint itself as external corroboration.
- The [OpenAI catalogue](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/CONTENTS.md) was screened by titles and descriptions. Selected PDFs were inspected in families 110, 124, 129, 137, 229, 376 and 391. The formalization scope pages were checked for families 110, 137, 229 and 376. A family-level Lean link can refer to a different paper or to only one direction of a result.
- The review also checked the [OpenAI research index](https://openai.com/research/index/), [Google DeepMind publications](https://deepmind.google/research/publications/), [Anthropic research](https://www.anthropic.com/research) and [Microsoft Research publications](https://www.microsoft.com/en-us/research/publications/). The findings cite the paper, report or lab account directly. Affiliations in coauthored papers identify contributors. They do not imply a lab endorsement of NLUS.

## How to challenge the conclusion

For a possible predecessor, record its exact admission test, access to failed and interrupted runs, allowed restore operations, knowledge of the unmarked tree and cost unit. Attempt the two four-fork examples in [the review](ranked-prior-art.md). Then test whether the result gives an exact finite upper bound and a matching last-mark lower bound in the same model. A change in the definition of cost can preserve a logarithm while changing the theorem.
