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
If unavailable, PARK refresh as NOT_RUN and continue with direct source reads;
do not query a stale graph as if it were current.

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
