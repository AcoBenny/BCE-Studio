# BCE agent workflow — Graphify G01

Scope: development/bce-llm-converter only, subject to owner instructions.

1. **Graph First:** read docs/graphify/receipt.json and INDEX.md; find target symbols with the local G01 query, or use the compact index and read exact GitHub source files if CLI is unavailable. Use source file + line and fully qualified node ID, not an ambiguous label. Check freshness against the selected committed source blob inventory before relying on the graph. Repo docs and CHECKPOINT.md remain the authority for qualifications and roadmap; Graphify is a navigation aid, not proof.
2. **Impact First:** before editing a shared function, use G01 impact on its exact node ID, inspect reverse callers/imports, and verify extracted/inferred edges against actual source. Dynamic dispatch, cross-language routes, unsupported inputs, missing edges and source-less external nodes require direct inspection. Select focused new tests only; no replay of previous evidence.
3. **Freshness Guard:** run G01 check; a changed selected source blob, added/removed source, changed policy, dirty admitted file or invalid graph receipt means STALE. Refresh after each relevant committed change; see the mandatory completion gate below. If unavailable, inspect actual source directly, hold batch completion and use the authorized free fallback. Do not equate an index with runtime qualification.

Only local pinned code-only extraction and no-label clustering. No hosted Graphify, API backend, semantics over docs/media, automatic git hooks or external publication (only the dedicated free Graphify workflow is authorized). Preserve the existing owner rules, Product First, Anti-Loop and PARK–SKIP–CONTINUE. No automatic merge/build/Stable. No automatic source-code execution. See tools/graphify/README.md.

## G02 micro index (supplements G01)
Before edits, run `python tools/graphify/g02.py check`, consult
`docs/graphify/g02/MICRO_INDEX.md`, and use `g02.py file <path>` and
`g02.py impact <path>` for micro facts and current cross-file candidates.
After a relevant committed change, run `g02.py refresh` instead of a separate
G01 refresh; it checks G01 first, reuses validated unchanged micro facts,
recomputes global links and independently compares Python AST definitions.
Do not treat candidate edges or unmatched definitions as runtime evidence.
If G02 is unavailable or stale, read exact source and apply the mandatory sync gate below.

## Graphify Mandatory Sync — owner mandate 2026-12-23

- A source batch is not DONE until both G01 and G02 checks pass against the actual committed admitted blob inventories and the graph artifacts are durably published on the same development branch. A documentation/graph-only commit does not require extraction when both checks pass.
- Local first: exact committed checkout, pinned requirements; run `python -B tools/graphify/g02.py refresh`, then both checks, commit only docs/graphify, and verify remote HEAD/inventory. G01 re-extracts its code-only graph on change; G02 reuses unchanged per-file facts and rebuilds global candidate links. No semantic API.
- If local is unavailable, the owner authorizes the existing public-repository standard Ubuntu Graphify workflow only, free compute, no paid fallback, no artifacts/cache purchase. Source commits using [skip ci] suppress Graphify too; immediately make a separate non-skip commit changing only `docs/converter/graphify-refresh.request` to identify the exact source SHA. If already stale, request once. Do not start another source batch before successful graph custody and readback. Ordinary non-skip source pushes trigger the existing workflow directly; do not send a duplicate request for a running refresh.
- Check run outcome, graph-only fast-forward and both receipts against final source inventory (not simple HEAD equality because graph and checkpoint commits do not change indexed source). If the graph run fails or is unavailable, mark GRAPH_SYNC_HOLD, report actual reason, do not claim DONE or repeat unchanged retries. No paid compute, builds, merge or Stable authorization. Graph-only commits never trigger indexing. Direct source inspection remains required for correctness; graph links are not runtime evidence.
