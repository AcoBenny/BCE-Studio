# BCE-UCA-MCC-001 | Micro-Clue Convergence

2026-12-15 | FIXTURE_COMPLETE / SELECTIVE_CONVERGENCE_PROMISING / NO_NATIVE_SPEEDUP / ARCHIVED_LLM_MICRO_FACTOR_NEGATIVE / ADOPTION_NOT_DECIDED. Parent 4a9efdfe931a941ed4a13c70f6b031e25d4b3f65. AEGIS AGD GUIDED, DRP/ARA/ARD, Development First and focused author HARD RED TEAM. No independent reviewer, compiler-runtime enforcement, neural inference, model training/download, CI, spend, BCE core modifications or Stable promotion. Existing UCA-003A-R1 admission remains zero.

## Decision and comparative research
A cell need not output a complete answer. A typed cell may emit a hard predicate (only if proven), a bounded soft compatibility increment, an abstention or an explicit conflict. MCC is not claimed to invent local probabilistic inference. Related foundations inspected via public abstracts/search results: [Mackworth, constraint consistency](https://doi.org/10.1016/0004-3702(77)90007-8), [Kschischang et al., factor graphs/sum-product](https://doi.org/10.1109/18.910572), [Hinton et al., soft-target distillation](https://arxiv.org/abs/1503.02531), [Koh et al., concept bottlenecks](https://arxiv.org/abs/2007.04612). Compare hard filtering, independent weighted accumulation, provenance-grouped accumulation and bounded exact-score pruning. No reproduction of general message passing or concept-bottleneck training. Distinct conceptual contribution to investigate: compile verified microrecognizers and typed compatibility operators into existing BCE cells with revision/provenance custody, sparse activation and cost-gated consolidation. Do not equate confidence with proof or multiply correlated evidence as independent.

## Local controlled experiment
Python 3.13.5 Linux x86_64 standard library. Known synthetic 256-candidate codebook with four base-4 features and four redundant modular sums, eight noisy recognition channels. All candidate signatures are available to all structured methods (not learned from the LLM). Fit 2048 noisy observations on128 IDs, smoothed per-channel reliability; six sets of512 fresh draws each, seed31051. Final unseen-ID scenario uses disjoint128 candidate IDs from calibration, but known codebook; not unseen world knowledge. Exact full-pattern table (1424 entries from fit) is deliberately weaker than UCA's program grammar; not a rerun of current converter on this synthetic domain. The hard arm is unary intersection, not general arc consistency. Naive sums all observations; grouped deduplicates group ID and refuses conflicting same-group observations. MCC uses the grouped score and margin1, strongest weight first, candidate upper bound = partial score + sum remaining positive weights, prunes only if upper bound plus margin is below current leader; stops only when winner exceeds every possible competitor by margin. All observations already available, so no claimed acquisition-cost savings. Work = candidate-cell evaluations; table hash lookup unit not comparable. Timing under tracemalloc includes overhead, not optimized native latency. No calibrated probabilities or generic causal independence established.

Each entry below is correct/covered out of512 (difference = wrong accepted; 512-covered = abstentions).
| Scenario | Whole pattern table | Hard filter | Naive weighted | Grouped weighted | MCC |
|---|---:|---:|---:|---:|---:|
| Clean |507/507|512/512|512/512|512/512|512/512|
| Noise |226/230|172/172|416/460|416/460|416/460|
| Repeated false clue |0/0|0/1|0/383|258/354|258/354|
| Conflicting same group |0/0|0/0|380/407|0/0|0/0|
| Missing clues |0/0|0/0|0/0|0/0|0/0|
| Unseen calibration IDs |0/2|146/146|396/436|396/436|396/436|

MCC exactly matches grouped decisions including abstention on3072/3072 fixtures. Noise: 416/512 correct,460 covered,44 incorrect; conditional accuracy90.43%. Duplicate corruption:96 wrong even after grouping; naive383 wrong. Hard filter lower coverage but zero wrong in clean/noise/unseen, one wrong under duplicate corruption. Conflict refusal prevents wrong acceptance at the cost of all useful answers in that scenario. Missing clues insufficient. Do not claim universal superiority. Coherent false clues can still produce a confident false answer. Distinct groups can be correlated; grouped scoring only handles exact known provenance duplicates.

| Scenario | Grouped work | MCC work | Grouped time ms | MCC time ms | Grouped traced peak B | MCC traced peak B |
|---|---:|---:|---:|---:|---:|---:|
| Clean |1048576|631808|1001.9|1263.4|28368|30064|
| Noise |1048576|648461|977.9|1298.7|27920|30176|
| Duplicate |1048576|652633|928.7|1348.1|27920|30176|
| Missing |393216|319488|435.4|666.8|26680|26688|
| Unseen |1048576|648804|988.5|1307.7|27976|30176|
Conflict grouped/MCC both zero evaluations. Noise work -38.16%, but Python wall +32.8% and traced allocation +8.1%. No runtime or RAM win. Full synthetic + archive run external wall17.12s max RSS100360KiB; internal peak100232KiB. Includes host, complete codebook, generated fixtures, and observation archive, not BCE active RSS. Illustrative canonical JSON lookup 100437B (string tuple keys), known codebook4609B, reliability152B (different representation/coverage; excludes engine and evidence). No general compression or memory savings claim.

## Actual archived Pythia observations (posthoc, not new independent holdout)
Reused exact R1 archive SHA256 2ea1c201da3369b8fdecb58019e9fb04ec5da8c052c5ee9b69513c2f0f1c0ad0, ZIP CRC checked. All312 actual candidate-score observations, no new model call. Create four partitions of candidate label space (numeric base4 digits/hash; factual spelling/length/hash). Marginalize normalized restricted likelihood scores by bin, combine local bin masses via sum-log, compare direct restricted argmax. These are arbitrary output partitions, NOT extracted semantic circuits, NOT independent evidence. Existing test had already been seen historically; exploratory only.
On 108 heldout rows: direct28 correct, factor approximation26 correct, exact teacher-argmax agreement92/108. Factual rows36: direct28 correct, factor26; correct city within direct and factor top3 on33/36; 120/144 group-top matches, but these correlated clue counts do not imply correct final answer. Four numerical tasks72 test rows: neither direct nor factor top1 correct. No R1 admission changes; no unconstrained LLM capability.
Second offline replay: only acquisition rows (36 factual observations for12 countries) produce average restricted distributions quantized to255, then 4x4 micro-bin masses. No oracle or heldout used to construct artifacts. Same 36 heldout factual rows, 24 covered seen subjects,12 unseen abstain. No new model execution; reference replay still uses known country input and supplied label dictionary, not raw language recognition.

| Representation | JSON bytes | Semantic correct / covered | Restricted teacher agreement / covered | Query evaluations | Traced peak B | Time ms |
|---|---:|---:|---:|---:|---:|---:|
| Direct table |229|20/24|21/24|24|368|0.064|
| Full score |828|20/24|21/24|432|576|0.380|
| Micro factors |1852|20/24|19/24|1728|2264|9.591|

MCC factors lose fidelity and increase size here (8.09x table). No selection or conversion promotion. Table is a materially stronger simple alternative for this domain. Full process peak98316KiB includes Python/archive and is not standalone active memory. No fair full LLM workload comparison.

## HARD RED TEAM
4098 executed author assertions on1024 additional randomized cases, seed31151: margin equivalence1024, order invariance1024, duplicate invariance1024, same-group conflict refusal1024, empty refusal1, coherent-false-observation limit1 (deliberately confirms failure possibility). Margins 0,.1,1,3,100 and flat/extreme calibrated weights. This is not a formal floating-point proof or independent test. No native SSD/revision/budget tests; test code assumes trusted typed observations and bounded 256-candidate set. Future must reject untrusted IDs/values, missing scope, stale cells and unbounded activation; ensure integer/fixed-point safe interval arithmetic or verified upper bounds. No false proof emitted.

## Reuse contract for next development stage (proposal)
- Existing BCE-011-A HDC and BCE-009 candidate ranking are not factual proof; retain that separation. SPARK schedules only relevant recognizers; SCC/typed executable cell emits bounded result and source revision; RSM/Store preserves stable identity, dependencies and revocation. No second authoritative DB. Existing BCE-011-B/C/D memory and proof machinery remains unchanged. MCC should be a ranking/selection adapter before verified exact proof/query, not an authority-producing solver. Historical 16,384-slot capacity and Store/Index materialization remain constraints.
- Record cell ID, recognizer grammar, semantic input/output type, scope, source/model revision, provenance/dependency group, observed calibration, bounded score, acquisition/eval cost, proof witness or no-proof status. Hard constraint only when verified; soft evidence never silently upgrades to fact. Duplicate source families grouped; additional correlations require calibration/conditional model. Soft winner with insufficient margin/unknown/out-of-domain/conflict -> UNKNOWN/HOLD. Stop only with admissible remaining bound, not arbitrary certainty.
- AHCL coarse domain recognition -> micro discrimination -> counterexample-driven refinement; enable additional detail only if expected value exceeds full cost, reuse learned rules without forced macros (MB5 negative). ELRAM persistent postings/cells on SSD with bounded active working set and no always-resident copy; evaluate indexed/bitset direct alternative first, include SSD reads, calibration/index/metadata costs. Current Python holds entire codebook and scores in RAM, so this is not achieved.
- Next MCC-002: prospective semantic microrecognizers from actual model (domain/relation/entity/attribute and paired contrast controls), model-appropriate prompts, concept leakage and intervention checks, frozen heldout distinct combinations and templates; compare direct verified UCA, exact constraints and calibrated grouped evidence on same inputs, no assumption of independence. Stronger teacher gate remains open; use UCA-004 candidate only after verified identity and separate execution authorization. Need extract executable local recognizers, not merely encode LLM output labels or memorize teacher responses. Measure per-cell acquisition and execution, fidelity and semantic correctness, coverage/abstention, full payload, active native RAM and end-to-end time. Consider sparse postings/bitsets before integrating; no automatic adoption. Existing negative Pythia results retained.

## Reproduction and evidence
python experiment.py /path/to/BCE-UCA-003A-R1-evidence.zip > receipt.json
python distill.py /path/to/BCE-UCA-003A-R1-evidence.zip > distill-receipt.json
python red_team.py > red-team-receipt.json
Full measured receipts delivered in MCC evidence ZIP; timing varies. Exact local source SHA256: experiment.py c0addbc18890924212cbf63a23a8b41fe75c87928c399922ce97806d22d99284; distill.py d1c2ebb98bd5fd5d5a910f65d7fc1b1bf58b231bd459457eaa9a8bb33b8dff01; red_team.py 002aaec2a99ec309e31082a471c1e059232c918cff3f036b06a4873882c663aa. Receipt SHA256 ae0ce27b3934aaeee1ad310d2892d012a501e351d1070e9838e24eb89986fc0b; distill-receipt 314636324c088c08868ed147c74abb17e98c6ab525550b838ba5d3fe74609add; red-team-receipt a5d76393f981426132f1f0633c50920ff1a5c8243adc5135c4e4329af5edf0a5. No costs, CI, or product changes.
