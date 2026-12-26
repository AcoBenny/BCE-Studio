"""C20 offline orchestration; separate product profiles, explicit experimental routes."""
import contextlib, hashlib, json, os, platform, re, shutil, sqlite3, stat, sys, tempfile, time, zipfile
from pathlib import Path
import brain_container as bc
from brain_session import BrainSession
import gguf_inspector as gg
import operation_report as receipt
import hybrid_cost as hc
import studio_rights as rights
from dataclasses import asdict
from conversion_contracts import BuildTicket,Request,key,capability,legacy_llama,adapter_binding

MIB=1024**2
INTEGRITY_ALLOWANCE=4*gg.MAX_HEADER+4*bc.MAX_MANIFEST+8*MIB+bc.AUTH_MAX_BYTES
PROFILE_SCHEMA='BCE-C20-PROFILE-1'
DEFAULT=dict(schema=PROFILE_SCHEMA,budget_mib=4,reserve_disk_mib=64,reserve_ram_mib=512)
LIMITS={'config.json':4096,'c19-registry.sqlite':16*MIB}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def valid_sha(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def check_sha(v):require(valid_sha(v),'expected SHA-256 required')
def digest(path):
    with bc.opened(path) as f:
        ident=gg._file_identity(f);require(ident[2]<=gg.MAX_FILE+bc.MAX_MANIFEST+bc.FOOTER.size+8,'file cap');h=bc.digest_range(f,0,ident[2]);bc.stable(path,f,ident);return h
def safe_dir(path):
    s=Path(path).lstat();require(stat.S_ISDIR(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'regular directory required')
def file_ok(path):
    s=Path(path).lstat();require(gg._regular(s) and s.st_nlink==1,'profile file must be regular and not hardlinked')
def bounded_json(path,cap=4096):
    file_ok(path)
    with bc.opened(path) as f:
        data=f.read(cap+1);require(len(data)<=cap,'JSON size');return bc.decode(data)
def config_check(c):
    require(type(c) is dict and set(c)==set(DEFAULT) and c['schema']==PROFILE_SCHEMA,'profile settings')
    for k,lo,hi in [('budget_mib',1,128),('reserve_disk_mib',0,65536),('reserve_ram_mib',256,8192)]:
        require(type(c[k]) is int and lo<=c[k]<=hi,k+' outside policy')
    return c
def available_ram():
    if os.name=='nt':
        import legion
        return legion.metrics()['availPhys']
    if sys.platform.startswith('linux'):
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):return int(line.split()[1])*1024
    return None
def admit(c,extra=0):
    host=available_ram();need=c['reserve_ram_mib']*MIB+extra
    require(host is not None,'RESOURCE_UNKNOWN: host RAM');require(host>=need,f'LIMIT_EXCEEDED: RAM requires {need} bytes including reserve; available {host}')
    return {'available_ram_bytes':host,'required_headroom_bytes':need,'scope':'host preflight, not hard process cap'}
def metrics():
    import legion
    m=legion.metrics()
    return {k:v for k,v in m.items() if k in ('VmRSS','VmHWM','RssAnon','RssFile','read_bytes','write_bytes','rchar','wchar','workingSet','peakWorkingSet','privateBytes','readTransfer','writeTransfer','availPhys','totalPhys','loadPercent')}
def measured(fn):
    before=metrics();wall=time.perf_counter();cpu=time.process_time();r=fn()
    return dict(r,product_resources={'wall_seconds':time.perf_counter()-wall,'cpu_seconds':time.process_time()-cpu,'process_before':before,'process_after':metrics(),'scope':'whole process counters; peak is lifetime, not operation-isolated'})
def atomic_config(path,obj):
    fd,tmp=tempfile.mkstemp(prefix='.settings-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(bc.canonical(obj));bc.sync(f)
        os.replace(tmp,path);bc.sync_dir(path.parent)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def registry_check(path):
    file_ok(path);require(path.stat().st_size<=LIMITS['c19-registry.sqlite'],'registry cap')
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        db.execute('pragma trusted_schema=off');db.execute('pragma query_only=ON')
        # Admit only the original C19 table/index names and column layouts; not arbitrary SQL objects.
        db.execute('BEGIN')
        import registry_validation as rv
        rv.validate(db)
        db.execute('COMMIT')
    finally:db.close()
def registry_snapshot(path,dst):
    registry_check(path)
    source=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=2);target=sqlite3.connect(dst)
    deadline=time.monotonic()+5
    def bounded(status,remaining,total):
        require(time.monotonic()<deadline,'registry backup timeout')
    try:source.backup(target,pages=64,progress=bounded,sleep=.05)
    finally:target.close();source.close()
    registry_check(dst)

class Profile:
    def __init__(self,root,name):
        require(type(name) is str and re.fullmatch('[a-z][a-z0-9_-]{0,31}',name) is not None and name not in {'con','prn','aux','nul',*(f'com{i}' for i in range(1,10)),*(f'lpt{i}' for i in range(1,10))},'profile name')
        self.root=Path(root);self.path=self.root/name;self.name=name;self.db=self.path/'c19-registry.sqlite'
    def config(self):
        safe_dir(self.root);safe_dir(self.path)
        return config_check(bounded_json(self.path/'config.json'))
    def create(self,budget_mib=4,reserve_disk_mib=64,reserve_ram_mib=512):
        c=config_check(dict(schema=PROFILE_SCHEMA,budget_mib=budget_mib,reserve_disk_mib=reserve_disk_mib,reserve_ram_mib=reserve_ram_mib))
        self.root.mkdir(parents=True,exist_ok=True);safe_dir(self.root)
        require(not os.path.lexists(self.path),'profile already exists')
        self.path.mkdir(mode=0o700);atomic_config(self.path/'config.json',c);return c
    def configure(self,**kw):
        c=self.config();require(set(kw)<=set(DEFAULT)-{'schema'},'unknown controls')
        c=config_check(dict(c,**kw))
        # Serialize changes against a guarded final publication when store exists.
        if rights.directory(self) is not None:
            with rights.locked(self):atomic_config(self.path/'config.json',c)
        else:atomic_config(self.path/'config.json',c)
        return c
    def export(self,target,include_history=False):
        require(type(include_history) is bool,'explicit private backup policy')
        c=self.config();target=Path(target);safe_dir(target.parent)
        require(not os.path.lexists(target),'export target exists')
        with tempfile.TemporaryDirectory(dir=target.parent,prefix='.c20-export-') as t:
            tmp=Path(t);(tmp/'config.json').write_bytes(bc.canonical(c));members={'config.json':tmp/'config.json'}
            if include_history and os.path.lexists(self.db):
                registry_snapshot(self.db,tmp/self.db.name);members[self.db.name]=tmp/self.db.name
            manifest={'schema':PROFILE_SCHEMA,'members':{n:{'bytes':p.stat().st_size,'sha256':digest(p)} for n,p in members.items()}}
            zpath=tmp/'profile.zip'
            with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_STORED) as z:
                z.writestr('manifest.json',bc.canonical(manifest))
                for n,p in members.items():z.write(p,n)
            with zpath.open('r+b') as f:bc.sync(f)
            h=digest(zpath);os.link(zpath,target);bc.sync_dir(target.parent)
        return {'status':'PROFILE_EXPORTED','sha256':h,'bytes':target.stat().st_size,'scope':'C20 settings and private C19 observations; no Brain or legacy graph' if self.db.name in members else 'C20 settings only; no private history','includes_history':self.db.name in members}
    def restore(self,archive,expected):
        check_sha(expected);require(not os.path.lexists(self.path),'restore needs new profile')
        archive=Path(archive);self.root.mkdir(parents=True,exist_ok=True);safe_dir(self.root)
        with tempfile.TemporaryDirectory(dir=self.root,prefix='.c20-restore-') as t:
            tmp=Path(t);stage=tmp/'profile';stage.mkdir()
            with bc.opened(archive) as f:
                ident=gg._file_identity(f);n=ident[2]
                require(n<=sum(LIMITS.values())+65536 and bc.digest_range(f,0,n)==expected,'profile archive checksum or cap')
                with zipfile.ZipFile(f) as z:
                    names=z.namelist()
                    require(len(names)==len(set(names)) and 'manifest.json' in names and 'config.json' in names and set(names)<=set(LIMITS)|{'manifest.json'},'profile archive entries')
                    require(all(x.compress_type==zipfile.ZIP_STORED and not x.is_dir() and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG) for x in z.infolist()),'stored regular members only')
                    require(z.getinfo('manifest.json').file_size<=4096,'profile manifest cap')
                    m=bc.decode(z.read('manifest.json'))
                    require(type(m) is dict and set(m)=={'schema','members'} and m['schema']==PROFILE_SCHEMA and type(m['members']) is dict and set(m['members'])==set(names)-{'manifest.json'},'profile manifest')
                    for name,v in m['members'].items():
                        require(type(v) is dict and set(v)=={'bytes','sha256'} and type(v['bytes']) is int and 0<v['bytes']<=LIMITS[name] and valid_sha(v['sha256']) and z.getinfo(name).file_size==v['bytes'],'member bound')
                        with z.open(name) as src,(stage/name).open('xb') as dst:
                            left=v['bytes'];h=hashlib.sha256()
                            while left:
                                b=src.read(min(MIB,left));require(bool(b),'truncated member');left-=len(b);h.update(b);dst.write(b)
                            require(not src.read(1) and h.hexdigest()==v['sha256'],'profile member digest');bc.sync(dst)
                bc.stable(archive,f,ident)
            config_check(bounded_json(stage/'config.json'))
            if (stage/self.db.name).exists():registry_check(stage/self.db.name)
            # Exclusive new directory; publish config last as activation marker.
            self.path.mkdir(mode=0o700)
            owned=[]
            try:
                if (stage/self.db.name).exists():
                    os.link(stage/self.db.name,self.db);owned.append(self.db)
                config=self.path/'config.json'
                os.link(stage/'config.json',config);owned.append(config)
                bc.sync_dir(self.path);bc.sync_dir(self.root)
            except BaseException:
                # Remove only links published by this transaction; no existing
                # profile or unknown file is ever deleted.
                for path in reversed(owned):
                    if path.exists() and os.path.samefile(path,stage/path.name):path.unlink()
                try:self.path.rmdir()
                except OSError:pass
                raise
        return {'status':'PROFILE_RESTORED','scope':'new profile; historical C19 observations not eligible until fresh activation and evidence'}
    @contextlib.contextmanager
    def registry(self):
        self.config()
        require(not getattr(sys,'frozen',False),'C19 frozen runtime HOLD; select C17 explicitly')
        for path in (self.db,Path(str(self.db)+'-journal'),Path(str(self.db)+'-wal'),Path(str(self.db)+'-shm')):
            if os.path.lexists(path):file_ok(path)
        import hybrid_engine as he
        with he.Registry(self.db) as r:yield r

