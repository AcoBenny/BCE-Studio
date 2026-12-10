# BCE-007 — Cognitive Navigation & Reader

Research spike, isolated from JARVIS and BCE-006. No external runtime dependencies for the HTML demo. No trained encoder or model.

## Run
Open `BCE-007_Cognitive_Navigation_Lab.html` in a browser with JavaScript enabled. Try `curent tensiune rezistenta`, inspect the matching cell, execute DIV with 12 and 6, follow the synaptic links or step through the actual traversal trace. Reset to the 8×8 root grid; select and open subdivisions.

## Reproduction
With Node.js, run `node test.js`. `results.json` preserves the observed benchmark (Node v22.16.0). Timings are machine-dependent. The benchmark uses 16,384 synthetic leaves, 112 tags, 360 exact conjunction queries in six families; tree and inverted-index results are checked against flat scan. The index build includes both structures. The 19-cell demonstration is a separate curated example, not the benchmark corpus.

## Observed results
- 360/360 result sets equal across search strategies.
- Median batch times: flat 253.32 ms; tree 140.07 ms; inverted 64.83 ms.
- Precise query family: mean 81 visited tree nodes and one verified leaf, vs 16,384 flat candidates and 256 inverted candidates.
- Broad query family: all 21,825 tree nodes visited; tree is not universally advantageous.
- Demo: 13 examined nodes, one verified leaf, 18 pruned leaves; 12 / 6 = 2. Division by zero blocked.
- Chromium automation: desktop/mobile viewport checks, search/no-match, execution, zero guard, synapses, trace, root and recursive zoom, width; no page errors. Sandbox policy blocked file:// navigation, so HTML was loaded into the browser with set_content for testing. Physical Android and ordinary local file launch remain unverified.

## Boundaries
Exact masks summarize descendant tags with bitwise OR. A region can contain every queried tag across different leaves, so leaf verification is mandatory. Synaptic traversal is bounded with deduplication; links are curated, not inferred proofs. Semantic embeddings/HDC, automatic indexing, dynamic mutations and persistent learned memory are not implemented. The UI shows actual RCN events, not native BCE-006 SPARK runtime integration. RAM was not measured. The adaptive routing policy is proposed, not implemented. No claim of superiority over real-world semantic search, general intelligence or hardware efficiency.
