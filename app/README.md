# BCE Arena — integrated symbolic source

B02.1 on converter development branch. Arena is a bounded explicit-symbolic workspace, not a model converter, neural generation backend or automatic-learning service. The historical Arena pins at 99569371ab00f5e075b3dffb850b1f3192a02ae9 are reused exactly: 25 identical source blobs already existed; only four missing BCE-022-R2 modules are imported. The license/notice files are historical source notices, not evidence of a current package or clearance.

## Run with existing Python (no build)

Create an empty workspace directory outside the repository/application. From this checkout run:

```
python -B app/launch.py --data PATH_TO_EXISTING_WORKSPACE --engine reference
```

The launcher verifies the 29 source pins, opens the managed `arena-v1` subdirectory, starts the existing R2 Store and loopback HTTP service, checks the authenticated UI/state endpoint, then opens the browser. The B01 C25B installer uses precisely `app/launch.py --data ... --engine ... --no-browser --port 0` and waits for BCE READY. A native executable is optional and must be explicitly selected; missing/rejected native does not fall back. Native Windows qualification NOT_RUN. `--selftest --engine reference` uses only a disposable workspace and cannot accept --data. Ctrl+C stops the foreground service.

## Route → engine → storage contract

| UI | Service operations | Existing authority / storage |
|---|---|---|
| Knowledge/import | /state, /preview, /commit, /query, /revoke | R2 Store, canonical explicit facts/rules, snapshot proof and declared provenance; immutable SQLite revisions + CURRENT |
| Evolution | /navigate, /inspect-cell, /history, /restore-preview, /restore, /export | revision-bound derived index, ancestor restore with digest and confirmation; no converter profile restore |
| Cognition | /page, /clues, /execute | bounded R2 composition on disposable snapshots, exact proof/witness; no automatic admission |
| Imagination | /imagine, /imagination-state | isolated hypothetical snapshots; must leave base revision/bytes unchanged |
| Plasticity | /plasticity-state, /consolidate-preview, /consolidate, /reuse, /cascade-preview, /cascade, /bundle-preview, /bundle-import, /plasticity-export | explicit revision/digest/rights confirmation and R2 staged publish; no automatic learning |

/arena-info exposes the explicit scope and mode, not data. All inherited authorization, origin, schema and approval checks remain; unknown routes (including converter/model/profile routes) are denied before dispatch. Existing two page-session token families are preserved. Theme overlay is served dynamically using exact existing BCE-023 assets; raw research sources remain unchanged. No browser rendering validation was done.

## Storage and source layout

A separate marked arena-v1 store is created only under the explicitly supplied existing workspace. No implicit adoption or migration of legacy stores. C25B kernel lease plus a managed session receipt permits removal of only a receipted empty legacy writer lock after process exit. Concurrent launcher rejected. Unowned/linked entries, nonempty or unreceipted writer lock, unknown leftover staging directories and invalid revisions fail closed; manual review, no recursive cleanup. This is a cooperative managed-launcher contract, not hostile local-account or native filesystem qualification.

Future authorized packaging can call assembly.attach_arena_application and attach_arena_installer on a fresh payload and independently review the full C25B manifest. Application sources are raw pinned bytes; theme added only on responses. No runtime/native binaries or actual package were prepared. Source-layout and installed-source-layout fixture verified with existing host Python, not the Windows embedded runtime.

## B02.2 — explicit source-only C17 and hybrid modes

The symbolic mode above is unchanged; C25 installed candidate remains symbolic, with no new package or C19 admission. In an existing checkout with Python 3.12 and NumPy already installed, select a trusted local `.bcebrain` and independently known SHA-256. The Brain must be outside the chosen workspace; no HTTP path, model upload, download, conversion, generic CLI, profile restore/export, finite C18, GPU, or automatic migration route is exposed.

```sh
python -B app/launch.py --data PATH_TO_EXISTING_WORKSPACE --product-mode c17 --brain ABSOLUTE_BCEBRAIN_PATH --brain-sha TRUSTED_SHA256 --profile alpha --create-profile --budget-mib 4
python -B app/launch.py --data PATH_TO_EXISTING_WORKSPACE --product-mode hybrid --brain ABSOLUTE_BCEBRAIN_PATH --brain-sha TRUSTED_SHA256 --profile alpha --create-profile --budget-mib 4
```
Omit `--create-profile` on subsequent launches; match its budget. Do not supply `--engine` for these CPU source-only modes. The separate marked `arena-c17-v1` and `arena-hybrid-v1` directories have cooperative C25B kernel leases; existing unknown entries or linked paths are preserved/refused. Profiles use the existing C20 settings and H3 registry validation, never the symbolic store or the legacy HOME. New profile creation is explicit; a failed Brain validation can leave the explicitly created empty profile for inspection/reuse. No files automatically deleted.

