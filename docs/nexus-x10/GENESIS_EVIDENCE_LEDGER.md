# GENESIS — exact source/evidence ledger
Source HEAD 6ce3468a6f433837251b6aa1547d59f40ec3b9bd; all 29 pairs read and matched to directory blob SHA. No experiments rerun; raw results historical. E historical execution recorded, U provenance incomplete (rerun required before reliance), N negative/limitation, H unqualified hypothesis. No inference speedup from synthetic experiments. SHA values are Git blob IDs, not independent signatures.

| Source and raw receipt (relative links) | Status | Result recovered | Limitation / adverse evidence |
|---|---|---|---|
| [bypass_experiment.js](bypass_experiment.js) / [bypass_evidence.json](bypass_evidence.json) | E/N | 3 scoped repairs and 15 paired 100-call trials; median 146/1ms repeat, 133/14 at 10 unique, 129/131 all-unique. | Hash-loop toy; coarse fixed baseline-first; 8-entry repair not byte cap; no LLM cache proof. |
| [evolution_experiment.js](evolution_experiment.js) / [evolution_evidence.json](evolution_evidence.json) | E/H | 12 scoped checks; 103/1,98/10,96/95ms by uniqueness; serialized payload cap 8192; exact array parity. | H1 simulated file identity; H2 recurrent toy; H3 abstract memory; H4 key incomplete; alternating order, no cost adaptivity or heap cap. |
| [prometheus_experiment.js](prometheus_experiment.js) / [prometheus_evidence.json](prometheus_evidence.json) | E/H | 9 scoped checks, bounded affine rule 2x+3, 1000 input parity; unknown/missing model route guards. | Parity includes training points, no LLM teacher, no general synthesis; router and graph isolated predicates. |
| [genome_experiment.js](genome_experiment.js) / [genome_evidence.json](genome_evidence.json) | E/N | Depth3 failed; 1555 candidates depth4, 2 counterexamples, 1000 parity; recompute 1 of 2; 98 chars snapshot. | Guard not integrated, in-memory graph not SSD; 2ms coarse, no end-to-end benefit. |
| [foundry.py](foundry.py) / [foundry_evidence.json](foundry_evidence.json) | U/N | Historical 7 checks, 2000 parity; SQLite reopen and uncommitted absent, DB12288B; eval median54.93 vs direct35.10ms. | Transcribed unresolved; child exit not asserted, payload cap not heap; eval optimization loses; no physical SSD. |
| [physics.py](physics.py) / [physics_evidence.json](physics_evidence.json) | U/N | Historical 100000 parity; Python10.487104/native9.532840ms median, compile313.399328ms, SQLite closure and constraint checks. | Transcribed no verified source byte identity; native input conversion excluded; bad remainder hypothetical; unrestricted int64 overflow; ~329 batch amortization incomplete. |
| [fusion.py](fusion.py) / [fusion_evidence.json](fusion_evidence.json) | U/N | Historical 100000 parity; Python14.924005ms, native e2e35.422168ms, native buffer0.266401ms; compile110.486889ms. | Transcribed; corrected buffer median; unequal outputs, kernel-only advantage not pipeline; full input/output and guarded ABI; unsafe overflow variant not executed. |
| [bloodstream_fixture.js](bloodstream_fixture.js) / [bloodstream_evidence.json](bloodstream_evidence.json) | E/H | 3 JS checks: revision, effect identity, stale generation handle. | Neither Blood toolchain used; two separate upstream projects, audit/Windows HOLD. |
| [merkle.py](merkle.py) / [merkle_evidence.json](merkle_evidence.json) | U | 6 scoped assertions, transitive cycle invalidation, reopened DB; 10000 keys median53.333912ms. | Transcribed provenance; manually seeded edges, no equivalence, lookup or integrated amortization. |
| [wormholes.js](wormholes.js) / [wormholes_evidence.json](wormholes_evidence.json) | E/H | 3 checks, 1000 exact BigInt parity; commutation and x+x=2*x. | Narrow grammar; no general rewrite proof; canonical order robustness and malformed inputs pending. |
| [integrated.py](integrated.py) / [integrated.json](integrated.json) | U/N | Hist. SQLite cache, normalized exact trees, child hit exact value, recursive invalidation, fixed 50us/128-char admission; cold 7.017/9.944ms direct/cached, subsequent warm positive; RSS97176KiB. | Git blobs match recorded IDs, but execution provenance outstanding; no global cap or dynamic adaptation, fixed ordering, edge growth and fetchall closure unbounded. |
| [antimatter.js](antimatter.js) / [antimatter_evidence.json](antimatter_evidence.json) | E | 1000 exact integer parity + 3 scoped checks, Infinity and effect counterexamples. | General floating-point/effectful cancellation invalid; no optimizer or speed measurement. |
| [hologram.js](hologram.js) / [hologram_evidence.json](hologram_evidence.json) | E/N | 10000 exact, JSON56307/184 B ~306x, access median3/15ms, noisy raw107414 vs wrapper107433 B. | Fixed known rule, decoder excluded, wrapper expansion retained, no neural compression/heap. |
| [archaeology.js](archaeology.js) / [archaeology_evidence.json](archaeology_evidence.json) | E | Affine search robust first outlier, shift/noise reject, 10000 predictions/reconstructions; JSON63459/61B. | Bounded affine only, decoder excluded, no MDL/recurrence/search generality, no physical savings. |
| [genetics.js](genetics.js) / [genetics_evidence.json](genetics_evidence.json) | E/N | 1472 evaluations, 1000 parity; median direct5/interpreter21ms. | Training overlap in so-called holdout; overfit control not target-fitting; slower interpreter, no native or general proof. |
| [cambrian.js](cambrian.js) / [cambrian_evidence.json](cambrian_evidence.json) | E/N | 600 GCD parity; static modulo 600 loop counts, hindsight300, locked1599, exploring18804, sliding18669, with fee19869, simple guard900. | Modeled loop counts not CPU time; static beats adaptivity; positive input only, zero subtraction may not terminate. |
| [endosymbiosis.js](endosymbiosis.js) / [endosymbiosis_evidence.json](endosymbiosis_evidence.json) | E | 1000 parity slices, 3 checks (predicate, effect order, sparse holes); median separate210/fused188ms ~1.12x; logical intermediate 300000->0. | Dense pure integer only; one fused sample slower; sparse/effect guards illustrative; not measured heap. |
| [photosynthesis.js](photosynthesis.js) / [photosynthesis_evidence.json](photosynthesis_evidence.json) | E/H | Guarded idle60 foreground40 hits60 total100 vs baseline100; naïve total120/waste20. | Supplied confidence/idle, extra oracle work excluded; no scheduler, actual energy or latency benefit. |
| [seasons.js](seasons.js) / [seasons_evidence.json](seasons_evidence.json) | E/N | Scan modeled LRU24657 vs season15142, shift1788 vs1828, stable996 equal. | In-memory JSON, model weights/cost assumptions; real SSD/archive/GC and adaptive policy absent. |
| [seed_bank.js](seed_bank.js) / [seed_bank_evidence.json](seed_bank_evidence.json) | E/N | 100000 same-generator parity JSON1074075/35B (~30688x), median raw63/seed166ms ~2.63x slower. | Recipe generated data, not general compression; no independent oracle / SSD/decoder cost; expansion limits. |
| [fossil.js](fossil.js) / [fossil_evidence.json](fossil_evidence.json) | E | 528384 parity, raw2493108/delta20781B (~120x). | Parsed delta replay vs raw JSON parse asymmetric; no physical SSD or cryptographic lineage; no arbitrary state proof. |
| [multiverse.js](multiverse.js) / [multiverse_evidence.json](multiverse_evidence.json) | E/N | 528384 parity, full2498631/shared82479B (~30.29x); median full19/shared30ms. | Full decode and full materialization slower, no hash/parallel evolution/GC; alias guard illustrative. |
| [selection.js](selection.js) / [selection_evidence.json](selection_evidence.json) | E | Two fixture cases; threshold chooses scan/index; median indexed11/adaptive6ms (~1.83x). | Fixed heuristic includes set rebuild, no learned policy or hardware calibration, entry cap not heap. |
| [immunity.js](immunity.js) / [immunity_evidence.json](immunity_evidence.json) | E/N | First historical fixture killed 2 mutants, corrected 3->2->1->0; 1000 parity reverse BigInt vs forward. | Only one sum family, not full three-phase attacks for every candidate; no independent QA or persisted vaccination. |
| [constitution.js](constitution.js) / [constitution_evidence.json](constitution_evidence.json) | E/H | 101 exhaustive points, 3 rejected attacks, interval bounds and op budget. | Restricted nonnegative affine DSL; malformed missing fields may throw, no general proof or code hash binding/Blood. |
| [information_physics.js](information_physics.js) / [information_physics_evidence.json](information_physics_evidence.json) | E/N | 131072 values parity; structured JSON234004/2473B ~94.62x; decode median raw14/packed47ms; noise raw fallback. | No universal lossless shrinkage, raw decoder path does not enforce same length bound; pseudorandom not incompressible; no SSD. |
| [event_horizon.js](event_horizon.js) / [event_horizon_evidence.json](event_horizon_evidence.json) | E/H | 256 parity, 8320/1048576 nodes total; median full2595/selective22ms ~118x vs full DAG; yes/no/unknown fixtures. | No strong already-sliced baseline; missing digit domain precondition, exhausted full traversal handling and no real neural escalation. |
| [causality.js](causality.js) / [causality_evidence.json](causality_evidence.json) | E/N | Repeat 214/13ms 16.46x, shift201/11 18.27x, unique205/209 loss; calls4000->8/32/4000. | Aggregate parity plus singleton tests not full trace outputs; repeated synthetic hash work not inference; FIFO not cost-adaptive. |
| [execution_atlas.js](execution_atlas.js) / [execution_atlas_evidence.json](execution_atlas_evidence.json) | E/N | Cycle and shift 2000 misses/loads each; local3 both; predictor attempts0, correct0. | No measured prefetch benefit; unbounded history, no actual transfer, latency, output or GPU. |