def _inspection(p,source,expected=None):
    import model_inventory as mi
    c=receipt.check_profile(p.config());head=admit(c,256*MIB)
    r,i,d,plan,probe=mi.external(source,expected=expected,header_guard=lambda n:admit(c,max(128*MIB,4*n)+4*MIB))
    receipt.update(source_sha256=i.source.sha256,source_id=i.source.id,inventory_id=i.id,plan_id=d.plan_id)
    result=dict(status='INSPECTED',sha256=i.source.sha256,source_bytes=i.source.length,architecture=i.architecture,tensor_count=len(i.tensors),quantization=r['quantization'],tokenizer=r['tokenizer'],license_declared=r['license_declared'],license_verified=False,hash_status='FULL_SHA256',quantization_version=i.quant_version,structural_candidate=legacy_llama(i.architecture) and i.shard_count==1,decoder_status='SCHEMA_PASS' if d.eligible else 'UNSUPPORTED_FEATURE',source_id=i.source.id,inventory_id=i.id,plan_id=d.plan_id,reasons=list(d.reasons),resource_preflight=head,estimated_max_new_disk_bytes=i.source.length+bc.MAX_MANIFEST+bc.FOOTER.size+8+8193+bc.VOLUME_PROBE_ROOM+c['reserve_disk_mib']*MIB)
    result['adapter_contract']=capability(i.architecture)
    if d.eligible:
        runtime=receipt.runtime_digest()
        if runtime is not None:
            result['adapter_binding']=adapter_binding(i,plan,runtime,key(c))
            receipt.update(adapter_digest=result['adapter_contract']['adapter_digest'],adapter_binding=result['adapter_binding'])
    if 'compatibility_policy' in r:
        result['compatibility_policy']=r['compatibility_policy']
        receipt.update(compatibility_digest=key(r['compatibility_policy']))
    if probe is not None and probe.tokenizer.byte_tokens:
        result['byte_fallback_count']=len(probe.tokenizer.byte_tokens)
        receipt.update(byte_fallback_count=result['byte_fallback_count'])
    result.update(rights.projection(p,result))
    receipt.update(rights_status=result['rights_status'],rights_evidence_digest=result.get('rights_evidence_digest'),rights_scope=result.get('rights_scope'))
    return result,i,d,probe
