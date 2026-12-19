"""One catalog and cancellable hover/touch/key help for Studio's beginner surface."""
CATALOG={
'choose_source':('Alege modelul','Citesc detaliile fără să modific originalul.','Alege un GGUF local. Alte formate și arhivarea rămân în Avansat.'),
'inspect':('Verifică','Verific identitatea, compatibilitatea și resursele.','Citibil nu înseamnă calificat. Licența și modelul real trebuie verificate.'),
'choose_target':('Destinație','Aici se salvează un Brain separat.','Alege un nume liber și un disc cu spațiu. Niciun fișier existent nu se înlocuiește.'),
'confirm_rights':('Confirmă drepturile locale','Confirmă numai după consultarea dovezii.','Autorizație locală asociată digestului și profilului; nu confirmă licența sau redistribuirea.'),
'revoke_rights':('Revocă drepturile locale','Revocă autorizația pentru model.','Conversia sau reluarea nu mai este permisă după revocare.'),
'convert':('Convertește','Creez un Brain separat; păstrez originalul.','Confirmă destinația. Serviciul reverifică sursa, planul și resursele.'),
'choose_brain':('Am deja un Brain','Alege un Brain existent.','Pentru un Brain străin ai nevoie de o referință SHA de încredere.'),
'open_brain':('Deschide Brain','Verific integritatea și schema Brain.','Deschiderea nu califică inferența; generarea CPU rămâne experimentală.'),
'run':('Generează','Folosește Brain-ul verificat pe CPU.','Textul și limita sunt verificate; rezultatul nu este certificat.'),
'recover':('Recuperează Brain publicat','Verific fișierul deja publicat față de sursa inspectată.','Nu copiez sau înlocuiesc Brain-ul; verific planul, sursa și drepturile locale.'),
'resume':('Reia conversia','Continuă de la jurnalul salvat.','Originalul, drepturile și prefixul sunt reverificate.'),
'stop':('Oprește','Solicită oprirea la un punct sigur.','Așteaptă confirmarea; nu închide în timpul scrierii.'),
'library':('Bibliotecă','Păstrează referința locală verificată.','Lista nu reprezintă o verificare curentă și nu conține ponderi.'),
'relocate':('Localizează','Alege noua locație a aceluiași Brain.','Verific identitatea existentă înainte de actualizarea listei.'),
'forget':('Elimină din listă','Elimină doar referința locală.','Fișierul de pe disc rămâne intact.'),
'report':('Raport redactat','Exportă rezultatul fără căi sau prompturi.','Nu este un backup privat; nu include ponderi sau text generat.'),
'details':('Detalii','Arată identitatea și motivele tehnice.','Digestul este calculat automat pentru sursă. Nu confunda integritatea cu licența sau adevărul.'),
'home':('Acasă','Alege modelul și verifică dacă este eligibil.','Originalul rămâne intact; nu se descarcă nimic.'),
'models':('Modelele mele','Deschide un Brain ales explicit.','Lista conține referințe locale; fiecare deschidere verifică Brain-ul din nou.'),
'settings':('Setări','Profil local implicit, fără modificare automată.','Resursele sunt estimate și reverificate. Editarea profilurilor existente este în Avansat.'),
'hover':('Ajutor la staționare','Activează explicația după 800 ms.','Poți opri hoverul; F1 și butonul Ajutor rămân disponibile.'),
'advanced':('Avansat','Acces la instrumentele și profilurile vechi.','Funcțiile de cercetare sunt experimentale; nu reprezintă un model real calificat.'),
'back':('Înapoi','Revii la alegerea modelului.','Aprobarea este invalidată când schimbi fișierul.'),
'technical':('Instrumente avansate','Deschide fluxurile de diagnostic istorice.','Rutele, digesturile și funcțiile experimentale sunt păstrate explicit.'),
}

class HoverGate:
    """Scheduler-independent timer lifecycle; no action dispatch."""
    def __init__(self,after,cancel,show,hide):
        self.after=after;self.cancel=cancel;self.show=show;self.hide=hide
        self.token=0;self.timer=None;self.enabled=True
    def clear(self,hide=True):
        self.token+=1
        if self.timer is not None:self.cancel(self.timer);self.timer=None
        if hide:self.hide()
    def enter(self,key,anchor):
        self.clear()
        if not self.enabled:return
        token=self.token
        def fire():
            if token!=self.token:return
            self.timer=None;self.show(key,anchor,False)
        self.timer=self.after(800,fire)
    def leave(self):
        self.clear(False)
        token=self.token
        def fire():
            if token!=self.token:return
            self.timer=None;self.hide()
        self.timer=self.after(180,fire)
    def keep(self):self.clear(False)
    def persistent(self,key,anchor):
        self.clear();self.show(key,anchor,True)
    def enable(self,value):self.clear();self.enabled=bool(value)

