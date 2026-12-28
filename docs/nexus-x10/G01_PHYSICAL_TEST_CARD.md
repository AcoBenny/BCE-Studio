# G01 — physical control test card (owner Lenovo, preparation only)
Prepared under G00. **Do not execute until G01 separately authorized / owner explicitly chooses test.** No CI, no costs, no download, no rebuild, no installation of additional software, no NVIDIA service changes. Windows Native only. G00_BASELINE_CONTRACT.md is authority for locked comparator/mix, this card is first physical control only. G01 is NOT_RUN.

## A. One-time preflight using existing files
1. Locate your already downloaded **complete** Alpha 2.4 ZIP or extracted package, release ann-alpha24-74755bad5d05. Do not run standalone EXE without adjacent files; use a fresh local extraction folder if ZIP already exists, preserve old package and data. If package absent, HOLD_PACKAGE_ABSENT; no downloads authorized by G00. Existing release remains permanently available for separate owner-approved retrieval.
2. Verify ZIP SHA if available before extraction: expected 84e592f0f403a6d0b2432e655621c7347bb5bdf01a68e3dcfabb55bf58cf6453, 100587002 bytes. Verify launcher if extracted: 3f08a26d582eab2b81986692f768fe24464bc156dec890dc68e096fd499c2d1b, 4608 bytes. Package manifest and built-in runtime verify are still required; ZIP/launcher alone does not establish all local runtime bytes. If ZIP was discarded, label PACKAGE_ZIP_NOT_OBSERVED; launcher/manifest+runtime identities still check, no complete ZIP custody claim. Reject mismatches; no retry/reinstall.
3. Choose exactly one existing GGUF, configure as Rapid (only this role needed). No assumption model is the old Gemma screenshot. Preserve model source and private config. Prefer a known working local model within capacity, not necessarily maximum-size. Record SHA256+bytes once before run and keep stable. No direct or speculative new model transfer. Plugged-in, normal fixed power mode, close unrelated workload if owner chooses; do not kill processes/services, change GPU settings or weaken floors. Use existing private work folder on adequate storage. If there is no verified local model or current resource preflight is HOLD, stop. Record observed driver/VRAM before and after if available.

Optional read-only PowerShell identity check, only after owner chooses local test, not executed here. It prints no file path. Paste absolute paths when prompted; leave optional ZIP blank if absent. Do not share full private path or terminal history. This does not bypass product checks.
```powershell
$zip = Read-Host 'Existing Alpha24 ZIP (blank if absent)'
$exe = Read-Host 'Extracted BCE-ANN-Alpha24.exe path'
$model = Read-Host 'Existing GGUF absolute path'
if ($zip) {
  $zh = (Get-FileHash -LiteralPath $zip -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
  if ($zh -ne '84e592f0f403a6d0b2432e655621c7347bb5bdf01a68e3dcfabb55bf58cf6453' -or
      (Get-Item -LiteralPath $zip -ErrorAction Stop).Length -ne 100587002) { throw 'HOLD_ZIP_IDENTITY' }
  'ZIP_SHA256=' + $zh
} else { 'ZIP_SHA256=NOT_OBSERVED' }
$eh = (Get-FileHash -LiteralPath $exe -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
if ($eh -ne '3f08a26d582eab2b81986692f768fe24464bc156dec890dc68e096fd499c2d1b' -or
    (Get-Item -LiteralPath $exe -ErrorAction Stop).Length -ne 4608) { throw 'HOLD_LAUNCHER_IDENTITY' }
'EXE_SHA256=' + $eh
'MODEL_SHA256=' + (Get-FileHash -LiteralPath $model -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
'MODEL_BYTES=' + (Get-Item -LiteralPath $model -ErrorAction Stop).Length
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, TotalVisibleMemorySize, FreePhysicalMemory
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfLogicalProcessors
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
  nvidia-smi --query-gpu=name,driver_version,compute_cap,memory.total,memory.free --format=csv
} else { 'GPU_METADATA=NOT_OBSERVED' }
```
If a read fails, don't share a private path from error text; report HOLD and missing field. Full hash is not an immutable lock and may take time; outside timed blocks; existing runtime held verification remains unchanged.

