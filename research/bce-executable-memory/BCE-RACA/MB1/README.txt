BCE Cognitive Studio | Mega Batch 1 | Candidat experimental (Windows x64)

1. Extrage acest ZIP. Pastreaza candidate-raca.exe si fisierele MB1 impreuna.
2. Descarca o singura data arhiva de surse exacta (nu un branch flotant):
   https://github.com/AcoBenny/BCE-Studio/archive/222902a02fba39cc211f1aabec52ea82d82ece5e.zip
   Lasa BCE-Studio-222902a02fba39cc211f1aabec52ea82d82ece5e.zip langa
   START_BCE.cmd sau in Downloads. Nu trebuie extrasa. Se accepta si un arbore
   local exact de surse; START_BCE.cmd --source "C:\cale\arhiva-sau-folder".
3. Dublu click START_BCE.cmd. Browserul local se deschide dupa staging.
   Nu este necesar Git, Codex, compilator Rust sau internet dupa download.

Dependinte: Python Windows AMD64 3.12+ deja instalat (locatii standard 3.12-3.14,
exemplu runtime\python.exe existent, sau variabila BCE_PYTHON cu calea exacta
catre un python.exe de incredere), modulele standard sqlite3/ssl/ctypes si
Microsoft VC runtime x64 deja prezent in System32. Nu sunt incluse redistributabile
Microsoft sau Python si nu sunt descarcate/instalate automat. Nu folosim un
installer neadmis sau UAC automat. Daca lipseste Python sau CRT, HOLD. Informatii
oficiale: https://docs.python.org/3.14/using/windows.html si
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/.
O reparare de sistem necesita decizia utilizatorului; fara bypass de politici.

Fiecare pornire creeaza un folder separat MB1-* sub
%USERPROFILE%\BCE-Cognitive-Reports. Motorul exact este copiat intr-un director
izolat (nu se executa DLL-uri adiacente motorului original), sursele sunt
verificate dupa manifestul COG005 (350 blob-uri) si politica SDM (1 blob), apoi
se ruleaza generatorul Python existent, nu compilatorul Rust. Modelul vechi SDM
pentru alt installer ramane HOLD ca profil de calificare. Acesta este un candidat
de preflight, nu installerul R2 calificat sau o distributie complet independenta.
Nu se modifica instalarea BCE sau memoria canonica.

Panou: Determinist (fixture COG002), Pilot combinat (COG002/003/004/005),
Interogare memorie (lab BCL izolat). Pornirea panoului nu ruleaza motorul nativ
si nu face inferenta. Pilotul combinat cere un llama-server CPU local existent
si declaratia explicita CPU, alias/identitate model, port/PID si limite de
planificare. Nu porni sau descarca automat modele. Citeste maparea afisata si
confirma digestul exact doar daca este corecta; gol inseamna oprire. Pentru o
singura calificare fizica, prefera pilotul combinat daca runtime-ul exista;
altfel foloseste determinist, fara reluari automate. Rezultat asteptat pentru
fixture: 8, UNKNOWN, 8 (dovezi native reale necesare). Foloseste Interogare
memorie doar cu un lab BCL existent explicit izolat.

Telemetrie: RAM/commit/spatiu disponibile, CPU logic, optional inventar NVIDIA
prin nvidia-smi deja instalat. Marjele globale nu sunt bugetul GPU al motorului;
GPU/VRAM, SSD fizic, peak RSS si transferuri nu sunt calificate. Ruta admisa
ramane CPU; fara activare GPU. Reverifica resursele numai cand este necesar.
Fara fallback automat la cloud. Un singur pilot combinat per sesiune UI, iar
confirmarea maparii nu este automatizata. Inchide BCE din panou dupa operatie.
Nu se opreste serverul LLM al utilizatorului. Oprirea in timpul inferentei nu
reprezinta anulare garantata pe server.

Rapoarte: stage-result.json, generate.log, hardware-preflight.json si
run-*/product-result.json; raportul paired/result.json daca a rulat pilotul.
Pastreaza dovezile local; transmite doar raportul sintetic/redactat aprobat.

Engine COG001: artifact 16762955728, run 49304651998, bytes 2951680,
SHA256 ad91342a74b87eda0cc9df2a3be487fee9cb6ab3880238b29513288a3a8feea6.
Arhiva originala a fost recuperata si verificata; receipt original inclus.
Motorul nu a fost recompilat. Fara promovare Stable, garantie de productie,
redistribuire publica noua sau calificare fizica/independenta. Pachet personal
pentru utilizator. Verifica SHA256SUMS.txt si hash-ul ZIP transmis separat.
