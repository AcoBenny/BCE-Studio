"""Local-only product conversion authority. Trusted local OS account, not legal certification."""
import contextlib, hashlib, hmac, os, secrets, stat, time
from pathlib import Path
import brain_container as bc
from conversion_contracts import key,sha

POLICY='BCE-LOCAL-RIGHTS-1'
SCOPE='LOCAL_CONVERT_ONLY'
TTL=86400
ATTESTATION='I reviewed the source evidence and authorize local conversion only.'
CATALOG={'047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b':{
    'evidence_digest':'49543eb469ca1c7047b82d382fa0401812338488e1dda19a5ffb231724e09ebf',
    'evidence_url':'https://github.com/AcoBenny/BCE-Studio/blob/99733726c8465518a22c157e9d250e413a67283f/research/mb2-neural/c21/STORIES260K-ADMISSION.md',
    'summary':'Stories260K: upstream MIT and conversion lineage documented; embedded license absent. No redistribution or inference authorization.',
    'license_declared':None}}
# Historical redistributable synthetic C15 fixture only; separate from trained-model rights.
FIXTURE_SOURCE='4eb9bb6c24bfc58e2ccd7e857ba8d464149041f837f6893ea954e10b7468e3b6'
CATALOG[FIXTURE_SOURCE]={'evidence_digest':'233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911',
    'evidence_url':'historical pinned synthetic C15 Brain SHA-256','summary':'Redistributable synthetic C15 qualification fixture only.','license_declared':'MIT'}
def require(ok,msg):
    if not ok:raise ValueError('RIGHTS_REQUIRED: '+msg)