@receipt.tracked
def inspect(p,source,fast=False):
    if fast:
        import model_inventory as mi
        require(type(fast) is bool,'INVALID_REQUEST')
        admit(receipt.check_profile(p.config()),256*MIB)
        r=mi.header_only(source)
        result=dict(status='INSPECTED',sha256=None,source_bytes=r['file_bytes'],architecture=r['architecture'],tensor_count=r['tensor_count'],quantization=r['quantization'],tokenizer=r['tokenizer'],license_declared=r['license_declared'],structural_candidate=False,decoder_status='NOT_VALIDATED',hash_status='HEADER_ONLY')
        result['adapter_contract']=capability(r['architecture'])
        if 'compatibility_policy' in r:result['compatibility_policy']=r['compatibility_policy']
        return result
    require(type(fast) is bool,'INVALID_REQUEST')
    r,i,d,probe=_inspection(p,source)
    # Read-only UX2 projection from the existing estimator. Disk is assessed after choosing a destination.
    if d.eligible:
        import resource_plan as rp
        try:
            c=receipt.check_profile(p.config())
            plan=rp.estimate(probe,prompt_tokens=1,output_limit=1,array_budget=c['budget_mib']*MIB,available_ram=available_ram(),reserve_ram=c['reserve_ram_mib']*MIB,available_disk=None,reserve_disk=0,additional_disk=0,header_bytes=i.header_bytes)
            r['conversion_preview']=dict(eligible=plan.eligible,required_ram_bytes=plan.additional_ram_bytes+plan.reserve_ram_bytes,available_ram_bytes=plan.available_ram_bytes,reason='; '.join(plan.reasons),scope='RAM estimate only; rechecked before writes')
        except ValueError as e:r['conversion_preview']=dict(eligible=False,reason=str(e))
    return r
