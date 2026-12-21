# BCE agent workflow — Graphify G01

Scope: development/bce-llm-converter only, subject to owner instructions.

1. **Graph First:** read docs/graphify/receipt.json and INDEX.md; find target symbols with the local G01 query, or use the compact index and read exact GitHub source files if CLI is unavailable. Use source file + line and fully qualified node ID, not an ambiguous label. Check freshness against the selected committed source blob inventory before relying on the graph. Repo docs and CHECKPOINT.md remain the authority for qualifications and roadmap; Graphify is a navigation aid, not proof.
2. **Impact First:** before editing a shared function, use G01 impact on its exact node ID, inspect reverse callers/imports, and verify extracted/inferred edges against actual source. Dynamic dispatch, cross-language routes, unsupported inputs, missing edges and source-less external nodes require direct inspection. Select focused new tests only; no replay of previous evidence.
3. **Freshness Guard:** run G01 check; a changed selected source blob, added/removed source, changed policy, dirty admitted file or invalid graph receipt means STALE. Refresh only after a relevant source change is committed and only when allowed; do not loop on graph-only updates. If unavailable, park graph refresh NOT_RUN, inspect actual source directly and continue eligible product work. Do not equate an index with runtime qualification.

Only local pinned code-only extraction and no-label clustering. No hosted Graphify, API backend, semantics over docs/media, automatic git hooks, CI or external publication. Preserve the existing owner rules, Product First, Anti-Loop and PARK–SKIP–CONTINUE. No automatic merge/build/Stable. No automatic source-code execution. See tools/graphify/README.md.

## G02 micro index (supplements G01)
Before edits, run `python tools/graphify/g02.py check`, consult
`docs/graphify/g02/MICRO_INDEX.md`, and use `g02.py file <path>` and
`g02.py impact <path>` for micro facts and current cross-file candidates.
After a relevant committed change, run `g02.py refresh` instead of a separate
G01 refresh; it checks G01 first, reuses validated unchanged micro facts,
recomputes global links and independently compares Python AST definitions.
Do not treat candidate edges or unmatched definitions as runtime evidence.
If G02 is unavailable or stale, read exact source and PARK the refresh.
