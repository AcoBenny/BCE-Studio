# Portable CPU · private preservation review

Read-only experimental contract for the [pre-RC 901 distribution](PORTABLE-CPU-RC-INVENTORY.json). No archive export, activation, policy promotion or destructive operation. Only synthetic Cloud fixtures have been authorized.

## Eligible inventory

| Object | Live binding | Independent copy |
| --- | --- | --- |
| Store root and ownership, policy and sessions directories | Current TokenUser, pinned IDs, protected ACL and exact children. Sessions must be empty. | Separate pinned root containing only ownership and policy. Different object identities throughout. |
| ownership/owner.guard | Required empty file with independent exclusive read handle during review. Part of the private registration binding. | Excluded. A guard belongs to its original owner. |
| ownership/r00.dpapi through the final committed index | CurrentUser, version, original directory and file IDs, guard, volume, contiguous index, prior ciphertext digest and exact inventory at that step. | Identical protected bytes. Keep original IDs inside the sealed data. Never claim these are IDs of the copy. |
| policy/ann-policy.lock | Same object. Initially empty, then exactly ASCII 0 at the first successful lookup. | Same bytes. File presence cannot establish a live lock. |
| policy/bce-ann-preflight-*.json | One registered file per verified completion, exact exporter format, allowlisted fields, digest, role, runtime and volume. Measured advisory history only. | Same names and bytes with distinct, independently recorded IDs. |

No session directory, credential, owner guard, DPAPI key, model, stage, partial file, policy snapshot or extra metadata file belongs in the copy. A protected registration can contain private owner and volume information. Never log the inventory, directory identities, report content, tokens or seals. Preserve unknown objects in place on refusal.

## Two independent sequences

The [contract](../../.github/genesis/g21_archive_contract.py) requires index 0 with empty lock and no reports. Index 1 records the first byte with no report. Each subsequent index adds exactly one report without mutating earlier records. A later cancellation leaves that inventory unchanged. Maximum 32 reports of 256 KiB each, 8 MiB total. Up to 34 protected records of 16 KiB each, 544 KiB separate metadata budget. One lock byte maximum. No staging allowance inside a committed copy.

An archive generation is an externally anchored record for one store. It binds the reviewed manifest, owner fingerprint, immutable store binding, previously trusted source seal, independently captured copy inventory digest and report count. Start at ordinal 1 with a 32-byte zero predecessor only for an externally established empty history. Require contiguous ordinals, each predecessor digest, the same owner, distinct store, seal and copy pins and a separately supplied latest committed tip. Only a full predecessor can precede another generation. A partial snapshot can be checked without committing it as a rotation. Neither the store nor the candidate copy can supply their own authority. This contract does not persist or advance a ledger.

## Comparison boundary

The [validator](../../.github/genesis/g21_archive_review.py) accepts a private path to an already independently pinned copy, a proposed generation, committed history and external tip. It never writes a copy or issues trusted pins. Load only from a separately trusted checkout with the reviewed candidate modules. The live path is always the original Known Folder scope. Disallow overlapping roots. Acquire owner.guard exclusively and pin both directory trees. Reject unrecognized names before file reads. Validate file identity against the read descriptor, length, owner and ACL, compare each raw digest, then check both trees again before closing. A read or close failure withholds the match.

The copy digest commits to the canonical tuple BCE-COPY-1, directory map and file map. Directory records bind relative name, device and inode pair and the original ACL helper's handle ID for that directory. File records bind relative name, device, inode, length and modification time. The separately trusted source seal and exact content comparison bind the data. A trusted creator must capture destination identities during exclusive creation before review. No enrollment from an existing untrusted tree. A second name for the same object is ineligible. Distinct file objects do not prove separate physical failure domains.

An independent copy is evidence of preservation only. Original IDs embedded in registrations do not match new objects. No restore by copying these bytes back, no reuse of the empty guard and no key export. Live registration checks use the existing vocabulary and canonical encoding. No SSD classification is performed. Public projections are limited to structural reason, count on a match and fixed non-authority fields. Native access, completeness of Windows metadata such as alternate streams, protection against concurrent malicious writes and recoverability require separate evidence.

## Stopped-state decisions

[Recovery review](../../.github/genesis/g21_archive_recovery.py) consumes an externally established access state and prior private seal. An ACTIVE input never authorizes access by itself. Require verified stopped ownership. Every result has qualification HOLD and grants no operation. New service admission must repeat the original SSD, identity, model, quota and inventory checks.

