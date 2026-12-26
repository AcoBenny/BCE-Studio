# ANS-03a — BCE-ANN-MAP-1 / Python reference and Rust coordinator boundary

Source anchor: 9ea7afe2d7f381a97dc828854b54223c27300a63. D-002–D-004 remain binding.

## Run locally
From a checkout containing the existing C13 inspector and conversion_contracts.py:
```sh
python -B docs/ann/model_map.py /path/to/local.gguf --header-only
python -B docs/ann/model_map.py /path/to/local.gguf
python -B docs/ann/model_map.py /path/to/local.gguf --rows token_embd.weight 0 2
python -B docs/ann/model_map.py /path/to/local.gguf --blocks token_embd.weight 0 1
python -B -m unittest discover -s docs/ann -p test_model_map.py -v
```
No model bundled, imported, executed or converted. No output file is created by the CLI; stdout only.
C13 uses read-only regular-file identity checks and a streamed SHA-256 by default. It supports
GGUF v3 LE, up to 64 GiB source, 64 MiB header and 20,000 tensors. Unsupported quant types,
invalid ranges, overlaps, truncated files, stale identity and invalid range requests fail closed
(exit 2). HEADER_ONLY skips the payload hash and is provisional, never a cache identity.

## Wire contract / Rust reference oracle
JSON UTF-8. Version `BCE-ANN-MAP-1`, integers exact (Rust u64 + checked arithmetic, no JS float
round-trip). Use existing format recognition from C13, not a second tensor parser/index, until
a standalone Rust counterpart is justified and differential-tested. One tensor dictionary keyed
by unique GGUF tensor name. Each entry has shape (GGUF dimension order, dimension 0 contiguous),
type and type_id, absolute file_offset, bytes, block_elements, block_bytes. No weight data.
Range semantics: half-open [offset, offset+bytes), block index zero-based; count strictly positive.
Rows flatten dimensions 1..n in GGUF storage order; rank one has one row. A block request takes
constant work; row spans are lazy and limited to 4096 per call. No per-neuron expansion.
Map memory is O(tensor count + macro nodes); C13 header parsing remains bounded by its own envelope;
no measured system RSS cap.

Macro is a topologically ordered sequence of nodes with id, operator, depends_on (prior node IDs),
tensors (canonical keys), state_inputs (token_id, position, per-layer prior KV history). Dense Llama
template groups operators: embedding -> each layer attention/residual -> FFN/residual -> final norm
-> projection. Tied output uses the embedding key. Every tensor role and shape must match the template.
The map does NOT establish numerical precision, tokenizer, runtime capability, actual allocator budget,
operator implementation, epsilon value, activation values, or inference correctness. Structural template
status is not execution approval. Unknown architecture, variant, shards, geometry, roles, or layouts
return HOLD_* with inventory but no macro nodes. Unknown physical quant format is a parse failure.
Only the conservative dense Llama shape template (F32/F16/Q4_0/Q8_0 and full even RoPE geometry,
up to 128 layers) is recognized. No Gemma/MoE/sharded graph support. C13's parser limits also apply.

Identity fields: source_sha256 (full bytes) and map_sha256 (SHA-256 of canonical JSON of all fields
except map_sha256; ASCII escapes, sorted keys, compact separators, integer decimals, null; no NaN).
Both are null under HEADER_ONLY. These are content identities, not signatures or authorization.
Full hash confirms the inspected snapshot, not immutability after close. Before dispatch or persistent
reuse, reopen verified file, revalidate identity/fingerprint against trusted expected digest; keep a
verified handle during actual consumption. Range helpers accept only a map returned by build_map in
the same process; importing externally supplied JSON as trusted map is NOT implemented. Rust must not
trust a claimed digest from arbitrary JSON. Schema changes require a version bump.

Coordinator Rust scope: consume/verify the exact reference schema and checked range arithmetic, then
hand admitted dependencies to existing backend. No new deserializer/executable/build this batch.
Future differential fixtures must compare canonical digest, status, tensor coverage, offsets, row/block
boundaries and failure cases before any Rust implementation is selected. Full fingerprint and runtime
admission must precede persistent policy reuse (ANS-03b/c). Exact scheduling only; approximations PARK.

## ANS-08 — exact optional vocabulary declaration and metadata-only mapping
Anchor d7b3d2e4cc11e31d158dd0524c69008083ce46ae. Reuse actual isolated ANS-07c
CPU load/release PASS, no new model load, inference or converter edit. Pinned HF
SmolLM2-135M-Instruct-Q8_0.gguf revision 91e94c6d3178482531fc34c5532744446f584317;
resolver HEAD linked digest 40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357
and exact size 144811072 match previous actual verified full SHA. The upstream
linked identity is not a new local full-file hash. Header-only acquisition used
verified 206 ranges with exact Content-Range, Content-Length and identity encoding:
24 contiguous requests, 1785664 unique header bytes (plus one initial 24-byte
range probe; total model-file response bytes 1785688), zero tensor payload bytes.
Acquisition independently stopped exactly at C13 data_offset, 4 MiB/64-request cap.
No raw header, tokenizer payload or model retained. No full response fallback.
Metadata-only resolver summary and file page were inspected first, not model bytes.
One canonical typed evidence inventory real-gguf-metadata-evidence.json contains
field types, architecture values and tensor descriptors, not raw tensors.

Exact discriminator: llama.vocab_size UINT32 49152, matches tokenizer vocabulary count.
All other architecture fields in existing allowlist. Add only this optional field;
retain its raw value on same stable held descriptor via C13 Reader and ANN-local
header projection, no changes to shared converter/C13. If present, type UINT32,
actual integer value, equality with tokenizer vocabulary and subsequent tensor
shape/role checks mandatory. Wrong/missing retained value => HOLD_VOCAB_DECLARATION;
unknown additional fields still HOLD_LLAMA_VARIANT, unknown arch/shards/tensor
roles/layout still rejected. No blanket prefix or architecture widening. Existing
digest/body for earlier admitted templates kept; changed actual macro map produces
new full map digest when owner file is verified, invalidating prior policy identities.
Both ANN direct build and backend HeldFile use same projection; same C13 stable-file
and full-hash checks preserved. Metadata-only scan reuses C13 validation and strict
range lower bounds based on validated GGUF record minima/counts and byte sizes,
cap, no inference. Malformed sources fail closed; no claimed header boundary for
invalid documents.

Actual prior header map body reconstructed for comparison using prior full-hash
receipt only: digest 2373d0e22e960549867727252c139fd9fc81a5d1b453a3b4ecaad8ff107dce8f
MATCH (not a new full model SHA). Actual scanned optional scalar projected into
retained inspection; 30 layers, 63 macro nodes, 62 ordered dependencies, 272/272
tensors covered; 1088 first/last block/row boundary checks PASS, tied output embedding.
Actual real header-only structural template PASS, source_sha256/map_sha256 null,
runtime_status NOT_ADMITTED; no full file rehash or runtime/workload admission
from metadata evidence. Exact variant optional-field guard and header-only
source/range/custody regressions 18/18 focused PASS (11 new incl. actual stored
metadata projection, seven impacted existing). No CI, costs, model download,
tensor payload, Rust rebuild, merge or converter modification. Context7 PARK.
