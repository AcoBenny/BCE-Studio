"""Read-only, bounded diagnoses. No repair, migration, deletion or promotion authority."""
from contextlib import ExitStack
import os
import re
from types import MappingProxyType

import g21_portable_qualification as q
import g21_discovery_delivery as delivery

SESSION = re.compile("BCE-Genesis-Harness-[0-9a-f]{32}")
ABSENT = {"api":"ABSENT","owner":"ABSENT"}
# The only reviewed inventory here is the experimental target. No rollback authorized.
VERSIONS = MappingProxyType({delivery.MANIFEST:"BCE-PORTABLE-CPU-1"})


def result(reason, *, credentials=None, count=None):
    return dict(state=reason, credentials=credentials or dict.fromkeys(ABSENT,"UNKNOWN"),
                reports=count, mutation=False, authority=False, qualification="HOLD")


def offline(*, expected_seal=None):
    """Only for a stopped owner. Never request a new root or contact the service."""
    stage = "HOLD_ROOT"
    try:
        from g21_portable_scope import Scope, names, ps, LIMIT
        from g21_1r_cleanup_observer import credential_state
        s = Scope()
        try:
            s.root.lstat()
        except FileNotFoundError:
            return result("ROOT_ABSENT",credentials=ABSENT.copy())
        with ExitStack() as stack:
            for folder in (s.root,s.meta,s.policy,s.sessions):
                s.acl.pin_dir(folder,stack)
            stage = "HOLD_FOREIGN_STATE"
            q.need(names(s.root,3)=={"ownership","policy","sessions"})
            stage = "HOLD_OWNER_OR_GUARD"
            guard = s.meta/"owner.guard"
            fd = s.acl.read_fd(guard,exclusive=True)
            stack.callback(os.close,fd)
            q.need(ps.signature(os.fstat(fd))[2] == 0)
            stage = "HOLD_FOREIGN_SESSION"
            children = names(s.sessions,1)
            if children:
                name, = children
                q.need(SESSION.fullmatch(name))
                session = s.sessions/name
                s.acl.pin_dir(session,stack)
                creds = credential_state(session,ps.safe_chain)
                if "PRESENT" in creds.values():
                    return result("HOLD_CREDENTIAL_RESIDUE",credentials=creds)
                if creds != ABSENT:
                    return result("HOLD_CREDENTIAL_STATE",credentials=creds)
                return result("HOLD_ABANDONED_SESSION",credentials=creds)
            stage = "HOLD_INVENTORY"
            files = names(s.policy,LIMIT+2)
            records = names(s.meta,LIMIT+4)
            if "ann-policy.stage" in files or any(n.endswith(".part") for n in files|records):
                return result("HOLD_INTERRUPTED_PUBLICATION",credentials=ABSENT.copy())
            q.need(ps.LOCK in files and all(ps.REPORT.fullmatch(n) for n in files-{ps.LOCK}))
            stage = "HOLD_STORE_CONTINUITY"
            try:
                inv, chain, seal = q.read_private()
            except ValueError as exc:
                if exc.args == ("HOLD_MIGRATION_REQUIRED",):
                    return result("HOLD_MIGRATION_REQUIRED",credentials=ABSENT.copy())
                if exc.args in (("HOLD_DPAPI",),("HOLD_DPAPI_INPUT",)):
                    return result("HOLD_USER_PROTECTION",credentials=ABSENT.copy())
                raise
            # Compare before releasing the guard. Reopening after offline() returns
            # would allow another owner to advance the registration in between.
            if expected_seal is not None:
                q.need(type(expected_seal) is bytes and len(expected_seal)==32 and seal==expected_seal)
            q.need(ps.signature(os.fstat(fd))==ps.signature(guard.lstat()))
            count = len(inv["reports"])
            q.need(count <= LIMIT and len(chain) == 1+inv["lock"][2]+count)
            q.need(names(s.sessions,1)==set() and names(s.policy,LIMIT+2)==files
                   and names(s.meta,LIMIT+4)==records)
            return result("HOLD_REPORT_QUOTA" if count==LIMIT else "REVALIDATE_ON_RESTART",
                          credentials=ABSENT.copy(),count=count)
    except Exception:
        return result(stage)


def refusal(*, before, after, entered_session, writes, attempts, accepted, retained=False):
    # Absence alone does not demonstrate that a credential was never created.
    valid = (before == result("ROOT_ABSENT",credentials=ABSENT)
             or (retained is True and before == result("REVALIDATE_ON_RESTART",credentials=ABSENT,count=2)))
    if (before == after and valid
            and entered_session is False and type(writes) is int and writes==0
            and type(attempts) is int and attempts==0 and accepted is False):
        return dict(scope="BEFORE_SESSION",credentials=dict.fromkeys(ABSENT,"NOT_CREATED"),
                    full_cleanup="NOT_RUN",qualification="HOLD")
    return dict(scope="UNCONFIRMED",credentials=dict.fromkeys(ABSENT,"UNKNOWN"),
                full_cleanup="HOLD",qualification="HOLD")


def review_target(path, approved_pin, previous_seal):
    """External verifier and continuity comparison only. Never switch directories."""
    try:
        from g21_portable_scope import VERSION
        if approved_pin not in VERSIONS:
            return "HOLD_UNREVIEWED_TARGET"
        if VERSIONS[approved_pin] != VERSION:
            return "HOLD_MIGRATION_REQUIRED"
        check = delivery.verify(path)
        q.need(check["manifest_sha256"] == approved_pin and check["source"] == delivery.SOURCE)
        q.need(type(previous_seal) is bytes and len(previous_seal)==32)
        q.need(offline(expected_seal=previous_seal)["state"]=="REVALIDATE_ON_RESTART")
        return "MATCH_ONLY_REQUIRES_OWNER_APPROVAL"
    except Exception:
        return "HOLD_TARGET_OR_CONTINUITY"

def retention_review(previous_seal):
    """Report only capacity and disposition for a privately anchored stopped store."""
    row = result("HOLD_MISSING_ANCHOR")
    if type(previous_seal) is bytes and len(previous_seal)==32:
        row = offline(expected_seal=previous_seal)
    count = row["reports"]
    decision = "PRESERVE_STOPPED"
    remaining = None
    if row["state"] in ("REVALIDATE_ON_RESTART","HOLD_REPORT_QUOTA"):
        q.need(type(count) is int and 0<=count<=32
               and (count==32)==(row["state"]=="HOLD_REPORT_QUOTA"))
        remaining = 32-count
        decision = "OWNER_REVIEW_REQUIRED" if not remaining else "REVALIDATE_ON_RESTART"
    return dict(row,action=decision,remaining_reports=remaining,export=False,eviction=False,
                migration=False,revocation=False,rollback=False)
