BCE Cognitive Studio | Adaptive CPU/GPU Intelligence | candidat experimental
==========================================================================
1. Extrage TOT ZIP-ul intr-un director nou. Dublu click START_BCE.cmd.
   Reutilizeaza arhiva exacta a surselor MB2 (in Downloads sau langa launcher):
   https://github.com/AcoBenny/BCE-Studio/archive/222902a02fba39cc211f1aabec52ea82d82ece5e.zip
   Python Windows x64 3.12+ si VC runtime existente raman necesare.
2. In Brain Manager, modelul si motorul CPU inregistrate anterior sunt citite
   din acelasi catalog local. Daca lipsesc, Adauga GGUF / Alege motorul sau
   Foloseste motorul detectat. Nu este necesar sa pornesti manual llama-server.
   Nicio distributie llama.cpp sau GGUF nu este inclusa. Nu se descarca nimic.
3. Bifeaza acordul CPU, apasa Activeaza si asteapta READY inainte de Chat.
   Eroarea este afisata langa model, chiar daca ulterior revii in Chat. Daca
   activarea reuseste, Chat se deschide automat. Scrie o intrebare si apoi Opreste.

Profilul CPU adaptiv calculeaza din metadatele GGUF dimensiunile K/V f16 pe
straturi, cu padding conservator, fara a scadea cache-ul partajat/SWA pana la
calificarea runtime-ului. Greutatile mapate sunt taxate integral in estimarea
RAM rezidenta. Workspace este o alocatie experimentala derivata din dimensiuni
si batch 128 (minimum 1 GiB), plus 128 MiB tranzitoriu. Nu e plafon dovedit.
Rezerva sistemului COG004 este neschimbata: max(3 GiB, 20% RAM total), 2 GiB
commit, 1 GiB VRAM, 256 MiB stocare. Limita Job commit este separata si nu poate
depasi marjele RAM/commit si plafonul conservator calculat. Nu promite ca modelul
se incarca. Geometria necunoscuta/ambigua nu obtine reducerea estimarii; se revine
la plannerul vechi, fara retry al lansarii. Profilul CPU nou cere --mmap,
--no-repack, --cache-type-k f16, --cache-type-v f16, 0 straturi GPU, device none,
fit off, offline si loopback autenticat. Compatibilitatea flagurilor versiunii
instalate se confirma numai prin test fizic. Motorul selectat este repinat
la fiecare activare. Nu exista bypass al Job Object sau auto-retry.

Diagnostic: %USERPROFILE%/BCE-Cognitive-Reports/MB1-*/gguf-*/admission.json
exista inclusiv la refuz preflight. Contine faza, motivul, marjele si bugetul,
metadate selectate, eventual cod exit si masuratori disponibile. La READY exista
si managed-start.json; dupa mesaj reusit, chat-last.json cu latenta, contori
server daca sunt disponibili si telemetrie proces (fara text). Jurnalul local
llama-local.log poate contine text, cai sau alte date; NU il trimite integral.
Nimic nu este incarcat in cloud. Rapoartele raman pe disc dupa inchidere; bannerul
de diagnostic este persistent in sesiune, nu restaurat automat la o relansare.
Verificari praguri in bucla de incarcare si inainte/dupa chat; nu este monitor
continuu si nu dovedeste varful fizic complet. Job commit pastreaza limita.

CUDA / Hybrid Auto: evaluare preliminara din inventar global, marja 1 GiB VRAM,
full model/ KV / workspace, eventual spans pe ultimele straturi din directorul
GGUF. Fara credit RAM din offload necalificat. Nicio activare CUDA automata.
Plan de calificare: ADAPTIVE_QUALIFICATION.md. Motorul GPU necesita runtime
CUDA exact, masuratori WDDM/VRAM per proces/transfer si calificare separata.
