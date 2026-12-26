# ANN Mission Control — local usage

One canonical ledger: `docs/ann/brain.json`. The GitHub-readable [Mission Control](MISSION_CONTROL.md) is generated from it, never edited manually. Work from the ANN branch and repository root. Python standard library for memory operations; existing pinned GMM environment for source retrieval.

## Read and work

```powershell
python docs/ann/brain.py queue
python docs/ann/brain.py show ANS-03
python docs/ann/brain.py search "neural"
python docs/ann/brain.py traverse ANS-03
python docs/ann/brain.py status ANS-03 in_progress
```

The Markdown lanes and JSON queue derive from task states and directed task-to-task dependencies. A task with unfinished prerequisites appears in Waiting unless explicitly blocked or parked. Non-task links are associations, not prerequisites. Completing a task with unfinished dependencies, task cycles, missing and duplicate links are rejected.

## Add and relate

Example commands, with a unique ID and an explicit immutable source anchor. Review before publishing public project memory; no secrets or private chat records.

```powershell
python docs/ann/brain.py add I-002 idea active "Evaluate an ANN scheduling hypothesis" --source-commit (git rev-parse HEAD) --source-path docs/ann/CHECKPOINT.md --link ANS-03
python docs/ann/brain.py add N-003 note active "Record observed limitation" --source-commit (git rev-parse HEAD) --source-path docs/ann/CHECKPOINT.md --link ANS-03
python docs/ann/brain.py link I-002 N-003
python docs/ann/brain.py unlink I-002 N-003
python docs/ann/brain.py status I-002 parked
```

Other types are task, decision and evidence; specify the valid status for each. The source must resolve to a local immutable Git file blob. The source reference is provenance, not validation of the claim. An idea can be approved or parked; add a separate task or decision and link it when adopted. Preserve original IDs/claims; no destructive delete or arbitrary content rewrite. New claims are separate records and prior records may be superseded/staled with status where applicable.

## Retrieve and recover

```powershell
python docs/ann/retrieval.py decision ANS-03 --budget 4096
python docs/ann/retrieval.py macro docs/ann/brain.py --budget 4096
python docs/ann/retrieval.py micro docs/ann/brain.py --symbol queue --budget 4096
python docs/ann/brain.py mission --check
python docs/ann/brain.py mission --write
```

Retrieval requires committed memory and fresh G01/G02 for macro/micro. Git lookups request no lazy fetch by default (verified on Git 2.56.1; Windows runtime not qualified). Missing historical source is labeled, never silently downloaded as part of retrieval. A newly edited ledger must be committed before retrieval; no auto-commit or push.

All mutations regenerate Mission Control. Use one writer at a time; each file replacement is atomic but the two files are not transactional as a pair. If interrupted after ledger write, `mission --write` repairs the derived view. Verify `mission --check` before publishing. No browser server, database, separate task index, timer, or agent ownership lock. The Markdown view is the minimal interface; CLI is the write path.