## B. First physical G01 test — built-in One Click diagnostic
- Open BCE-ANN-Alpha24.exe from complete package. Modele → choose existing GGUF / Rapid → save. In Chat select manual Rapid, context **256**, Fire CPU **2**, no other active session. Do not select GPU by guessing whether available; diagnostic evaluates both independently.
- Performance / Performanță → **Testează CPU și GPU** once. Button authorizes exactly up to four local completions, no network: fixed raw prompt “Count from one to twenty in words.”, max 32 generated tokens, seed=1, temperature=0, prompt cache disabled. CPU cold then CPU resident warm; Vulkan cold then Vulkan resident warm; each route ends with owned release. The diagnostic stops on cancellation or uncertain release; if CPU blocked safely, Vulkan remains separately assessed as source permits. No auto retry, no extra session or loop. Diagnostic context and threads come from UI. The UI device selection is not the diagnostic order.
- Wait for terminal status, or Stop under resource pressure/cancel. The fresh `REPORT_SHARE.json` path appears in Performance. Save/attach original file as produced; do not manually label PASS/FAIL, edit it or merge reports. Share SHA/bytes and sanitized hardware observations from A if obtained; no model, prompt history, credentials or private paths. Close controlled session/UI if done. Do not kill unrelated processes.

One run gives four turns at most. If G01 specifically authorizes repeat comparison, reserve exactly three full diagnostic blocks total with identical settings, fresh owned Jobs and same power conditions; pause until previous Job exit and stable VRAM/RAM, do not repeat HOLD without changed eligible conditions. Collect 3 separate reports; single first block enough to establish observed route/answer-stream availability within scope. Repeats are secondary descriptive only, diagnostic always CPU first; not balanced/randomized or a 10x gate. No repeat required just to create more files. If owner has authorized only one block, stop after one. No G21 full benchmark now.

## C. Automated interpretation when report arrives (do not hand-score owner)
Read schema BCE-ANN-ALPHA24-1, context_tokens 256, threads 2. Preserve reported terminal state and individual holds. For each device separately:
- QUALIFIED_CONTROL_SCOPE only if exactly 2 turns COLD,WARM, nonempty first text TTFT finite, generated tokens >0 and <=32, wall_us>0, same selected model (source enforces expected held digest across runs; report doesn't export digest), positive Vulkan backend_layers with documented offload proof where GPU, release=OWNED_JOB_EXIT. Record actual load/turn/TTFT/wall/rate and Job memory/OS snapshot and estimate scope. Missing data -> NOT_OBSERVED or HOLD, never zero or fake PASS.
- DIAGNOSTIC_COMPLETE indicates both routes returned two turns/TTFT and owned exits according to source; not numerical parity, quality, true decode-only tokens/sec, physical peak VRAM or 10x. Inspect positive tokens and offload proof additionally. DIAGNOSTIC_PARTIAL, HOLD_DIAGNOSTIC, CANCELLED, HOLD_REPORT_WRITE preserve exact state; any uncertain release quarantines, stop. NOT_STARTED safe refusal is not inference.
- Owner machine metrics: VRAM free snapshots before/turn/after, Job bytes, estimated KV/placement separate. Not whole-host RAM or process VRAM peak. Report actual units, unobserved metrics null. Do not infer driver, model identity or storage from history. If CPU/Vulkan refuse, conclude only respective unavailable route; no silent fallback. 
- For real usable response and quality, diagnostic export omits text by design. With separate G01 authorization use normal Chat → Completare brută, same Rapid/context 256/2 threads, max 32, streaming, fixed valid prompt such as "Return only the integer 23." or the diagnostic count prompt, explicit selected successful route, default cold (one completion then release); if using persistent session explicitly stop and confirm release. Collect only sanitized known-test response/terminal metrics as evidence, not private conversation. No mandatory manual user PASS/FAIL. This separately verifies visible simple answer, not full parity. If not authorized report answer-content NOT_OBSERVED. No comparison of output correctness from REPORT_SHARE alone.

## D. Expected evidence, next decision
G01 receipt must cite package, selected local model SHA/bytes if available, exact actual model/runtime configured/held identity, physical host/driver and model-free/run facts observed, raw original reports and status. If owner not available, mark G01 physical HOLD and retain G00, advance only independently authorized work. G21 mixed frozen benchmark and independent reviewer, stronger existing baseline, actual matched quality, p95, physical resource claims remain separate. G01 is not proof of GENESIS performance.