@receipt.tracked
def confirm_rights(p,source,expected,evidence_digest,attestation,expected_profile=None,expected_plan=None,expected_inventory=None):
    check_sha(expected)
    if expected_profile is not None:require(key(p.config())==expected_profile,'INVALID_REQUEST: profile changed since inspection')
    r,i,d,probe=_inspection(p,source,expected)
    require(d.eligible,'UNSUPPORTED_FEATURE: '+ '; '.join(d.reasons))
    for field,wanted in (('plan_id',expected_plan),('inventory_id',expected_inventory)):
        if wanted is not None:require(valid_sha(wanted) and r[field]==wanted,'RIGHTS_REQUIRED: inspection identity changed')
    rights.confirm(p,r,evidence_digest,attestation)
    return inspect(p,source)
@receipt.tracked
def revoke_rights(p,source,expected,expected_profile=None):
    check_sha(expected)
    if expected_profile is not None:require(key(p.config())==expected_profile,'INVALID_REQUEST: profile changed since inspection')
    r,i,d,probe=_inspection(p,source,expected)
    rights.revoke(p,r)
    return inspect(p,source)
def _target(source,target,i,ticket,resume_only=False):
    target=Path(target);safe_dir(target.parent)
    require(not os.path.lexists(target) and Path(source).resolve()!=target.resolve(),'destination exists or aliases source')
    require(target.suffix.lower()=='.bcebrain','destination extension')
    work=bc.stage_path(target)
    require(not Path(source).resolve().is_relative_to(work.resolve()),'source inside staging')
    done=0
    if resume_only:require(os.path.lexists(work/'journal.json'),'RESUME_MISMATCH: checkpoint missing')
    if os.path.lexists(work):
        safe_dir(work);jpath=work/'journal.json'
        if os.path.lexists(jpath):
            j=bc.state_read(jpath)
            base={'schema','source_sha256','source_bytes','committed'}
            require(type(j) is dict and ((not resume_only and set(j)==base) or (set(j)==base|{'ticket','prefix_sha256'} and j['ticket']==asdict(ticket) and valid_sha(j['prefix_sha256']))) and j['schema']==bc.SCHEMA and j['source_sha256']==i.source.sha256 and j['source_bytes']==i.source.length,'RESUME_MISMATCH: checkpoint source or ticket')
            done=j['committed'];require(type(done) is int and 0<=done<=i.source.length,'checkpoint range')
            require(os.path.lexists(work/'data'),'checkpoint stage missing');file_ok(work/'data')
        else:require(not os.path.lexists(work/'data'),'orphan stage')
    # Includes two coexisting bounded journals and lock; publication is same-volume hardlink.
    return i.source.length-done+bc.MAX_MANIFEST+bc.FOOTER.size+8+8193+bc.VOLUME_PROBE_ROOM,done
def _write(p,source,target,expected,cancel,progress,ticket=None,phase_guard=None,final_validator=None,resume_only=False):
    c=receipt.check_profile(p.config())
    def tick(n):
        if cancel and cancel():return True
        if progress and progress(n,Path(source).stat().st_size):return True
        return False
    ledger=bc.ReadLedger()
    try:return measured(lambda:bc.build(source,target,expected_source=expected,reserve_bytes=c['reserve_disk_mib']*MIB,cancel=tick,ticket=ticket,phase_guard=phase_guard,final_validator=final_validator,ledger=ledger,resume_only=resume_only))
    finally:receipt.update(custody=ledger.snapshot())
