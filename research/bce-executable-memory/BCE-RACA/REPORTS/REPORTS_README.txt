BCE Cognitive Studio | Report Center Hotfix
==========================================
Extrage arhiva completa intr-un director nou, inchide BCE anterior si porneste
START_BCE.cmd. Pastreaza arhiva de surse, runtime-ul CPU si Python/VC existente.
NU trebuie sa activezi Gemma din nou ca sa recuperezi raportul vechi.

Brain Manager -> Rapoarte anterioare si directorul general -> Copiaza jurnalul
llama.cpp. Lipeste textul aici dupa ce il verifici. Daca jurnalul nu exista,
Deschide directorul te duce la ultimul raport gasit in sesiunile recente.
Alternativ, Toate rapoartele locale deschide directorul general in Explorer.

Dupa o activare, actiunile raportului curent sunt chiar sub starea modelului:
Deschide directorul / Copiaza calea / Copiaza JSON / Copiaza jurnalul llama.cpp.
Developer Lab are propriile butoane pentru raportul de test si pentru ultima
interogare cognitiva. Copierea JSON citeste fisierul real, nu sumarul din ecran.
Cand clipboard-ul este indisponibil, caseta selectabila permite Ctrl+C.
Textul neschimbat nu mai este rescris de polling. Accesul este local, la
rapoarte cunoscute; nu sunt acceptate cai furnizate din browser, fisiere secrete
sau uploaduri automate. Jurnalul poate contine date personale: verifica-l.

admission.json primit: native_launch=true, phase=loading, exit_code=1;
Job readback nu mai este blocajul observat. Cauza iesirii llama.cpp nu poate fi
dedusa din JSON. managed-stop.json confirma doar STOPPED; fara metrici proces.
Developer Lab: metadata-cpu HOLD_ADAPTER ValueError; mesaj intern indisponibil.
Nu am modificat motorul, profilul de resurse, Job Object sau parametrii llama.cpp.
Nu am eliminat vreo protectie. Nu este un remediu confirmat pentru exit code 1.
Teste locale: 7 noi + 53 regresii = 60/60; fixture JavaScript pentru selectie,
clipboard si fallback PASS. Explorer/clipboard fizic pe Windows necalificate.
