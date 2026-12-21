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