| Mode | UI and authenticated routes | Authority |
|---|---|---|
| c17 | Verify Brain, Generate; /converter-state, /converter/validate, /converter/run | C20 load + C17 run, existing custody, resource plan, CPU-only, no registry/persistence |
| hybrid | Same plus explicit activate, registry, rollback, invalidate; persistence opt-in unchecked by default | C20 run C19 + H1 generation-bound revision, H2 provisional/conflict/exact observations, H3 profile/registry/caps, H4 internal exploratory counters |

Only the CLI-selected Brain/profile and fixed route can be used. The existing R2 loopback transport, Origin/session/CSP checks are reused without a symbolic Store. All other routes fail closed. No result is verified truth; no automatic copy into symbolic memory. Receipt redaction reuses C20; local terminal text is displayed via textContent. Confirm revisions explicitly; only the selected Brain's text revision may be rolled back/invalidated. No C19 fallback in C17 or when C19 is refused. Twenty converter module source pins checked before import. Native Windows, real-model/independent evidence, browser rendering and installed converter payload are NOT_RUN/OPEN. Four new Linux source integration tests PASS with the existing tiny synthetic Brain only. No historical replay, CI or build.

## B02 product completion — explicit GGUF preparation (source only)

```sh
python -B app/launch.py --data PATH_TO_EXISTING_WORKSPACE --product-mode gguf --source ABSOLUTE_GGUF_PATH --source-sha TRUSTED_GGUF_SHA256 --target ABSOLUTE_NEW_BCEBRAIN_PATH --profile alpha --create-profile --budget-mib 4
```
Source and destination are selected locally at launch; the destination must be outside the repo and managed workspace. Omit create-profile when reopening. The independent marked `arena-gguf-v1` profile never opens the symbolic or C19 store. Inspect fully (trusted SHA match); review the existing catalog evidence and exact local-only rights attestation; explicitly convert, resume an existing reviewed checkpoint, or validate a published Brain through existing C20/C14 methods. On refusal inspect again. No automatic conversion, no HTTP path parameters, no arbitrary rights grant, no profile restore/CLI, no model upload/download or publishing. The same profile retains local rights across restart; unknown/linked profile or checkpoint entries are refused/preserved. Recovery verifies source, plan and target without deleting stage links; if a second link remains, generation admission still requires manual custody review (C17 expects an ordinary one-link file). After verified conversion, restart Arena in c17 or hybrid mode using the selected target and returned Brain SHA; no implicit generation admission. Windows/real-model/browser rendering and actual conversion/resume/recover execution NOT_RUN; four focused Linux tests PASS covering real synthetic GGUF inspection/rights/restart/revocation + real HTTP and conversion/recovery dispatch spies only (no container build). The installed C25 candidate remains unchanged.

## Local Start Center (source-only UX completion)

```sh
python -B app/start_center.py
```

With the existing Python runtime (Tk and NumPy for converter modes), choose
one explicit Arena mode, an existing separate workspace and, if applicable,
a local Brain/GGUF, independently trusted SHA-256, profile, profile budget,
and fixed GGUF destination. New profile creation is unchecked by default.
Native never falls back to reference. The Start Center never calculates a
trusted digest, downloads/installs a model, converts without an existing
approved browser action, or exposes an additional HTTP route. It launches
the existing `launch.py` in a fresh isolated Python process and rechecks the
authenticated readiness endpoint for the selected mode and digest before
opening the browser. Stop/close requests cooperative shutdown over a private
parent pipe (EOF also handles parent exit); a current synchronous request
must finish before Store/profile closure. No automatic retry or forced
termination. Slow or blocked operation remains stopping/HOLD for manual
review, not success. No settings/paths are persisted by the launcher.
This is source-only; C25 installed candidate, package manifest/assembly,
existing shortcut arguments and active workflows are unchanged. Linux
source tests cover actual reference/C17 startup and shutdown with synthetic
fixtures; native Windows, desktop widget rendering and physical acceptance
NOT_RUN. No actual conversion, inference or build.
