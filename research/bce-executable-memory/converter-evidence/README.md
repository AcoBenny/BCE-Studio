# BCE converter: durable evidence custody (AGF, 2026-12-16)

Parent `3c408656d19e525b21cbf92637541ca339c2db42`. Owner-authorized archival consolidation only, not a new experiment, qualification, or admission. Branch: `development/bce-llm-converter`.

## What is here

* [MANIFEST.json](MANIFEST.json): identities, byte counts, SHA-256, Git blob IDs, all ZIP member SHA-256, source/receipt inventory and original Actions artifact IDs, expiry and digests. No Library access required.
* [SHA256SUMS](SHA256SUMS): SHA-256 of every archive or binary part, existing source archives and decoded logs in the repository. Paths relative to repository root.
* [archives/](archives/): exact original available owner ZIPs, not re-generated experiments; larger MCC006 and MCC008 raw ZIPs are stored as ordered exact binary parts (196608 bytes per full part), to avoid API payload constraints. The manifest contains the original whole ZIP SHA-256, exact lengths, part order and hashes.
* [verify.py](verify.py): Python 3.10+ standard-library verification and optional exact ZIP restoration. No model dependencies, network, extraction of executable ZIP members or source execution.

25 owner archives recovered, three already exact Git objects, 22 newly preserved (3,461,931 bytes, excluding metadata/logs). Eleven existing Git archives independently fetched and verified against their Git blob IDs and historical SHA-256. Total 33 different historic archives; 5 exact Actions archives verified against current Actions artifact metadata before expiration. All 13 members of the MBC raw-observations derivative match the full MBC original bytes. UCA-002A/C/D/E/F and AHCL originals recovered. MCC001 and MCC005 fixture archive whole-file SHA-256 newly recorded here; historical member hashes match, not a retroactive proof of whole-archive provenance. Existing source and results in UCA-002B and original UCA-003A are preserved as existing Git files. No prior results overwritten. Twelve public Actions job logs (including the failed UCA-002B preflight and MCC008 serialization failure) are preserved as API-decoded UTF-8 logs in a fresh ZIP, not the original server's log ZIP. GitHub-masked Authorization lines remained masked; common credential-pattern/path/ZIP CRC screens checked, not independent security review.

## Recovery, without Actions or ChatGPT

From a checkout of this branch at the consolidation commit or a descendant retaining these files, use repository root as the working directory:

```sh
python research/bce-executable-memory/converter-evidence/verify.py
python research/bce-executable-memory/converter-evidence/verify.py --restore ./bce-original-archives
sha256sum -c research/bce-executable-memory/converter-evidence/SHA256SUMS
```

The restore command writes original named owner ZIPs, checks all original hashes, and refuses to overwrite different bytes. This includes the full MCC006 and MCC008 archives reconstructed from ordered binary parts. Existing source ZIPs remain under their original study paths, listed in the manifest; these are not duplicated by this consolidation. The verifier checks 95 pre-existing Git source/receipt entries against the pinned tree (Git blob SHA-1 and byte length; archives and members have SHA-256). On an archive-only snapshot, use `--archives-only` and explicitly record the skipped source-file verification. Local exact restoration validated all 25 owner ZIPs byte-for-byte; one deliberately corrupted segment was rejected. Original programs and synthetic PyTorch files must not be blindly executed/deserialized.

## Scientific status is unchanged

See [master checkpoint](../../../docs/converter/CHECKPOINT.md) and [CER-MBC results](../BCE-CER-MBC/RESULTS.md). The last run is infrastructure SUCCESS but semantic HOLD_SOURCE_COMPETENCE, zero admitted source-derived cells. All 51 generations truncated; 0/3 complete proposals; no real mathematical proof; 0/48 free and 14/48 restricted; all five gates fail. Classical cases are not converted knowledge. Preserve all negative findings and the restricted-choice ordinal leakage. MCC009 remains suspended; native, independent and ELRAM physical gates remain open. No model acquisition, inference, test retry, changed criteria, CI, or Stable promotion introduced by archival consolidation. The public pretrained weight snapshots are not embedded; the pinned model revision and weight file hashes remain in original artifacts/receipts. Full equivalence, complete model conversion, and guaranteed archival retention outside Git are not claimed. A future study must materially change extraction strategy rather than rerun a failed weak-teacher protocol.
