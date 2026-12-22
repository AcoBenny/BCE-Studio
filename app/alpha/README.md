# BCE Alpha Automation — A01–A04
Private Windows x64 source preview. No global installation, WSL, Hyper-V, CI,
models or package build. From the delivered ZIP root, run Start_BCE.cmd; it
offers one confirmation for the pinned dependencies, runs the diagnostics,
and opens Start Center if successful. Run_Diagnostic.cmd repeats only the
diagnostic/verification. Both create a fresh BCE_Diagnostic_<id>.zip in
the extracted preview root; send that ZIP. On startup failure a HOLD report
is also generated when possible. No blanket cleanup or automatic retry.
Do not place real workspace data in the preview root.

## A01
PowerShell 5.1 x64; process-only execution policy; fixed official PyPI wheel
URLs and published SHA256 for uv 0.13.15 and NumPy 2.5.5 cp312 win_amd64.
uv exact managed CPython 3.12.16 key and release URL checked against the
pinned executable's built-in metadata; uv handles portable Python download
and extraction with its own integrity policy, not independently attested
Python archive bytes. No-bin/no-registry, explicit private interpreter,
local verified NumPy wheel extracted by the private interpreter into its exact
site-packages (no pip resolver, CLI entry-point generation or index), no inherited UV/PIP/PYTHON
overrides. Private fresh GUID stage, cooperative exclusive kernel file lease,
reparse refusal, source manifest check in delivery, hash inventory of all
private Python files before reuse, create-only publication and runtime
version/Tcl/NumPy probe after relocation. Unknown/partial roots preserved,
not automatically removed; explicit download consent only on fresh setup.
The physical Alpha report confirmed uv and private Python installation, then
NumPy install failed with exit 2; underlying original stderr was unavailable.
The replacement bypasses uv pip entirely; original bounded native stdout/stderr
is captured in subsequent HOLD receipts. The exact Windows wheel extraction and import, Tcl/Tk and GUI still
require the user's native Windows run. No dependency download executed
in the development environment. The lock derives from official PyPI pages
https://pypi.org/project/uv/0.13.15/ and https://pypi.org/project/numpy/2.5.5/
and local pinned uv metadata (uv python list --all-platforms --all-versions
--only-downloads --output-format json).

## A02–A04
Automated 21 historical Arena methods (owner-requested local diagnostic)
and 29 continuous synthetic checks through actual Start Center supervision,
GGUF conversion, C17, Hybrid/restart and separate workspace protection.
Synthetic inputs only; no real user data / model files touched. Native Tk
mapped-window probe (not visual acceptance). Existing C20/C21 Resource
Governor and redacted operation receipts preserved; no weakened admission.
Report includes exact source pin and preview manifest digests, hardware, each
test result, timings, operation receipts and sampled process telemetry.
Windows GetProcessMemoryInfo, GetProcessTimes, GetProcessIoCounters,
GlobalMemoryStatusEx, GetSystemTimes via ctypes. Linux proc fallback is
for development only. Optional system/vendor NVIDIA driver nvidia-smi,
device-wide sampled values, not BCE-attributed VRAM. OS logical I/O is not
physical SSD transfer. Nonstreaming HTTP means TTFT unavailable; selected
tokens/request-second is end-to-end, not pure decode rate. Unavailable
counters are marked null/UNAVAILABLE. Sampling may miss short peaks; Windows
peak working set records the OS lifetime peak. No CPU temperature/physical
SSD or GPU per-process claim. No automatic report upload.
Real trained GGUF, GPU execution, hardware performance, independent
HOLD_REFERENCE/O2/O3/R2 and final Windows installer remain unqualified.

## Physical runtime junction incident
The owner inspection observed 4,753 entries and exactly one uv-created sibling
junction, cpython-3.12-windows-x86_64-none, targeting the exact 3.12.16 private
directory. Runtime imports already passed. Publication now moves only the
exact interpreter into a new clean root, never the uv alias or cache; strict
reparse refusal remains inside that interpreter. The separate incident recovery
launcher verifies the original preview and cached wheels, copies only the exact
runtime with create-only writes, compares inventories, probes after relocation,
and publishes the original receipt format. It preserves the failed stage and
does not download. Reuse of that previously acquired Python is local custody,
not independent upstream archive attestation. Native recovery NOT_RUN here.

## Physical readiness incident
Runtime recovery and Tk mapping passed on Windows; symbolic E2E passed but
GGUF readiness timed out (120 seconds; supervised child stopped normally).
C17 readiness and the abrupt-recovery regression also failed. The Windows
regression harness had incorrectly killed even its normal-stop child; it now
uses private pipe EOF except for the explicit abrupt case. On Windows the
supervisor now waits with native ReadFile rather than blocking CRT stdin read
(a plausible interaction with NumPy/native imports, not a proven root cause).
Converter startup phases and bounded path-free stack frames identify any
remaining stall; cleanup no longer replaces the reported failing operation.
For an already recovered runtime, extract the new preview into the old BCE
root and run Start_BCE_Reuse.cmd. The new source is isolated, the parent's
receipt and same lock digest are checked, and both cooperative leases held;
no new dependency download or overwrite of old source. Native rerun required.