def _convert_checked(p,source,target,inspection,cancel,progress,expected_rights=None,resume_only=False):
    from dataclasses import asdict
    import resource_plan as rp
    r,i,d,probe=inspection
    require(d.eligible,'UNSUPPORTED_FEATURE: '+ '; '.join(d.reasons))
    grant=rights.authorize(p,r,expected_rights);receipt.update(rights_status='LOCAL_RIGHTS_CONFIRMED')
    c=receipt.check_profile(p.config());ticket=BuildTicket(i.source.sha256,d.plan_id,key(os.path.normcase(str(Path(target).resolve()))));additional,done=_target(source,target,i,ticket,resume_only)
    request=Request('convert',key(c),1,1,requested_context=probe.context);receipt.update(request_id=key(asdict(request)))
    resources=rp.estimate(probe,prompt_tokens=1,output_limit=1,array_budget=c['budget_mib']*MIB,available_ram=available_ram(),reserve_ram=c['reserve_ram_mib']*MIB,available_disk=shutil.disk_usage(Path(target).parent).free,reserve_disk=c['reserve_disk_mib']*MIB,additional_disk=additional,header_bytes=i.header_bytes,already_allocated_disk=done)
    receipt.update(resource_plan=asdict(resources));require(resources.eligible,'; '.join(resources.reasons))
    publication=contextlib.ExitStack()
    def guard(phase):
        try:
            # At the final link boundary, hold the same OS lock used for
            # revocation/configuration until _write returns (or raises).
            if phase=='publish_verified':publication.enter_context(rights.locked(p))
            receipt.check_profile(p.config());rights.authorize(p,r,grant);admit(c,resources.additional_ram_bytes)
        except (ValueError,OSError) as e:
            if phase=='before_stage':raise
            raise bc.Paused('rights or resource/profile pressure; checkpoint retained') from e
    def final(r):
        guard('before_publish')
        v=_validate_reader(r,r.sha256)
        require(v['status']=='DECODER_SCHEMA_PASS' and v['source_sha256']==i.source.sha256 and v.get('plan_id')==d.plan_id,'final executable plan mismatch')
        return v
    with publication:
        result=_write(p,source,target,i.source.sha256,cancel,progress,ticket,guard,final,resume_only)
    receipt.update(custody=result['custody'])
    return dict(result,source_id=i.source.id,plan_id=d.plan_id,resource_plan=asdict(resources))
@receipt.tracked
def convert(p,source,target,expected,cancel=None,progress=None,expected_profile=None,expected_rights=None,resume_only=False):
    require(type(resume_only) is bool,'INVALID_REQUEST')
    check_sha(expected)
    if expected_profile is not None:
        check_sha(expected_profile);require(key(receipt.check_profile(p.config()))==expected_profile,'INVALID_REQUEST: profile changed since inspection')
    return _convert_checked(p,source,target,_inspection(p,source,expected),cancel,progress,expected_rights,resume_only)
@receipt.tracked
def archive(p,source,target,expected,cancel=None,progress=None):
    # Explicit structural-only C14 route; not neural admission.
    check_sha(expected);admit(receipt.check_profile(p.config()),INTEGRITY_ALLOWANCE)
    return _write(p,source,target,expected,cancel,progress)
def _validate_reader(r,expected):
    import model_inventory as mi
    m=r.manifest
    try:
        report,i,d,plan,probe=mi.from_brain(r)
        r.check()
        require(d.eligible,'; '.join(d.reasons))
    except (bc.BrainError,OSError):raise
    except (ValueError,KeyError,TypeError) as e:
        r.check()
        return dict(status='STRUCTURAL_ONLY',sha256=expected,source_sha256=m['source_sha256'],reason=str(e),truth=None,neural='NOT_QUALIFIED')
    receipt.update(source_sha256=i.source.sha256,source_id=i.source.id,inventory_id=i.id,plan_id=d.plan_id)
    result=dict(status='DECODER_SCHEMA_PASS',sha256=expected,source_sha256=m['source_sha256'],source_id=i.source.id,inventory_id=i.id,plan_id=d.plan_id,architecture=i.architecture,context=probe.context,vocabulary=probe.tokenizer.size,truth=None,neural='EXPERIMENTAL_ONLY',semantic='HOLD')
    result['adapter_contract']=capability(i.architecture)
    receipt.update(adapter_digest=result['adapter_contract']['adapter_digest'])
    if 'compatibility_policy' in report:
        result['compatibility_policy']=report['compatibility_policy']
        receipt.update(compatibility_digest=key(report['compatibility_policy']))
    if probe.tokenizer.byte_tokens:
        result['byte_fallback_count']=len(probe.tokenizer.byte_tokens)
        receipt.update(byte_fallback_count=result['byte_fallback_count'])
    return result
@receipt.tracked
def validate(p,path,expected):
    check_sha(expected);admit(receipt.check_profile(p.config()),INTEGRITY_ALLOWANCE)
    ledger=bc.ReadLedger()
    try:
        with bc.BrainReader(path,expected,authenticated=True,ledger=ledger) as r:
            v=_validate_reader(r,expected);return dict(v,custody=r.stats())
    finally:receipt.update(custody=ledger.snapshot())
@receipt.tracked
def load(p,path,expected):
    r=validate(p,path,expected);require(r['status']=='DECODER_SCHEMA_PASS','decoder not supported: '+r.get('reason',''))
    return dict(r,status='LOADED_EXPERIMENTAL')
def library(p):
    p.config();path=p.path/'brain-library.json'
    if not os.path.lexists(path):return []
    data=bounded_json(path,262144)
    require(type(data) is dict and set(data)=={'schema','entries'} and data['schema']=='BCE-BRAIN-LIBRARY-1' and type(data['entries']) is list and len(data['entries'])<=128,'library schema')
    seen=set()
    for e in data['entries']:
        require(type(e) is dict and set(e)=={'sha256','path','bytes','plan_id','verified_utc'} and valid_sha(e['sha256']) and valid_sha(e['plan_id'])
                and type(e['path']) is str and 0<len(e['path'])<=4096 and Path(e['path']).is_absolute()
                and type(e['bytes']) is int and e['bytes']>0 and type(e['verified_utc']) is int and e['verified_utc']>0
                and e['sha256'] not in seen,'library entry')
        seen.add(e['sha256'])
    return data['entries']

