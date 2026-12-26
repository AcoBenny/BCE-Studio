"use strict";
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="bce-session"]').content;
let mode, busy = false, inspection = null, view = "dashboard";
function selectView(next) {
  view = next;
  document.querySelectorAll("[data-panel]").forEach(panel => {
    panel.hidden = panel.dataset.panel !== view ||
      (panel.id === "registry-panel" && mode !== "hybrid") ||
      (panel.id === "generate-panel" && mode === "gguf") ||
      (panel.id === "gguf-panel" && mode !== "gguf");
  });
  document.querySelectorAll("[data-view]").forEach(b => {
    if (b.dataset.view === view) b.setAttribute("aria-current","page");
    else b.removeAttribute("aria-current");
  });
}
function navAvailability() {
  document.querySelectorAll("[data-view]").forEach(b => {
    b.disabled = busy || !mode || (b.dataset.view === "convert" && mode !== "gguf") ||
      (b.dataset.view === "chat" && mode === "gguf");
  });
}
document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => selectView(b.dataset.view));
$("primary-task").onclick = () => selectView(mode === "gguf" ? "convert" : "chat");
const reasonMessages = {
  ARCHITECTURE_UNSUPPORTED:"Architecture not supported by this decoder.",
  SHARDS_UNSUPPORTED:"Only a single GGUF shard is eligible.",
  TENSOR_TYPE_UNSUPPORTED:"At least one tensor type is not supported.",
  TOKENIZER_UNSUPPORTED:"Tokenizer or chat template is unsupported.",
  QUANT_VERSION_UNSUPPORTED:"Quantization version is not qualified.",
  METADATA_MISSING:"Required metadata is missing.",
  METADATA_UNSUPPORTED:"Model metadata contains unsupported features.",
  DECODER_CONSTRAINT:"Model geometry or decoder contract was refused."
};
const transcript = [];
function appendTurn(prompt, output, outcome = "") {
  transcript.push("You: " + prompt + "\nAI (experimental): " + output + (outcome ? "\n" + outcome : ""));
  if (transcript.length > 12) transcript.shift();
  $("result").textContent = transcript.join("\n\n");
}
function buttons(disabled) {
  document.querySelectorAll("button").forEach(b => b.disabled = disabled);
  if (!disabled && mode === "gguf") {
    const allowed = inspection?.rights_status === "LOCAL_RIGHTS_CONFIRMED" && inspection?.decoder_status === "SCHEMA_PASS";
    $("convert").disabled = !allowed || inspection.target_state !== "NEW";
    $("resume").disabled = !allowed || inspection.target_state !== "CHECKPOINT_REVIEW_REQUIRED";
    $("recover").disabled = !allowed || inspection.target_state !== "PUBLISHED_REVIEW_REQUIRED";
    $("confirm-rights").disabled = !inspection?.rights_evidence_digest || inspection?.decoder_status !== "SCHEMA_PASS" || allowed;
    $("revoke-rights").disabled = !allowed;
  }
  navAvailability();
}
function showInspection(data) {
  inspection = data;
  $("attest").checked = false;
  $("inspection-summary").textContent = [data.architecture, data.decoder_status, data.rights_status,
    data.source_bytes ? data.source_bytes + " bytes" : null].filter(Boolean).join(" · ");
  const messages = (data.reason_codes || []).map(code => reasonMessages[code] || "Decoder refused this model.");
  const adapter = data.adapter_contract;
  if (adapter) messages.unshift("Adapter: " + (adapter.adapter_id || "none") + " · " + adapter.availability +
    " · structural container: " + (adapter.structural_container ? "candidate" : "unavailable") +
    " · executable schema: " + (adapter.executable_schema ? "candidate only" : "unavailable"));
  if (data.rights_status === "RIGHTS_UNAVAILABLE") messages.push("No verified local rights evidence for this exact file. Conversion is blocked.");
  if (data.ram_estimate?.eligible === false) messages.push("Existing resource estimator refused the model. Review diagnostics.");
  $("compatibility").textContent = messages.join(" ") || "Check decoder admission and explicit rights before converting.";
  $("rights-controls").hidden = !data.rights_evidence_digest;
  $("rights-evidence").textContent = [data.rights_summary, data.rights_evidence_url,
    "Evidence SHA-256: " + data.rights_evidence_digest].filter(Boolean).join("\n");
  $("target-state").textContent = data.target_state;
}

