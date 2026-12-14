BCE Cognitive Studio | Native GGUF Brain Manager | candidat experimental
=======================================================================
Pornire: extrage TOT ZIP-ul intr-un director nou si dublu click START_BCE.cmd.
Pastreaza exact arhiva de surse folosita la MB2, in Downloads sau langa launcher:
https://github.com/AcoBenny/BCE-Studio/archive/222902a02fba39cc211f1aabec52ea82d82ece5e.zip
Python Windows x64 3.12+ si VC runtime existente raman necesare. Motorul cognitiv
BCE original este inclus si nu a fost recompilat. START_BCE_UX.cmd deschide UX-ul
anterior; START_QUALIFICATION.cmd pastreaza calificarea formala MB2 separata.

1. Brain Manager -> Modele GGUF -> Adauga GGUF. Selecteaza un model text local,
   intr-un singur fisier .gguf, nu mmproj sau model divizat. Fisierul ramane pe SSD.
   Detectarea este limitata la primele 256 intrari din fiecare director: models
   langa launcher, Documents/BCE-Models, Downloads (fara scanare recursiva).
2. Configurare initiala llama.cpp: daca ai deja distributia Windows x64 CPU,
   selecteaza llama-server.exe din directorul complet extras (DLL-urile alaturi).
   Daca nu, ia o distributie oficiala Windows x64 CPU de la
   https://github.com/ggml-org/llama.cpp/releases si extrage-o in llama-runtime/
   langa launcher, sau alege motorul prin dialog. Nu porni manual llama-server.
   Confirma provenienta runtime-ului. BCE face pin SHA-256 pentru EXE/DLL din
   director, nu certifica semnatura sau furnizorul. Nu include/distribuie motorul
   llama.cpp, nu descarca si nu instaleaza nimic. Daca dialogul nativ nu exista,
   foloseste campul de cale din Configurare initiala. Nu folosi un EXE necunoscut.
3. Bifeaza acordul de activare CPU si apasa Activeaza la model. BCE alege automat
   port, alias, cheie de sesiune, context 2048/1024/512, fire CPU 1-8 si limitele
   estimate. Dupa READY revii in Chat / LLM local. Scrie o intrebare. Apasa Opreste
   sau alege un alt model pentru schimbare. In timpul incarcarii, poti anula.
   Catalogul de cai si pinurile runtime se salveaza local in
   %LOCALAPPDATA%/BCE-Cognitive-Studio/gguf-catalog.json; nu in memoria canonica.
   Modelul NU porneste automat la relansare. Niciun prompt nu este trimis la detectare.

Profil: CPU de referinta, RAM/commit adaptiv cu aceleasi rezerve COG004,
GGUF + max(2 GiB, 25% dimensiune) + context*512 KiB (estimare conservatoare,
nu garantie de compatibilitate). Limita Job commit si 7200 s CPU cumulat folosesc
WinJob existent. Procesul este creat suspendat, asignat Job si apoi reluat;
calificarea nativa a acestei integrari este RESTANTA. Fara GPU auto: 0 straturi,
--device none, --no-op-offload, --fit off, --offline, loopback si cheie interna.
Nu exista profil GPU admis. Inventarul RTX/VRAM NU este bugetul motorului.
Daca versiunea llama.cpp nu accepta optiunile, modelul nu este compatibil sau
resursele nu ajung, HOLD; fara fallback ascuns sau retry automat. Offline flag
nu reprezinta o izolare de retea la nivel OS. Se cere runtime CPU de incredere.

Raspunsurile LLM nu sunt dovezi native si nu intra in memoria BCE. COG005/MB2
raman separate; Developer Lab are inca propriile setari tehnice pentru pilotul
combinat. Nu se ruleaza inferenta reala in testele de dezvoltare. Model text
compatibil si motor Windows existent trebuie calificate fizic. Probele noi au
folosit GGUF/PE sintetice, procese simulate si HTTP local de test, nu motorul.
Rapoartele managed-start.json si managed-stop.json se pastreaza in
%USERPROFILE%/BCE-Cognitive-Reports/MB1-*/gguf-*/; fara chei sau text chat in
aceste rapoarte. Inspecteaza inainte de a trimite. Cheia temporara se sterge la
oprire normala; la crash poate ramane local, dar Job se inchide cu procesul.
