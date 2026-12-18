"""UX1–UX3 source-level navigation/view model; no execution or license authority."""
from dataclasses import dataclass
from pathlib import Path
import os, shutil, re

NAV=('Acasă','Modelele mele','Setări','Avansat')
ACTIONS={
    'EMPTY':('choose_source','Alege modelul'),'SELECTED':('inspect','Verifică'),
    'INSPECTING':(None,'Verificare în curs'),'RIGHTS':('confirm_rights','Confirmă drepturile locale'),'CONFIRMING':(None,'Confirmare în curs'),'REVOKING':(None,'Revocare în curs'),'BLOCKED':('choose_source','Alege alt model'),
    'DESTINATION':('choose_target','Alege destinația'),'READY':('convert','Convertește'),
    'CONVERTING':(None,'Conversie în curs'),'PUBLISHED':('open_brain','Deschide Brain'),
    'BRAIN_SELECTED':('open_brain','Verifică și deschide'),'LOADING':(None,'Verificare Brain'),
    'LOADED':('run','Generează'), 'RUNNING':(None,'Generare în curs'),
    'PAUSED':('resume','Reia conversia'), 'RECOVERY_SELECTED':('resume','Reia conversia salvată'), 'PUBLISHED_SELECTED':('recover','Verifică Brain publicat'), 'RECOVERING':(None,'Recuperare în curs'), 'STOPPING':(None,'Aștept confirmarea opririi'),
    'FAILED':('inspect','Verifică din nou')
}

def sha(v):return isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) is not None

def free_name(source):
    p=Path(source)
    for n in range(100):
        dst=p.with_name(p.stem+('' if not n else f'-{n}')+'.bcebrain')
        if not os.path.lexists(dst) and not os.path.lexists(str(dst)+'.c14-work'):return str(dst)
    return ''

def destination_reason(source,target,required,free=None):
    if not target:return 'Alege un fișier Brain nou.'
    try:
        p=Path(target)
        if p.suffix.lower()!='.bcebrain' or p.resolve()==Path(source).resolve():return 'Alege un fișier .bcebrain diferit de original.'
        if os.path.lexists(p) or os.path.lexists(str(p)+'.c14-work'):return 'Destinația este ocupată sau are un checkpoint. Alege alta; folosește Recuperare pentru un checkpoint existent.'
        if not p.parent.is_dir() or p.parent.resolve()!=p.parent.absolute():return 'Alege un director local existent, fără redirecționare.'
        if type(required) is not int or required<=0:return 'Spațiul necesar nu este cunoscut.'
        available=shutil.disk_usage(p.parent).free if free is None else free
        if type(available) is not int or available<required:return 'Spațiu insuficient. Schimbă destinația.'
    except (OSError,ValueError):return 'Destinația nu poate fi verificată.'
    return ''

@dataclass(frozen=True)
class Ticket:
    epoch:int
    operation:str
    source:str
    target:str
    profile:str

