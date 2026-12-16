# FCR-004 | Public structural generalization, 2026-12-16

Parent 64eee7904912e55052a2f9d3aeb90aa5d65f4cd0. Development only. NOT_BLIND / INDEPENDENT_HOLD / NO_ADMISSION. FCR-001, FCR-002 and MBC gates unchanged. MCC009 suspended. No LLM inference, model acquisition, CI, spend, release or Stable work.

## Product and reproduction

Python 3.12 stdlib on Linux. Keep BCE-FCR003 alongside this directory. From here run the following. The batch writes exclusively to a fresh working directory and refuses to overwrite a freeze. Do not retry failed qualification or use public data as hidden cases.

    python3 -B verify.py
    python3 -B -m unittest -v test_fcr004.py
    (cd ../BCE-FCR003 && python3 -B -m unittest -v test_fcr003.py)
    here=$PWD
    out=$(mktemp -d)
    (cd "$out" && python3 -B "$here/batch.py" && python3 -B "$here/verify.py" .)

lift.py reads canonical graph JSON on stdin and expected canonical SHA256 as argv[1]. It returns source binding, normalized FCR003 proof digest, semantic revision, rejected hypotheses, complete program hex and selected tag. codec.py accepts program hex and its trusted raw SHA256 and emits one output index per word in length then lexicographic order. Use only after binding the source, typed interface and program to a trusted receipt. A caller-supplied digest alone cannot establish provenance. Alphabet and output order are external. codec.play enforces indexed words length 0..5. This compact format is experimental and separate from WIR. It expands to a table in RAM.

## Scope and evidence

DRP/ARA/ARD used the pinned FCR-001/002 hypotheses, compiler, archive and comparison arms. No external discovery needed. Product-first goal was exact executable recovery across graph changes, with a counterexample to any unjustified universal compression or speed claim. One fixed public campaign, no label-driven repair, source replacement, tuning or real trial replay. Author preflight included checking the public lift choices and reference code before freeze. No private cases.

- Continuity verified all five parts, archive SHA256 and 63 members. Rechecked 16,380 stored replay outputs against public oracle, counted 256 successful stored causal rows, reran 21/21 tests. Initial archive comparison failed because the new checker used tuples against JSON arrays. Corrected only the word representation before the campaign. Prior negatives including FCR003 import failure, oversized structural WIR and incomplete B retained.
- 3 semantic families × A/B × original/conjugate × 2 topologies = 24 constructed sources, only six distinct functions. PRE adds a nonnegative pair shear ReLU before the indicator layer, followed by its inverse folded into the gate weights. POST uses signed differences, positive/negative ReLU rails and cumulative projection. Both reduce algebraically to SINT-1 on the declared domain. Static W uses zero observation queries. No evidence for arbitrary graphs, unseen learned networks or hidden-rule discovery. CYCLE is a public new family.
- AHCL coarse hypotheses use output-aligned states, cyclic orbits and GF(2) factorization with finite counterexamples and exact fallback. A 3-bit raw table (T), four factoradic permutation ranks (P), orbit plus offsets (C) and orbit plus special affine action (F) compete on exact serialized size including a one-byte tag. Ties keep earlier candidates. All candidates decode exactly. The structural encodings are themselves classical algorithms. No superiority over an equally specialized classical implementation is established.
- Public salt and packet commitment, source-only subprocesses, all 24 reports frozen together before scoring, separate replay subprocesses containing only codec code and arguments. No OS sandbox, private custodian, independent reviewer, trusted external timestamp, private commitments or enforced aggregate caps. Public freeze cannot authorize G1. The FCR002 protocol and draft remain authoritative. verify.py cross-checks the frozen programs with different rank and affine arithmetic, sharing the reference and fixture code. Same author, no independent QA.
- HARD RED TEAM 13/13 additional tests include every permutation rank, false-but-rehashed program, malformed padding, out-of-domain word, stale cache, interface mutation, wrong source/oracle, invalid graph, metadata leakage, public opening corruption, post-freeze edits, near-cycle witness and nonpermutation fallback. This is a scoped regression suite. It does not complete all prospective blind controls.
- 64/64 programs, 87,360/87,360 clean child word results including 81,920 length 4/5. Selected subset 32,760/32,760. Each checked at all 32 transitions, eight output correspondences and complete eight-state reachability. Pair disagreements (transitions, long words) LUT (25,1105), STRUCT (30,1168), CYCLE (23,1165). No denominator pruning. The 768/768 additional synthetic rows compare clean, live knockout (zero invalid vector), rescue, dead placebo, inactive knockout and next-state-index donor against the oracle. Six downstream and two gate computations per row, not full network queries. Inactive knockout is a weak control. No independent randomized intervention suite. Receipt stores per-source commitments to recomputable controls and truth, not raw process traces.
- B uses 85 prefix-closed observations per source from the checked direct interface. It scores 31,912/32,760 with 848 abstentions, 29,872/30,720 long. Only LUT A misses, repeated across four representations. Exact in five of six functions. Behavioral parity alone cannot demonstrate extraction. Direct table and P are exact on the same words. W and B access differ by design. No matched full acquisition cost claim.

## Storage, reuse and limits

| Per executable | LUT | STRUCT | CYCLE |
|---|---:|---:|---:|
| T | 14 B | 14 B | 14 B |
| P | 10 B | 10 B | 10 B |
| Selected | 10 B | 5 B | 5 B |

CCC-style reuse is exact semantic deduplication scoped to a revision of interface, start and all edges. Six inserts and 18 verified hits across topologies and symmetries. Each source still pays extraction and proof costs. No cross-task complementary composition or authoritative BCE Store integration. ELRAM experiment reads one selected payload back per case and shares prefixes (1,364 edges instead of 6,372 per exhaustive traversal). The identical direct classical traversal gets the same benefit. Temporary store, no durable cache qualification. 160 B becomes 40 B after deduplication vs 60 B for equally deduplicated P or 84 B for T. Six payload files allocated 24,576 B excluding directory metadata. Inputs 55,686 B, frozen reports 16,565 B and receipt 12,172 B plus code, interface and evidence. No physical compression or memory win established.

Single-run medians per 1,365 words in microseconds, no statistical speed claim. Direct unchecked loop 186.5, guarded decode plus replay T 652.4, P 643.4, F 641.5, C 641.9 (F/C on applicable subsets). Prefix direct 45.8 vs store read/decode 70.5. B acquisition through direct array plus replay 578.6. Guarding, I/O and startup differ. Child timings include startup. Batch wall 2.110 s including extraction 0.937 s, parent/child CPU 0.451/1.719 s, separate RSS maxima 16,680 KiB each. Excludes tests, external verification, documentation, Git and final receipt write. Aggregate peaks, native Windows, energy, full economics, physical ELRAM, independent blind seal and learned source competence remain HOLD. No real cells admitted. Next gate requires independent custody and review, private precommitment, enforced isolation and caps, explicit authorization. No automatic progression.