def remember_brain(p,path,expected):
    # Explicit local trust: the caller supplies an already trusted SHA; never derive trust from the file.
    check_sha(expected);p.config();path=Path(os.path.abspath(path))
    v=load(p,path,expected);require(v['status']=='LOADED_EXPERIMENTAL' and valid_sha(v['plan_id']),'library requires verified Brain')
    size=path.stat().st_size
    entry=dict(sha256=expected,path=str(path),bytes=size,plan_id=v['plan_id'],verified_utc=int(time.time()))
    # Serialize read/modify/write on existing profile-local lock primitive.
    with bc.lock(p.path):
        entries=[e for e in library(p) if e['sha256']!=expected]
        require(len(entries)<128,'library limit')
        entries.append(entry);body=dict(schema='BCE-BRAIN-LIBRARY-1',entries=entries)
        require(len(bc.canonical(body))<=262144,'library size')
        atomic_config(p.path/'brain-library.json',body)
    return dict(v,library_saved=True)

def forget_brain(p,expected):
    check_sha(expected);p.config()
    with bc.lock(p.path):
        before=library(p);entries=[e for e in before if e['sha256']!=expected]
        require(len(entries)!=len(before),'library entry absent')
        atomic_config(p.path/'brain-library.json',dict(schema='BCE-BRAIN-LIBRARY-1',entries=entries))
    return {'status':'LIBRARY_ENTRY_REMOVED'}

@receipt.tracked
def recover(p,source,target,expected,expected_profile=None,expected_rights=None):
    # Explicit adoption after an interrupted final publish, never infer trusted digest from arbitrary input.
    check_sha(expected)
    if expected_profile is not None:require(key(receipt.check_profile(p.config()))==expected_profile,'INVALID_REQUEST: profile changed since inspection')
    r=_inspection(p,source,expected)[0]
    grant=rights.authorize(p,r,expected_rights);receipt.update(rights_status='LOCAL_RIGHTS_CONFIRMED')
    admit(receipt.check_profile(p.config()),INTEGRITY_ALLOWANCE)
    ledger=bc.ReadLedger()
    try:
        with bc.recovery_reader(target,ledger=ledger) as reader:
            h=reader.sha256;v=_validate_reader(reader,h)
            require(v['source_sha256']==expected and v['status']=='DECODER_SCHEMA_PASS' and v.get('plan_id')==r.get('plan_id'),'published target does not match inspected executable plan')
            receipt.check_profile(p.config());rights.authorize(p,r,grant);reader.check()
            return dict(status='RECOVERED_PUBLISHED',sha256=h,validation=v,custody=reader.stats())
    finally:receipt.update(custody=ledger.snapshot())
@receipt.tracked
def prepare(p,source,target,cancel=None,progress=None,expected=None):
    inspection=_inspection(p,source,expected);r=inspection[0]
    built=_convert_checked(p,source,target,inspection,cancel,progress)
    v=built['validation']
    require(v['source_sha256']==r['sha256'] and v.get('plan_id')==r['plan_id'],'source/plan binding')
    return dict(status='PREPARED',sha256=built['sha256'],inspection=r,conversion=built,validation=v)
@receipt.tracked
@hc.operation('C19_ACTIVATION','TEXT',boundary='SERVICE_BODY',receipt_update=receipt.update)
def activate(p,path,expected):
    check_sha(expected);c=receipt.check_profile(p.config())
    admit(c,INTEGRITY_ALLOWANCE+c['budget_mib']*MIB)
    with p.registry() as reg:
        selection=reg.activate('text',path,expected)
    return dict(status='ACTIVATED_EXPERIMENTAL',**selection)

def run_policy(p,path,expected,prompt,limit,route='C17',cancel=None,on_token=None,expected_profile=None,persist=False):
    if route=='C17':return 'C17_DIRECT'
    if route=='C19':return 'C19_EXACT_OPT_IN' if persist is True else 'C19_PRIVATE_DIRECT'
    return 'INVALID_POLICY'