| Condition | Disposition and next evidence |
| --- | --- |
| Valid stopped state below 32 | REVALIDATE_ON_RESTART. Check the original live store again under exclusive custody at restart. A report at 31 consumes the final slot. |
| 32 valid reports | HOLD_REPORT_QUOTA. Stop dispatch. Request a separate preservation review for this exact seal. Even a matching full copy leads only to HOLD_OWNER_ROTATION_DECISION. |
| Missing store, seal, generation evidence or changed binding | Preserve both trees. Establish independent continuity or HOLD. An absent root after enrollment cannot be treated as first use. |
| Invalid or unavailable CurrentUser protection | HOLD_USER_PROTECTION or HOLD_STORE_CONTINUITY. Validate the original user and approved recovery authority offline. Never replace keys, change ACLs or initialize over the state. |
| Interrupted registration, stage, changed copy or partial transfer | Stop. Preserve all objects including temporary entries. No rename, stage promotion or inferred completion. An interruption invalidates the comparison. |
| Abandoned workspace, credential residue or uncertain credential state | Isolate the session. Prevent reuse and exposure. Require separate incident handling and evidence of invalidation. An empty directory alone does not prove credentials were never created. |
| Unexpected inventory, active owner or ambiguous release | Preserve in place. Resolve ownership and release before any further management. |
| Revoked, unconfirmed or requested revocation | Deny before reading the store. A request requires owner decision. An offline flag cannot revoke material already accessible to a Windows principal. |
| Incompatible version or requested migration | Preserve source. Require an approved schema map, isolated destination, independently verified conversion and interruption rehearsal. No migration path is enabled. |
| Application rollback | Require a distinct owner-approved build, external verification, compatible storage and unchanged private anchor while stopped. Only the current build is reviewed, so no fallback exists. Never roll back retained data with the executable. |

## Proposed full-generation rotation, subject to separate approval

1. Name the recovery authority, confidential destination and its retention period, independent latest-generation register and allowed access and revocation boundary. Keep registrations and reports private. CurrentUser protection on registrations does not encrypt report files.
2. With the owner stopped, establish exclusive custody, a full anchored live generation and an independently created protected destination. Record identities as created. Do not enroll an existing tree. Compare the entire copy under the same evidence contract and independently rehearse recovery with new identities before considering a switch.
3. Require a separate approval bound to the reviewed manifest, full source seal, copy identity, predecessor and proposed successor. Recheck all proofs under uninterrupted custody. A past read-only match cannot authorize later writes.
4. A future version must support a distinct exclusively created empty generation and a recoverable activation record. The current fixed root cannot switch generations. Do not rename or overwrite it. Require a single conditional advance of the independent tip and unambiguous active selection. Prove interruption behavior before allowing this design to operate.
5. On uncertainty before or after the switch, preserve both generations, stop admission and reconcile against the external record. Never choose by timestamp or infer success from absence. Require fresh owner and restart checks. Keep the prior sealed generation until a separate disposition decision. No automatic deletion.

CurrentUser and a digest chain detect some substitutions but cannot distinguish a complete older valid snapshot with its matching local history. A trusted tip outside the restoration domain must be fresh, protected against replay and advanced durably. Repeating the same proposal against an unchanged tip is not prevented by this stateless check. Protection against a compromised process acting as the same user, recovery after key loss, and anti-rollback remain unproven.

## Cloud evidence and scope

The [supplemental source plan](PORTABLE-CPU-ARCHIVE-PLAN.json) pins three validators, their tests, supporting fixture modules, the original pre-RC input plan and inventory at the reviewed commit. It does not extend the qualification launcher or modify its 901 payloads. From .github/genesis the focused command was `python -B -m unittest discover -p 'test_g21_archive*.py'`. 45/45 Cloud tests passed across 8 contract, 26 copy and 11 recovery tests. Native boundaries use synthetic fixtures. Reuse earlier suites only for their original scopes.

SSD remains PARK. No new eligibility evidence and no changes to the original discovery. The [two-session plan](PORTABLE-CPU-REVIEW-PLAN.json) remains dormant pending separate authorization. After original SSD and GGUF admission and authentication refusals, session one requires unary and streaming completions, two independent reports and cleanup 18/18. Session two requires new credentials, the same private inventory, one active native cancellation, original effect semantics including HOLD_UNKNOWN_EFFECT and null real_dispatches where returned, release, unchanged inventory and cleanup 18/18. Require identical retention after separately authorized disposal. Maximum three requests, one cancellation, no retry. Historical evidence from other candidates cannot meet these gates.