## Source and receipt custody manifest
All file IDs verified against complete tree listing at the pinned commit. Exact independent executions, physical measurements and separate reviewer still pending.

| File | Git blob SHA | Bytes |
|---|---|---:|
| BLOODSTREAM.md | 176d9e2bb192f343ed84e8962c3523d2f70f0e6f | 1421 |
| CHECKPOINT.md | e9a4eb8926020c53a0a9fa8bddb3af62685cc3f3 | 21521 |
| GENESIS_ATLAS.md | e903018899439197d66bfef650d9dcfcf9ecba7a | 9460 |
| GENESIS_MASTER_ATLAS.md | 14ef73061f15d9e1040b9db674d9796fb5da9cda | 6177 |
| antimatter.js | 501380286e9773cc1c6889e1f1553028dd6e8f03 | 729 |
| antimatter_evidence.json | 9c2efabb521567adfeed1abb13f0da8eb3c323d9 | 430 |
| archaeology.js | 3f988e67f5a0a379806bd4280f7d831bcdc3653d | 1780 |
| archaeology_evidence.json | 823e1a56fcdefea3bdf795317c344b8c7193bc74 | 685 |
| bloodstream_evidence.json | 1769d453124f532996d756aade153707fd0e7bae | 397 |
| bloodstream_fixture.js | 21701d73e457fc4cccc86659d455e631258d1eee | 923 |
| bypass_evidence.json | f5e5d4572d8358c6daa0e6f9acff1fb1234999a2 | 2826 |
| bypass_experiment.js | d8cc89e5c1a3f459fc48b556fe4a4daa32c1cb3c | 1994 |
| cambrian.js | 6868e6a7334a94ddf65da946b5aa0464215f96fd | 1426 |
| cambrian_evidence.json | 0264eb7496f58d473a6c4055a8d5c332e2d5bff1 | 708 |
| causality.js | 168b451b4afbe3c497e1dcf0717176927f7de710 | 1699 |
| causality_evidence.json | 46fc05cf90e2ef6b809d55173685ad30ceb619cb | 2606 |
| constitution.js | 78be2afcc56db3b4aafa5578627e59d2355892f4 | 1358 |
| constitution_evidence.json | 96c798542b73a6ce6d7043d7029d96ebe39ffc98 | 272 |
| endosymbiosis.js | f340ecfeea06669da4dd792a92080ba77606c394 | 1688 |
| endosymbiosis_evidence.json | f8ff39c73802c22f9757590cc740db953db27225 | 1155 |
| event_horizon.js | 8dfafdfbd517af384a7c7a8976eb53f2fff1ce71 | 1505 |
| event_horizon_evidence.json | dba11047117f639e002894b4c3afdc377a9bc420 | 840 |
| evolution_evidence.json | 4f73622b173ee27b6667cd4e1919d611e73b4601 | 4218 |
| evolution_experiment.js | 98ee3794959752e6a7f6fe4d529acc2fa103a230 | 3671 |
| execution_atlas.js | 2e4605c513b73c1e1dbfbe4e99eabf1b1a2f135f | 1278 |
| execution_atlas_evidence.json | b7905f6c3d119ad636f6209c9405bbf086bf13ae | 1155 |
| fossil.js | 085304edbe46237cb89671f6423696384012b31a | 1097 |
| fossil_evidence.json | df9c1206a40b82ced93be7e7542b67f9c8d762a8 | 556 |
| foundry.py | 439b85db0ef338c0c4238706680dae7ce6d2d569 | 3132 |
| foundry_evidence.json | a98d34aa1db6a10de38f99121edb219631024c41 | 1391 |
| fusion.py | cfa9e26fe778e11157f8302f293ff37ef4f5ea31 | 2068 |
| fusion_evidence.json | 772ebec3726688285a33ccf5fe2ca3c169b9f7b3 | 2278 |
| genetics.js | e2825db78fbfd0c3e64faa4d1cb1209652275419 | 1988 |
| genetics_evidence.json | cf6a94b6e2421619a523c86ef5df6f9c88a52401 | 1722 |
| genome_evidence.json | 67ebac67bb95b127919712b99cb1e7560f289366 | 1033 |
| genome_experiment.js | 30869283c59eb836ed35ff441769e23249fe11bc | 2159 |
| hologram.js | 30c1303c3535311c0eaa700dd92f253fa0f1fe11 | 1615 |
| hologram_evidence.json | 48094b0fe873a439ba7ad2ef88c0788469e7b51c | 793 |
| immunity.js | da88a882a0812223dd1548bc8a78940bf77efdb4 | 1318 |
| immunity_evidence.json | d85ce8f8ced919c55200ee39eb182ea4bd0d4811 | 667 |
| information_physics.js | d9be87e2a32cdb3c9a99e0c1e4fe17e2541ba232 | 1539 |
| information_physics_evidence.json | 5695cff2d1ae349adabdec4bdf7e01a44ea59f3a | 1349 |
| integrated.json | 2091460584bab35b40de4d4e821805de666336dc | 235 |
| integrated.py | e9be75fd752c8ceb8a2b062417b89fe7e4500974 | 2984 |
| merkle.py | c8c154a685eb4648015ddb27fdee3b90c4afd6ba | 1715 |
| merkle_evidence.json | a45f95a431631bda5cc126104332f65ce2003946 | 221 |
| multiverse.js | 296d621386fdef823d3fea7bb537484bf06a724c | 1810 |
| multiverse_evidence.json | 204a1432d4a23896783bc7ccd1500a871187c70d | 939 |
| photosynthesis.js | c0d158c37855e35789b81faa00077b7189686232 | 1645 |
| photosynthesis_evidence.json | fe93071ae74ead35c59f4aa742d6647c0733ab1b | 944 |
| physics.py | c5cd40d1a33ecbb232f0bdc62fb869a6d90cf5c4 | 3042 |
| physics_evidence.json | 59bc087f1a078f9601532bb44d090c8e09f5bc8a | 1629 |
| prometheus_evidence.json | bc386a461ecb3584c32c6e1becc9c59e49a63bb1 | 1291 |
| prometheus_experiment.js | a4a5588dc0412b87fa0224eb7c36446e78ae0551 | 2014 |
| seasons.js | 328f8f8e11c2985f78dc4601c95babb867e19829 | 1865 |
| seasons_evidence.json | ed7bdca397726c13a53f977969a8505089268f02 | 1960 |
| seed_bank.js | 6201efd00cd2d167ae2dd25d9e4895b69a6166aa | 1384 |
| seed_bank_evidence.json | b009c0c7a1fa5c996c3e2f20b57b4df0b83d163f | 919 |
| selection.js | 7f6ca46ce3a5a21f9f1df05fab96cd53f70202cc | 1141 |
| selection_evidence.json | a6c05e136127808bea59364695e19b68f4187469 | 758 |
| wormholes.js | 449e9db945baa3ea9aa2cbe7a509a69ec456341a | 1276 |
| wormholes_evidence.json | 24ed5c2ac62d660669a9ab8c66aa9f3aa1189701 | 404 |