@receipt.tracked
@hc.operation(run_policy,'TEXT',boundary='SERVICE_BODY',receipt_update=receipt.update)
def run(p,path,expected,prompt,limit,route='C17',cancel=None,on_token=None,expected_profile=None,persist=False):
    require(type(persist) is bool and (route=='C19' or not persist),'explicit C19 persistence policy')
    import resource_plan as rp
    import model_inventory as mi
    check_sha(expected);c=receipt.check_profile(p.config())
    if expected_profile is not None:
        check_sha(expected_profile);require(key(c)==expected_profile,'INVALID_REQUEST: profile changed since load')
    budget=c['budget_mib']*MIB;admit(c,INTEGRITY_ALLOWANCE+budget)
    require(route in ('C17','C19'),'explicit route required')
    require(type(limit) is int and 1<=limit<=512,'token limit')
    if cancel is not None and cancel():
        receipt.update(selected_count=0,emitted_count=0,special_stop_count=0)
        return dict(status='CANCELLED',route=route,truth=None)
    generation=None
    if route=='C19':
        require(not getattr(sys,'frozen',False),'C19 frozen runtime HOLD; select C17 explicitly')
        if not os.path.lexists(p.db):return dict(route='UNKNOWN',reason='explicit activation required',truth=None)
        with p.registry() as reg:
            head=reg.head('text',expected)
            if head is None:return dict(route='UNKNOWN',reason='explicit activation required',truth=None)
            generation=head['generation']
    def plan_for(probe,count,header,phase='preflight'):
        request=Request('run',key(c),count,limit,route=route,requested_context=probe.context);receipt.update(request_id=key(asdict(request)))
        # C17 is read-only. C19 local registry has a bounded 16 MiB profile budget plus journal.
        extra=2*LIMITS['c19-registry.sqlite'] if persist else 0
        free=shutil.disk_usage(p.path).free if persist else None
        plan=rp.estimate(probe,prompt_tokens=count,output_limit=limit,array_budget=budget,available_ram=available_ram(),reserve_ram=c['reserve_ram_mib']*MIB,available_disk=free,reserve_disk=c['reserve_disk_mib']*MIB if persist else 0,additional_disk=extra,header_bytes=header,operation='run',phase=phase)
        receipt.update(resource_plan=asdict(plan),prompt_tokens=count)
        require(plan.eligible,'; '.join(plan.reasons))
        return plan
    with BrainSession(path,expected,key([p.name,c,receipt.RUNTIME,receipt.runtime_digest()])) as session:
        try:
            with hc.phase('brain_preflight'):
                with session.lease(path,expected,session.scope) as r:
                    _,i,d,model_plan,probe=mi.from_brain(r);require(d.eligible,'UNSUPPORTED_FEATURE: '+'; '.join(d.reasons))
                    receipt.update(source_sha256=i.source.sha256,source_id=i.source.id,inventory_id=i.id,plan_id=d.plan_id)
                    descriptor=capability(i.architecture)
                    require(legacy_llama(i.architecture) and route in descriptor['routes'],'UNSUPPORTED_FEATURE: adapter route')
                    runtime=receipt.runtime_digest()
                    if runtime is not None:
                        receipt.update(adapter_digest=descriptor['adapter_digest'],adapter_binding=adapter_binding(i,model_plan,runtime,key(c)))
                    count=len(probe.tokenizer.encode(prompt));plan=plan_for(probe,count,i.header_bytes)
            if cancel is not None and cancel():
                receipt.update(selected_count=0,emitted_count=0,special_stop_count=0)
                return dict(status='CANCELLED',route=route,truth=None,resource_plan=asdict(plan))
            def admission(decoder,tokens,capacity):
                receipt.check_profile(p.config())
                require(tokens==count and capacity==plan.horizon,'INVALID_REQUEST: request geometry changed')
                actual=plan_for(decoder,tokens,i.header_bytes,phase='allocation')
                require(actual.horizon==capacity,'INVALID_REQUEST: request horizon changed')
                receipt.update(allocation_plan=asdict(actual))
            def call():
                receipt.check_profile(p.config());admit(c,plan.additional_ram_bytes)
                if route=='C17':
                    import adaptive_decoder as ad
                    with hc.phase('neural_text'):
                        hc.count('neural_text_calls');result=ad.generate(path,expected,prompt,limit,budget=budget,cancel=cancel,on_token=on_token,admission=admission,session=session)
                    return dict(status='CANCELLED' if result['stop_reason']=='CANCELLED' else result['status'],route='NEURAL_C17',truth=None,result=result)
                with p.registry() as reg:
                    # Publish C19 results only at terminal generation-checked return.
                    return reg.text(expected,prompt,limit,path,budget=budget,cancel=cancel,admission=admission,session=session,expected_generation=generation,persist=persist)
            result=measured(call);receipt.check_profile(p.config())
            return dict(result,resource_plan=asdict(plan),custody=session.stats())
        finally:receipt.update(custody=session.stats())

