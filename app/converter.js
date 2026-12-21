"use strict";
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="bce-session"]').content;
let mode, busy = false;
function buttons(disabled) { document.querySelectorAll("button").forEach(b => b.disabled = disabled); }
async function request(path, body) {
  const headers = {"X-BCE-Session": token};
  const options = {headers, cache: "no-store"};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    options.method = "POST"; options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    $("receipt").textContent = JSON.stringify(data.receipt || {}, null, 2);
    throw new Error(data.error || "Request refused");
  }
  return data;
}
async function call(op, payload, registry = false) {
  if (busy || !mode) return;
  busy = true; buttons(true); $("status").textContent = "Working…";
  if (op === "run") $("result").textContent = "";
  $("receipt").textContent = "";
  try {
    const data = await request("/converter/" + op, payload);
    $("status").textContent = [data.status, data.route, data.observation_state,
      data.provisional ? "Provisional — not confirmed" : null].filter(Boolean).join(" · ") || "Done";
    if (registry) $("registry-result").textContent = JSON.stringify(data, null, 2);
    if (op === "run") $("result").textContent = data.result?.text || data.status || data.route || "No output";
    const {result, ...details} = data;
    $("receipt").textContent = JSON.stringify(details, null, 2);
  } catch (e) { $("status").textContent = e.message; }
  finally { busy = false; buttons(false); }
}
$("validate").onclick = () => call("validate", {});
$("run").onclick = () => call("run", {prompt: $("prompt").value, limit: Number($("limit").value),
  persist: mode === "hybrid" && $("persist").checked});
$("activate").onclick = () => { if (confirm("Activate the selected Brain in this profile?")) call("activate", {confirm:true}); };
$("registry").onclick = () => call("registry", {}, true);
for (const op of ["rollback", "invalidate"]) {
  $(op).onclick = () => { if (confirm(op + " the selected Brain revision?")) call(op, {revision:Number($("revision").value), confirm:true}); };
}
(async () => {
  buttons(true);
  try {
    const data = await request("/converter-state"); mode = data.mode;
    $("mode").textContent = data.engine + " · SOURCE ONLY / HOLD REFERENCE";
    $("brain").textContent = "SHA-256: " + data.brain_sha256;
    $("profile").textContent = data.profile + " · " + data.budget_mib + " MiB array budget";
    if (mode === "hybrid") for (const id of ["activate", "persist-label", "registry-panel"]) $(id).hidden = false;
    buttons(false);
  } catch (e) { $("status").textContent = e.message; }
})();
