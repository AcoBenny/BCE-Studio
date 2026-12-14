BCE Cognitive Studio | Windows Job readback hotfix
==================================================
Extract the entire ZIP into a new folder. Close the previous BCE instance.
Start START_BCE.cmd. Keep the existing source ZIP and installed CPU llama.cpp,
Python x64 3.12+ and VC runtime. The registered model/runtime catalog is reused.
In Brain Manager, activate Gemma once. No GPU activation or automatic retry.
If READY, send one chat question. If HOLD, open the diagnostic and provide
admission.json (review it first); it now includes job_readback.expected,
job_readback.observed and job_readback.mismatches when the native comparison fails.

The user's screenshot confirms the previous planner reached launch, but a
Windows Job readback rejected the suspended process before ResumeThread.
Exact differing field was not recorded. Page alignment is a hypothesis, not a
confirmed Windows root cause. The new managed adapter floors the requested
commit cap to mmap.PAGESIZE and preserves all required flags, per-process and
job commit caps, single process, CPU time limits and kill-on-close. It does not
weaken readback or modify the frozen staged winjob.py; it reuses its structures.
All mismatches still block process resume. No GPU admission or reserve change.
53/53 portable tests (7 new, 46 regressions) PASS. No Windows native execution
or real inference in development host. See JOBFIX-evidence.json.
Historical ADAPTIVE checksums/evidence describe the parent, not the new overlay.
