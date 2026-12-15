# UCA-003A-R1 | Actual Pythia qualification result

2026-12-15 | EXECUTION_PASS / HOLD_NO_TRANSFERABLE_CAPABILITY / NATIVE_NOT_RUN / INDEPENDENT_NOT_RUN / PRODUCT_NOT_ADOPTED.
Source d19d131018426ba794d029a5a1878ed6b772bb8e; [run 49543532350](https://github.com/AcoBenny/BCE-Studio/actions/runs/49543532350), job 152538716790, attempt 1, Ubuntu 24.04 standard public runner, 12:47:59–12:51:07 UTC (188s). No retry, new CI or paid runner. Expected compute cost $0, billing invoice not inspected. Owner budget last declared $7. Original BCE and main untouched. AGF GUIDED recovery, no independent evaluator or runtime qualification.

## Verified execution and evidence
26/26 software tests PASS in 0.038s; protected-source diff passed; all 6 historical snapshot files hash-verified; same Pythia-70m-deduped revision and weights as original 003A. Python3.12.3, torch2.6.0+cpu, transformers4.49.0. Conversion 144.592s internal, 147.05s external, 767108KiB peak RSS (749.13MiB); snapshot download/hash step ~2s; local model load/hash 2.120s. Fixture digest 0dcb639239ad85ee3f3fa4d4f3e70e0f8035094bbf00e22d961027b71b4c7507, 312 observations, 204 acquisition/validation +108 test. All 312 status OK, restricted scores available; no tokenization HOLD. Source hashes recorded by runner: converter.py 7deeff69ba5f2bec40cf451f9eaa91a8ba18ffe2c413e752433ade505163a534; test_converter.py e4dae6828451bbdad8ddd10f781691e426c05945809c1eeacb16dcff0a71d57c.

| Capability | Fit free/restricted | Validation free/restricted | Test free/restricted |
|---|---:|---:|---:|
| Copy |21/24;22/24|0/18;3/18|0/18;0/18|
| Sequence |0/24;1/24|0/18;2/18|0/18;0/18|
| Lookup |10/24;10/24|0/18;0/18|0/18;0/18|
| Compose |0/24;0/24|0/18;1/18|0/18;0/18|
| Facts |0/24;17/24|0/12;10/12|0/36;28/36|

Full run free correct31/312, restricted94/312; heldout free0/108, restricted28/108. Free parser produced non-null on47/312 (4/108 test). Fact restricted test seen21/24, unseen7/12; relative preference among supplied answers, not autonomous factual recall. No numeric or factual candidate met frozen selection gate. Frozen JSON 26B, empty programs/facts; accepted JSON256B, 0/4 programs, 0/12 acquired facts, 0/108 covered. Fidelity on accepted scope undefined (0/0), not zero percent fidelity on a converted model. 108/108 abstain in standalone Python -I -S, external peak18672KiB (18.23MiB), wall0.03s; internal peak18524KiB, internal0.000529s. No equivalent functional workload, no compression or RAM saving claim. Native branch explicitly skipped (HOLD_NO_ACCEPTED_FACTS); numeric native lowering not implemented; no native compilation, execution, SSD or physical Windows evidence. Existing UCA-002 evidence unchanged.

## Focused posthoc inspection (no reselection, no inference)
Read all 312 actual archived observations. Copy fit21/24 correct, validation/test zero free correct; examples include looping "the number of the number" and question-list continuations. Pythia base model is a continuation model; this protocol mixes different prompt forms. Because input and template change simultaneously, their separate effects are confounded. Do not claim universal inability or solely template failure. Fact free completions include repeated descriptions rather than city answer, while restricted candidates can prefer correct city. Sequence parser rejects comma-delimited continuations; posthoc first-number-before-comma diagnostic on all42 acquisition sequence rows gives 0/24 fit, 1/18 validation exact, so parser deficiency alone does not explain failure. Frozen outcome unchanged. Actual complete-answer screen is stricter/different than 003A next-token screen; not matched direct comparison. No AHCL comparison because no stable teacher behavior admitted; no evidence whether AHCL would help on a qualified nontrivial scope. 966 nominal candidate-row scores per receipt are upper-bound accounting, not realized operation count.

## Archive custody
Artifact [16882015802](https://github.com/AcoBenny/BCE-Studio/actions/runs/49543532350/artifacts/16882015802), 174505 bytes, expires 2026-12-22 12:51:02 UTC. Downloaded exact ZIP, CRC passes, SHA256 2ea1c201da3369b8fdecb58019e9fb04ec5da8c052c5ee9b69513c2f0f1c0ad0 matches GitHub digest. Full archive delivered to owner; raw ZIP and full observations not uploaded to repository in this documentation commit. Durable receipt, replay, accepted/frozen JSON, member hashes and aggregate findings preserved here.
| Member | Bytes | SHA256 |
|---|---:|---|
| accepted.json |256|96a4da74e800575f972917c94575eaac1fc936ac955e3ffe288c0d35330a6c29|
| fixtures.json |46311|0dcb639239ad85ee3f3fa4d4f3e70e0f8035094bbf00e22d961027b71b4c7507|
| acquisition.json |323205|c68d71bfa5e1affbe947eb600a3d458281aba8dcd885a12a33cef1ee1b52df62|
| frozen.json |26|53bbebcce0847f416dac0fa83a39077585273e7942335044995ab2b0e7acaa1f|
| heldout.json |153492|dcddadee79e856a3c64c4346f40ea3fe1cc40a94587d071ffd8d94e1a22d42d3|
| native.log |81|ae131a634d82210804c4b4d020915294e40333ba937a07cc77d0c372c18bbb21|
| receipt.json |1952|cac0d736f4c81f46608b4eca81c7993cbaca50f45f9282bd4500aa1271d7c952|
| replay.json |99|36f4c513de543379ca2f54b1877a08dfd25821a4769bce588e4820de57cc3b00|

## Next decision
Do not repeat same Pythia pilot or relax gates. Next development batch should separate teacher competence screening from conversion, use model-appropriate prompt format and predeclared semantic/format controls, select a more capable small teacher (e.g. SmolLM2-135M-Instruct, subject to verified model identity/license and readiness), include direct/classical baselines, holdouts independent of acquisition and avoid conflating subject/prompt changes. Preserve original failed pilot; no retrospective changes. Prepare offline conversion/native lowering where possible, then seek separate authorization for one model run; no CI now. Real broader model conversion remains unproven.
