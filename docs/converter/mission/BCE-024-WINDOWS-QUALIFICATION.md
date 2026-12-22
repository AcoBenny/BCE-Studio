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

## Run 1 actual result — FAIL
Run 50989610492, job 157416771184; checkout and preview composition PASS,
bootstrap HOLD before dependency download (Windows PowerShell inherited
module path; Get-FileHash unavailable), diagnostic export PASS (artifact
17517368539, 1205 bytes, SHA-256 68314ef2486231b75f31c2b25bca13d948263d6740fc2eab9193b0a56081aac0).
Native handle rename/collision/deletion PASS; COM shortcut failed system
PowerShell file single-link check. Lifecycle 10/19 PASS, 9 same marker read
PermissionError during Windows byte-range lease. GGUF/C17 NOT_RUN. Runner
system Python 3.12.10 used for independent C25 tests, not private runtime.

Material correction before second run: reset Windows PowerShell module path,
stream SHA-256 using .NET; exact native system directory and regular non-reparse
PowerShell permits OS component-store hardlinks only, not package files;
reuse same leased owner handle for marker checks while preserving original
byte-zero locking protocol and validate identity via stat. Three affected Linux
methods PASS; native reread NOT_RUN pending second one-shot. Second attempt
uses exact parent 38965ae065b1a3fafd1637f54f39e4c96d4726ce, 35-minute cap,
only 10 failed C25 methods, full previously blocked diagnostic; aggregate
70 minutes maximum and $0.70 conservative taxable compute reservation, public
standard compute expected $0. No automatic retry.

Correction source 1fd376a92f169da83bb0703ac88478168123b5b5, GitHub run
50990253041, job 157418873717, checkout PASS at time of receipt. G01/G02
FRESH for corrected source, 726 files (5 parsed, 721 reused), 5554/5650
AST matches, 503 cross-layer links.
