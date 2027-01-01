# RCA Alpha 0.2 — experimental adaptive cognitive amplification

This is a non-invasive, opt-in **GUIDED** companion to the existing owner contract. It does not change AEGIS, AI-Psychiatry, Stable, or the installed RCA 0.1.1 plugin. There is no model invocation, external API, second ACE/APM journal, or automatic release. The program governs explicit caller transactions; it does not inspect hidden reasoning, intercept the host, or enforce host compute limits.

## Reproduce

From this directory (with the original sibling directory preserved):

    python -B -m unittest discover -v
    python -B demo.py
    cd ../RCA-experimental-0.1.1
    python -B -m unittest discover -v

Python 3.12.16 used for the recorded receipts. The adapter verifies the SHA-256 of the legacy Governor source before compiling those exact bytes. Original reserve, monotonically increasing spent counter, candidate retention and cancel are reused. The legacy global NO_PROGRESS decision is replaced only in the experimental adapter; the original file and compatibility tests are unchanged.

## Usage and invariants

    from adaptive import AdaptiveController, make_contract, digest

    contract = make_contract(
        "my-project", "reviewed-revision", "test-oracle-v1",
        mandatory={"correctness": [], "integrity": []},
        mode="AUTO", auto_cap=5)

    def verify(candidate, issue):
        passed = [k for k in ("correctness", "integrity") if candidate.get(k) is True]
        return dict(verifier_id="test-oracle-v1", candidate_digest=digest(candidate),
                    issue=issue, verified=True, score=len(passed), passed=passed,
                    refs=["fixture:" + issue + ":" + digest(candidate)], resolved=issue in passed)

    g = AdaptiveController(contract)  # or supply a new local checkpoint path
    g.baseline({"correctness": False, "integrity": False}, lambda c: verify(c, "baseline"))
    t = g.reserve("correctness")
    g.finish(t, {"correctness": True, "integrity": False}, lambda c: verify(c, "correctness"))

- OFF / integer N=0..10 (default 3 when explicitly enabled); RCA-AUTO defaults to a hard cap of 5, can be explicitly capped at 1..10. Complexity is a bounded heuristic: one simple independent mandatory gate -> window 1; multiple/dependent gates -> 3; explicit uncertainty or >=4 mandatory gates -> 5. Initial window covers as many mandatory gates as possible, never exceeds hard cap. Valid mandatory work and independently declared optional work can extend the AUTO window one cycle at a time; speculative work requires room and a material-gain signal at the boundary. All caps are ceilings, not loop quotas.
- Baseline verification does not consume a refinement cycle. Freeze canonical issue IDs, dependencies, mandatory set, owner scope, revision and verifier ID. No new mandatory gate is admitted on a branch; unresolved protected requirements cannot be silently removed. All discoveries share one counter, depth <=2 and at most two children per parent. Canonical IDs are validated; semantic alias review is external, not inferred by the helper.
- One reserve before work, one pending ticket. After a stale or failed action, no replay until explicit reconciliation. No ticket refund. One changed-strategy retry per issue after a new inspected reference; a receipt reference is not proof of semantic novelty on its own. Mandatory ready issues take priority, and optional work cannot consume the reserved one-cycle allowance for each unresolved nonblocked mandatory issue. Explicit blocked descendants are held, not other independent gates.
- Candidate proof binds the verifier ID, candidate digest, current issue, boolean verdict, integer score, passed mandatory gate IDs, resolution flag and inspected evidence refs. A verified candidate must retain every already-passed gate and not reduce the score; accept only a new proof reference and a higher score on changed candidate bytes or an increased verified gate set. Previously verified candidate data is copied, never replaced by a failed proof. A provenance reference can be used once in scored evidence; it does not count twice as scored progress. Reject unknown gates, missing gate dependencies, invalid proof identity and unsupported claims. Verifier and receipt metadata are trusted caller inputs, not authenticated or independently graded by RCA.
- Two stagnant optional cycles park further speculative descendants of that family, not independent mandatory work or owner-declared optional roots. Reviewed changed-evidence retries remain eligible subject to cap and reserve. Optional dependencies require explicit resolution plus accepted objective improvement, recorded as historical investigation closure; they are not candidate-specific regression gates. A verified diagnostic with no objective gain can be retained as a lesson separately, not counted as an accepted candidate. These conservative choices need evaluation before Stable.
- COMPLETE requires every frozen mandatory gate to pass on the retained candidate. HOLD_UNRESOLVED/HOLD_OPTIONAL_STAGNATION are non-success outcomes with known unresolved obligations, not permission to stop an independent ready issue. A subsequent material observation may reopen a route without reset. Cancellation/owner authority stop outrank progress. A blocked or exhausted optional strategy is not a mandatory success.

## Checkpoint contract

Supply a new path in an already-existing trusted directory. Alpha stores one canonical JSON envelope (payload plus SHA-256) with atomic create-if-absent via hard link, atomic replacement after flush/fsync and an ordered bounded stream of RCA cycle events. Events are **not** an ACE research journal. Replay reconstructs the fixed contract, retained candidate, spent count, branch and retry state, verifies event consistency, and never invokes the verifier or repeats work. A resumed pending cycle is HOLD_PENDING; caller must reconcile the effect before abandoning it or cancel explicitly. `AdaptiveController.resume(path, contract, expected_digest=retained_digest, min_spent=trusted_floor)` supports an independently retained digest and/or minimum spent floor. If omitted, integrity alone does not detect rollback of the complete envelope. No authenticated freshness, concurrency lock/CAS, power-loss durability or distributed consensus. The pre-read/replace guard detects observed stale writers, not concurrent races. Existing 0.1.1 checkpoints remain in their original schema; no automatic migration or reset. Do not publish live checkpoints, private candidates, or memory.

## Software evidence vs cognitive qualification

The deterministic demo compares the old global stagnation policy with Alpha on the exact same arithmetic fixture; it is deliberately designed to expose premature stopping. It does not measure LLM accuracy, intelligence, host token budgets, or model speed. Actual ACE/APM runtime integration, any model benchmark, Stable promotion and installation of Alpha are HOLD/NOT_RUN. Current source-only usage does not imply host enforcement. See CHECKPOINT.md and BETA_PROTOCOL.md.