def directory(p,create=False):
    p.config();d=p.path/'local-rights'
    if create:
        try:d.mkdir(mode=0o700)
        except FileExistsError:pass
    if not os.path.lexists(d):return None
    s=d.lstat();require(stat.S_ISDIR(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'unsafe rights store')
    if os.name!='nt':require(s.st_uid==os.getuid() and not s.st_mode&0o077,'unsafe rights store permissions')
    return d
def read(p,cap):
    s=p.lstat();require(s.st_nlink==1 and stat.S_ISREG(s.st_mode),'unsafe rights file')
    if os.name!='nt':require(s.st_uid==os.getuid() and not s.st_mode&0o077,'unsafe rights file permissions')
    with bc.opened(p) as f:
        fs=os.fstat(f.fileno());require(bc.gg._fingerprint(s)==bc.gg._fingerprint(fs) and fs.st_nlink==1,'rights file changed')
        ident=bc.gg._fingerprint(fs);b=f.read(cap+1);bc.stable(p,f,ident)
    require(len(b)<=cap,'rights file cap');return b
def secret(d,create=False):
    p=d/'authority.key'
    if create and not os.path.lexists(p):write_new(p,secrets.token_bytes(32))
    b=read(p,32);require(len(b)==32,'authority key');return b
def write_new(path,b):
    # Exclusive publication; no overwriting immutable grants/tombstones.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);bc.sync(f)
    bc.sync_dir(path.parent)
def sign(k,body):return hmac.new(k,bc.canonical(body),hashlib.sha256).hexdigest()
def sealed(k,body):return bc.canonical({'body':body,'mac':sign(k,body)})
def unseal(d,path):
    k=secret(d);v=bc.decode(read(path,8192))
    require(type(v) is dict and set(v)=={'body','mac'} and type(v['body']) is dict and isinstance(v['mac'],str) and hmac.compare_digest(v['mac'],sign(k,v['body'])),'invalid rights authentication')
    return v['body']
def binding(p,r):
    e=CATALOG.get(r.get('sha256'))
    if not e or r.get('license_declared')!=e['license_declared'] or r.get('hash_status')!='FULL_SHA256' or r.get('decoder_status')!='SCHEMA_PASS':return None
    b={k:r.get(k) for k in ('sha256','source_id','inventory_id','plan_id')}
    if not all(sha(v) for v in b.values()):return None
    # Atomic settings replacement invalidates grants even when old values are restored.
    config=p.path/'config.json';before=bc.gg._fingerprint(config.lstat());c=p.config()
    require(before==bc.gg._fingerprint(config.lstat()),'profile changed while binding')
    return dict(b,policy=POLICY,scope=SCOPE,evidence_digest=e['evidence_digest'],profile_digest=key(c),profile_epoch=key(before),profile_binding=key(os.path.normcase(str(p.path.resolve()))))
def active(p,r):
    b=binding(p,r)
    if b is None:return None
    d=directory(p)
    if d is None:return None
    pointer=d/(key(b)+'.active')
    if not os.path.lexists(pointer):return None
    v=unseal(d,pointer);g=v.get('grant')
    require(set(v)=={'grant'} and sha(g),'invalid grant pointer')
    body=unseal(d,d/(g+'.grant'))
    require(key(body)==g and set(body)=={'binding','created_utc','expires_utc','nonce','attestation'} and body['binding']==b and body['attestation']==ATTESTATION,'rights grant binding')
    require(type(body['created_utc']) is int and type(body['expires_utc']) is int and body['expires_utc']==body['created_utc']+TTL,'rights expiry')
    marker=d/(g+'.revoked')
    if os.path.lexists(marker):
        rev=unseal(d,marker);require(set(rev)=={'grant','revoked_utc'} and rev['grant']==g and type(rev['revoked_utc']) is int,'invalid revoke marker')
        return None
    if not body['created_utc']<=int(time.time())<body['expires_utc']:return None
    return g
def projection(p,r):
    b=binding(p,r)
    if b is None:return {'rights_status':'RIGHTS_UNAVAILABLE'}
    e=CATALOG[r['sha256']]
    out={'rights_status':'RIGHTS_CONFIRMATION_REQUIRED','rights_evidence_digest':e['evidence_digest'],'rights_evidence_url':e['evidence_url'],'rights_summary':e['summary'],'rights_scope':SCOPE}
    try:
        g=active(p,r)
        if g:out.update(rights_status='LOCAL_RIGHTS_CONFIRMED',rights_grant_id=g)
    except (ValueError,OSError,bc.BrainError):out['rights_status']='RIGHTS_STORE_INVALID'
    return out
@contextlib.contextmanager
def locked(p,create=False):
    d=directory(p,create)
    require(d is not None,'no local rights store')
    ident=bc.dir_identity(d)
    with bc.lock(d):
        bc.pinned_dir(d,ident);yield d;bc.pinned_dir(d,ident)
def confirm(p,r,evidence,attestation):
    b=binding(p,r)
    require(b is not None and b['evidence_digest']==evidence and attestation==ATTESTATION,'exact reviewed evidence and explicit local-only attestation required')
    with locked(p,True) as d:
        require(binding(p,r)==b,'profile changed')
        k=secret(d,True);g=active(p,r)
        if g:return g
        with os.scandir(d) as entries:
            for n,_ in enumerate(entries):require(n<1024,'rights store capacity; manual review required')
        now=int(time.time());body=dict(binding=b,created_utc=now,expires_utc=now+TTL,nonce=secrets.token_hex(32),attestation=ATTESTATION)
        g=key(body);write_new(d/(g+'.grant'),sealed(k,body))
        # Pointer replace is atomic; previous immutable grant/revocation remains.
        import tempfile
        fd,tmp=tempfile.mkstemp(prefix='.rights-',dir=d)
        try:
            with os.fdopen(fd,'wb') as f:f.write(sealed(k,{'grant':g}));bc.sync(f)
            os.replace(tmp,d/(key(b)+'.active'));bc.sync_dir(d)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return g
def revoke(p,r):
    with locked(p) as d:
        g=active(p,r);require(g is not None,'no active grant')
        write_new(d/(g+'.revoked'),sealed(secret(d),dict(grant=g,revoked_utc=int(time.time()))))
        return g
def authorize(p,r,grant=None):
    g=active(p,r);require(g is not None and (grant is None or g==grant),'missing, expired, changed or revoked authorization')
    return g
