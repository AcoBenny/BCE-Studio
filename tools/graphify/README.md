# BCE Graphify Local — G01

Development tooling only; not a BCE runtime dependency. Use the existing
`development/bce-llm-converter` branch. The checked-in snapshot was produced
with official `graphifyy==0.9.132` (PyPI; Graphify-Labs/graphify). Policy records
the upstream wheel's published SHA-256 and source revision; the downloaded
wheel bytes were not independently attested. Python 3.12 was used for G01.

## Local setup (once)

From the repository root, create a separate environment outside the tracked
tree; no build, CI, provider account, API key, or hosted service is required.
For example, with uv already installed:

```sh
uv venv --python 3.12 ../bce-graphify-venv
uv pip install --python ../bce-graphify-venv/bin/python --only-binary=:all: -r tools/graphify/requirements.txt
../bce-graphify-venv/bin/python tools/graphify/g01.py check
```

On Windows use `..\bce-graphify-venv\Scripts\python.exe` instead of the Unix
Python path. Windows installation/runtime qualification is NOT_RUN.

## Before editing: Graph First + Impact First

Using the environment's Python:

```sh
python tools/graphify/g01.py check
python tools/graphify/g01.py query "Arena launch and service" --seed app_launch_run
python tools/graphify/g01.py impact app_arena_service_server
```

Open exact source files/lines for candidate paths and reverse dependencies.
Read `docs/graphify/INDEX.md` and `ACTIVE_MAP.md` selectively if local CLI is
unavailable. The verified initial query found the launch path, service server,
workspace session and readiness logic. Impact found callers in app/launch.py.
Static links (including INFERRED) are leads, not correctness or runtime proof.
CSS has no modeled nodes for five admitted files; dynamic imports, runtime
routing, external nodes, and excluded formats need direct source inspection.

## After a committed code change: Freshness Guard

```sh
python tools/graphify/g01.py refresh
python tools/graphify/g01.py check
python tools/graphify/test_g01.py -v
```

Refresh indexes only eligible committed ordinary source blobs in app/, research/
and tools/ (excluding the G01 tooling itself), using the explicit extension
allowlist in policy.json. It checks Git blob identities and rejects dirty
admitted sources, unsafe paths and stale or corrupt snapshots. Documentation,
JSON/config, HTML, archives, binaries, model/data files, credentials, untracked
files and the graph output are not inputs. No semantic extraction or labeling:
local code-only extract and no-label clustering; the report must show zero
semantic input/output tokens. Subprocesses use an isolated staging directory
and a reduced environment without inherited provider credentials.
Unchanged fingerprints skip extraction, including graph-only commits; a
changed source inventory currently triggers full extraction, not per-file
incremental updates. No automatic git commit or hooks: review and commit
generated artifacts deliberately, only on the allowed development branch.
If unavailable, use exact source reads and follow the mandatory sync gate below; do not query a stale graph as current.

## Evidence

- `docs/graphify/receipt.json`: producer, source commit, admitted inventory
  digest, counts, graph digest and artifact hashes (receipt published last).
- `inputs.json`: exact path, Git mode and blob SHA for each admitted file.
- `graph.json.gz`: lossless compressed native graph; checked before queries.
- `GRAPH_REPORT.md`: native local clustering report; `INDEX.md` and
  `ACTIVE_MAP.md`: file coverage and active component symbol lookup.
- 595 admitted files, 590 with modeled nodes; 7,922 graph nodes, 23,710
  raw multigraph links (22,508 extracted, 1,202 inferred). Zero semantic tokens.
- Seven focused local G01 tests PASS on Python 3.12. This is not a BCE build,
  runtime, historical qualification replay, or certification.

Official project: https://github.com/Graphify-Labs/graphify
Package: https://pypi.org/project/graphifyy/0.9.132/

## G02 — micro intelligence

```sh
python tools/graphify/g02.py check
python tools/graphify/g02.py file app/arena_service.py
python tools/graphify/g02.py impact app/arena_converter.py
python tools/graphify/g02.py refresh
python tools/graphify/test_g02.py -v
```

G02 adds Python qualified definitions, line/column ranges, parameters, imports,
calls and assignment bindings from independent stdlib AST, JavaScript functions
and anonymous callbacks from pinned Tree-sitter, and HTML IDs/assets plus
selected configuration keys/path references. Other languages retain native G01
symbols. No arbitrary literal values, configuration values or source bodies are
copied into facts. No source is executed. Explicit route/DOM/adapter matches
are candidates, not runtime resolution; computed dispatch, reflection and
indirect dependencies still require source inspection. Coverage counts Python
classes/functions matched by name and definition/decorator line against G01;
unmatched definitions are listed, not asserted to be absent in every form.

The G02 receipt binds the extractor, committed inventory, G01 graph digest and
all generated artifacts. A verified previous receipt allows per-file reuse by
path, mode and Git blob identity. Additions/changes are parsed; removed files
are discarded; all cross-file links and coverage are reconstructed globally.
If the extractor changes or the cache is invalid, re-extract. G01 stays canonical
and still performs a full native extraction when its code inventory changes.
Neither refresh runs CI or invokes a semantic API. The GitHub-readable sharded
symbol index is separate from compressed complete facts. The CLI exposes facts
and direct file-level dependencies; G01 impact remains available for deep node
traversal. All outputs are under docs/graphify/g02; commit them together.

## Graphify Mandatory Sync — owner mandate 2026-12-23

- A source batch is not DONE until both G01 and G02 checks pass against the actual committed admitted blob inventories and the graph artifacts are durably published on the same development branch. A documentation/graph-only commit does not require extraction when both checks pass.
- Local first: exact committed checkout, pinned requirements; run `python -B tools/graphify/g02.py refresh`, then both checks, commit only docs/graphify, and verify remote HEAD/inventory. G01 re-extracts its code-only graph on change; G02 reuses unchanged per-file facts and rebuilds global candidate links. No semantic API.
- If local is unavailable, the owner authorizes the existing public-repository standard Ubuntu Graphify workflow only, free compute, no paid fallback, no artifacts/cache purchase. Source commits using [skip ci] suppress Graphify too; immediately make a separate non-skip commit changing only `docs/converter/graphify-refresh.request` to identify the exact source SHA. If already stale, request once. Do not start another source batch before successful graph custody and readback. Ordinary non-skip source pushes trigger the existing workflow directly; do not send a duplicate request for a running refresh.
- Check run outcome, graph-only fast-forward and both receipts against final source inventory (not simple HEAD equality because graph and checkpoint commits do not change indexed source). If the graph run fails or is unavailable, mark GRAPH_SYNC_HOLD, report actual reason, do not claim DONE or repeat unchanged retries. No paid compute, builds, merge or Stable authorization. Graph-only commits never trigger indexing. Direct source inspection remains required for correctness; graph links are not runtime evidence.
