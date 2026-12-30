"""Owner-local G16.9R lifecycle over unchanged G16.8R cold resource gateway."""
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import struct
import sys
import time

import resource_harness_endpoint as e
import product_runtime as runtime
from portable_acl import WindowsACL
from portable_manifest import need,safe_chain,unique

ROOT=e.cold.ROOT
SESSION_NAME=re.compile(r'BCE-Genesis-Harness-([0-9a-f]{32})')
URL=re.compile(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})/v1')

class DeliveryHandler(e.Handler):
    def do_POST(self):
        if self.path!='/v1/bce/shutdown':return super().do_POST()
        try:
            need(self.header('Host')==self.server.host and self.header('Origin') in (None,self.server.origin),'HOLD_ORIGIN')
            auth=self.header('Authorization')
            if type(auth) is not str or not hmac.compare_digest(auth.encode(),('Bearer '+self.server.owner_token).encode()):
                self.error(401,'HOLD_OWNER_AUTH');return
            body=self.body()
            need(body=={'session_id':self.server.session_id},'HOLD_SESSION_ID')
        except (ValueError,TypeError,KeyError,OSError,UnicodeError,RecursionError) as exc:
            self.error(400,e.cold.reason(str(exc),'HOLD_SHUTDOWN_REQUEST'));return
        if not self.server.begin_stop():
            self.error(409,'HOLD_GATEWAY_STOPPING');return
        try:self.reply(202,{'status':'STOP_REQUESTED','release':'PENDING','session_id':self.server.session_id})
        finally:self.server.shutdown()

class DeliveryServer(e.Server):
    def __init__(self,controller,token,owner_token,session_id,port):
        need(type(owner_token) is str and e.cold.TOKEN.fullmatch(owner_token) and owner_token!=token
             and type(session_id) is str and e.cold.HEX.fullmatch(session_id),'HOLD_SESSION_AUTH')
        super().__init__(controller,token,port)
        self.owner_token=owner_token;self.session_id=session_id;self.stopping=False
        self.RequestHandlerClass=DeliveryHandler

    def start(self,body,request_id):
        with self.gate:
            need(not self.stopping,'HOLD_GATEWAY_STOPPING')
            return super().start(body,request_id)

    def begin_stop(self):
        with self.gate:
            if self.stopping:return False
            self.stopping=True
            if self.active is not None:self.abort(self.active)
            return True

    def capabilities(self):
        r=super().capabilities()
        r.update(delivery='G16.9R_WINDOWS_PORTABLE_EXPERIMENTAL',owner_shutdown='SEPARATE_OWNER_BEARER',
                 stopping=self.stopping,actual_named_harness='NOT_RUN',model_downloads=False)
        return r

def exact_session_path(path,kind):
    path=Path(path);safe_chain(path)
    m=SESSION_NAME.fullmatch(path.parent.name)
    need(m is not None and path.name==('owner.json' if kind=='OWNER' else 'session.json'),'HOLD_SESSION_PATH')
    return m.group(1)

def read_credential(acl,path,kind):
    sid=exact_session_path(path,kind);data=acl.read(path)
    k='control_key' if kind=='OWNER' else 'api_key'
    need(type(data) is dict and set(data)=={'schema','session_id','base_url',k}
         and data['schema']=='BCE-GENESIS-HARNESS-'+kind+'-1' and data['session_id']==sid
         and type(data[k]) is str and e.cold.TOKEN.fullmatch(data[k])
         and type(data['base_url']) is str,'HOLD_SESSION_SCHEMA')
    m=URL.fullmatch(data['base_url']);need(m is not None and int(m.group(1))<=65535,'HOLD_SESSION_ENDPOINT')
    return int(m.group(1)),data[k],sid

def call(port,token,method,path,body=None):
    need(type(port) is int and 1<=port<=65535 and path in ('/v1/models','/v1/bce/capabilities','/v1/bce/shutdown'),'HOLD_SESSION_ENDPOINT')
    headers={'Authorization':'Bearer '+token}
    if body is not None:headers['Content-Type']='application/json';body=json.dumps(body)
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
    try:
        conn.request(method,path,body,headers);r=conn.getresponse();data=r.read(65537)
        need(len(data)<=65536,'HOLD_SESSION_RESPONSE')
        return r.status,json.loads(data,object_pairs_hook=unique)
    finally:conn.close()

def owner_stop(path):
    port,key,sid=read_credential(WindowsACL(),path,'OWNER')
    status,row=call(port,key,'POST','/v1/bce/shutdown',{'session_id':sid})
    need(status==202 and row=={'status':'STOP_REQUESTED','release':'PENDING','session_id':sid},'HOLD_STOP_UNCONFIRMED')
    print('STOP_REQUESTED; wait for launcher exit / release receipt.',flush=True)
    return 0

def client_probe(path):
    port,key,_=read_credential(WindowsACL(),path,'API')
    status,models=call(port,key,'GET','/v1/models')
    need(status==200 and models.get('object')=='list' and type(models.get('data')) is list,'HOLD_HARNESS_MODELS')
    status,cap=call(port,key,'GET','/v1/bce/capabilities')
    need(status==200 and cap.get('schema')=='BCE-GENESIS-G16.8R-1' and cap.get('delivery')=='G16.9R_WINDOWS_PORTABLE_EXPERIMENTAL'
         and cap.get('device')=='CPU' and cap.get('persistent') is False and cap.get('tools')=='UNSUPPORTED','HOLD_HARNESS_CAPABILITIES')
    print('BCE_HARNESS_PROBE '+json.dumps({'models':models,'capabilities':cap},sort_keys=True),flush=True)
    return 0