## Explicit unresolved obligations
- U: reproduce Foundry, Physics, Fusion, Merkle, Integrated on exact source with stdout, source hashes and environment, retain negative outcomes; no replay of other unchanged fixtures unless claim depends on them. All three full adversarial repair cycles per promoted mechanism remain required.
- E is historical, not independent: frozen comparable optimized baselines, per-output oracle, exact domains, malformed/corruption/ownership/lifecycle/byte-budget tests, actual Linux/Windows provenance and independent review still needed.
- H1 real OS write exclusion; H2 actual transformer KV; H3 real GPU/static placement; H4 complete result identity incl effects/privacy. Blood pinned external source and Windows toolchain, ABI/ownership, BIR/SIMD/mmap/refinement unqualified. ANN local Windows real inference/quality/TTFT/VRAM/RAM and release NOT_RUN.
- Original component map is selective: broader AHCL/CCC and actual C3/ELRAM combined authority unresolved; no cross-branch changes, no automatic promotion. Graphify code scope fresh via source->HEAD comparison, not semantic proof. The user authorized conceptual convergence only.

## G17 — Bounded exact PROMETHEUS/Genetics economic probe (2026-12-30)
**PASS_SCOPED_EXACT_INTEGER_PROJECTION / ECONOMIC_NO_CHANGE / ORIGINAL_UNCHANGED.** 844/844 cumulative final hosted checks (826 retained + 18/18 new Windows diagnostic methods). [Windows 52717123222](https://github.com/AcoBenny/BCE-Studio/actions/runs/52717123222), source `6f81846c4fa9f8549aa3adf5874f22dafe896059`. Exact original G15R CPU-only `envelope` and COG004 `margins` pinned by Git blob and SHA-256; bounded six-integer authored domain, no actual model/host authority. Deterministic three-locus typed DSL 100 distinct candidates, 1,410 candidate training evaluations; 98 removed by recorded counterexamples, 2 sampled/proved normal forms, 0 unproved survivors. Full original dictionary parity for direct and interpreter on 204 training + 1,664 disjoint structural held-out cases (1,868 cases, separately counted); algebraic proof limited to the exact bounded CPU projection, not extrapolated from samples. Selected candidate `29a504746d9302e4818654e3d8639b55782e6d90c560fe84be2e182109cad7ee`, source/domain/revision/implementation receipt and fail-closed rollback, no arbitrary code or generated binary. Search/proof 7.5332 ms; measured setup+cleanup 63.3572 ms. 24 matched AB/BA timing pairs over 384 held-out cases x4 per arm, 36,864 candidate calls. Raw median original/interpreter 3.8264/4.0370 µs, stronger direct/interpreter 2.0927/4.0767 µs; guarded original/interpreter 11.8794/10.8432 µs (mixed paired results), guarded direct/interpreter 6.3999/7.4222 µs. No comparison passed all-pair positive saving; no demonstrated break-even, interpreter rejected, original and direct-GGUF release G16.9R unchanged. Separate Python heap tracer peak 1,452/1,144/1,200 B original/direct/interpreter, no measured process I/O during timing batches; process working set and cumulative peak not isolated per arm or physical SSD proof. [Graphify 52717239862](https://github.com/AcoBenny/BCE-Studio/actions/runs/52717239862) 4 FRESH checks G01/G02, 57/60 changed-file symbol matches, 3 documented nested-class association gaps, zero parse errors, graph publication `9a251c92f9d1590f3828fe5b0cb2870b444ceeca`. Freshness is not full micro coverage; no code churn to force symbol matches. No independent review, actual model/inference/named harness, physical qualification or Stable. Public standard Free First expected USD0 incremental, no paid jobs, billing inaccessible. G05 disabled, G07 restricted, G08–G10/G13/G16.10R NO_CHANGE, warm HOLD, Linux PARK. Windows Actions only intermediate testing, owner laptop excluded until Stable. Principal scoped closed 16/22 (72.7%), reached 18/22 (81.8%), G01/G15 physical HOLD, four unstarted. G18 optional compile/fuse only with a separately established eligible pure-batch win, not this rejected candidate; PARK if absent, no new binary/rebuild. G19 separate authorization, G20 only admitted equivalent arms, G21 physical/independent gate retained. Direct GGUF harness remains priority 1; converter priority 2. See GENESIS-G17-BOUNDED-GENETICS.md and G17 receipts.

## G18 — Exact compile/fusion eligibility (2026-12-30)
**PARK_NO_ELIGIBLE_PURE_BATCH_WIN / ORIGINAL_NO_CHANGE / G19_PREPARED_NOT_RUN.** Anchor `3092c02f8452a3989e6ac83658ab590d12da4fa1`. Retain 844/844 final hosted methods, 0 new runtime methods, 0 new benchmark/Actions runs, no redundant replay. Source-confirmed audit of the existing ledger, G03–G17 receipts, actual AR02D custody and b13667 boundary plus exact historical Fusion/Physics/Foundry/Endosymbiosis/selection evidence. G17 two proved normal forms are not economic wins (raw direct 2.0927 µs vs interpreter 4.0767 µs, no paired break-even). G08 390/390 exact and native batch 179.0739 ms at 12 goals vs Reference grouped 148.2653 ms, fails strongest comparator; existing Rust PE x64 2,872,832 B blob ac2037b223ee6c35f4eba689ef4b380cf0c9b445 remains unchanged, verified manifest SHA256 af0bb3dceecf854b8abff99b116b60426599608e66f52e4cddb3b8db0bc7cca4, not general callable buffer ABI. Historical write-group win is stateful and already retained. Fusion kernel-only 0.266401 ms vs Python 14.924005 ms, guarded native full 35.422168 ms and compile 110.486889 ms; Physics modest partial timing excludes input conversion, unresolved provenance/width; Foundry eval loses. Endosymbiosis historical dense JS separate/fused 210/188 ms, already direct loop, logical intermediates not measured heap, no incremental native Windows ABI or strong baseline win. G09/G10 negative, G05 disabled/G07 restricted, G13 original NO_CHANGE, G14.2 actual exact stateful Prefix/KV win remains scoped and not pure compile/fuse, G16.10R preflight PARK. No eligible new pure batch with full measured benefit and exact supported existing Windows ABI; no compilation, new code, binary, runtime test, external source access or product change. G19 resume contract prepared from internal BLOODSTREAM.md and 3 JS fixtures only; two separate unpinned projects, no licensed pinned source/toolchain or actual Blood compiler evidence in reviewed custody. Full non-truncated anchor tree 2,593 entries, only three Blood-named files (docs and JS fixture/evidence), not proof about arbitrary opaque archives. G19 external access/toolchain/build requires separate owner authorization, otherwise PARK/NOT_RUN. Graphify Mandatory Sync by unchanged custody: prior [G17 graph run 52717239862](https://github.com/AcoBenny/BCE-Studio/actions/runs/52717239862) success 4 FRESH checks; 808/808 admitted G01 blobs match current tree, G01/G02 graph digest cross-bound, no indexed source/policy delta since graph publication `9a251c92f9d1590f3828fe5b0cb2870b444ceeca`; G17 micro 57/60, three documented nested-class gaps, zero parse errors. Docs-only no redundant extraction; no new hosted compute or cost. Principal scoped closed 17/22 (77.3%), reached 19/22 (86.4%), two physical HOLD, three unstarted (G19 preparation not execution). Priority 1 Windows direct GGUF harness, priority 2 converter. Cold default, warm economic HOLD, Linux PARK, owner laptop excluded until Stable. Original BCE/Rust, release G16.9R unchanged; no download, rebuild, merge, actual trained inference/named harness or physical Stable. See GENESIS-G18-COMPILE-FUSION-ELIGIBILITY.md, G18 receipts and GENESIS-G19-RESUME-CONTRACT.md.