class ViewState:
    def __init__(self):
        self.epoch=0;self.profile='default';self.source='';self.target='';self.result={};self.brain_sha='';self.phase='EMPTY';self.message='Transformă un model local într-un fișier BCE separat. Originalul rămâne intact.';self.pending=None;self.loaded_profile='';self.progress=None;self.preview='';self.token_index=0
    def invalidate(self):
        self.epoch+=1;self.pending=None;self.result={};self.brain_sha='';self.loaded_profile='';self.progress=None;self.preview='';self.token_index=0
    def select(self,path):
        self.invalidate();self.source=str(path);self.target='';self.phase='SELECTED';self.message='Verifică modelul fără să îl modifici.'
        if not Path(path).is_file() or Path(path).is_symlink() or Path(path).suffix.lower()!='.gguf':
            self.phase='BLOCKED';self.message='Alege un fișier GGUF local. Directoarele, linkurile și alte formate nu sunt eligibile în fluxul curent.'
    def select_brain(self,path,digest):
        self.invalidate();self.source='';self.target=str(path);self.brain_sha=digest
        self.phase='BRAIN_SELECTED';self.message='Referința SHA trebuie să provină dintr-o dovadă de încredere, nu din fișierul importat.'
        if not sha(digest) or not Path(path).is_file() or Path(path).is_symlink() or Path(path).suffix.lower()!='.bcebrain':
            self.phase='BLOCKED';self.message='Brain sau referință de încredere indisponibilă. Nu este încărcat.'
    def begin(self,op):
        allowed={'inspect':('SELECTED','FAILED'),'confirm-rights':('RIGHTS',),'revoke-rights':('READY','DESTINATION','BLOCKED'),'convert':('READY','PAUSED','RECOVERY_SELECTED'),'recover':('PUBLISHED_SELECTED',),'load':('BRAIN_SELECTED','PUBLISHED'),'run':('LOADED',)}
        if self.pending or self.phase not in allowed.get(op,()) or (op=='run' and not sha(self.loaded_profile)):return None
        self.epoch+=1;self.pending=Ticket(self.epoch,op,self.source,self.target,self.profile);self.progress=None
        if op=='run':self.preview='';self.token_index=0
        self.phase={'inspect':'INSPECTING','confirm-rights':'CONFIRMING','revoke-rights':'REVOKING','convert':'CONVERTING','recover':'RECOVERING','load':'LOADING','run':'RUNNING'}[op]
        self.message={'inspect':'Verific modelul și resursele disponibile.','confirm-rights':'Verific autorizația locală.','revoke-rights':'Revoc autorizația locală.','convert':'Serviciul reverifică identitatea și resursele înainte de scriere.','recover':'Verific Brain publicat față de sursa inspectată.','load':'Verific integritatea și compatibilitatea Brain.','run':'Generez local; rezultatul este provizoriu.'}[op]
        return self.pending
    def current(self,t):return t is not None and t==self.pending and t.epoch==self.epoch and (t.source,t.target,t.profile)==(self.source,self.target,self.profile)
    def stop(self):
        if self.pending is None or self.pending.operation not in ('convert','run') or self.phase=='STOPPING':return False
        self.phase='STOPPING';self.message='Oprire solicitată. Aștept confirmarea serviciului.';return True
    def advance(self,t,kind,value):
        if not self.current(t) or self.phase=='STOPPING' or not isinstance(value,dict):return False
        if kind=='PROGRESS' and t.operation=='convert':
            n,total=value.get('done'),value.get('total')
            if type(n) is not int or type(total) is not int or not 0<=n<=total or (self.progress and (n<self.progress[0] or total!=self.progress[1])):return False
            self.progress=(n,total);return True
        if kind=='TOKEN' and t.operation=='run':
            piece=value.get('piece');index=value.get('index')
            if type(index) is not int or index!=self.token_index+1 or type(piece) is not str or len(self.preview)+len(piece)>65536:return False
            self.token_index=index;self.preview+=piece;return True
        return False
    def accept(self,t,value):
        if not self.current(t):return False
        self.pending=None
        if not isinstance(value,dict):value={}
        if t.operation in ('inspect','confirm-rights','revoke-rights'):
            if t.operation!='inspect' and (value.get('sha256')!=self.result.get('sha256') or value.get('plan_id')!=self.result.get('plan_id')):
                self.invalidate();self.phase='SELECTED';self.message='Confirmare nevalidă; verifică din nou.';return True
            self.result=value
            if value.get('status')!='INSPECTED' or value.get('hash_status')!='FULL_SHA256' or not sha(value.get('sha256')):
                self.phase='FAILED';self.message='Inspecția nu a fost confirmată. '+str(value.get('detail','Verifică fișierul și resursele.'));return True
            if t.operation=='inspect':self.target=free_name(self.source)
            self.evaluate()
        elif t.operation in ('convert','recover'):
            v=value.get('validation') or {}
            if (value.get('receipt') or {}).get('status')=='PAUSED':
                self.phase='PAUSED';self.message='Pauză confirmată de serviciu. Păstrează originalul; reluarea reverifică jurnalul și drepturile.';return True
            if value.get('status')==('CONTAINER_PASS' if t.operation=='convert' else 'RECOVERED_PUBLISHED') and sha(value.get('sha256')) and v.get('status')=='DECODER_SCHEMA_PASS' and v.get('source_sha256')==self.result.get('sha256') and v.get('plan_id')==self.result.get('plan_id'):
                self.brain_sha=value['sha256'];self.phase='PUBLISHED';self.message='Brain publicat și validat ca schemă; modelul real și utilizarea rămân necalificate.'
            else:self.phase='FAILED';self.message='Conversia nu a fost confirmată. Originalul rămâne intact. '+str(value.get('detail','Consultă Detalii.'))
        elif t.operation=='load':
            rc=value.get('receipt') or {}
            if value.get('status')=='LOADED_EXPERIMENTAL' and value.get('sha256')==self.brain_sha and (not rc or (rc.get('profile_local')==self.profile and rc.get('brain_sha256')==self.brain_sha and sha(rc.get('profile_digest')))):
                self.phase='LOADED';self.loaded_profile=(value.get('receipt') or {}).get('profile_digest','');self.message='Brain verificat; generarea CPU este experimentală, nu certificată.'
            else:self.phase='BRAIN_SELECTED';self.message='Brain refuzat. '+str(value.get('detail','Verifică referința.'))
        elif t.operation=='run':
            rc=value.get('receipt') or {};data=value.get('result') or {}
            self.phase='LOADED';self.preview=''
            if rc.get('brain_sha256')!=self.brain_sha or rc.get('profile_digest')!=self.loaded_profile or rc.get('profile_local')!=self.profile:
                self.phase='BRAIN_SELECTED';self.loaded_profile='';self.message='Rezultat refuzat: identitate sau profil diferit. Reverifică Brain.';return True
            if value.get('route')=='NEURAL_C17' and value.get('status') in ('EXPERIMENTAL_GENERATION','CANCELLED','GENERATION_REFUSED'):
                self.preview=data.get('text','') if isinstance(data.get('text',''),str) else ''
                self.message='Rezultat experimental. '+('Oprit; rezultat incomplet.' if value.get('status')!='EXPERIMENTAL_GENERATION' else 'Finalizat. '+str(data.get('stop_reason','')))
            elif value.get('status')=='CANCELLED':self.message='Oprire confirmată înainte de generare.'
            else:self.phase='BRAIN_SELECTED';self.loaded_profile='';self.message='Generare refuzată. Reverifică Brain și resursele.'
        return True
    def evaluate(self,free=None):
        r=self.result
        if r.get('status')!='INSPECTED' or not sha(r.get('sha256')) or r.get('hash_status')!='FULL_SHA256':
            self.phase='BLOCKED';self.message='Identitate sau plan neconfirmat.';return
        if r.get('decoder_status')!='SCHEMA_PASS':
            self.phase='BLOCKED';self.message='Fișier citibil, dar execuția nu este compatibilă: '+ '; '.join(map(str,r.get('reasons',[])));return
        if not sha(r.get('plan_id')):
            self.phase='BLOCKED';self.message='Plan executabil neconfirmat.';return
        if r.get('license_verified') is not True:
            status=r.get('rights_status')
            if status=='RIGHTS_CONFIRMATION_REQUIRED' and sha(r.get('rights_evidence_digest')):
                self.phase='RIGHTS';self.message='Verifică proveniența și confirmă doar conversia locală.';return
            if status!='LOCAL_RIGHTS_CONFIRMED' or not sha(r.get('rights_grant_id')):
                self.phase='BLOCKED';self.message='Drepturi locale neconfirmate sau indisponibile. Conversia normală este blocată.';return
        preview=r.get('conversion_preview') or {}
        if preview.get('eligible') is not True:
            self.phase='BLOCKED';self.message='Resurse sau plan insuficiente: '+str(preview.get('reason') or 'estimare indisponibilă');return
        reason=destination_reason(self.source,self.target,r.get('estimated_max_new_disk_bytes'),free)
        self.phase='DESTINATION' if reason else 'READY'
        self.message=reason or 'Destinație nouă; originalul rămâne intact. Confirmă înainte de conversie.'
    def set_target(self,target,free=None):
        if self.pending or self.phase not in ('READY','DESTINATION','BLOCKED') or not self.result:return False
        self.epoch+=1;self.target=str(target);self.evaluate(free);return True
    def select_recovery(self,target,published=False):
        r=self.result
        if self.pending or self.phase not in ('READY','DESTINATION','BLOCKED','RECOVERY_SELECTED','PUBLISHED_SELECTED') or r.get('hash_status')!='FULL_SHA256' or not sha(r.get('sha256')) or not sha(r.get('plan_id')) or r.get('decoder_status')!='SCHEMA_PASS' or r.get('rights_status')!='LOCAL_RIGHTS_CONFIRMED' or not sha(r.get('rights_grant_id')):return False
        p=Path(target)
        try:
            if p.suffix.lower()!='.bcebrain' or p.resolve()==Path(self.source).resolve():return False
        except (OSError,ValueError,RuntimeError):return False
        self.epoch+=1;self.target=str(p);self.phase='PUBLISHED_SELECTED' if published else 'RECOVERY_SELECTED'
        self.message='Recuperare explicită; serviciul reverifică identitatea și drepturile. Nu înlocuiește fișiere.'
        return True
    @property
    def primary(self):
        if self.phase=='LOADED' and not sha(self.loaded_profile):return (None,'Brain verificat; referință de profil necesară')
        return ACTIONS[self.phase]
