"""Bounded local C19 registry validation. Integrity is not authentication."""
import hashlib, json, re

MAX_BYTES=16*1024**2
MAX_PAYLOAD=65536
MAX_EVENTS=4096
MAX_VERSIONS=64
FINITE_SOURCE='da314dcf3b5d103718d230d03f57fc8e3c3b10a0dd32eec1667d4a4a1cbcd39a'
FINITE_PROGRAM='ebf8058e720d011497257d55c3a87e7149e4eebc83d94ca2e92aaf3b06561fec'
FINITE_EVIDENCE='e7b53a782fb95f9991826db4b364b1703187d04576e2c723d16deeafb4a7c82d'

def require(ok,msg):
    if not ok:raise ValueError(msg)
def is_sha(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None
def encoded(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def payload(body,digest):
    require(type(body) is bytes and 0<len(body)<=MAX_PAYLOAD and is_sha(digest) and hashlib.sha256(body).hexdigest()==digest,'registry evidence digest')
    obj=json.loads(body)
    require(encoded(obj)==body and type(obj) is dict,'registry canonical object')
    return obj

def observation(obj):
    if obj.get('status')=='EXPERIMENTAL_GENERATION' and obj.get('stop_reason') in ('TOKEN_LIMIT','EOS','CONTEXT_LIMIT'):return 'SUCCESS'
    if obj.get('status')=='GENERATION_REFUSED' and obj.get('stop_reason') in ('UNSUPPORTED_PIECE','UNSUPPORTED_SPECIAL'):return 'REFUSAL'
    return None

def validate(db,stamp=None):
    """Call within one read or write transaction, before using any entries."""
    require(db.execute('pragma page_count').fetchone()[0]*db.execute('pragma page_size').fetchone()[0]<=MAX_BYTES,'registry byte cap')
    expected={'c19_version':'id kind source stamp program program_sha valid','c19_head':'kind revision','c19_entry':'rev key input body sha count state conflict conflict_sha','c19_event':'id revision action key'}
    objs=[tuple(r) for r in db.execute("select type,name,tbl_name from sqlite_master")]
    allowed={('table',k,k) for k in expected}|{('index','sqlite_autoindex_c19_version_1','c19_version'),('index','sqlite_autoindex_c19_head_1','c19_head'),('index','sqlite_autoindex_c19_entry_1','c19_entry')}
    require(set(objs)==allowed,'registry schema objects')
    ddl={
        'c19_version':'CREATE TABLE c19_version(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,source TEXT NOT NULL,stamp TEXT NOT NULL,program BLOB,program_sha TEXT,valid INTEGER NOT NULL, UNIQUE(kind,source,stamp))',
        'c19_head':'CREATE TABLE c19_head(kind TEXT PRIMARY KEY,revision INTEGER NOT NULL)',
        'c19_entry':'CREATE TABLE c19_entry(rev INTEGER NOT NULL,key TEXT NOT NULL,input BLOB NOT NULL,body BLOB NOT NULL,sha TEXT NOT NULL,count INTEGER NOT NULL,state TEXT NOT NULL,conflict BLOB,conflict_sha TEXT,PRIMARY KEY(rev,key))',
        'c19_event':'CREATE TABLE c19_event(id INTEGER PRIMARY KEY,revision INTEGER NOT NULL,action TEXT NOT NULL,key TEXT)'
    }
    require(dict(db.execute("select name,sql from sqlite_master where type='table'"))==ddl,'registry schema DDL')

    for k,cols in expected.items():require(' '.join(x[1] for x in db.execute('pragma table_info('+k+')'))==cols,'registry columns')
    require([tuple(r) for r in db.execute('pragma quick_check')]==[('ok',)],'registry integrity')
    for k,cap in [('c19_version',64),('c19_entry',1024),('c19_event',4096),('c19_head',2)]:
        require(db.execute('select count(*) from '+k).fetchone()[0]<=cap,'registry row cap')
    versions={}
    for rev,kind,source,rs,program,ps,valid in db.execute('select * from c19_version'):
        require(type(rev) is int and rev>0 and kind in ('text','finite') and is_sha(source) and is_sha(rs) and type(valid) is int and valid in (0,1),'registry revision')
        require((program is None)==(ps is None) and (kind=='finite' or program is None),'registry program binding')
        if program is not None:
            obj=payload(program,ps)
            require(source==FINITE_SOURCE and ps==FINITE_PROGRAM and obj.get('source_sha256')==source and obj.get('evidence_sha256')==FINITE_EVIDENCE,'registry program provenance')
        versions[rev]=(kind,rs,valid)
    heads={};dead=set();seen=set();history={}
    for event,rev,action,key in db.execute('select * from c19_event order by id'):
        require(type(event) is int and event>0 and rev in versions,'registry event revision')
        kind,rs,valid=versions[rev]
        if action in ('ACTIVATE','ROLLBACK'):
            require(key is None and rev not in dead,'registry activation event')
            require(action=='ACTIVATE' or rev in seen,'registry rollback event')
            seen.add(rev);heads[kind]=rev
        elif action in ('INVALIDATE','FINITE_CONFLICT'):
            require(rev in seen and rev not in dead,'registry invalidation event')
            if action=='FINITE_CONFLICT':
                require(kind=='finite' and heads.get(kind)==rev and type(key) is str and len(key)<=MAX_PAYLOAD,'registry finite conflict')
                obj=json.loads(key);require(type(obj) is dict and encoded(obj).decode()==key,'registry finite conflict payload')
            else:require(key is None,'registry invalidation key')
            dead.add(rev)
            if heads.get(kind)==rev:del heads[kind]
        else:
            require(kind=='text' and heads.get(kind)==rev and rev not in dead and is_sha(key),'registry observation event')
            h=history.setdefault((rev,key),[])
            require((not h and action in ('OBSERVE','OBSERVE_REFUSAL')) or
                    (h==['OBSERVE'] and action=='VERIFY_EXACT') or
                    (h in (['OBSERVE'],['OBSERVE_REFUSAL'],['OBSERVE','VERIFY_EXACT']) and action=='CONFLICT'),'registry observation sequence')
            h.append(action)
    require(seen==set(versions) and all(versions[v][2]==int(v not in dead) for v in versions),'registry revision history')
    require(dict(db.execute('select kind,revision from c19_head'))==heads,'registry head history')
    entries=set()
    for rev,key,inp,body,digest,count,state,conflict,ch in db.execute('select * from c19_entry'):
        require((rev,key) in history,'registry entry history')
        entries.add((rev,key));h=history[(rev,key)]
        req=payload(inp,key)
        require(set(req)=={'prompt','limit','budget'} and type(req['prompt']) is str and len(req['prompt'])<=8192 and type(req['limit']) is int and 1<=req['limit']<=512 and type(req['budget']) is int and 1<=req['budget']<=128*1024**2,'registry request')
        result=payload(body,digest);kind=observation(result)
        expected='CONFLICT' if h[-1]=='CONFLICT' else 'VERIFIED' if h[-1]=='VERIFY_EXACT' else 'REFUSED' if h[0]=='OBSERVE_REFUSAL' else 'PENDING'
        require(state==expected and type(count) is int and count==(2 if 'VERIFY_EXACT' in h else 1),'registry state/count history')
        require(kind==('REFUSAL' if h[0]=='OBSERVE_REFUSAL' else 'SUCCESS'),'registry observation type')
        if state=='CONFLICT':
            contrary=payload(conflict,ch)
            # Old H1 code could record transient results as conflicts. Retain
            # those diagnostics, but never admit them under a current stamp.
            require(contrary!=result and (versions[rev][1]!=stamp or observation(contrary) is not None),'registry contradiction')
        else:require(conflict is None and ch is None,'unexpected registry contradiction')
    require(entries==set(history),'registry missing observation')
