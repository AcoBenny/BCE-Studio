# BCE-SDM-001 | design prepared
Base GitHub: bf0748a1e69fc93e6b06e7d98fe8610bb96f2acf
Status: local preparation only; R2 untouched, no CI, no new costs, no remote writes.
Deliverables: IMPLEMENTATION_PLAN.md, dependency_policy.py, test_dependency_policy.py, test-results.txt, SHA256SUMS.txt.
Evidence: 39/39 pure policy tests PASS; Windows bootstrap, trusted effect adapters, local repair lifecycle, and native qualification NOT_RUN/HOLD. No approved real download catalog. Prototype contains no actual download or install operations.
Next: implement and qualify read-only Windows bootstrap and guarded exact-kit local recovery as isolated candidate; retain original R2 native qualification. Optional VC download adapter only for separately qualified dynamic profile. No automatic external effects or new CI authorization.
