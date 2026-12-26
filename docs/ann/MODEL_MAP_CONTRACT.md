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
