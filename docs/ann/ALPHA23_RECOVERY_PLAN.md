# Alpha 2.3 — first response & observable progress

Owner evidence: Alpha 2.2 finds `gemma-4-E2B-it-Q4_0.gguf`, selects Rapid/CPU/manual, starts verification then returns `HOLD_GOVERNOR_REVALIDATION`, effective context 256 and 64 max output. No confirmed model output. Screenshot alone does not identify the failed revalidation predicate. No retry loop.

## A23-01 — Governor startup recovery (source)
- Source confirms product budget could consume the entire headroom above unchanged OS RAM/commit floors; normal memory fluctuation could fail revalidation. Introduce 256 MiB launch cushion, preserve minimum/caps, both live gates, owned process containment and release. A smaller cap is not guaranteed sufficient for physical model allocation.
- Return the specific predicate and stage (before launch/resume) to chat diagnostics. Synthetic tests reproduce small headroom loss and a larger real-budget refusal (no resume or completion). No weaker allowlist, no GPU/Policy coupling, no automatic retries.

## A23-02 — Observable chat (source)
- Distinguish verify/hash, admission, launch/load, generation and release/terminal. Animate only active work, show elapsed and time since last reported progress, determinate bytes during hashes, native stream chunks, actual OS RAM/CPU and owned process working set when available. VRAM is an OS admission snapshot, not GPU execution telemetry. No invented percentages.
- Show a concise native provider-supplied reasoning summary only when explicitly available; no fabricated thoughts or hidden reasoning disclosure. Default clearly unavailable. Preserve Stop, no duplicate generation, actionable HOLD, reduced-motion support.
- Source tests and model-free clean-extract smoke; optional real Chromium fixture test remains unavailable until usable browser exists. No physical model inference implied.

## A23-03 — Windows Alpha 2.3 delivery (prepared)
- Dedicated marker workflow, exact parent, one standard Windows x64 job <=30 min only after explicit authorization and budget gate. Reuse existing pinned CPU archive and license. Native tests, clean extract smoke, EXE inside ZIP, SHA256, durable verified experimental prerelease. No models acquired, Rust rebuild, converter or merge. Do not execute CI in this source lot.

## A23-01Q — physical acceptance (separate)
- With owner existing Gemma GGUF, Rapid/CPU, AUTO context, 64 max, one short prompt; observe phase, elapsed, hash, load, generation, release. Record either first real response or exact HOLD stage/reason and real sample. No automatic replay. Retain all guards; GPU/Carrier/SPARK and SSD Policy Memory remain distinct from CPU first response. No speed claims without observed physical evidence.
