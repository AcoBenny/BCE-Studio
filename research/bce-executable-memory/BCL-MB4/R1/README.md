# BCL-MB4 R1 external exploratory benchmark

Classification **EXTERNAL_AI_ASSISTED_EXPLORATORY**.

The Windows operator ran the five published MB4 configurations from commit `2f178b92687ea1d22a9a7561af924401f84235c1`. A separate runner orchestrated the frozen trial, order, model and training interfaces on disposable workspaces. The original freeze, scorer, rubric, candidate and installed application were preserved. The run used the qualified Rust executable and the existing Qwen3 CPU cache through an isolated loopback process.

## Input integrity

The attached input-only archive was unsealed. The operator verified its SHA-256, CRCs of the members read, the exact included freeze and rubric bytes, strict UTF-8 schemas, 120 unique case IDs and the prescribed family quotas. The operator found 120 distinct case payloads after excluding identifiers and grouping metadata. The primary families contained 30 arithmetic/unit cases, 30 graph cases, 20 language cases, 20 lifecycle cases and 20 missing/unsupported cases. There were 96 formal and 24 language-track cases.

No reference answers entered the run or the operator audit. The exploratory wrapper verifies content digests and case coverage without manufacturing an input seal, evaluator identity or verdict. Its typed-proof check verifies structure and the referenced revision evidence. A subsequent evaluator needs private reference answers to determine exactness and equivalence.

## Results

The run on December 13, 2026 produced 600 first-pass rows in about 20 minutes. Each configuration has 120 rows. The Qwen3 process handled 92 standalone requests and one hybrid extraction request, with zero timeout or not-run rows. It rejected 12 standalone responses at the output boundary. Ten predeclared eligible arm/case pairs returned unsupported.

The operator rechecked the structure and provenance of 201 result proofs and 50 operation proofs. The three native configurations each observed 11 revocations, 9 exact restorations and 9 fresh-process restarts. These observations establish execution and evidence integrity for R1. Answer accuracy and comparative quality are pending external scoring.

[Redacted Windows execution evidence](RESULTS_WINDOWS.json) records the execution outcome, all-case and eligible coverage, model calls, integrity checks and SHA-256 digests. The operator delivered the observations, closed revisions, proof artifacts, input bytes and model responses in a portable local ZIP. GitHub retains the aggregate and documentation.