function renderResources(data) {
  const measured = data.product_resources, receipt = data.receipt || {}, plan = receipt.resource_plan;
  const mib = value => Number.isFinite(value) && value >= 0 ? (value / 1048576).toFixed(2) + " MiB" : "Unavailable";
  const seconds = value => Number.isFinite(value) && value >= 0 ? value.toFixed(3) + " s" : "Unavailable";
  const lines = [];
  const diag = data.operation_diagnostics;
  if (diag) {
    const read = (metric, format) => metric?.status === "OBSERVED" || metric?.status === "ESTIMATED"
      ? metric.status + ": " + format(metric.value) : "UNAVAILABLE";
    lines.push("Operation " + diag.outcome + " · wall " + read(diag.wall_seconds, seconds) +
      " · service CPU " + read(diag.process_cpu_seconds, seconds));
    for (const phase of diag.phases || []) lines.push(phase.name + ": " + read(phase.elapsed_seconds, seconds));
    const o = diag.observations || {};
    lines.push("Sampled service RAM max: " + read(o.rss_bytes?.sampled_max,mib) +
      " · " + diag.sample_count + " samples" + (diag.sample_cap_reached ? " (cap reached)" : ""));
    lines.push("OS process read/write delta: " + read(o.process_read_bytes?.delta,mib) + " / " + read(o.process_write_bytes?.delta,mib));
    lines.push("OS storage-accounting delta: " + read(o.process_storage_read_bytes?.delta,mib) + " / " + read(o.process_storage_write_bytes?.delta,mib));
    lines.push("Physical SSD I/O, process-tree peak, BCE GPU VRAM, first-token latency: UNAVAILABLE");
    lines.push("Scope: whole service process; concurrent activity possible. Sampled max is not an isolated operation peak.");
    for (const [key,value] of Object.entries(diag.estimates || {})) lines.push(key + ": " + read(value,mib));
  }
  if (Number.isFinite(receipt.wall_seconds)) lines.push("Operation elapsed: " + seconds(receipt.wall_seconds));
  if (plan) {
    lines.push("Estimated additional RAM: " + mib(plan.additional_ram_bytes) +
      " · reserve: " + mib(plan.reserve_ram_bytes) + " (not an RSS cap)");
    lines.push("Estimated KV: " + mib(plan.kv_bytes) + " · cache limit: " + mib(plan.cache_budget_bytes));
    lines.push("Estimated additional disk: " + mib(plan.additional_disk_bytes) +
      " · already allocated: " + mib(plan.already_allocated_disk_bytes));
  }
  if (data.ram_estimate) lines.push("RAM preflight estimate (not a measurement): " + mib(data.ram_estimate.required_ram_bytes) + " required; " + mib(data.ram_estimate.available_ram_bytes) + " available; " + (data.ram_estimate.eligible ? "eligible" : "held"));
  if (measured) {
    const before = measured.process_before || {}, after = measured.process_after || {};
    lines.push("Observed process RAM before → after: " + mib(before.VmRSS ?? before.workingSet) +
      " → " + mib(after.VmRSS ?? after.workingSet));
    lines.push("Observed lifetime peak: " + mib(after.VmHWM ?? after.peakWorkingSet) +
      " · private bytes: " + mib(after.privateBytes));
    lines.push("Measured inner work: " + seconds(measured.wall_seconds) + " · CPU: " + seconds(measured.cpu_seconds));
  } else if (!diag) lines.push("Process observations unavailable for this request.");
  if (Number.isInteger(receipt.evaluated_count)) lines.push("Live evaluated positions: " + receipt.evaluated_count +
      (data.route === "EXACT_NEURAL_REUSE" ? " (exact reuse)" : ""));
  if (receipt.reason_code && receipt.reason_code !== "OK") lines.push("Admission / result: " + receipt.reason_code);
  $("resources").textContent = lines.join("\n");
}

