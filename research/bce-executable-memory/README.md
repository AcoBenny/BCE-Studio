# BCE Research | Binary Cognitive Engine
**Checkpoint:** BCE-005 / 2026-12-10  
**Status:** isolated research prototype; not a trained model, not production JARVIS, no integration or release approval.

## Research question
Can a compact, recursively addressed, event-driven memory represent both knowledge and executable transformations, with approximate associations proposing operations and exact checks validating them, rather than verbalizing every intermediate reasoning step?

Origin: the owner's 8x8 grid, recursive four-way subdivision, QR-like representation, elementary synaptic rules and propagating SPARK events. The goal is hardware-friendly cognitive computation, not a claim that biological neurons are binary or that tokenization is the main cost of LLMs.

## Research history (DRP 01–05)
| Stage | Concept | Evidence boundary |
|---|---|---|
| BCE-01 | Low-bit arithmetic, binary dot product via XOR/popcount, ternary weights, latent reasoning; Rust as possible runtime | Earlier chat reports 3000 dot-product tests; original script not archived here. Low-bit/ternary representation is not lossless conversion of arbitrary LLMs. |
| BCE-02 | Biological inspiration: sparse activation, synaptic plasticity, inhibition, neural replay, working memory | Literature-driven analogy, not a faithful brain simulation. |
| BCE-03 | Spatial/structural thought, bitboards, state prediction, visual graphs | Earlier chat reports 10000 8x8 reachability cases and ~3.05x vs Python set BFS; original script not archived here. No evidence of universal exponential cognitive speedup. |
| BCE-04 / RSM-001 | Quadtree-style addresses, cross-region links, indexed SPARK propagation, 4-bit LUTs | Original runnable pilot preserved; exact monotone Boolean closure, not learned semantics. |
| BCE-05 | HDC/VSA bundling, recursive partitioning, executable LUTs, primitive consolidation, guarded adaptive preference | Original experiment and raw JSON preserved and locally reproduced for non-timing fields. |

## Architecture candidate
```mermaid
flowchart TD
 P[Perception / structured input] --> R[Recursive Synaptic Matrix]
 R <--> A[Associative HDC memory]
 R <--> X[Executable rules / LUTs]
 R <--> G[Explicit dependency graph]
 A --> S[SPARK event scheduler]
 X --> S
 S --> V[Exact verification]
 V -->|valid| C[Consolidation and preference]
 V -->|invalid or unresolved| H[Hold or revise]
 C --> R
 V --> O[Expression / output]
```

- Recursive addressing: root 6 bits, each quadrant adds 2 bits; up to 29 subdivisions in a u64 if depth stored separately. At depth d the virtual leaf count is 64 * 4^d; allocate sparse structures only. Hex is notation, not a speedup itself.
- SCC: concept reference, typed operation, local state, connections. Spatial address does not imply semantic similarity. Nonlocal graph links allowed.
- SPARK: indexed event routing, session separation, bounded deliveries; future state changes need versioning, invalidation and deterministic conflict handling.
- Cognitive superposition: bind via XOR, bundle by majority, retrieve via Hamming distance. Approximate candidates must not become facts without suitable independent evidence. Sharding limits interference but uses more memory and requires a routing index.
- Executable memory: store verified finite operations as data (LUTs or typed programs), compose and consolidate reusable primitives. General program synthesis and learning are not implemented.
- Proposed cognitive instruction set: native bit ops; logic; spatial transforms; relational operators; inference/prediction; plan/verify/correct. Higher levels are design goals, not available instructions.
- Rust is a candidate for efficient packed storage, SIMD and predictable execution, not a guarantee of higher performance.

## Reproduce
Python 3.10+ standard library only. From this folder:
```sh
python experiments/rsm_pilot.py
python experiments/bce5_experiment.py > bce5_recheck.json
sha256sum -c SHA256SUMS.txt
```
Original historical measurements: [bce5_results.json](experiments/bce5_results.json). Local timing varies. Do not overwrite historical results when rerunning.

## Results and limitations
RSM: 1000 address round trips, 500 randomized monotone rule networks, 3 explicit cases. Original chat reports 141120 scan checks vs 63 event deliveries, ~232x sparse / 8.1x dense against repeated full scans. Fresh local recheck: sparse 24.032 vs 0.103 ms; dense 25.507 vs 3.872 ms; index construction 6.294 ms. These are Python toy workloads; not a comparison against Rete or a modern incremental rule engine, nor an isolated test of quadtree benefit.

BCE-005: 1768 adder cases against native integer addition, 64 two-input LUT checks, 100 bundle checks, four integrated routes and six guards. Five primitive gates per bit consolidated into two 3-input LUTs (0x96 sum, 0xE8 carry): 60% fewer firings. Original timing improvements 1.52–2.00x compared with primitive Python circuits, while native addition is far faster. The 3-input tables require exhaustive examples and are not learned semantic rules. LUT storage grows exponentially with input arity.

HDC: 3150 queries, 1851 correct top-1, 1299 wrong. An externally supplied exact role-to-ID table provides the oracle/fallback; zero false acceptance under that oracle does not establish real-world semantic reliability. With 255 associations, 1024-bit vectors and 960 queries/configuration, 1/4/16/64 regions gave 118/587/958/960 correct; raw bundle memory 128/512/2048/8192 bytes. Region selection was known numeric indexing, not learned semantic routing. Memory excludes dictionary, links, index and runtime overhead; unequal total bit budgets confound conclusions about partitioning. Compare at equal total bytes.

Recheck performed 2026-12-10: both original scripts executed successfully in isolated Linux sandbox; all BCE-005 non-timing fields matched the original JSON after excluding platform/version metadata. No native Rust, GPU, physical, independent evaluator or LLM benchmark. Historical BCE-01/03 results are reported, not independently reproduced here.

## Related research
Prior literature leads with canonical links (archival references from previous research; not newly reviewed during this checkpoint):
- [BitNet](https://github.com/microsoft/BitNet), [Candle](https://github.com/huggingface/candle), [Byte Latent Transformer](https://arxiv.org/abs/2412.09871), [Coconut](https://github.com/facebookresearch/coconut): low-bit execution, byte/latent reasoning.
- [Language is primarily a tool for communication rather than thought](https://www.nature.com/articles/s41586-024-07522-w), [Organizing conceptual knowledge in humans with a gridlike code](https://pmc.ncbi.nlm.nih.gov/articles/PMC5248972/), [Reasoning with programs in replay](https://pmc.ncbi.nlm.nih.gov/articles/PMC12632884/): cognitive inspiration, not proof of BCE.
- [V-JEPA 2](https://github.com/facebookresearch/vjepa2), [DreamerV3](https://github.com/danijar/dreamerv3), [ARGA](https://arxiv.org/abs/2210.09880), [egg](https://github.com/egraphs-good/egg): latent prediction, graph program search and equivalence.
- [Growing Neural Cellular Automata](https://distill.pub/2020/growing-ca/), [In-memory hyperdimensional computing](https://research.ibm.com/publications/in-memory-hyperdimensional-computing), [DreamCoder](https://arxiv.org/abs/2006.08381), [Differential Dataflow](https://github.com/TimelyDataflow/differential-dataflow): local state, distributed memory, abstraction and incremental computation.
Other leads from the discussion: Morton coding, FPGA LUTs, Loihi 2, HiAER-Spike, CLIPS/Rete, HashLife, truth maintenance, HDC/VSA. Verify exact sources, versions and licenses before adoption. No dependency adoption in this archive.

## Continuation
See [CHECKPOINT.md](CHECKPOINT.md). Keep research separate from production and preserve negative evidence.
