# MCC-005 | Real SmolLM2 qualification results
2026-12-15 | RUN_SUCCESS / TEACHER_SCREEN_FAIL / NO_ACCEPTED_CELLS / REPLAY_ABSTENTION_ONLY / NATIVE_NOT_RUN / NO_PROMOTION.
Owner-authorized one public Ubuntu standard job only. AGF GUIDED, DRP/ARA/ARD and focused posthoc author HARD RED TEAM; no independent semantic reviewer, no new model call, no retry or extra CI. Source 9acd4fc8383a3c620c7153e34b257fcdd959ca86; handoff 30aa24dcb196c272243a3f85dbd7d1d8848e3f74.
[Run 49563571033](https://github.com/AcoBenny/BCE-Studio/actions/runs/49563571033), job152609610186, attempt1, success. Run14:30:00Z–14:32:41Z; job14:30:03Z–14:32:40Z,157s. All steps success. Preflight15/15 in0.167s, protected source diff and both archives passed. Source hashes independently compared locally to runner source-sha256.txt: four exact matches. Protocol320 unique prompts, SHA256 aa71890265ece0856ddd1a22e3cb702ef934cd021d336b878f5ff779bbf5a99e unchanged. No altered gates. Screen fit/validation minimum7/8 free and8/8 restricted per kind/phase. None passed.

## Actual identity and custody
HuggingFaceTB/SmolLM2-135M-Instruct, ac94f3519c88ee53e6549ef63ecdfd62a80434d9. Runner verified pinned snapshot metadata and bytes, and adapter rehashed all8 files. Model weights269060552B SHA256 5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c; total snapshot272437573B. torch2.6.0+cpu, transformers4.49.0, tokenizer0.21.1, four CPU threads, float32. Actual model weights not downloaded to this chat; verification is runner evidence, not independent local rehash of weights.
Artifact16890498678, [download](https://github.com/AcoBenny/BCE-Studio/actions/runs/49563571033/artifacts/16890498678),20560B SHA256 907479649d7cf6becc2d59f1fbb793a4f3b289cfc3630cdc9cf0a890ca8ed933. Downloaded exact ZIP, local SHA matched GitHub digest, CRC passed. Expires2026-12-22T14:32:37Z. Full raw evidence delivered to owner as ZIP; not committed as binary in this checkpoint. Key member hashes:
- conversion/probes.json aa71890265ece0856ddd1a22e3cb702ef934cd021d336b878f5ff779bbf5a99e
- conversion/screen.json a717ef06c83f9fb994feb9e629d263c4d05f071f88fab2508f0840f753753b79
- conversion/heldout.json 6e72fbfc4d1a70d539a746d1ea8b2da2b416ed9e5d07f332c409ce4efcd4d458
- conversion/composition.json 01081cc88e04656552898fcdd952d1a529b2cade37152d7dd5edfae3f141c368
- conversion/acquisition.json and frozen.json (both empty object2B) 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a
- conversion/receipt.json 2821c270373cced8e0ce407838c00b6e93781aa5285e80b5147c086cd0c31727
- model-manifest.json 0f73ad78ad347f5d1240c5ab8e3692ecc61bcda3e8ceb969b9dd77e6d3bb79b4
- conversion/cells.sqlite 307e8b6f13070bb1d1c34c00896dc332c5ffdbb2d099f642ffaa0fc80d15f923
- replay.json a185b898aed0eb17a9ca40712fa9f9783c4279a46b7a8319af6d434ec183ed6d
- calls.jsonl 947076f40f2975e323159990c50b839c1ad7dda86e4d8ac3ad29ff018874737b
- conversion-time.txt 8990d4652be037da0c0c223d620246a0ae22fd411d4581b28a2f45f4a3d53c19
- replay-time.txt ef4d736063a3cc21ace55f973717cb365e8190da5ca6a903b592531159521bf4

## Measured teacher competence
Each entry free correct/restricted correct out of8:
| Kind | Fit | Validation | Screen-test |
|---|---:|---:|---:|
| Category |3/4|4/4|4/4|
| Attribute |3/4|4/4|4/4|
| Relation |3/3|4/4|4/4|
| Contrast |3/4|4/4|5/4|
96 screening probes:45 free correct,47 restricted; fit12/32 and15/32, val16/32 both, test17/32 and16/32. Every phase/kind balanced. No eligible kind, so all128 planned acquisition probes correctly skipped. No acquisition/frozen/cell candidates accepted. Additional64 heldout paraphrase observations33 free correct,37 restricted; 32 composition observations16/32 both. Total192 unique actual calls, IDs match raw observations exactly; 94/192 free correct,100/192 restricted correct. Both correct50/192, channel agreement93/192. None of these are converter fidelity. No accepted scope; conditional fidelity undefined, coverage0/64. 32 novel claims refused; conjunction0/32 covered. SQLite integrity_check ok, cell count0, edge count0. Empty database32768B includes schema and provenance metadata. Fresh isolated Python -I -S replay no neural modules; HOLD_NO_CELLS, convergence parity0, temporary mute0, Ripple0 because no actual cells. Native lowering not run. No functional compaction or memory saving claim.

## Cost
Download+verification1.83s, process peak68532KiB. Actual teacher call sum108.040332197s, median0.5506955495s; internal compilation phase108.075749129s; model load and verification3.235695111s; total conversion111.313898555s internal,111.90s external; peak1112488KiB=1086.414MiB. Replay external0.04s peak18780KiB=18.340MiB; internal0.009622835s. Workloads unequal (empty store abstains), no speedup or RAM reduction ratio. Runner full job157s, standard public Ubuntu, expected compute charge0 USD, invoice not inspected, artifact storage billing not independently verified. One run only; no retry.

## HARD RED TEAM: actual observations, not new inference
All192 raw observations examined; restricted decision equals sign of logged Yes/No loglikelihood difference for every row, no missing scores. Free:175 Yes,5 No,12 unparsed; of96 true claims90 correct and of96 false claims4 correct. Composition always Yes in both channels despite16 false claims. Examples false assertions eagles are mammals, dolphins breathe using gills receive Yes. All raw response distributions, counts and score signs reconciled with receipts. SQLite local integrity and zero rows checked. First-word-only posthoc permissive parser diagnostic gives49/96 screen vs45 strict,34/64 heldout vs33 strict,16/32 composition unchanged. This is diagnostic only, never re-admission. Parser alone cannot explain failure. Restricted scoring compares exact Yes/No + EOS, whereas free generation frequently outputs Yes. with punctuation or explanation; EOS and template effects confound preference, not evidence of independence. Posthoc pairwise score-margin AUC (no fitting/calibration, seen results): screen0.569878, heldout0.623047, composition0.507813. Weak signal on some claims is not qualified microrecognition; no new model call or hidden-state proof. Screen subject and template shifts co-vary, cannot isolate their effects. Author-curated generic ontology, finite claims and balanced probes not universal model assessment or independently held test. This run establishes failure of this teacher+adapter+protocol combination, not inability of all small models or invalidity of Ripple. All earlier synthetic results retain exact scope. 
Decision: do not keep selecting models blindly or relax admission. Next bounded preparation only: factor prompt/label-order/answer-format controls on prospective calibration separate from heldout; compare direct class/attribute/relation choices and contrastive pairs, align restricted format with free generation, distinguish competence from extraction, keep independent truth and refusal gates; test if verified tiny microrecognizers carry genuinely discriminative information before paying for graph orchestration. Select teacher only after credible competence evidence. No new CI without separate authorization. Original BCE and Stable unchanged.