def role_paths(args):
    out={}
    for role in e.cold.ROLES:
        raw=getattr(args,role.lower())
        if raw is None and not args.headless:
            raw=input(role+' GGUF path (Enter to skip): ').strip()
            if len(raw)>=2 and raw[0]==raw[-1]=='"':raw=raw[1:-1]
        if raw:
            p=Path(raw);safe_chain(p)
            need(p.is_file() and p.suffix.lower()=='.gguf','HOLD_MODEL_PATH')
            out[role]=str(p)
    return out

def cleanup(acl,session,created,workspace):
    # Only files created with this session's exact identity, and only empty owned
    # directories. Never recursively delete policy observations or user files.
    acl.verify(session,True)
    clean=True
    for name,identity in created.items():
        try:acl.remove(session/name,identity)
        except (OSError,ValueError):clean=False
    if workspace is not None:
        for folder in (workspace/'work',workspace/'policy',workspace):
            try:
                safe_chain(folder)
                if folder.exists():folder.rmdir()
            except (OSError,ValueError):clean=False
    try:session.rmdir()
    except OSError:clean=False
    return clean

def run(args,manifest):
    e.verify_sources()
    archive=runtime.verify_archive(runtime.bundled_archive(ROOT))
    need(e.backend.ARCHIVE==manifest['engine_archive_sha256'],'HOLD_RUNTIME_PROVENANCE')
    parent=Path(args.state_parent) if args.state_parent else Path(os.environ.get('LOCALAPPDATA',''))
    need(parent.is_absolute() and not parent.is_relative_to(ROOT),'HOLD_OWNER_PARENT');safe_chain(parent)
    acl=WindowsACL()
    # Configuration is explicit, never automatically load a model.
    models=role_paths(args) if not args.native_check else {}
    session=acl.new_root(parent)
    sid=exact_session_path(session/'session.json','API')
    created={};workspace=None;controller=None;server=None;release='NOT_STARTED';code=2
    try:
        if args.native_check:
            release='HOLD_RELEASE_UNCONFIRMED'
            r=e.backend.bridge(archive.parent,session,session)
            if r.get('status')!='PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY':
                reason=e.cold.reason(r.get('status'),'HOLD_NATIVE_CHECK')
                print('BCE_PACKAGED_NATIVE_HOLD '+json.dumps(dict(status=reason,elapsed_ns=r.get('elapsed_ns'),
                      registered_capabilities=r.get('registered_capabilities'),authority=False)),flush=True)
                raise ValueError(reason)
            need(r.get('worker_released') is True and r.get('model_loads')==0 and r.get('real_dispatches')==0
                 and r.get('authority') is False,'HOLD_NATIVE_CHECK')
            native=r['native_witness'];release='MODEL_FREE_WORKER_EXIT'
            print('BCE_PACKAGED_NATIVE '+json.dumps(dict(status=r['status'],profiles=len(native['profiles']),worker_released=True,
                  runtime_sha256=native['runtime_sha256'],archive_sha256=native['archive_sha256'],
                  model_loads=0,real_dispatches=0,authority=False,elapsed_ns=r['elapsed_ns']),sort_keys=True),flush=True)
            code=0
        else:
            workspace=session/'workspace';workspace.mkdir();safe_chain(workspace)
            controller=e.Controller(workspace=workspace,runtime_root=ROOT)
            if models:
                result=controller.configure({'models':models},persist=False)
                need(result.get('status')=='CONFIGURED_NOT_ADMITTED' and {r for r,v in result['roles'].items() if v['status']=='CONFIGURED_NOT_ADMITTED'}==set(models),
                     e.cold.reason(result.get('status'),'HOLD_CONFIG'))
            key=secrets.token_urlsafe(32);owner=secrets.token_urlsafe(32)
            server=DeliveryServer(controller,key,owner,sid,args.port)
            base=server.origin+'/v1'
            created['session.json']=acl.write(session/'session.json',dict(schema='BCE-GENESIS-HARNESS-API-1',session_id=sid,base_url=base,api_key=key))
            created['owner.json']=acl.write(session/'owner.json',dict(schema='BCE-GENESIS-HARNESS-OWNER-1',session_id=sid,base_url=base,control_key=owner))
            print('BCE_HARNESS_READY '+json.dumps(dict(base_url=base,session_file=str(session/'session.json'),owner_file=str(session/'owner.json'),
                  scope='EXPERIMENTAL_COLD_CPU',models=list(models)),ensure_ascii=True),flush=True)
            if not args.headless:print('Copy the API key privately from session.json into the harness. Ctrl+C or Stop_BCE_Genesis_Harness.cmd with owner.json to close.',flush=True)
            try:server.serve_forever(poll_interval=.05)
            except KeyboardInterrupt:pass
            code=0
    except Exception as exc:
        print(e.cold.reason(str(exc),'HOLD_DELIVERY'),file=sys.stderr,flush=True)
    finally:
        if server is not None:server.begin_stop()
        if controller is not None:
            try:
                st=controller.close();task=st.get('task')
                release=task.get('release','HOLD_RELEASE_UNCONFIRMED') if task else 'NOT_STARTED'
                if controller.quarantined or controller.busy() or release not in ('NOT_STARTED','OWNED_JOB_EXIT','OWNED_PROCESS_EXIT_UNASSIGNED'):
                    release='HOLD_RELEASE_UNCONFIRMED';code=2
            except Exception:release='HOLD_RELEASE_UNCONFIRMED';code=2
        if server is not None:server.server_close()
        try:clean=cleanup(acl,session,created,workspace) if release!='HOLD_RELEASE_UNCONFIRMED' else False
        except (OSError,ValueError):clean=False
        if not clean:code=2
        print('BCE_HARNESS_EXIT '+json.dumps(dict(release=release,cleanup='PASS' if clean else 'HOLD_RESIDUAL',status='PASS' if code==0 else 'HOLD')),flush=True)
    return code
