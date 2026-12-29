# G11 hosted qualification — PASS_IN_RESTRICTED_SCOPE

Exact source `76556b97a87a926b5879283329f5641fa0179000`. [Actions run 52467319744](https://github.com/AcoBenny/BCE-Studio/actions/runs/52467319744). Both public standard hosted jobs succeeded. 27/27 methods per OS, 54/54 new; cumulative 419/419 scoped final hosted method executions; 84 first/last row/block boundary checks per host, 168 total. G00–G10 365/365 methods and G10 600/600 byte restores reused, not replayed. Local 27/27 and 84 boundary checks separate.

G05 DEFAULT_DISABLED, G07 restricted declared subset/FCR reuse HOLD, G08–G10 NO_CHANGE. **G11 verified structural-only adapter in restricted scope**. Original ANN/C13/model_map and existing BCE sources remain unchanged. No runtime admission; G01 physical remains deferred.

## Lazy range receipt

| Metric | Ubuntu | Windows |
|---|---:|---:|
| Fixture bytes | 14161760 | 14161760 |
| Tensors | 20 | 20 |
| Macro nodes | 7 | 7 |
| ANN map JSON B | 4970 | 4970 |
| Rows of wide FFN gate | 131072 | 131072 |
| Requested rows | 4096 | 4096 |
| Materialized spans in range probe | 1 | 1 |
| Python range-construction peak B | 2720 | 36640 |
| Per-read cap B | 1048576 | 1048576 |

These are real synthetic-file observations; tracemalloc only measures Python allocations during range construction and first next(), not model peak RSS/SSD device throughput. Explicit full hash at open/reverify; no inference, no cache or per-weight objects.

## Controls

- Exact expected digest pair; held read-only descriptor, original C13/ANN source and projection, including actual nonzero fixture bytes; tied/untied topology and state inputs; original map canonical digest and all referenced roles/shape/type/range verified. Rehashed forged map/deps and wrong digest refuse.
- Unsupported architecture, variant, shard, missing role, geometry/quantization, malformed/truncated/overlapping source, unprojected general.type and header-only (including claimed digest) refuse. Historical real header remains unqualified for G11, not inferred from metadata.
- Forged/foreign/closed spans, write refusal, mutation between sessions, simulated path change before and after read, full reverify mismatch, lazy rows and oversize read cap covered. No claim hostile POSIX concurrent mutation or arbitrary in-process isolation.

## Boundaries

- Author-generated local synthetic fixture only; no actual model, runtime, telemetry, independent QA or physical qualification.
- Only positive dense Llama structural template, F32/F16/Q4_0/Q8_0 and observed scalar types; not numerical/operator/epsilon/tokenizer proof.
- Explicit general.type HOLD_GENERAL_TYPE_UNPROJECTED (original C13 report only type, not value). Historical SmolLM2 header includes general.type and null full-hash identities; not admitted by G11. Preserve historical ANN statuses; no parser or original modifications.
- Trusted caller-provided digest pair required; digest identity is not external authority/signature. Full source streamed on admission and explicit reverify; check held descriptor/path before/after each read. Caller-controlled immutable local snapshot only; hostile concurrent writes/ABA, symlink-parent adversaries, in-process private-state tampering, physical device durability not qualified.
- Retained memory O(tensors+macro), C13 bounded transient metadata and 1MiB hash chunks; one MiB read cap per call, no per-weight graph or payload cache; range construction tracemalloc only, not process RSS or real SSD performance.
- No product integration, persistent cache, original source, Rust binary, BCE authority, model acquisition or merge.

Budget: expected USD0 public standard compute; actual cumulative billing inaccessible, no paid fallback. Graphify receipt separately.
