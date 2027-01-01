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
