"use strict";
// Never replace unchanged report DOM text during the 700 ms polling loop.
function stableReportText(id, value) {
  const node = document.getElementById(id);
  if (node.textContent !== value) node.textContent = value;
}
function reportUI(s) {
  const paths = {gguf: s.brain.report || "", lab: s.lab.report || "", native: s.native_report || ""};
  for (const scope of ["gguf", "lab", "native"]) {
    const group = document.getElementById(scope + "ReportActions");
    group.hidden = !paths[scope];
    group.querySelectorAll("button").forEach(b => b.disabled = !paths[scope] || b.dataset.copyBusy === "1");
    const field = document.getElementById(scope + "ReportPath");
    if (field.value !== paths[scope]) field.value = paths[scope];
  }
}
async function copyReportText(text) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch (_) {
    const field = document.getElementById("reportCopyFallback");
    document.getElementById("reportFallbackPanel").hidden = false;
    field.value = text; field.focus(); field.select();
    try { if (document.execCommand("copy")) return true; } catch (_) {}
    return false;
  }
}
function downloadDiagnostic(r) {
  const url = URL.createObjectURL(new Blob([r.text], {type:"application/json"}));
  const a = document.createElement("a"); a.href = url; a.download = "BCE-startup-diagnostic.json";
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
async function reportAction(button) {
  const scope = button.dataset.reportScope, action = button.dataset.reportAction;
  const notice = document.getElementById(scope === "all" ? "allReportNotice" : scope + "ReportNotice");
  button.dataset.copyBusy = "1"; button.disabled = true;
  try {
    const r = await call("/report/action", {scope, action});
    if (action === "open") notice.textContent = "Director deschis în Explorer.";
    else if (action === "diagnostic") { downloadDiagnostic(r); notice.textContent = "Diagnostic pregătit pentru descărcare. Verifică Downloads și conținutul înainte de trimitere."; }
    else if (await copyReportText(r.text)) notice.textContent = "Copiat. Poți lipi direct în conversație.";
    else notice.textContent = "Text pregătit în caseta de copiere de mai jos. Apasă Ctrl+C.";
  } catch (e) { notice.textContent = e.message; }
  finally { delete button.dataset.copyBusy; button.disabled = false; }
}
document.querySelectorAll("[data-report-action]").forEach(b => b.addEventListener("click", () => reportAction(b)));
document.getElementById("reportFallbackClose").addEventListener("click", () => {
  document.getElementById("reportFallbackPanel").hidden = true;
  document.getElementById("reportCopyFallback").value = "";
});
