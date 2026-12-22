# Windows Qualification Factory — owner-authorized run 1

Base b4c4673052013b807086b45609d57cf163faac88; development/bce-llm-converter only.
Public repository visibility verified before activation. Official standard runner
pricing: https://docs.github.com/en/actions/concepts/billing-and-usage (free
standard compute for public repositories), https://docs.github.com/en/billing/reference/actions-runner-pricing
(private 2-core Windows fallback $0.010/min). One Windows-2022 job, 35 minute cap,
first attempt only, exact parent and path; no retry or independent parallel jobs.
Conservative compute reservation $0.35 of $2.00; actual compute expected $0 on
public standard runner; small synthetic evidence retained one day, no cache
or binary artifact. Account-level storage/billing balance not observed.

| Batch | Execution / acceptance |
|---|---|
| WQ01 | Compose exact portable, fresh pinned private bootstrap, parent runtime verification without downloads or diagnostic replay. |
| WQ02 | Existing 29 synthetic diagnostic checks + 21 regressions on native Windows; GGUF/C17, hybrid, cooperative stop, actual phase evidence. |
| WQ03 | Native shell handle collision and COM readback, lifecycle, interrupted recovery and installer UI fixture methods, even after diagnostic failure. |
| WQ04 | Existing C25 assembly recipe and B03 reviewed distribution reused. HOLD until pinned build-dependency closure, reviewed payload inventory/provenance and independent R2/O2/O3 requirements are available. No legacy wrapper presented as final Arena installer. |
| WQ05 | Source portable E2E via WQ02; packaged EXE and independent release qualification NOT_RUN until WQ04. |

No real models, GPU inference, paid runners, merge, Stable or releases. No laptop
retest requested until native CI results reviewed. Physical GPU/VRAM, SSD
performance, SmartScreen, Defender and interactive desktop UX remain NOT_RUN.
Workflow is a one-shot qualification, not a recurrent CI pipeline; original
workflows and inert B03 release template are unchanged. Any new attempt needs
material evidence or an independent next stage and remaining budget.

## Run receipt
Source bccc4377b630c38a6a329925f5aad36ce64f1639; public GitHub run
50989610492, job 157416771184, checkout PASS, qualification in progress at
initial receipt. No second run authorized by this receipt.
Graphify G01/G02 refreshed for exact source, 725 files (3 parsed, 722 reused),
5554/5650 Python AST matches, 502 cross-layer links; FRESH.
