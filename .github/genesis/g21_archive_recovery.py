"""Read-only operator review. No access grant, storage switch or registration writes."""
import g21_archive_contract as contract
import g21_archive_review as archive
import g21_rc_recovery as rc


STOPPED_FAILURES = {
    "HOLD_ROOT", "HOLD_FOREIGN_STATE", "HOLD_OWNER_OR_GUARD", "HOLD_FOREIGN_SESSION",
    "HOLD_CREDENTIAL_RESIDUE", "HOLD_CREDENTIAL_STATE", "HOLD_ABANDONED_SESSION",
    "HOLD_INVENTORY", "HOLD_INTERRUPTED_PUBLICATION", "HOLD_STORE_CONTINUITY",
    "HOLD_MIGRATION_REQUIRED", "HOLD_USER_PROTECTION",
}


def disposition(status):
    """Allowlist projections and require complete, mutually consistent capacity evidence."""
    state = status["state"]
    if state=="ROOT_ABSENT":
        return "HOLD_LOST_STORE"
    if state in STOPPED_FAILURES:
        return state
    count = status["reports"]
    contract.need(type(count) is int and 0<=count<=contract.MAX_REPORTS)
    full = count==contract.MAX_REPORTS
    expected = rc.result("HOLD_REPORT_QUOTA" if full else "REVALIDATE_ON_RESTART",
                         credentials=rc.ABSENT,count=count)
    expected.update(action="OWNER_REVIEW_REQUIRED" if full else "REVALIDATE_ON_RESTART",
                    remaining_reports=contract.MAX_REPORTS-count,export=False,eviction=False,
                    migration=False,revocation=False,rollback=False)
    contract.need(contract.canonical(status)==contract.canonical(expected))
    return state


def result(reason):
    return dict(decision=reason, authority=False, mutation=False, export=False,
                rotation=False, rollback=False, migration=False, revocation=False,
                qualification="HOLD", windows="NOT_RUN")


def assess(action, seal, *, access, copy_root=None, generation=None,
           history=None, trusted_tip=None, target=None, target_pin=None):
    """Review supplied independent evidence. ACTIVE describes an input, never a permission."""
    try:
        if access=="REVOKED":
            return result("HOLD_REVOKED")
        if access!="ACTIVE":
            return result("HOLD_ACCESS_UNKNOWN")
        if action=="REVOKE":
            return result("HOLD_REVOCATION_DECISION")
        if not contract.pin(seal):
            return result("HOLD_MISSING_ANCHOR")
        if action not in ("RESTART","ROTATION","ROLLBACK","MIGRATION"):
            return result("HOLD_ACTION")
        supplied = (copy_root,generation,history,trusted_tip)
        if ((action!="ROTATION" and any(v is not None for v in supplied))
                or (action!="ROLLBACK" and (target is not None or target_pin is not None))):
            return result("HOLD_SCOPE")

        state = disposition(rc.retention_review(seal))
        if state not in ("REVALIDATE_ON_RESTART","HOLD_REPORT_QUOTA"):
            return result(state)
        if action=="MIGRATION":
            return result("HOLD_MIGRATION_DECISION")
        if action=="ROTATION":
            if state!="HOLD_REPORT_QUOTA":
                return result("HOLD_INCOMPLETE_GENERATION")
            if (any(v is None for v in supplied) or type(generation) is not contract.Generation
                    or generation.seal!=seal or generation.reports!=contract.MAX_REPORTS):
                return result("HOLD_COPY_EVIDENCE")
            check = archive.review(copy_root,generation,history=history,trusted_tip=trusted_tip)
            if contract.canonical(check)!=contract.canonical(archive.projection("MATCH",contract.MAX_REPORTS)):
                return result("HOLD_COPY_VERIFICATION")
            return result("HOLD_OWNER_ROTATION_DECISION")
        if state=="HOLD_REPORT_QUOTA":
            return result(state)
        if action=="ROLLBACK":
            if target is None or target_pin is None:
                return result("HOLD_NO_APPROVED_TARGET")
            check = rc.review_target(target,target_pin,seal)
            if check=="MATCH_ONLY_REQUIRES_OWNER_APPROVAL":
                # Only this same candidate is on the reviewed list. It is not a fallback.
                return result("HOLD_NO_APPROVED_TARGET")
            contract.need(check in ("HOLD_UNREVIEWED_TARGET","HOLD_MIGRATION_REQUIRED",
                                     "HOLD_TARGET_OR_CONTINUITY"))
            return result(check)
        return result("REVALIDATE_ON_RESTART")
    except Exception:
        return result("HOLD_UNCONFIRMED")
