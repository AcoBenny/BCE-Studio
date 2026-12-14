BCE Cognitive Studio | Startup diagnostics hotfix
================================================
Close the old BCE, extract the complete ZIP into a new folder and start START_BCE.cmd.
Existing source archive, Python/VC and registered trusted CPU runtime are reused.
In Brain Manager > Rapoarte anterioare, choose Descarca diagnosticul complet.
It saves BCE-startup-diagnostic.json to the browser download location, without
clipboard. Review the file (local logs can contain private text/paths) before sharing.
If all three logs are MISSING or EMPTY, activate Gemma once in this new version,
then choose Descarca diagnosticul complet beside the activation result. Do not retry.
The report contains admission.json and bounded tails of stdout, stderr and the
llama.cpp internal log, with explicit MISSING/EMPTY/PRESENT states.
No parameters, memory reserves, Job limits, GPU policy or cognitive engine changed.
Windows STARTUPINFOEX with a three-handle allowlist redirects standard streams
before the same suspended process is admitted to its Job and resumed.
Log size is checked at existing sampled guard points, not a continuous disk quota.
65/65 portable Python tests and two JavaScript fixture scripts passed. Native
Windows stream capture and actual browser download are not yet qualified. No real
model execution on the developer host. Exit 1 cause and Developer Lab metadata
failure remain unknown. No CI, cost, recompilation, or promotion.
