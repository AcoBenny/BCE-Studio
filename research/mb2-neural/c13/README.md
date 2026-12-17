# MB2-C13 | Inspect GGUF — bounded source qualification

Parent: d12b57eeb789dfc346778e2a005455577a0c9b66. User authorized implementation only (no CI/model download/inference/Stable). C9/C10/C11B historical results are not replayed or widened. C12 physical remains independent and open. No changed C11B binary.

## Use
In updated Studio source select **Inspect Model** -> choose a local GGUF. Full SHA-256 is default; uncheck it for a faster bounded header-only inventory with no full custody claim. Source never overwritten, no model loading, network, teacher, dequantization or conversion. The existing background worker displays the JSON report and refuses malformed data. CLI:

```sh
python research/bce-executable-memory/BCE-FCR015/gguf_inspector.py model.gguf
python research/bce-executable-memory/BCE-FCR015/gguf_inspector.py model.gguf --header-only
```

[Example synthetic report](example-report.json). Full inventory includes dimensions in GGUF order, type IDs, elements, bytes, payload-relative and file offsets, quantization mix, selected metadata, per-field type/array counts, tokenizer metadata, declared license (not verified), full SHA-256 (optional), and illustrative resource estimates. A mixed quantization preset is not a tensor type. No original token strings/chat template contents or source filesystem path are exported. No new persistent knowledge.

## Admission / resource envelope
Little-endian GGUF v3, real regular file <=64 GiB, non-empty tensor inventory <=20k, metadata <=4096, <=64 MiB header, <=1 MiB per string, bounded array/string count, 1 MiB hash chunks. Validated dimensions/row-block geometry/type IDs/offsets/ranges and non-overlap; reject unknown quant type, unsupported format, truncation, duplicate keys/tensors, malformed UTF-8/boolean, invalid tokenizer metadata and changed source fingerprints. No entire weight tensor allocated or mapped. Llama is prospective architecture candidate, **not convertible yet**. Other architectures and incomplete sharded collections explicitly unsupported for conversion; recognized layout is not dequantization support. Full hash is O(file bytes); header-only reads no payload, not a custody check. Estimate includes source payload, hypothetical fully expanded FP32 bytes, largest tensor, illustrative two-source-sized storage envelope; real conversion/runtime RAM and destination disk admission not known. No hard RAM limit claimed and no actual SSD hardware measurements.
Residual risks: inspection is structural, not validation of quantized payload values, actual tokenizer behavior, graph completeness, numeric array element semantics or model licensing. Metadata still untrusted; no evaluation of embedded templates. File fingerprints and no-follow where supported mitigate ordinary changes; not an adversarial filesystem sandbox, Windows junction/parent-path races and native isolation remain unqualified. UI can wait during full hashing, cancellation deferred to later conversion UI. Less-common versions, endian modes, vocab-only files and out-of-policy envelopes intentionally refused.

## DRP / ARA / ARD and upstream comparison
Pinned upstream llama.cpp 77d428cd108ce44220489bd8539ee296d18db498, package metadata gguf 0.19.0, MIT upstream license. Inspected ggml/include/gguf.h, GGUF reader, constants, quant block layout, package dependencies. Upstream reader maps input via NumPy and supports broader formats; useful independent *implementation comparator* for trusted fixtures, not a hostile-file boundary. Reuse its type geometry and compare on known-good fixtures, but prefer a small stdlib-only bounded reader for Studio preflight (no new runtime dependency or install). No upstream source vendored or executable model downloaded. Reference modules fetched as source only, used in scratch against synthetic data, git-blob readback verified:
- gguf-py/gguf/gguf_reader.py: e81268c12eafd1da3e99df6900d04526d928c53b
- gguf-py/gguf/constants.py: 5b4d93b0539fed19c052107a8fe9376431132087
- gguf-py/gguf/quants.py: 4d0159af46d68f2f9e083156b51e4c1f9a42a1ba
- gguf-py/gguf/lazy.py: 3aa10ec5e3d58a0576e6732e821bd1b2dd438e7e

Source: https://github.com/ggml-org/llama.cpp/tree/77d428cd108ce44220489bd8539ee296d18db498/gguf-py/gguf ; upstream MIT license https://github.com/ggml-org/llama.cpp/blob/77d428cd108ce44220489bd8539ee296d18db498/LICENSE.
Reproduce comparator with these exact four modules in an isolated gguf package with empty __init__.py, existing NumPy and PYTHONPATH pointed to its parent, then run compare_upstream.py. No execution of upstream on hostile data. No independent reviewer asserted.

## Qualification
- TDD initial missing implementation reproduced; final 8 inspector + 4 Studio/CLI groups PASS, 25 malformed cases plus path/FIFO/link, sparse header, mutation, no-write checks. Actual inspected Studio route/picker callback via AST isolation (not Tk window rendering). Syntax compilation PASS. Existing C9/C10 routing and C11 relative buttons intact.
- 37/37 upstream type geometries and 37 tensor descriptors (6 fields each), six metadata checks + data offset parity; trusted synthetic mixed-type fixture, not 37 implemented quantized operators. [Comparison](upstream-comparison.json).
- [Resource probe](resources.json): fresh child process reports Linux RSS including interpreter/imports, 4 GiB sparse header-only and 100k synthetic tokens full hash. Not real 4 GiB model or physical SSD result; no hard RAM cap.
- [Test logs](tests.log), [receipt](receipt.json). AEGIS Unified/AI-Psychiatry/DRP/ARA/ARD/HARD RED TEAM author GUIDED: reviewed read-only boundaries, limits, malformed controls, source custody, no model execution; independent security/native/real model validation HOLD. Native Windows exe/GUI NOT_RUN. ChatGPT CLI login observed, native app-server init no response/startup error, usage unavailable. No CI, no unauthorized cost, no redundant historical replay, no Stable.

Next C14: typed model IR and portable staging/manifest, streaming byte-preserving output, atomic cancel/resume; retain explicit C13 format compatibility, no automatic model conversion admission.
