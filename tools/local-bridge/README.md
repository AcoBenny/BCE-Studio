# AEGIS–Codex Local Bridge | BCE-Studio

## Contractul pilotului

- Repository-ul canonic este `AcoBenny/BCE-Studio`. Sursa pentru build este checkpoint-ul exact [64d923f](https://github.com/AcoBenny/BCE-Studio/commit/64d923f97e736f50085937f34ae554e79135cceb) de pe `research/bce-sdm-002`. Ramura pilotului găzduiește contractul, instrumentele locale și rapoartele.
- Buildul rulează pe Windows 11 x64, într-un checkout separat. GitHub Desktop poate furniza clona și Git. Codex orchestrează verificările, recuperarea erorilor și publicarea raportului. Launcherul poate fi rulat și din PowerShell.
- Sursele și binarul aplicației sunt evaluate conform fluxului R2-SDM de la checkpoint. Nu se rulează Actions, nu se creează repository ori release și nu se face merge. ZIP-ul este un candidat pentru uzul local al proprietarului. GitHub primește numai fișierele instrumentelor și dovezi filtrate.
- [SDM-009](../../research/bce-executable-memory/BCE-SDM-002/SDM-009_RESULT.md) documentează calificarea istorică găzduită. Poate fi folosită pentru criterii și triere. Un ZIP construit din nou primește o identitate SHA-256 și dovezi de execuție proprii.

## Execuție

Deschide această ramură într-un proiect local Codex sau într-un PowerShell obișnuit, pornit ca utilizator standard.

```powershell
& .\tools\local-bridge\Invoke-BceLocalDelivery.ps1
```

Launcherul caută Git, Python, Node.js, MSVC și SDK. Runnerul caută Rust 1.100.1 MSVC x64 și verifică identitatea înainte de a folosi compilatorul. Poți indica o clonă canonică prin `-Repo`. Cu o clonă locală care conține ramura pilotată, runnerul creează un snapshot temporar din obiectele Git. Altfel clonează repository-ul public și verifică filiația. Fiecare rulare are un director propriu.

- `-AllowInstall` activează instalarea explicită a componentelor lipsă. Rulează doar cu dreptul de a folosi Visual Studio Community. Pachetele Python și Node.js folosesc Windows Package Manager în mod interactiv. Bootstrapperul Visual Studio este validat prin Authenticode și cere aprobarea administratorului. Rust este instalat în cache din distribuția oficială după verificarea SHA-256 publicat.
- Fără `-AllowInstall`, descărcările permise pentru pregătirea buildului sunt repository-ul public, CPython 3.14.11 cu SHA-256 fix și dependențele din Cargo.lock. Cargo compilează cu `--locked --offline`. `-Offline` aplică și clonării și pregătirii restricția de a folosi doar date deja disponibile. `-Cache`, `-Work` și `-Downloads` indică directoare locale. Păstrează o cale scurtă pentru `-Work`, deoarece linkerul MSVC poate refuza căile intermediare lungi.
- `-CheckOnly` execută preflight-ul, fixture-urile și verificările de licențe. `READY` înseamnă că se poate încerca buildul. `HOLD` înseamnă că lipsește o dependență sau o observație obligatorie. Un refuz la hardlink în sandbox-ul Codex se rezolvă printr-o rulare autorizată ca utilizator standard într-un PowerShell Windows obișnuit, dacă politicile hostului permit operația. Integritatea aplicației se verifică prin probele originale, inclusiv refuzul hardlinkurilor.

## Calificare și livrare

1. Verifică sursele congelate și generarea R2.1, testele de portabilitate, runtime, pachet și SDM, fixture-ul de temă, scriptul PowerShell și identitatea compilatorului.
2. Verifică PE-urile CPython, dependențele Cargo blocate și licențele. Compilează Rust cu CRT static și confirmă importurile PE prin parserul proiectului și `dumpbin`.
3. Generează kitul cu generatorul SDM congelat, compară engine-ul ambalat cu cel inspectat și rulează probele de recuperare, lifecycle, runtime nativ pe loopback, integritate și Defender legate de procesele testate. O dovadă Defender absentă produce `HOLD`. Probele de loopback verifică comportamentul observat în procesele testate. Verificarea manuală în browser și pe un calculator deconectat trebuie consemnată distinct când are loc.
4. Copiază ZIP-ul, fișierul SHA-256 și chitanțele de licențe și portabilitate într-un subfolder unic în Downloads numai după succes și reverificarea octeților copiați. Kitul BCE conține instalatorul One-Click `INSTALL.cmd`. Se extrage întregul ZIP, apoi se pornește `INSTALL.cmd` ca utilizator standard după verificarea hashului. Aplicația pornește în browserul local la `127.0.0.1`. Pentru pornirile ulterioare se folosește `OPEN_STUDIO.cmd`. Dacă politica Windows blochează candidatul, se consemnează blocajul.

## Raportare pe GitHub

Checkpoint-ul și raportul pentru candidatul privat din decembrie 2026 se află în [CHECKPOINT.md](CHECKPOINT.md) și [rezultatul final](results/20261213-bce-local-final.json).

### Regenerarea pachetului final și verificarea persistenței

Pentru a reproduce exact pachetul calificat, folosește arhiva intermediară locală `BCE-Studio-0.7-Windows-x64-PS7-Panda.zip`. Scriptul verifică hashul acesteia și codul inclus al [regulii Panda](bce_panda_rule.py), schimbă doar `INSTALL.cmd` și verifică hashul rezultatului. Directorul de staging trebuie să fie nou. Arhivele rămân pe laptop.

```powershell
python -B .\tools\local-bridge\prepare_bce_final.py "$HOME\Downloads\<folder-panda>\BCE-Studio-0.7-Windows-x64-PS7-Panda.zip" .\bce-final-stage
python -B .\tools\local-bridge\verify_bce_restart.py
```

Închide BCE cu Ctrl+C în consola lui înaintea verificării. Testul deschide de două ori aplicația instalată și folosește demo-ul deja salvat. În ambele porniri verifică interfața loopback, rezultatul de 48 W și dovada asociată. După fiecare oprire verifică eliberarea lockului și identitatea datelor salvate. Copiază ZIP-ul și fișierul `.zip.sha256` în Downloads după PASS și verifică hashul copiei. Pentru a folosi aplicația instalată, rulează `%LOCALAPPDATA%\BCEStudio\app-0.7-candidate\START.cmd`.

### Publicarea raportului

După fiecare rulare, Codex citește `result.public.json` și confirmă SHA-ul sursei, starea, probele și eventualele hashuri ale pachetului. Publică numai receipt-ul revizuit și un rezultat scurt pe ramura pilotului, verificând mai întâi head-ul și apoi commitul rezultat. Un raport public poate conține versiuni de toolchain, nume de etape, statusuri, timpi și hashuri. Jurnalele brute, căile utilizatorului, credențialele, datele de lucru și fișierele de distribuție rămân locale. Orice confirmare de pornire interactivă trebuie să provină dintr-o observație efectivă.

## Reutilizare pentru JARVIS, SPARK și ANRE Trainer

`local_delivery.py` oferă checkout-ul izolat, execuția cu jurnale locale, receipt-ul filtrabil și copierea cu verificare SHA-256. `bce_windows.py` conține dependențele și probele specifice BCE. Pentru un alt proiect, adaptorul furnizează repository-ul și checkpoint-ul exact, verificările de dependențe, build și instalare, lista de fișiere livrabile și condițiile de promovare a rezultatului. Se păstrează o rută locală pentru artefacte și un raport filtrat în repository-ul deja existent. Adaptoarele pentru celelalte proiecte se califică pe propriul host și checkpoint.