class TkHelp:
    def __init__(self,root):
        self.root=root;self.popup=None;self.sticky=False;self.anchor=None
        self.gate=HoverGate(root.after,root.after_cancel,self.show,self.hide)
    def hide(self,restore=False):
        if self.popup is not None:
            self.popup.destroy();self.popup=None
        if restore and self.anchor is not None:
            try:
                if self.anchor.winfo_exists():self.anchor.focus_set()
            except Exception:pass
        self.sticky=False;self.anchor=None
    def dismiss(self):self.gate.clear(False);self.hide(True)
    def show(self,key,anchor,persistent):
        import tkinter as tk
        from tkinter import ttk
        if not anchor.winfo_exists() or not anchor.winfo_ismapped():return
        self.hide();self.sticky=persistent;self.anchor=anchor
        name,short,detail=CATALOG[key]
        pop=tk.Toplevel(self.root);self.popup=pop;pop.title('Ajutor pentru '+name)
        pop.transient(self.root)
        if not persistent:pop.overrideredirect(True)
        frame=ttk.Frame(pop,padding=10);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text=name,font=('Segoe UI',11,'bold')).pack(anchor='w')
        ttk.Label(frame,text=short,wraplength=280,justify='left').pack(anchor='w')
        if persistent:
            ttk.Label(frame,text=detail,wraplength=280,justify='left').pack(anchor='w',pady=6)
            close=ttk.Button(frame,text='Închide (Esc)',command=self.dismiss);close.pack(anchor='w')
            pop.protocol('WM_DELETE_WINDOW',self.dismiss);pop.bind('<Escape>',lambda e:self.dismiss())
        else:
            for w in (pop,frame,*frame.winfo_children()):
                w.bind('<Enter>',lambda e:self.gate.keep());w.bind('<Leave>',lambda e:self.gate.leave())
        pop.update_idletasks()
        # Prefer below / above anchor, clamp to visible root and display.
        x=max(0,min(anchor.winfo_rootx(),pop.winfo_screenwidth()-pop.winfo_reqwidth()))
        y=anchor.winfo_rooty()+anchor.winfo_height()
        if y+pop.winfo_reqheight()>pop.winfo_screenheight():y=max(0,anchor.winfo_rooty()-pop.winfo_reqheight())
        pop.geometry(f'+{x}+{y}')
        if persistent:close.focus_set()
    def attach(self,control,key):
        if key not in CATALOG:raise ValueError('missing help')
        control.bind('<Enter>',lambda e:(not self.sticky) and self.gate.enter(key,control),add='+')
        control.bind('<Leave>',lambda e:(not self.sticky) and self.gate.leave(),add='+')
        control.bind('<FocusIn>',lambda e:(not self.sticky) and self.gate.enter(key,control),add='+')
        control.bind('<FocusOut>',lambda e:(not self.sticky) and self.gate.leave(),add='+')
        def f1(e):self.gate.persistent(key,control);return 'break'
        control.bind('<F1>',f1,add='+')
        control.bind('<Return>',lambda e:(control.invoke(),'break')[1],add='+')
    def pair(self,parent,control,key):
        from tkinter import ttk
        self.attach(control,key)
        help_button=ttk.Button(parent,text='? Ajutor',command=lambda:self.gate.persistent(key,help_button))
        help_button.pack(side='left',padx=4)
        self.attach(help_button,key)
        return help_button

