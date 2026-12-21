# B03 reviewed distribution — source-only, inert

`b03-reviewed-distribution.yml.in` is JSON-form YAML, intentionally outside
`.github/workflows`. It is not a GitHub Actions workflow, a runner request, a
build, or permission to activate one. Do not copy/rename into an active workflow
without a separate owner decision and review. Historical one-time workflows
remain unchanged. The new route uses only a prebuilt, externally reviewed
candidate; no compilation, discovery, dependency download, upload, publish,
merge or release step is provided.

## Future authorized use

The template assumes an isolated, pre-provisioned Windows x64 runner with the
dedicated label `bce-b03-reviewed`, a clean full development checkout, an externally
reviewed local staging directory and a pinned CPython 3.12 gate interpreter.
No runner, environment, accounts, credentials or variables are provisioned by
B03. This runner choice keeps the future prebuilt handoff local; it does not
assume a hosted runner has the staging inputs. A hosted implementation needs a
separately approved input acquisition/custody design.

Before any activation an independent owner/reviewer must configure a protected
environment named `bce-b03-reviewed-distribution` with appropriate approval
controls, restricted runner access and these trusted environment values (not
self-derived from the staged data):

- `BCE_B03_REVIEWED_ROOT`: absolute local external stage path.
- `BCE_B03_GATE_PYTHON`, `BCE_B03_GATE_PYTHON_SHA256`: absolute reviewed
  interpreter path and SHA-256; verify before invoking it.
- `BCE_B03_APPROVED_PLAN_SHA256`, `BCE_B03_APPROVED_EVIDENCE_SHA256`,
  `BCE_B03_APPROVED_PROVENANCE_SHA256`: independently reviewed canonical JSON
  document identities. No example/hash placeholder is an approval.

If separately activated, use the exact filename
`.github/workflows/bce-b03-reviewed-distribution.yml`. Only dispatch on
`development/bce-llm-converter` in AcoBenny/BCE-Studio, first attempt. The
workflow uses read-only repository permissions, fixed ref, pinned checkout
action, no persisted credentials, no checkout cleaning, no retry or cancellation
of an active run. The entry validates the actual runner-provided context
(including workflow ref and SHA) and matches the reviewed source commit.
Any inability to prove the context, clean full checkout or independent
approval is HOLD; do not weaken the gate. The named environment's actual
protection and GitHub dispatch availability are NOT_RUN.

## Staging contract

The reviewed stage must be outside the repository. Exact initial entries:

```text
plan.json
evidence.json
provenance.json
inventory.json
inputs/
evidence/
payload/
BCE-Installer.exe
```

All input roots and manifest paths are checked using existing C25 containment
and file identity policy. `plan.json` and `evidence.json` are the canonical
schemas from `build_governance.py`: reviewed branch/commit/dispatch, pinned
external Python/NumPy/PyInstaller/BLAS/VC runtime/Tk/admission/rights artifacts,
and each required gate's exit-zero result plus exact evidence bytes and SHA-256.
`inventory.json` is the C25 reviewed payload inventory. The provenance schema
`BCE-B03-PREBUILT-PROVENANCE-1` has the exact fields:

| Field | Binding |
|---|---|
| repository, branch, source_commit | Fixed repository/ref and actual dispatch SHA |
| plan_sha256, evidence_sha256 | Externally approved documents |
| inventory_sha256, wrapper_sha256 | Reviewed prebuilt output identities |
| gate_python_sha256, checkout_action_sha | Reviewed gate interpreter and pinned checkout action |
| producer | Object with kind WINDOWS_NATIVE_OFFLINE or WINDOWS_GITHUB_ACTIONS, and reviewed producer id |
| scope | EXPERIMENTAL_HOLD_REFERENCE |

The producer claim, findings and independent admission are supplied and
reviewed externally; matching SHA-256 values do not establish their truth or
authorization. No synthetic evidence or observed runtime hash can substitute
for an independent approval. The template does not acquire or install the
inputs; a missing/altered input is HOLD.

## Single entry and result

`distribution_entry.py --stage ABSOLUTE_STAGE --check-only` is read-only and
checks the reviewed plan, gate evidence bytes and C25 payload without assembly.
It requires the same future approved dispatch context and interpreter.
`--assemble-reviewed` explicitly calls the existing reviewed C25 handoff,
after verification and cooperative kernel lease; then verifies the resulting
candidate readback. A successful handoff writes only a new `candidate/` and
`distribution-receipt.json` (plus the persistent lease), with hashes of the
candidate, manifest, inventory, wrapper and external approvals/dispatch
context. Receipt is EXPERIMENTAL_HOLD_REFERENCE / NOT_RELEASED, not an external
approval of the observed candidate. Nothing is uploaded or published.

Existing candidate/receipt, unknown staging entries, linked paths, hidden index
entries, ignored checkout files, tampered evidence, or invalid readback refuse.
Any interrupted candidate is preserved for external review. No automatic
cleanup or recursive deletion. This is a cooperative reviewed runner contract,
not adversarial runtime attestation or native filesystem qualification.

## Evidence

Six new local synthetic policy/entry tests PASS. They check template
restrictions, dispatch identity, real plan/evidence checks in read-only
preflight, approval/tamper refusals, hidden source refusal, and one gated
assembly/readback/receipt with spies (no actual package). No earlier tests
replayed, no CI, actual Windows, execution of workflow, build, assembly,
independent qualification, release or Stable. Those remain NOT_RUN/OPEN.
