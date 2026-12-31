# Prospective revision for N3 only · NOT APPROVED

[Frozen v1](G00_BASELINE_CONTRACT.md) blob `e05df0e5d4c16a0a0733cd1dfbd0d18278d70a35` requires two divergent suffixes. At b=3 the literal pair is (13,13). Preserve the pair, both request slots, block, order, denominator and HOLD_CONTRACT_COLLISION. No trial or retrospective selection.

Proposal for a separately versioned revision only. Use c+1 for the second N3 suffix and its expected integer only when b=3, giving (13,14) in both arms. Leave every other formula, input, task and calibration block unchanged. Test exact one-slot delta, all within-pair differences and actual token fit. Different blocks may reuse a numeric suffix. Keep their sessions isolated. Require independent pre-measurement review, owner approval, new locked inputs, digests and oracle before evaluation. No code path in v1 selects this proposal.
