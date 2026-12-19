"""Tk beginner adapter. Uses the existing operation dispatcher and worker unchanged."""
import json, os, shutil, threading
from pathlib import Path
from studio_view_state import ViewState,NAV
from studio_help import TkHelp

class BeginnerStudio:
    def __init__(self,root,nav,home,models,settings,advanced,submit,is_busy,profile_root):
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox, simpledialog
        self.root=root;self.nav=nav;self.home=home;self.models=models;self.settings=settings;self.advanced=advanced
        self.submit=submit;self.is_busy=is_busy;self.profile_root=profile_root;self.state=ViewState();self.help=TkHelp(root)
        self.tk=tk;self.ttk=ttk;self.dialog=filedialog;self.messagebox=messagebox;self.simpledialog=simpledialog
        self.last={};self.details_open=False;self.stop_event=threading.Event()
        ttk.Label(home,text='Alege → Verifică → Convertește → Folosește',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(0,8))
        self.info=tk.StringVar();self.summary=tk.StringVar()
        self.info_label=ttk.Label(home,textvariable=self.info,justify='left',wraplength=530);self.info_label.pack(fill='x',anchor='w',pady=5)
        self.summary_label=ttk.Label(home,textvariable=self.summary,justify='left',wraplength=530);self.summary_label.pack(fill='x',anchor='w',pady=5)
        self.run_panel=ttk.Frame(home)
        self.prompt=tk.StringVar();self.limit=tk.StringVar(value='32')
        ttk.Label(self.run_panel,text='Text (ASCII)').pack(anchor='w')
        ttk.Entry(self.run_panel,textvariable=self.prompt).pack(fill='x')
        ttk.Label(self.run_panel,text='Limită tokeni (1–512)').pack(anchor='w')
        ttk.Spinbox(self.run_panel,from_=1,to=512,textvariable=self.limit).pack(anchor='w')
        self.answer=tk.StringVar()
        self.answer_label=ttk.Label(self.run_panel,textvariable=self.answer,wraplength=530,justify='left');self.answer_label.pack(fill='x',anchor='w',pady=4)
        self.actions=ttk.Frame(home);self.actions.pack(fill='x')
        self.controls=ttk.Frame(home);self.controls.pack(fill='x')
        self.details=ttk.Label(home,text='',wraplength=530,justify='left')
        self.details_btn=self.make(home,'Detalii','details',self.toggle_details)
        ttk.Label(models,text='Deschide un Brain existent',font=('Segoe UI',12,'bold')).pack(anchor='w')
        ttk.Label(models,text='Alege un Brain verificat anterior. La deschidere verific din nou fișierul; lista nu confirmă integritatea actuală.',wraplength=530).pack(anchor='w',pady=8)
        self.library_entries=[]
        self.library_box=tk.Listbox(models,height=6,exportselection=False);self.library_box.pack(fill='x')
        self.make(models,'Actualizează lista','library',self.refresh_library)
        self.make(models,'Deschide din listă','open_brain',self.library_open)
        self.make(models,'Localizează','relocate',self.library_relocate)
        self.make(models,'Elimină din listă','forget',self.library_forget)
        self.make(models,'Am deja un Brain','choose_brain',self.choose_brain)
        ttk.Label(settings,text='Profil Automat · default',font=('Segoe UI',12,'bold')).pack(anchor='w')
        ttk.Label(settings,text='Profilul local se creează numai când alegi un model sau Brain. Un profil existent nu este rescris.',wraplength=530).pack(anchor='w',pady=8)
        self.hover=tk.BooleanVar(value=True)
        line=ttk.Frame(settings);line.pack(fill='x')
        c=ttk.Checkbutton(line,text='Ajutor la staționare (800 ms)',variable=self.hover,command=lambda:self.help.gate.enable(self.hover.get()));c.pack(side='left')
        self.help.pair(line,c,'hover')
        self.make(settings,'Setări avansate','settings',lambda:self.go(advanced))
        self.nav.bind('<<NotebookTabChanged>>',lambda e:self.help.gate.clear(),add='+')
        self.nav.bind('<<NotebookTabChanged>>',lambda e:self.refresh_library() if self.nav.index(self.nav.select())==1 else None,add='+')
        self.nav.bind('<Configure>',self.resize,add='+')
        self.nav.bind('<F1>',self.page_help,add='+')
        self.render()
    def resize(self,event):
        if self.help.sticky:self.help.dismiss()
        else:self.help.gate.clear()
        for w in (self.info_label,self.summary_label,self.details,self.answer_label):w.configure(wraplength=max(240,event.width-48))
    def page_help(self,e):
        page=self.nav.index(self.nav.select())
        self.help.gate.persistent(('home','models','settings','advanced')[page],self.nav);return 'break'
    def go(self,page):
        self.help.gate.clear()
        while str(page) not in self.nav.tabs():page=page.master
        self.nav.select(page)
    def make(self,parent,label,key,command,enabled=True):
        line=self.ttk.Frame(parent);line.pack(fill='x',pady=2)
        b=self.ttk.Button(line,text=label,command=command,state='normal' if enabled else 'disabled',style='Primary.TButton' if parent==self.actions else 'TButton')
        b.pack(side='left');self.help.pair(line,b,key)
        return b
    def ensure_profile(self):
        import studio_product as sp
        p=sp.Profile(self.profile_root,'default')
        if not os.path.lexists(p.path):p.create()
        return p.config()
    def choose_source(self):
        path=self.dialog.askopenfilename(title='Alege modelul local',filetypes=[('GGUF','*.gguf'),('Toate fișierele','*')])
        if path:
            self.state.select(path);self.last={};self.render()
            if self.state.phase=='SELECTED' and not self.is_busy():self.inspect()
    def choose_target(self):
        target=self.dialog.asksaveasfilename(title='Alege un Brain nou',initialfile=Path(self.state.target).name or None,defaultextension='.bcebrain',filetypes=[('BCE Brain','*.bcebrain')])
        if target:self.state.set_target(target);self.render()
    def choose_recovery(self,published=False):
        if self.is_busy():return
        if published:
            target=self.dialog.askopenfilename(title='Alege Brain-ul deja publicat',filetypes=[('BCE Brain','*.bcebrain')])
        else:
            work=self.dialog.askdirectory(title='Alege directorul checkpoint .bcebrain.c14-work',mustexist=True)
            if not work:return
            if not work.lower().endswith('.bcebrain.c14-work'):
                self.messagebox.showerror('Recuperare','Alege directorul .bcebrain.c14-work, nu directorul părinte.');return
            target=work[:-len('.c14-work')]
        if target:
            if self.state.select_recovery(target,published):self.render()
            else:self.messagebox.showerror('Recuperare','Destinație sau inspecție neeligibilă. Verifică sursa și drepturile locale.')
    def recover(self):
        if not self.is_busy() and self.state.phase=='PUBLISHED_SELECTED':
            self.invoke('recover',dict(source=self.state.source,target=self.state.target,expected=self.state.result['sha256']))
    def choose_brain(self):
        if self.is_busy():return
        p=self.dialog.askopenfilename(filetypes=[('BCE Brain','*.bcebrain')])
        if not p:return
        digest=self.simpledialog.askstring('Referință de încredere','SHA-256 din raportul verificat al Brain-ului primit.')
        if digest is None:return
        self.state.select_brain(p,digest.strip());self.last={};self.go(self.home);self.render()
    def refresh_library(self):
        if self.is_busy():return
        import studio_product as sp
        p=sp.Profile(self.profile_root,'default')
        try:entries=sp.library(p) if os.path.lexists(p.path) else []
        except (ValueError,OSError) as exc:self.messagebox.showerror('Bibliotecă','Lista nu poate fi verificată.');return
        self.library_entries=entries;self.library_box.delete(0,'end')
        for e in entries:self.library_box.insert('end',f"{Path(e['path']).name} · {e['bytes']/1048576:.2f} MiB · reverifică la deschidere")
    def library_selected(self):
        selected=self.library_box.curselection()
        return self.library_entries[selected[0]] if selected and selected[0]<len(self.library_entries) else None
    def library_open(self):
        if self.is_busy():return
        e=self.library_selected()
        if e:self.state.select_brain(e['path'],e['sha256']);self.last={};self.go(self.home);self.render();self.open_brain()
    def library_relocate(self):
        if self.is_busy():return
        e=self.library_selected()
        if not e:return
        path=self.dialog.askopenfilename(filetypes=[('BCE Brain','*.bcebrain')])
        if path:self.state.select_brain(path,e['sha256']);self.last={};self.go(self.home);self.render();self.open_brain(remember=True)
    def library_forget(self):
        if self.is_busy():return
        e=self.library_selected()
        if not e or not self.messagebox.askyesno('Elimină din listă','Fișierul nu va fi șters. Continui?'):return
        self.submit('product-forget-brain',profile='default',expected=e['sha256'],done=lambda _:self.refresh_library())
    def save_to_library(self):
        if self.is_busy() or self.state.phase!='LOADED':return
        self.submit('product-remember-brain',profile='default',path=self.state.target,expected=self.state.brain_sha,
                    done=lambda _:self.messagebox.showinfo('Bibliotecă','Referința verificată a fost salvată local.'))
    def share_report(self):
        if self.is_busy() or not (self.last.get('receipt') or {}):return
        path=self.dialog.asksaveasfilename(defaultextension='.json',filetypes=[('Raport redactat','*.json')])
        if path:self.submit('product-report',profile='default',target=path,value=self.last,
                            observe=self.report_outcome)
    def report_outcome(self,value):
        # The shared worker reports failures even when its success callback is
        # skipped. Keep the last operation receipt and loaded Brain unchanged.
        if value.get('status')=='REPORT_EXPORTED':
            self.messagebox.showinfo('Raport redactat','Raportul a fost salvat în fișierul ales.')
        else:
            self.messagebox.showerror('Raport refuzat','Raportul nu a fost salvat. Verifică profilul și alege o destinație nouă.\n'+str(value.get('detail','Verifică Detalii.')))
    def toggle_details(self):
        self.details_open=not self.details_open;self.render()
    def invoke(self,op,args):
        if self.is_busy():return
        try:config=self.ensure_profile()
        except (ValueError,OSError) as exc:self.state.message='Profil refuzat: '+str(exc);self.render();return
        if op in ('convert','recover','confirm-rights','revoke-rights'):
            from conversion_contracts import key
            if (self.state.result.get('receipt') or {}).get('profile_digest')!=key(config):
                self.state.invalidate();self.state.phase='SELECTED';self.state.message='Profilul s-a schimbat. Verifică din nou.';self.render();return
            args=dict(args,expected_profile=key(config))
            if op in ('convert','recover') and self.state.result.get('rights_grant_id'):args['expected_rights']=self.state.result['rights_grant_id']
        if op=='run':
            from conversion_contracts import key
            if self.state.loaded_profile!=key(config):
                self.state.phase='BRAIN_SELECTED';self.state.loaded_profile='';self.state.preview='';self.state.message='Profil schimbat; verifică din nou Brain.';self.render();return
            args=dict(args,expected_profile=key(config))
        if op in ('run','convert'):
            self.stop_event.clear()
            args=dict(args,cancel=self.stop_event.is_set)
        previous=(self.last.get('receipt') or {}) if hasattr(self,'last') else {}
        from studio_view_state import sha
        if previous.get('profile_local')=='default' and sha(previous.get('operation_id')):
            args=dict(args,parent_operation_id=previous['operation_id'])
        t=self.state.begin(op)
        if t is None:return
        self.render()
        def observed(v):
            if self.state.accept(t,v):self.last=v
        def event(kind,v):
            if self.state.advance(t,kind,v):
                if kind=='PROGRESS':self.info.set(f'Copiere: {self.state.progress[0]} / {self.state.progress[1]} octeți')
                else:self.answer.set('Provizoriu: '+self.state.preview)
        self.submit('product-'+op,observe=observed,current=lambda:self.state.current(t),event=event,profile='default',**args)
    def inspect(self):self.invoke('inspect',dict(source=self.state.source))
    def confirm_rights(self):
        if self.is_busy() or self.state.phase!='RIGHTS':return
        import studio_rights as rights
        r=self.state.result
        if not self.messagebox.askyesno('Confirmă drepturile locale',
            'Sursă SHA-256: '+r['sha256']+'\nDovadă: '+str(r.get('rights_evidence_url'))+'\nSHA dovadă: '+r['rights_evidence_digest']+'\n'+str(r.get('rights_summary'))+
            '\n\nConfirm că am consultat dovada și autorizez exclusiv conversia locală (24h), fără redistribuire sau inferență.',default='no'):return
        self.invoke('confirm-rights',dict(source=self.state.source,expected=r['sha256'],evidence_digest=r['rights_evidence_digest'],attestation=rights.ATTESTATION,expected_plan=r['plan_id'],expected_inventory=r['inventory_id']))
    def revoke_rights(self):
        if self.is_busy():return
        if self.messagebox.askyesno('Revocă drepturile locale','Revoci autorizația locală pentru acest model?',default='no'):
            self.invoke('revoke-rights',dict(source=self.state.source,expected=self.state.result['sha256']))
    def convert(self):
        if self.is_busy() or self.state.phase!='READY':return
        self.state.evaluate()
        if self.state.phase!='READY':self.render();return
        if not self.messagebox.askyesno('Confirmă destinația',f'Originalul rămâne intact:\n{self.state.source}\n\nBrain nou:\n{self.state.target}\n\nContinui?'):return
        self.invoke('convert',dict(source=self.state.source,target=self.state.target,expected=self.state.result['sha256']))
    def open_brain(self,remember=False):
        if remember:
            if self.is_busy() or self.state.phase!='BRAIN_SELECTED':return
            # Relocation is an explicit adoption of the same previously trusted digest.
            t=self.state.begin('load')
            if t is None:return
            def observed(v):
                if self.state.accept(t,v):self.last=v
            self.submit('product-remember-brain',observe=observed,current=lambda:self.state.current(t),profile='default',path=self.state.target,expected=self.state.brain_sha)
        else:self.invoke('load',dict(path=self.state.target,expected=self.state.brain_sha))
    def run(self):
        if self.is_busy() or self.state.phase!='LOADED':return
        try:n=int(self.limit.get())
        except ValueError:n=0
        if not 1<=n<=512:self.state.message='Alege o limită între 1 și 512.';self.render();return
        self.invoke('run',dict(path=self.state.target,expected=self.state.brain_sha,prompt=self.prompt.get(),limit=n,route='C17'))
    def stop(self):
        if self.state.stop():self.stop_event.set();self.render()
    def resume(self):
        if not self.is_busy() and self.state.phase in ('PAUSED','RECOVERY_SELECTED'):
            self.invoke('convert',dict(source=self.state.source,target=self.state.target,expected=self.state.result['sha256'],resume_only=True))
    def render(self):
        self.help.gate.clear()
        s=self.state;r=s.result
        self.info.set(s.message)
        if hasattr(self,'run_panel'):
            if s.phase in ('LOADED','RUNNING','STOPPING') and s.brain_sha:
                self.run_panel.pack(fill='x',before=self.actions);self.answer.set(s.preview)
            else:self.run_panel.pack_forget();self.answer.set('')
        lines=[]
        if s.source:lines.append('Model: '+Path(s.source).name)
        if r.get('architecture'):lines.append('Format: GGUF · '+str(r['architecture'])+' · '+str(r.get('decoder_status')))
        compatibility=r.get('compatibility_policy')
        if compatibility:
            lines.append('Metadate Llama legacy: '+str(len(compatibility['defaulted']))+' valori implicite din referință; '+str(len(compatibility['optional_absent']))+' ID-uri opționale absente')
        if r.get('byte_fallback_count'):lines.append('Byte fallback: '+str(r['byte_fallback_count'])+' byte tokens · text ASCII delimitat')
        if s.target:lines.append('Destinație: '+s.target)
        if type(r.get('estimated_max_new_disk_bytes')) is int:
            lines.append('Disc necesar (limită conservatoare): %.1f MiB'%(r['estimated_max_new_disk_bytes']/1048576))
            try:lines.append('Disc liber: %.1f MiB'%(shutil.disk_usage(Path(s.target).parent).free/1048576))
            except (OSError,ValueError):lines.append('Disc liber: necunoscut')
        p=r.get('conversion_preview') or {}
        if p.get('required_ram_bytes') is not None:lines.append('RAM estimată inclusiv rezervă: %.1f MiB'%(p['required_ram_bytes']/1048576))
        if p.get('available_ram_bytes') is not None:lines.append('RAM disponibilă: %.1f MiB'%(p['available_ram_bytes']/1048576))
        if r:lines.append('Licență declarată: '+str(r.get('license_declared') or 'necunoscută')+' · '+('verificată' if r.get('license_verified') is True else 'neverificată'))
        if r.get('rights_status'):lines.append('Drepturi locale: '+r['rights_status'])
        self.summary.set('\n'.join(lines))
        # One primary action derived from state; a busy shared worker never admits a second action.
        focus=self.root.focus_get();restore=focus is not None and any(str(focus).startswith(str(parent)+'.') for parent in (self.actions,self.controls))
        for parent in (self.actions,self.controls):
            for w in parent.winfo_children():w.destroy()
        key,label=s.primary
        callbacks={'choose_source':self.choose_source,'inspect':self.inspect,'choose_target':self.choose_target,'confirm_rights':self.confirm_rights,'convert':self.convert,'open_brain':self.open_brain,'run':self.run,'resume':self.resume,'recover':self.recover}
        primary=None
        if key:primary=self.make(self.actions,label,key,callbacks[key],not self.is_busy())
        else:self.ttk.Label(self.actions,text=label).pack(anchor='w')
        if restore and str(self.home.master.master)==self.nav.select():
            (primary if primary is not None and not self.is_busy() else self.details_btn).focus_set()
        if r.get('rights_status')=='LOCAL_RIGHTS_CONFIRMED' and s.phase in ('READY','DESTINATION','BLOCKED'):
            self.make(self.controls,'Revocă drepturile locale','revoke_rights',self.revoke_rights,not self.is_busy())
        if r.get('rights_status')=='LOCAL_RIGHTS_CONFIRMED' and r.get('decoder_status')=='SCHEMA_PASS' and s.phase in ('READY','DESTINATION','BLOCKED','RECOVERY_SELECTED','PUBLISHED_SELECTED'):
            if s.phase!='RECOVERY_SELECTED':self.make(self.controls,'Recuperează checkpoint','resume',self.choose_recovery,not self.is_busy())
            if s.phase!='PUBLISHED_SELECTED':self.make(self.controls,'Recuperează Brain publicat','recover',lambda:self.choose_recovery(True),not self.is_busy())
        if s.phase=='LOADED':self.make(self.controls,'Salvează în bibliotecă','library',self.save_to_library,not self.is_busy())
        if self.last.get('receipt'):self.make(self.controls,'Exportă raport redactat','report',self.share_report,not self.is_busy())
        if s.phase in ('RUNNING','CONVERTING'):self.make(self.controls,'Oprește','stop',self.stop)
        if key!='choose_source':self.make(self.controls,'Alege alt model','choose_source',self.choose_source,not self.is_busy())
        if key!='choose_target' and s.phase in ('READY','DESTINATION'):self.make(self.controls,'Schimbă destinația','choose_target',self.choose_target,not self.is_busy())
        elif s.phase=='EMPTY':self.make(self.controls,'Am deja un Brain','choose_brain',lambda:self.go(self.models),not self.is_busy())
        if self.details_open:
            # Compact visible summary, full raw receipt remains in Avansat.
            receipt=(self.last.get('receipt') or {}) if isinstance(self.last,dict) else {}
            self.details.configure(text='SHA sursă: '+str(r.get('sha256','—'))+'\nSHA Brain: '+str(s.brain_sha or '—')+'\nOperație: '+str(receipt.get('operation_id','—')))
            self.details.pack(fill='x',anchor='w')
        else:self.details.pack_forget()
    def close(self):self.help.gate.clear()
