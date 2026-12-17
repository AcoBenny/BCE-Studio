"""C21-B6 operation-scoped authenticated Brain custody; no global reader/KV cache."""
import copy, os, threading, time
from pathlib import Path
import brain_container as bc
from conversion_contracts import sha

MAX_LIFETIME=3600

class LeaseSegment:
    def __init__(self,lease,view):self._lease=lease;self._view=view
    def tell(self):self._lease.check();return self._view.tell()
    def seek(self,offset,whence=0):self._lease.check();return self._view.seek(offset,whence)
    def read(self,n):self._lease.check();return self._view.read(n)

class ReaderLease:
    """Sequential exclusive lease. Never hands raw file, shared mutable metadata or KV to a decoder."""
    def __init__(self,session,path,expected,scope):
        self._session=session;self.path=Path(path);self.expected=expected;self.scope=scope;self._active=False
    def __enter__(self):
        session=self._session
        self._reader=session._acquire(self)
        self._active=True
        try:
            self.manifest=copy.deepcopy(self._reader.manifest)
            self.index={t['name']:t for t in self.manifest['ir']['tensors']}
            return self
        except BaseException:
            self.__exit__(None,None,None);raise
    def check(self):
        bc.require(self._active,'expired Brain lease')
        self._session._check(self.path,self.expected,self.scope)
        try:self._reader.check()
        except (ValueError,OSError):self._session.invalidate();raise
    def segment(self):
        self.check();return LeaseSegment(self,self._reader.segment())
    def read(self,name,offset,length):
        self.check()
        try:return self._reader.read(name,offset,length)
        except (ValueError,OSError):
            if self._reader.invalid or self._reader.access.failed:self._session.invalidate()
            raise
    def stats(self):return self._session.stats()
    def __exit__(self,*args):
        if self._active:
            self._active=False;self._session._release(self)

class BrainSession:
    """One trusted SHA, selection/profile/runtime scope and owning thread.

    Authenticated pages prove the bytes served, not physical file immutability.
    A new session always rescans the complete artifact. Unknown stable file identity
    (or explicit no-reuse policy) forces full scan at every lease.
    """
    def __init__(self,path,expected,scope,*,reuse=True,lifetime=MAX_LIFETIME):
        bc.require(sha(expected) and sha(scope) and type(reuse) is bool and type(lifetime) is int and 1<=lifetime<=MAX_LIFETIME,'invalid Brain session contract')
        self.path=Path(os.path.abspath(path));self.expected=expected;self.scope=scope
        self.reuse=reuse;self.lifetime=lifetime;self.ledger=bc.ReadLedger()
        self._reader=None;self._active=None;self._owner=None;self._closed=True;self._invalid=False
        self.leases=0;self.reused_leases=0
    def __enter__(self):
        bc.require(self._owner is None,'session cannot reopen')
        self._owner=threading.get_ident();self._closed=False;self._deadline=time.monotonic()+self.lifetime
        try:
            st=self.path.lstat()
            # Stable inode/device is a necessary, not sufficient, condition.
            self.reuse=self.reuse and bool(st.st_dev and st.st_ino)
            return self
        except BaseException:self._closed=True;raise
    def _thread(self):bc.require(threading.get_ident()==self._owner,'concurrent Brain access refused')
    def _check(self,path,expected,scope):
        self._thread();bc.require(not self._closed and not self._invalid,'Brain session closed or invalidated')
        if (Path(os.path.abspath(path))!=self.path or expected!=self.expected or scope!=self.scope or time.monotonic()>=self._deadline):
            self.invalidate();raise bc.BrainError('Brain session scope changed or expired')
        if self._reader is not None:
            try:self._reader.check()
            except (ValueError,OSError):self.invalidate();raise
    def lease(self,path,expected,scope):
        return ReaderLease(self,path,expected,scope)
    def _acquire(self,lease):
        self._check(lease.path,lease.expected,lease.scope)
        bc.require(self._active is None,'concurrent Brain lease refused')
        try:
            if self._reader is None:
                self._reader=bc.BrainReader(self.path,self.expected,authenticated=True,ledger=self.ledger).__enter__()
            else:self.reused_leases+=1
            self.leases+=1;self._active=lease;return self._reader
        except BaseException:self.invalidate();raise
    def verify(self,path,expected,scope):
        # No raw reader transfer; verify/reverify on first or no-reuse lease.
        with self.lease(path,expected,scope) as r:r.check()
    def _release(self,lease):
        self._thread();bc.require(self._active is lease,'foreign Brain lease')
        self._active=None
        if not self.reuse or self._invalid:
            if self._reader is not None:self._reader.__exit__(None,None,None);self._reader=None
    def invalidate(self):
        self._thread();self._invalid=True
        if self._reader is not None:self._reader.invalidate()
        if self._active is None and self._reader is not None:self._reader.__exit__(None,None,None);self._reader=None
    def stats(self):return dict(self.ledger.snapshot(),leases=self.leases,reused_leases=self.reused_leases)
    def __exit__(self,*args):
        self._thread();self._closed=True
        if self._reader is not None:self._reader.__exit__(*args);self._reader=None