def save_report(p,target,value):
    c=p.config();target=Path(target);safe_dir(target.parent)
    require(not os.path.lexists(target),'report target exists')
    require(type(value) is dict,'report object')
    if 'receipt' in value:
        r=value['receipt'];require(type(r) is dict and r.get('profile_local')==p.name and r.get('profile_digest')==key(c),'INVALID_REQUEST: report belongs to another or changed profile')
    from operation_report import redact
    body=bc.canonical(dict(schema='BCE-C20-REPORT-1',result=redact(value)))
    require(len(body)<=MIB,'report cap')
    fd,tmp=tempfile.mkstemp(prefix='.c20-report-',dir=target.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(body);bc.sync(f)
        with bc.opened(Path(tmp)) as f:require(f.read(MIB+1)==body,'report readback')
        os.link(tmp,target);bc.sync_dir(target.parent)
    finally:os.unlink(tmp)
    return dict(status='REPORT_EXPORTED',sha256=hashlib.sha256(body).hexdigest(),bytes=len(body))
def dispatch(op,p,**kw):
    if op=='create':return p.create(**kw)
    if op=='settings':return p.configure(**kw) if kw else p.config()
    if op in ('export','restore'):return getattr(p,op)(**kw)
    if op=='library':return {'entries':library(p)}
    if op=='remember-brain':return remember_brain(p,**kw)
    if op=='forget-brain':return forget_brain(p,**kw)
    if op in ('registry','rollback','invalidate'):
        with p.registry() as r:
            return r.status() if op=='registry' else getattr(r,op)(**kw)
    return {'inspect':inspect,'confirm-rights':confirm_rights,'revoke-rights':revoke_rights,'convert':convert,'archive':archive,'prepare':prepare,'validate':validate,'load':load,'recover':recover,'run':run,'activate':activate,'report':save_report}[op](p,**kw)

FIXTURE_SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
def fixture_source(brain,target):
    """Only materialize the pinned redistributable synthetic C15 fixture into a new temporary file."""
    with bc.BrainReader(brain,FIXTURE_SHA) as r,Path(target).open('xb') as f:
        r.f.seek(8);left=r.manifest['source_bytes']
        while left:
            b=bc.exact(r.f,min(left,bc.CHUNK));f.write(b);left-=len(b)
        bc.sync(f);bc.stable(r.path,r.f,r.identity)
    return r.manifest['source_sha256']

def qualify(fixture,report):
    """One bounded portable lifecycle receipt; not a trained model or hardware certification."""
    import numpy as np
    report=Path(report);require(not os.path.lexists(report),'fresh report path required')
    pre=metrics();wall=time.perf_counter();cpu=time.process_time()
    with tempfile.TemporaryDirectory(prefix='bce-c20-qualify-') as tmp:
        tmp=Path(tmp);profile=Profile(tmp/'profiles','test');profile.create()
        source=tmp/'fixture.gguf';brain=tmp/'fixture.bcebrain'
        source_sha=fixture_source(fixture,source);i=inspect(profile,source);require(i['sha256']==source_sha==rights.FIXTURE_SOURCE,'fixture source custody')
        confirm_rights(profile,source,source_sha,rights.CATALOG[source_sha]['evidence_digest'],rights.ATTESTATION)
        try:convert(profile,source,brain,source_sha,progress=lambda n,total:n>0)
        except bc.Paused:pass
        else:raise ValueError('pause failed')
        require(not brain.exists(),'unvalidated publication')
        built=convert(profile,source,brain,source_sha);require(built['sha256']==FIXTURE_SHA and built['reused_bytes']>0,'resumed container parity')
        v=load(profile,brain,FIXTURE_SHA);source.unlink()
        r=run(profile,brain,FIXTURE_SHA,'ab',3,'C17')
        require(r['result']['selected_ids']==[9,3,5] and r['truth'] is None,'C15/C16/C17 generation parity')
        pack=tmp/'profile.zip';e=profile.export(pack);restored=Profile(tmp/'profiles','restored');restored.restore(pack,e['sha256'])
        require(restored.config()==profile.config(),'profile roundtrip')
        bad=tmp/'modified.bcebrain';shutil.copyfile(brain,bad)
        with bad.open('r+b') as f:f.seek(64);a=f.read(1);f.seek(64);f.write(bytes([a[0]^1]))
        try:load(profile,bad,FIXTURE_SHA)
        except ValueError:pass
        else:raise ValueError('tamper accepted')
        result=dict(status='SYNTHETIC_LIFECYCLE_PASS',scope='not trained model or physical qualification',platform=sys.platform,host={'machine':platform.machine(),'os_release':platform.release(),'logical_cpus':os.cpu_count()},numpy=np.__version__,frozen=bool(getattr(sys,'frozen',False)),source_absent=not source.exists(),source_sha256=source_sha,brain_sha256=built['sha256'],inspection=i,conversion=built,validation=v,run=r,profile_bundle_bytes=e['bytes'],profile_roundtrip='PASS',tamper='REFUSED',free_disk_bytes=shutil.disk_usage(tmp).free,hybrid='FROZEN_HOLD' if getattr(sys,'frozen',False) else 'covered by source tests',physical_ssd='NOT_MEASURED',gpu='NOT_RUN',process_before=pre,process_after=metrics(),wall_seconds=time.perf_counter()-wall,cpu_seconds=time.process_time()-cpu)
    # No overwrite; report contains only generated fixture identity/resources.
    with report.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())
    return result
