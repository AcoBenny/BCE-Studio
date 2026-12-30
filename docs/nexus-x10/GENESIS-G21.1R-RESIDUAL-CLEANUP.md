# G21.1R — owner cleanup, evidence boundary

Anchor `74c847e0915f71b600dc0dbb4dd9259372d98012` on `the-impossible-dreams-about-me`. [Windows job 163477030687](https://github.com/AcoBenny/BCE-Studio/actions/runs/52812340241/job/163477030687), [retained evidence](GENESIS-G21.1R-MATCHED-DETACHED-EVIDENCE.json). Historical evidence only. No new runtime or cleanup attempt.

## Demonstrated failure

The job log has one owner exit, one final receipt and a withheld disposal message. The run lists zero artifacts. The owner reported release `NOT_STARTED` for the last cancelled task, cleanup `HOLD_RESIDUAL`, exit 2. Earlier direct and gateway completions retain their own `OWNED_JOB_EXIT` receipts.

[portable_service.py lines 189–203](genesis/portable_service.py#L189) would have skipped cleanup only for `HOLD_RELEASE_UNCONFIRMED`. The observed release excludes that branch. The owner attempted cleanup, which returned false or raised a caught OSError/ValueError. Either sets exit 2. The probe withheld the deletion marker. The successful disposal **step** records that refusal. Neither actual deletion nor the presence of a specific remaining file follows.

[Probe lines 612–628](../../.github/genesis/g21_1r_probe.py#L612) first require cleanup PASS. On this run Python skipped **both** existence checks and copied the combined false result into `credentials_removed`. Even on a PASS, finding the API file would skip the owner file. This diagnostic defect hides the individual states. It runs after the launcher exits and cannot cause the launcher's HOLD.

## What remains unresolved

| Operation | Evidence and possible failure |
| --- | --- |
| Session ACL | [Creation and verification](genesis/portable_acl.py#L62) succeeded before READY. The initial verification at [cleanup entry](genesis/portable_service.py#L123) could still have failed and prevented every later operation. |
| API file | Creation, file ACL check and initial identity capture succeeded. The probe read and used the API key. Cleanup-time parent ACL, file ACL, identity match, unlink and final absence are all unknown. |
| Owner file | Creation, file ACL check and initial identity capture succeeded. The probe read a separate owner key. No individual removal outcome was recorded. An API removal exception caught by the loop does not prevent the owner attempt. |
| Identity | [remove](genesis/portable_acl.py#L108) rechecks protected ACLs, then device, inode, size and mtime against the creation tuple before unlink. The probe's earlier session/key checks cannot establish this later comparison. |
| Work and policy | [configure](../ann/product_controller.py#L199) creates both. Original cleanup checks each chain and removes empty directories only. Failed chain validation, nonempty directory, access error and sharing conflict have no distinct receipt. |
| Workspace and session | A failed child operation can cascade to both parent rmdir calls. A parent failure alone cannot identify the first failure. |

### Two conditional contributors

1. [lookup_policy](../ann/alpha_pilot.py#L337) requires an eligible store, matching CPU and volume and SSD classification. [PolicyMemory.lookup](../ann/policy_memory.py#L225) also requires current scope and budget. [The lock context](../ann/policy_memory.py#L141) opens `ann-policy.lock` with O_CREAT, releases the advisory lock and closes the descriptor on the normal path. It leaves the directory entry. A remaining lock file alone does not establish a held lock.
2. On successful completion [the controller](../ann/product_controller.py#L442) may export an observation after storage verification, a fresh identity and medium check, and a count limit. [export_report](../ann/local_preflight.py#L107) creates a new exclusive report. A matching name alone cannot establish a successful export. Storage verification can precede a failed lookup, so these two effects must be checked separately.

Either entry remaining at policy rmdir suffices to prevent empty-directory removal. The run exposes neither the SSD decision nor lookup/export receipts nor a directory inventory. Neither contributor is established. The exact failed operation for this historical job is unrecoverable from the published evidence.

## Prepared observation only

[Isolated helper](../../.github/genesis/g21_1r_cleanup_observer.py) and [focused tests](../../.github/genesis/test_g21_1r_cleanup_observer.py) are outside the candidate, historical probe, workflow and Graphify source inventories. No automatic activation. Use only in a future separately authorized disposable experimental launcher after verifying its exact source, candidate manifest, original package pins and owned state parent. Keep the original portable entrypoint, flags and exit status. In that process surround the original main call with `watch(portable_service, bundle, state_parent)` and read the yielded dictionary after context exit. Emit only this fixed-schema summary, including on failure. The observer does not call cleanup. It records original operation returns/exceptions, compares the actual identity return to the expected tuple without exporting either, and restores tracing. Missing operations are unobserved. Trace errors, duplicate calls, unsafe paths and truncated scans leave the affected evidence incomplete.

After launcher exit the parent must independently call `owner_evidence(row["cleanup"], verified_session, safe_chain)` with the previously bound session directory. Missing session binding means both states UNKNOWN. Preserve the existing release, exit, original cleanup and disposal guards. Require both absences in addition to those guards. Never treat a standalone absence observation as authorization to delete. Record the two states before combining them.

Directory counts are nonrecursive, at most 64 entries per directory, with regular lock and report name classes only under policy. Unknown entries remain private. Counts after cleanup are a later observation, not an atomic rmdir snapshot. No file contents, identities, paths, account identifiers or exception text in the summary. Do not retry removal, change permissions, delete reports or change the original release. Retain HOLD pending actual evidence. [Native cancellation](GENESIS-G21.1R-NATIVE-CANCEL-CONTRACT.md) has a separate evidence requirement.
