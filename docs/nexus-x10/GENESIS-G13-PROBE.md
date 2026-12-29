# G13 — Protected identity amortization economic probe

**PASS_RESTRICTED_SAME_DESCRIPTOR_ECONOMIC_PROBE / NO_CHANGE_ORIGINAL_NEURAL_ROUTE.**

Reuse G00–G12.2b, including the actual qualified isolated cold CPU inference, without replay or original application/runtime changes. C13 originally denies shared writes but allows delete sharing. A separate experimental lease uses original C13 same-handle identity and full initial streamed SHA-256, native GENERIC_READ + FILE_SHARE_READ only (no write/delete sharing), exact native final path, fixed NTFS volume, regular non-reparse source, single link, same file identity, path recheck, and bound caller/PID/digest pair/epoch/monotonic turn with cancellation and owned fixture child exit revocation. Trusted process and OS only; raw-volume/kernel and privileged bypass outside scope.

## CI and native adversarial tests
- [Initial run 52500665801](https://github.com/AcoBenny/BCE-Studio/actions/runs/52500665801) failed import due to missing pinned conversion_contracts in sparse checkout; no native methods executed.
- [Second run 52500773635](https://github.com/AcoBenny/BCE-Studio/actions/runs/52500773635) 5/16 passed, 11 HOLD_NATIVE_FINAL_PATH errors, benchmark skipped. Canonicalization limited to generated fixture roots; exact native final path equality retained. Exact earlier mismatch string not exported.
- [Final run 52500968632](https://github.com/AcoBenny/BCE-Studio/actions/runs/52500968632) source d01135776ccdb238549ba9057bd27741b68c4664: 16/16 hosted methods (14 native Windows and 2 contract), 18/18 exact matched pairs, 36 timed executions; 6/6 gates. No duplicate test inflation: 493 + 16 = 509 final cumulative scoped methods.

Actual native tests verified incompatible writer and pre-existing writable view exclusion (file and mapping handles closed before attempting lease), cross-process GENERIC_WRITE and DELETE rejection, write/truncate/replacement denial, exact content hashes, same-size restored-mtime mutation and runtime corruption rejection, aliases/reparse and lifecycle controls. The parent replacement and post-link tests accept either denial or detection with HOLD; the exact sub-branch was not logged. The child is an owned fixture process, not the native ANN worker. No assumptions of path consumer custody.

## Matched economic probe
Deterministic generated non-GGUF file plus 10,240-byte runtime fixture. Three paired alternate-order repetitions per configuration. E2E includes primary admission hash, all turn checks, and close. Full baseline uses unchanged C13 opening/hash/identity; candidate performs one initial hash and strict native checks at each turn. Pre-declared gate: all 3 paired runs faster and median total at least 10% lower. All six pass.

| Source bytes | Turns | Full median ms | Protected median ms | Speedup | Paired wins |
|---:|---:|---:|---:|---:|---:|
| 16777216 | 1 | 43.994 | 25.035 | 1.76x | 3/3 |
| 16777216 | 4 | 108.390 | 27.405 | 3.96x | 3/3 |
| 16777216 | 8 | 193.872 | 30.724 | 6.31x | 3/3 |
| 144811072 | 1 | 357.966 | 182.144 | 1.97x | 3/3 |
| 144811072 | 4 | 899.376 | 184.667 | 4.87x | 3/3 |
| 144811072 | 8 | 1620.896 | 191.469 | 8.47x | 3/3 |

At 144811072 source bytes and 8 turns, logical hashed bytes 1303391808 versus 144821312 (9x reduction). No controlled cold cache, physical disk I/O, RAM, or actual end-to-end ANN overhead claim. No model or runtime download, no Rust rebuild. Raw pairs in G13_HOSTED_EVIDENCE.json.

**NO_CHANGE** to original ANN route: the externally launched backend opens a name, not this held descriptor. No complete exact consumer-path exclusion or actual session/physical proof. Current full per-turn hash and all G12.2b guards remain. Same-handle measured economic benefit is confined to the synthetic protected descriptor experiment.

Graphify [52500993264](https://github.com/AcoBenny/BCE-Studio/actions/runs/52500993264) G01/G02 FRESH, exact 2 changed Python blobs, 46/46 scoped symbols, zero scoped unmatched, no parse errors. Original BCE/ANN/FCR015/runtime unchanged, no merge. Three standard public Windows jobs and one standard Graphify job Free First; expected incremental USD0, actual billing inaccessible, no Paid Fallback. G05 disabled, G07 restricted, G08–G10 NO_CHANGE. Next G14 exact prefix/KV only if supported and exact, otherwise HOLD/NO_CHANGE.
