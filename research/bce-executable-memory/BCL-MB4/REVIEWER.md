# MB4 independent evaluator

The independent reviewer owns the cases, gold, disclosure audit and verdict. Before sharing any evaluation inputs, verify the published research commit, the bytes of `FREEZE.json` and the candidate identities in it. Use the exact native executable and cached local CPU Qwen3 weights specified in the checkpoint. A different executable, scorer, rubric, prompt, model or configuration requires a fresh freeze before exposure.

## Author and seal the corpus

1. Prepare UTF-8 `cases.jsonl`, `gold.jsonl` and `learning.json` in private reviewer storage. Use the field names in `protocol.py` and the schema examples in `development.py`. The latter are visible development fixtures and must be excluded from the holdout. Use unique IDs `case001` through `case120` and the quotas in the checkpoint. Declare eligibility, expected statuses, source scope, mutation policies and proof/lifecycle invariants up front.
2. Derive gold separately with an exact-rational electrical oracle and directed graph oracle independent of the benchmark code. Review contradiction, revocation, restoration, evidence gaps and budget cases manually. Group related paraphrases and variants, split both entities and structural families from training, and document the normative treatment of units and ambiguity. Audit input text, filenames and metadata for answer leakage. A language input carries the question and raw premises. Its formal reference goal belongs solely in gold.
3. Use a closed learning packet with the approved starting rules `ohm-current`, `reach-direct` and `reach-recursive`, one reviewed acquisition `power-v1`, disjoint seed facts and up to two supported macro goals. Keep model-only context comparable with the relevant reviewed premises and ordered synthetic updates. Any hybrid extraction stays within the exact reviewed catalog and matching source digest. Mark unsupported capabilities before execution.
4. On a checkout of the published freeze, seal the three inputs below. Record the SHA-256 of the resulting seal in the private reviewer log before transfer. Send only the `input-only` directory to the operator. Keep originals and gold on a separate offline machine or under a reviewer-only OS account inaccessible to the runner. The harness checks the input directory and digest and has no gold argument. Storage access control is enforced by the reviewer.

```powershell
python -B review_packet.py --cases $Cases --learning $Learning --gold $Gold --out $InputOnly --published-commit $PublishedCommit --reviewer $Reviewer --declaration $Relationship
```

Run the command from this folder. Supply the actual reviewer identity and relationship declaration in private. The seal contains them and must stay private.

## Run and score

On Windows, run from the frozen checkout with an existing qualified engine, an existing Ollama executable and the verified local cache. Point scratch outside the checkout and all installed workspaces. Keep other benchmark jobs stopped.

```powershell
python -B qualify.py --exe $QualifiedEngine --work $Scratch --ollama $Ollama --cache $ModelCache --input $InputOnly --published-commit $PublishedCommit
```

Keep the original `rows.jsonl` and `run-seal.json` plus closed case databases, proof artifacts and raw local logs. Transfer the sealed run and the input packet privately to the reviewer. On the frozen offline reviewer checkout, from a reviewer-only working directory, score using the retained gold. Set `$Scorer` to the absolute path to the frozen `score.py`.

```powershell
python -B $Scorer --run $SealedRun --input $InputOnly --gold $Gold --out $PrivateScore
```

The score joins the predeclared rows and rechecks native proof and mutation evidence. Inspect any unverifiable receipt, model partial result, policy-limit stop or coverage warning. Compare first-pass completed exact pairs on the same host, separate timing strata and wall costs, and retain all denominators. A development pass establishes only readiness for reviewer-run qualification. Keep any result from a compromised or failed run. A repair after exposure needs a new freeze and a fresh independent holdout for affected claims.

## Verdict

Fill `verdict.template.json` only after independently reviewing the sealed inputs, gold, receipts, comparison and disclosure risks. Bind the exact published commit and SHA-256 digests of the freeze, input seal, gold, run seal and private score. Sign the completed bytes using an existing offline signing method and retain the detached signature, signer fingerprint and private originals. An independent pass requires sufficient eligible coverage, all five arms accounted for, intact provenance, demonstrated restart/restore and zero false verification or unauthorized mutation. An incomplete comparison remains on hold. Publish only consented, redacted aggregate counts and digests, with limitations. Keep evaluation cases, gold, seeds, reviewer-private metadata, raw logs and machine paths off GitHub.
