# BCE Genesis Portable CPU · Windows x64

**Versiune experimentală privată, fără promovare RC sau Stable.** [Jobul Windows 165087522814](https://github.com/AcoBenny/BCE-Studio/actions/runs/53307679963/job/165087522814) a verificat serviciul cu Python privat 3.12.10, două răspunsuri reale, repornire și anulare activă. A folosit direct serviciul și API-ul local. Extragerea ZIP-ului pe Windows și lansarea celor trei comenzi CMD rămân de calificat. Folosește doar un mediu izolat autorizat. Laptopul personal rămâne exclus până la Stable.

## Verificare înainte de pornire

1. Obține pachetul pe canalul privat aprobat. Verifică digestul față de această referință din checkout-ul de încredere. Oprește-te la orice diferență. Fișierul SHA256SUMS din același director ajută la verificare, dar nu garantează proveniența.

~~~powershell
$zip = '.\BCE-Genesis-PortableCPU-44168f9-Windows-x64.zip'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne '4254c77ab5fd09ef9415f7dbf1f6ae3d0381ae7693ec9dfaef1076db4b5f1d0b') { throw 'HOLD_ZIP' }
~~~

2. Extrage doar ZIP-ul într-un director local privat nou și gol. Păstrează ghidul și lista de sume în afara lui. Pachetul are 64.468.128 de octeți și conține 901 fișiere plus manifest.json. [Inventarul de referință](https://github.com/AcoBenny/BCE-Studio/blob/84468d6ff817e8008c9f535c6b3fbfb2eff53c6e/docs/nexus-x10/PORTABLE-CPU-LOOKUP-INVENTORY.json) identifică sursa 44168f9bba9aa784d69560f3fa250e6cc35f7e9d. SHA-256 pentru manifest.json este b682829864b695f628e0ee80753f06a2d72bc67b83524409b1cb759fa486ec53. Inventarul complet cu dimensiuni și SHA-256 se află în manifest.
3. Din checkout-ul de încredere, cu un Python 3.12 extern și înainte de orice lansare din pachet, verifică arborele extras. Înlocuiește calea exemplului cu cea reală.

~~~powershell
python -I -B -S .github/genesis/g21_lookup_delivery.py "C:\BCE\PortableCPU"
if ($LASTEXITCODE -ne 0) { throw 'HOLD_INVENTORY' }
~~~

Continuă doar la external_inventory egal cu MATCH și manifest identic. Verificatorul offline afișează statutul propriei verificări structurale. Nu acordă drept de lansare sau promovare.

## Pornire, verificare și oprire

Modelul nu este inclus. Profilul demonstrat folosește un singur GGUF local SmolLM2-135M-Instruct Q8_0 de 144.811.072 octeți, SHA-256 40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357. Verifică fișierul separat. Alege o cale absolută, în afara pachetului și a stocării private, pe volumul identificat al LocalAppData. SSD este preferat. Numai pentru CPU local, valoarea CIM UInt16 zero verificată poate fi admisă ca UNKNOWN. HDD, erorile și asocierile ambigue opresc pornirea.

Din directorul extras, într-o consolă privată, pornește serviciul. Poți omite argumentul pentru a introduce calea la solicitare.

~~~powershell
.\Start_BCE_Genesis_Harness.cmd --rapid "C:\Modele\SmolLM2-135M-Instruct-Q8_0.gguf"
~~~

La BCE_HARNESS_READY, păstrează consola deschisă. În a doua consolă, din același director, înlocuiește exemplul cu valoarea session_file.

~~~powershell
.\Probe_BCE_Genesis_Harness.cmd "<calea către session.json>"
~~~

BCE_PORTABLE_PROBE=CONFIGURED_NOT_ADMITTED confirmă configurarea. Resursele se verifică la fiecare cerere. Pentru agentul local folosește base_url, rolul Rapid și cheia api_key din session.json. Nu transmite agentului owner.json. Nu copia credențialele în loguri, chat sau argumente. Profilul verificat folosește CPU, context 512, două fire, maximum 64 de tokeni generați, seed 1, temperatură 0 și Job de 800 MiB. Trimite o singură cerere activă. Nu repeta automat o cerere anulată.

Pentru oprire folosește valoarea owner_file a aceleiași sesiuni.

~~~powershell
.\Stop_BCE_Genesis_Harness.cmd "<calea către owner.json>"
~~~

Așteaptă în prima consolă BCE_HARNESS_EXIT cu status și cleanup PASS și ieșire cu cod 0. Confirmă absența ambelor fișiere de credențiale și a directorului sesiunii. La repornire folosește doar noile credențiale. Cele două observații verificate în job sunt consultative. Nu există promovare automată a politicii.

## Oprire sigură și recuperare

La HOLD, carantină, stare incertă, pierdere DPAPI ori reziduuri, oprește utilizarea și izolează mediul. Nu refolosi credențiale, nu șterge date și nu modifica permisiuni. Păstrează numai diagnosticul sanitizat. La 32 de observații oprește cererile. Nu există încă o rotație sau restaurare aprobată. Păstrează stocarea privată separată de pachet. O versiune anterioară necesită aprobare și verificarea compatibilității înainte de restaurare.

## Reproducere privată în Cloud

Din checkout-ul LF de încredere cu istoric complet, folosește arhiva originală G16.9R verificată și o destinație privată inexistentă în afara depozitului. Nu este necesar un model. Exemplu pentru operatorul Cloud.

~~~sh
python -I -B -S .github/genesis/g21_lookup_package.py /workspace/g169r.zip /workspace/BCE-Genesis-PortableCPU-44168f9-Windows-x64
~~~

Comanda produce local arhiva, copia manifestului, acest ghid și SHA256SUMS. Nu publică fișiere. La HOLD păstrează ieșirea izolată și nu folosi un pachet parțial.