# Legacy commands retained under Advanced. Context text is shared only where the effect is identical.
_LEGACY_GROUPS=(
 (('Ask / Evidence','Hypotheses','Show history','Memory stats','Adaptive memory stats','Registry','Read settings'),'Citesc starea sau dovezile locale.','Rezultatele descriu starea locală, nu certifică adevărul semantic.'),
 (('Consolidate learning','Apply knowledge revision'),'Modific memoria cognitivă locală.','Verifică intrarea și păstrează o copie de siguranță înainte de modificare.'),
 (('Import JSON',),'Import date structurate în memoria locală.','Alege o intrare compatibilă; nu presupune că este o sursă verificată.'),
 (('Export graph backup','Export graph/C3 profile','Export C20'),'Scriu o copie locală într-un fișier separat.','Backupul poate conține date private; alege o destinație nouă.'),
 (('Restore graph backup','Restore graph/C3 profile','Restore as new'),'Restaurez dintr-o copie locală.','Respectă limitele profilului și confirmarea; nu suprascrie implicit un profil existent.'),
 (('Convert tensor (experimental)','Compose finite operators','Compile fixture','Compile archive','Compile contextual neural operator','Compile finite capability','Extract input'),'Pregătesc un artefact experimental pentru o sarcină delimitată.','Cere intrări compatibile și destinație nouă; nu reprezintă conversie universală.'),
 (('Replay operator (unit vector)','Replay hypothesis','Replay quarantined text relation','Replay review polarity hypothesis','Replay generalized review hypothesis','Replay subword hypothesis','Replay contextual neural operator','Adaptive contextual replay (C10)','Execute candidate','Execute goal and export evidence'),'Testez un operator ori obiectiv local delimitat.','Alege intrările și referințele cerute. Rezultatul experimental nu atestă adevărul.'),
 (('Run C10 adaptive','Run C9 fallback'),'Clasific text local cu modelul contextual inclus.','Sarcină experimentală în engleză ASCII; nu este generator general.'),
 (('Inspect Model','Inspect','Verify full file SHA-256 (may take time for large models)'),'Citesc modelul fără să modific ponderile.','Verificarea completă a hashului poate dura; citirea headerului nu oferă custodie completă.'),
 (('Browse',),'Alege sursa locală.','Identitatea selecției vechi nu se transferă la alt fișier.'),
 (('Open',),'Alege un Brain existent.','Alegerea nu validează integritatea; folosește o referință de încredere.'),
 (('Save as',),'Alege o destinație nouă.','Nu confirma o destinație ocupată.'),
 (('Build / Resume',),'Creez sau reiau o arhivă structurală.','Păstrează originalul și checkpointul; arhiva nu garantează execuția.'),
 (('Confirmă drepturile locale','Revocă drepturile locale'),'Gestionează autorizația locală exactă.','Consultă dovada; revocarea blochează conversia și reluarea.'),
 (('Prepare / resume','Convert pinned'),'Verific eligibilitatea și construiesc Brain separat.','Confirmă sursa, destinația, drepturile și resursele. Rutele rămân experimentale.'),
 (('Recover published',),'Reconciliez un Brain publicat cu sursa verificată.','Referința originalului este necesară; recuperarea nu forțează recopierea.'),
 (('Verify Brain','Validate','Load Brain'),'Verific fișierul Brain.','Integritatea și compatibilitatea sunt distincte; încărcarea nu înseamnă calificare reală.'),
 (('Probe next-token logits','Generate C16','Generate C17 adaptive','Run','Run with source','Source-free','Audit'),'Execut o probă neuronală sau cerere experimentală.','Verifică referința, profilul și limitele. Rezultatul poate fi incomplet sau refuzat.'),
 (('Pause at checkpoint','Cancel generation','Pause / Cancel'),'Cer oprirea operației active.','Cererea nu înseamnă confirmarea opririi; păstrează datele existente.'),
 (('Activate C19 (experimental)',),'Activez explicit Brain-ul verificat în registrul local experimental C19 al profilului selectat.','Necesită Brain și SHA-256 de încredere; modifică selecția persistentă C19, nu setările profilului și nu pornește generarea. C17 rămâne ruta implicită Acasă; C19 nu este calificat sau inclus în distribuție.'),
 (('Activate',),'Activez o revizie în registrul experimental.','Nu este calificare semantică. Verifică sursa și programul înainte de activare.'),
 (('Rollback',),'Selectez o revizie anterioară eligibilă.','Verifică identitatea și starea reviziei; nu recreez modelul.'),
 (('Invalidate',),'Pun în carantină o revizie.','Acțiune cu efect persistent; confirmă revizia exactă.'),
 (('Export report',),'Salvez un raport local redactat.','Alege un fișier nou și verifică domeniul raportat.'),
 (('Create profile',),'Creez explicit un profil local nou.','Nu înlocuiesc un profil existent.'),
 (('Save settings',),'Actualizez setările profilului selectat.','Schimbările pot invalida aprobarea anterioară; reverifică resursele.'),
)
for labels,short,detail in _LEGACY_GROUPS:
    for label in labels:CATALOG['legacy:'+label]=(label,short,detail)

def legacy_help_key(label):
    key='legacy:'+label
    if key not in CATALOG:raise ValueError('Missing advanced help: '+label)
    return key