async function request(path, body) {
  const headers = {"X-BCE-Session": token};
  const options = {headers, cache: "no-store"};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    options.method = "POST"; options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (body !== undefined) renderResources(data);
  if (!response.ok) {
    $("receipt").textContent = JSON.stringify(data.receipt || {}, null, 2);
    throw new Error(data.error || "Request refused");
  }
  return data;
}
async function call(op, payload, registry = false) {
  if (busy || !mode) return;
  busy = true; buttons(true); $("status").textContent = "Working…";
  $("receipt").textContent = "";
  $("resources").textContent = "";
  try {
    const data = await request("/converter/" + op, payload);
    $("status").textContent = [data.status, data.route, data.observation_state,
      data.provisional ? "Provisional — not confirmed" : null].filter(Boolean).join(" · ") || "Done";
    if (registry) $("registry-result").textContent = JSON.stringify(data, null, 2);
    if (op === "run") appendTurn(payload.prompt,
      data.result?.text || ("No generated text · " + (data.status || data.route || "No output")),
      [data.status, data.route, data.observation_state, data.result?.stop_reason,
        data.provisional ? "Provisional — not confirmed" : null].filter(Boolean).join(" · "));
    if (mode === "gguf") {
      if (data.inspection) showInspection(data);
      if (data.brain_sha256) {
        $("brain-output").textContent = "Verified Brain SHA-256: " + data.brain_sha256 +
          " — in Start Center choose Use Brain · C17 or Use Brain · Hybrid, then confirm the separate Chat profile to open it. No original GGUF required. For CLI-only use, restart explicitly with this digest.";
        inspection = null; $("rights-controls").hidden = true; $("target-state").textContent = data.target_state;
      }
    }
    const {result, ...details} = data;
    $("receipt").textContent = JSON.stringify(details, null, 2);
  } catch (e) {
    $("status").textContent = e.message;
    if (op === "run") appendTurn(payload.prompt, "REFUSED · " + e.message);
    if (mode === "gguf") {
      inspection = null; $("rights-controls").hidden = true;
      $("target-state").textContent = "Inspect again before retrying.";
    }
  }
  finally { busy = false; buttons(false); }
}
$("export-diagnostics").onclick = async () => {
  if (busy || !mode) return;
  try {
    const response = await fetch("/converter-diagnostics", {
      headers:{"X-BCE-Session":token}, cache:"no-store"
    });
    if (!response.ok || !(response.headers.get("Content-Type") || "").startsWith("application/zip"))
      throw new Error("Diagnostic export unavailable");
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href=url; link.download="BCE-diagnostics.zip";
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url),1000);
    $("status").textContent="Redacted ZIP prepared for download.";
  } catch(e) { $("status").textContent=e.message; }
};
$("clear").onclick = () => { transcript.length = 0; $("result").textContent = ""; };
$("validate").onclick = () => call("validate", {});
$("run").onclick = () => call("run", {prompt: $("prompt").value, limit: Number($("limit").value),
  persist: mode === "hybrid" && $("persist").checked});
$("activate").onclick = () => { if (confirm("Activate the selected Brain in this profile?")) call("activate", {confirm:true}); };
$("registry").onclick = () => call("registry", {}, true);
for (const op of ["rollback", "invalidate"]) {
  $(op).onclick = () => { if (confirm(op + " the selected Brain revision?")) call(op, {revision:Number($("revision").value), confirm:true}); };
}
$("inspect").onclick = () => { inspection = null; $("brain-output").textContent = ""; call("inspect", {}); };
$("confirm-rights").onclick = () => {
  if (inspection && $("attest").checked) call("confirm-rights", {
    inspection: inspection.inspection, evidence: inspection.rights_evidence_digest,
    attestation: "I reviewed the source evidence and authorize local conversion only."
  });
};
$("revoke-rights").onclick = () => {
  if (inspection && confirm("Revoke local conversion rights?"))
    call("revoke-rights", {inspection: inspection.inspection, confirm:true});
};
for (const op of ["convert", "resume", "recover"]) {
  $(op).onclick = () => {
    if (inspection && confirm(op + " the CLI-selected destination using the reviewed source?"))
      call(op, {inspection:inspection.inspection, grant:inspection.rights_grant_id, confirm:true});
  };
}
(async () => {
  buttons(true);
  try {
    const data = await request("/converter-state"); mode = data.mode;
    $("mode").textContent = data.engine + " · " + data.scope;
    $("dashboard-summary").textContent = mode === "gguf" ? "Selected GGUF · Inspect → review local rights → convert. Chat requires a separately verified Brain." : (mode === "hybrid" ? "Verified Brain session · Hybrid requires explicit activation; no original GGUF required." : "Verified Brain session · C17 Chat; no original GGUF required.");
    $("primary-task").textContent = mode === "gguf" ? "Inspect & Convert" : "Open Chat";
    $("brain").textContent = "SHA-256: " + (data.brain_sha256 || data.source_sha256);
    if (mode === "gguf") {
      $("selected-heading").textContent = "Selected GGUF";
      $("generate-panel").hidden = true; $("validate").hidden = true;
      $("gguf-panel").hidden = false;
    }
    $("profile").textContent = data.profile + " · " + data.budget_mib + " MiB array budget";
    if (mode === "hybrid") for (const id of ["hybrid-help", "persist-label", "registry-panel"]) $(id).hidden = false;
    selectView("dashboard");
    buttons(false);
  } catch (e) { $("status").textContent = e.message; }
})();
