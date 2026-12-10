# BCE-007 | Continuity after BCE-005
Date: 2026-12-10. Private research only; no production integration.
## Saved research
- BCE-005 base: ec66d07c656f7c12a714d840c116fdef93de5473. Original RSM and BCE-005 Python and JSON retained.
- [BCE-006 report](BCE-006/README.md): fractal executable memory, learned macros, held-out search, equal-bit HDC comparison, bounded events, invalidation, active probing.
- [BCE-007 report](BCE-007/README.md): exact hierarchical signature search, inverted index baseline, synthetic benchmark, reader and trace.
- [Standalone working reader](BCE-007/BCE-007_Cognitive_Navigation_Lab.html): original HTML, including embedded engine and demo, with no external dependencies. Save locally and open in a JS-capable browser.
## Genesis design decisions (proposal, not implemented product)
- BCE is an independent bounded cognitive engine, not a replacement for LLMs yet. Use a reference implementation before Rust; CPU-first; optional local interface. Preserve separate immutable experiments.
- RSM sparse recursive 8x8 roots, four-way children: spatial storage/addressing, not semantic equivalence.
- Native directed typed computational graph: actual dependencies, execution links, relation types, weights/thresholds when applicable, invalidation and nonlocal connections. Graphify/Memory Galaxy are optional observers; do not make a second authoritative graph or use invented activity.
- SCC types DATA, CONCEPT, RULE, MACRO, GUARD, REGION. Recursively composed typed operations, versioned identities and guards. SPARK events are bounded, isolated, deduplicated.
- RCN exact clue (complete descendant tag-mask OR) for sound pruning, approximate semantic clue (HDC/embedding) for ordering only. Vertical hierarchy, horizontal graph traversal and combined paths. Verify leaves, handle ambiguity/backtracking, unknown results and changes to clues. Adaptive route by measured benefit; direct/inverted lookup remains a serious baseline.
- CRI reader: hardware view (bits/address/hex), structural view (operation, properties, children, links), cognitive view (human-readable labels and provenance). Real trace, no simulated reasoning. Rule execution only after typed guards; unknown opcode or stale dependency is rejected.
- Generative clues: connect multiple verified partial rules to synthesize an operation if no matching answer exists; proposed, not implemented. Verify preconditions and results, abstain on inadequate evidence; update index and dependencies only after validation.
## Next: BCE Genesis v0.1
Consolidate reference core, persistent sparse cell store, SPARK, dependency invalidation, RCN/CRI, typed DSL for object/property/relation tasks, bounded synthesis and verified macro learning. Demonstrate Learn/Remember/Generalize across restart and held-out examples. Compare native direct solvers, indexed rules and synthesis baselines with equal budgets; record total RAM, latency, failures and exactness. Add learned semantic clues, dynamic index maintenance, and Rust only after reference behavior is frozen. No JARVIS integration, promotion or costs without separate permission.
## Archive transfer status
The two original ZIPs are still available as conversation artifacts. Their SHA-256 values were computed in the local container and ZIP CRC checks passed:
- BCE-006_Research_Packet.zip: eb08f3e7251f1f6cfec37cc80d704fdba953bf0d8cd76ec270d9336ff1bf410b
- BCE-007_Research_Packet.zip: 2c7b965d6625dc619814deef094780ca6c6667cfea9c928bbb9706c263d4fef1
Original ZIP byte upload not completed via the available GitHub connector. BCE-006 standalone Python source and raw JSON/recheck, and BCE-007 separated JS files/test/raw JSON, are not yet all in GitHub; keep the two original ZIPs. The standalone HTML and both reports were verified byte-identical by Git blob SHA. Do not claim full archive reproduction from GitHub alone. No experiments rerun in this archival operation.
