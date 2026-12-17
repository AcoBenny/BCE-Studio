# Contracte comune pentru implementarea ulterioară

[Tablou de lucru](README.md) · [Misiune](../MISSION.md) · [Registrul auditului](AUDIT-001.md)

**Specificație comună, cu nucleu C21-A implementat pentru subsetul sintetic Llama.** Denumirile sunt convenții de proiectare. În [21A1](C21-A.md#21a1) mapează fiecare valoare la câmpul existent înainte de a introduce altul. Păstrează denumirile externe calificate printr-un adaptor. Nu crea un al doilea parser, încă un format sau un serviciu pentru fiecare model.

## Repere de citire

| Prefix în fișe | Director din rădăcina proiectului | Rol |
|---|---|---|
| D/ | [docs/converter/](../) | Misiune, protocoale și registrul de dovezi |
| N/ | [research/mb2-neural/](../../../research/mb2-neural/) | Probe, calificări și rețete pe etape |
| B/ | [research/bce-executable-memory/](../../../research/bce-executable-memory/) | Cercetări și prototipuri istorice |
| E/ | [research/bce-executable-memory/BCE-FCR015/](../../../research/bce-executable-memory/BCE-FCR015/) | Aplicație și motor la reperul inițial |

Fișierele marcate „propus”, directoarele C21–C25, UHQ și families sunt locuri pentru muncă viitoare. O referință ulterioară la ele presupune proprietarul din fișa anterioară. Caută simbolul din revizia curentă înainte de editare. Dacă a fost mutat, notează corespondența. Nu recrea versiunea veche lângă cea nouă.

## 1. Dicționarul minim propus

| Obiect și proprietar | Conținut obligatoriu | Invariantă |
|---|---|---|
| SourceIdentity · 21A2/21A6 | ID logic, format și versiune, componente ordonate cu rol, lungime și SHA-256, starea verificării și originea referinței | Calea este un locator local. Schimbarea oricărei componente invalidează selecția confirmată. |
| Inventory · 21A2 | versiune, sursă, arhitectură și parametri, tokenizer, tensori cu nume, axe ordonate, tip și versiune, segment, offset și lungime, avertismente | Metadate limitate în memorie. Un interval valid aparține exact segmentului declarat. Nu încarcă ponderile. |
| TaskSpec și ModelPlan · 21A4 | operație, porturi tipizate, pre/postprocesare, graf, rolurile tensorilor, legături partajate, parametri, versiuni de operatori și motivele lipsurilor | Aceeași semantică la sursă și Brain. Graful logic nu conține căi, marca gazdei sau decizii de cache. |
| Request · 21A1/21B5 | operație, profil, versiune, intrare tipizată, politica de prompt, context cerut, limită de ieșire, precizie și backend | Nu se modifică în cursul execuției. O schimbare relevantă cere recalculare. |
| ResourcePlan · 21A5 | memorie estimată pe faze și dispozitiv, disponibil observat, rezervă, volum destinație, disc necesar, marjă, fereastră, buget de cache, politică și motive | Valori în octeți și durate cu unitate explicită. Lipsa unei măsurări nu devine zero. |
| Decision · 21A4/21A6 | identități, structură, eligibilitate per operație, nivel de dovadă, buget, motive ordonate, acțiuni posibile | Se recalculează pentru sursă, cerere sau mediu schimbat. GUI și CLI nu pot ocoli decizia. |
| BuildTicket · 21A6/21B7 | sursă confirmată, digestul planului, destinație nouă, versiunea formatului și a writerului, opțiuni cu efect asupra octeților, punct sincronizat, digest prefix | Reluarea verifică legătura cu sursa și ținta, apoi integritatea prefixului. Orice incompatibilitate conservă vechea lucrare. |
| BrainSession · 21B6 | identitatea Brain, originea dovezii, reader verificat, capabilități, generație, limite și închidere | Doar ponderile imuabile se pot partaja. KV privat pe cerere. Nicio poziție de citire concurentă neprotejată. |
| Event și Receipt · 21A7/21B8 | operație, părinte, profil, generație, secvență, fază, progres, verdict, motiv, amprente, resurse și erori | Un singur terminal per operație. Starea aplicației se modifică doar prin evenimente actuale, în ordine. |

**Tipuri și validare.** ID-uri opace, digest SHA-256 în 64 de cifre hexazecimale, dimensiuni întregi în limite, numere reale finite, liste și texte cu lungimi plafonate. Respinge duplicatele, valorile negative, booleenii folosiți ca dimensiuni și versiunile majore necunoscute. Definește serializarea canonică, ordinea, codarea UTF-8, unitățile, diferența dintre lipsă și valoare vidă și câmpurile acoperite de fiecare digest. Păstrează ordinea axelor, a tokenilor și octeții textului conform familiei. Nu normaliza universal promptul.

**Trei chei distincte.** Identitatea artefactului depinde de sursa completă și de octeții rezultați. Identitatea matematică depinde de graf, operatori și semantica intrării. Identitatea execuției adaugă runtime, backend, profil și opțiunile relevante. Schimbarea cache-ului poate cere proba de performanță și fidelitate, fără reconversia ponderilor. Schimbarea unui tokenizer poate păstra containerul numai dacă toate datele necesare se găsesc deja în el și compatibilitatea readerului este demonstrată.

**Legătura implementată (17.12.2026):** vezi matricea de câmpuri și rute în [COMPLETION.md](../../../research/mb2-neural/c21/COMPLETION.md). SourceIdentity v1 păstrat; Inventory/Request/ModelPlan v2, BuildTicket v1 cu prefix SHA-256 și comparație de octeți, verdict/receipt pe operație. Contractul Brain byte-identic C14 nu se schimbă. BrainSession și publicarea C21-B6/B7 sunt implementate și testate sursă/sintetic: [modelul de încredere, contorii și întreruperile](../../../research/mb2-neural/c21/CUSTODY.md). Snapshot logic autentificat pe pagini, exclusiv pe operație; nu reprezintă imutabilitate OS, garanție de durabilitate la pierderea alimentării ori cache global. Fluxul complet de evenimente și probele native aparțin 21B8/UX; suportul altor familii rămâne necalificat.

## 2. Stările și responsabilitatea comenzii

| Stare | Comanda permisă | Condiție sau efect |
|---|---|---|
| EMPTY → SELECTED | Alege | Resetare identități și aprobări vechi. |
| SELECTED → INSPECTING → INSPECTED | Inspect | Doar citire. Afișează inventar și eventuale lipsuri. |
| INSPECTED → READY sau BLOCKED | Prepare | Cere identitate confirmată, plan logic complet, mod eligibil și resurse. Pentru evaluare internă păstrează explicit statutul experimental. |
| READY → COPYING | Convert | Revalidează identitatea pe handle-ul folosit, volumul, spațiul, ținta și blocarea. Fără suprascriere. |
| COPYING → PAUSE_REQUESTED → PAUSED | Pauză | Confirmă numai după sincronizarea blocului și a jurnalului. În lipsa confirmării păstrează ultimul checkpoint valid. |
| PAUSED → CHECKING_RESUME → COPYING | Reia | Verifică sursa, versiunea, opțiunile, prefixul și spațiul rămas. |
| COPYING → VERIFYING → PUBLISHED | Validare automată | Verifică înainte de publicare. Folosește o operație atomică fără înlocuire pe același volum compatibil. |
| PUBLISHED sau fișier importat → VALIDATED → LOADED | Validează, Deschide | Cere referință de încredere, integritate, graf și politica de acces. Un rezultat STRUCTURAL_ONLY rămâne în afara rulării. |
| LOADED → RUNNING → LOADED | Rulează sau Oprește | Admite promptul exact, separă KV, produce un rezultat final sau oprire explicită, eliberează resursele cererii. Închide sesiunea nesigură. |
| Orice fază → BLOCKED, FAILED sau CANCELLED | Remediere explicită | Explică ce a rămas intact, dacă se poate relua și următorul pas permis. Nu reporni automat. |

Menține separat **structură**, **compatibilitate de execuție**, **integritate**, **origine**, **resurse**, **fidelitate**, **adevăr semantic** și **mediu verificat**. Un succes pe un ax nu deschide celelalte. Alege acțiunile după rezultat, nu după existența unui fișier. Nu confunda starea operației cu statutul fișei ori cu stările registrului hibrid.

## 3. Admitere și calcul

- Pentru ruta greedy cu un singur flux, P este lungimea după tokenizare și politica BOS, N este numărul maxim de selecții noi, C este fereastra efectiv admisă. Cere P ≥ 1 și N ≥ 1 în limitele profilului. La P > C refuză. La P = C păstrează oprirea CONTEXT_LIMIT fără prima selecție. Explică limita înainte de execuție. Pentru P < C estimarea conservatoare C17 folosește `H = min(C, P + N − 1)`. Ultimul token emis nu cere automat o evaluare ulterioară. Nu trunchia promptul.
- Pentru K și V de aceeași dimensiune, `KV = 2 × straturi × H × capete_KV × dim_cap × octeți_element`. La 16 straturi, 32 capete KV, dimensiune 32 și FP32 se obțin 1 MiB la H=8 și 64 MiB la H=512. Exemplu aritmetic. Păstrează explicit limita istorică de 32 MiB până se califică politica înlocuitoare. La loturi adună cererile active, rotunjirea paginilor, fragmentarea și metadatele.
- RAM pe fază însumează procesul de bază, costurile active simultan pentru citire, verificare, tokenizer, activări, KV, tile, cache, prefetch, rapoarte și copii temporare. Separă vârful absolut de creșterea față de baza măsurată. Compară **creșterea suplimentară** cu disponibilul actual minus rezerva, fără a scădea din nou memoria deja consumată. Pentru faze exclusive ia maximul. Pentru suprapuneri adună zonele simultane distincte. Măsoară procesul și sistemul separat. VRAM are buget separat.
- Disc suplimentar pe fiecare volum = maximul octeților noi care coexistă la un moment dat, plus jurnal, index, raport, backup necesar și marjă. Nu dubla aceeași alocare mutată atomic. La reluare contabilizează spațiul deja ocupat și restul de scris. Include orice copie de publicare într-o variantă care chiar o creează. Fără estimare sigură ori primitivă adecvată oferă alt volum, fără a slăbi condițiile de integritate.
- Pentru S octeți sursă și B octeți Brain, verificarea separată a fișierului și a payloadului poate citi logic aproximativ B + S la fiecare deschidere. Exemplu de buget de verificat pentru traseul rece cu trei treceri ale sursei și patru deschideri este `3S + 4(B + S) = 7S + 4B`, înainte de alte citiri. Descompune numărul real pe operații. Formula este un scenariu de analiză, fără pretenția unei măsurări SSD sau a unui număr fix de treceri.

## 4. Integritate, erori și revenire

Un SHA-256 verificat față de o referință deja de încredere detectează schimbarea. Un fișier și suma primită de lângă el pot fi înlocuite împreună. Păstrează dovada de creare în profil separat cu drepturi limitate și precizează ipoteza de încredere locală. Pentru importuri folosește o referință externă autorizată sau un manifest autentificat cu origine verificată. Raportează originea necunoscută dacă lipsește. Nu echivala un cont local compromis cu o origine autentică. Nicio executare de cod în timpul inspecției.

| Cod propus | Ce afișează Studio | Remediu sigur |
|---|---|---|
| INVALID_FORMAT / UNSUPPORTED_FEATURE | „Fișier incomplet” ori „Lipsește suportul pentru …” | Arată componenta. Alege alt fișier sau consultă formatele acceptate. |
| SOURCE_CHANGED / WRONG_PART | „Fișierul sau o parte din el s-a schimbat.” | Blochează copia și cere o nouă inspecție. |
| LIMIT_EXCEEDED / RESOURCE_UNKNOWN | „Această cerere depășește limita” ori „Nu pot verifica memoria disponibilă.” | Prezintă cantitatea, unitatea și opțiunile eligibile. Recalculează după o acțiune explicită. |
| DISK_LOW / DESTINATION_BUSY | „Nu este suficient spațiu” ori „Destinația este deja folosită.” | Oferă o țintă nouă, fără ștergere. Conservă progresul. |
| RESUME_MISMATCH / INTEGRITY_FAILED | „Progresul nu aparține acestui fișier” ori „Verificarea a eșuat.” | Izolează copia, conservă jurnalul și cere originalul corect sau o copie verificată. |
| UNTRUSTED_ORIGIN / NOT_EXECUTABLE | „Originea nu poate fi confirmată” ori „Acest fișier este doar o arhivă.” | Cere dovada lipsă sau un Brain executabil. |
| STALE_OPERATION / CONFLICT | „Rezultatul nu mai este valabil.” | Retrage previzualizarea, conservă probele și explică ruta directă permisă. |
| INTERNAL_ERROR | „Operația s-a oprit. Originalul este păstrat.” | Arată ultima fază sigură și raportul redactat. Afirmă starea originalului numai dacă a fost verificată. |

## 5. Raport și exemple de acceptare

Înregistrarea locală leagă ID-ul operației și părintele, revizia aplicației, identitățile sursei, planului, Brain-ului și runtime-ului, profilul, sarcina, ruta, starea terminală, codul motivului, durata, unitatea, sursa măsurării și numitorii. Pentru fiecare probă indică nivelul **static, sintetic, model antrenat, independent, fizic sau pachet instalat** pe axe distincte. Păstrează negativele. Exportul pornește de la o listă minimă permisă. Exclude căile, datele de intrare și ieșire, tokenii reversibili, secretele, identificatorii gazdei și informațiile private din excepții. Redactarea se verifică inclusiv pe calea de eroare.

| Intrare de control | Rezultat obligatoriu | Efect interzis |
|---|---|---|
| A valid, destinație nouă, buget permis | Un ticket A, un Brain verificabil, un rezultat terminal pe etapă | Schimbarea fișierului A |
| Selectează A, înlocuiește cu B înainte de Prepare | SOURCE_CHANGED, rămâne identificabilă selecția inițială | Refixarea automată la B |
| Candidat structural fără operator | UNSUPPORTED_FEATURE și detalii, eventual arhivă separată explicită | Pornirea conversiei executabile |
| Context plin sau anulare înainte de prefill | Oprire motivată, zero selecții noi | Afișarea unui răspuns memorat |
| Întrerupere după publicare și înaintea curățării | Reconciliere cu ținta prin identitate | A doua copiere sau ștergerea țintei valide |
| Eveniment întârziat după schimbarea profilului | Ignorare pentru noua interfață, jurnal local minim | Transfer de text între profiluri |


**UX1–UX3 adapter (17.12.2026).** View model separate from Tk, selection epoch and one pending operation; read-only service `inspect` projects RAM estimate from the existing estimator (`conversion_preview`, not physical peak), original `estimated_max_new_disk_bytes` is checked against selected disk. `convert` accepts optional expected_profile digest; existing signatures remain compatible, service rechecks profile/source/plan/resources before write. Normal flow requires verified license and schema; current inspector explicitly returns unverified license, therefore real-model conversion remains HOLD_MODEL. Legacy experimental routes remain in Advanced and are not newly qualified. UX4 event/lifecycle and UX5 persistent library are not executed. [Evidence](../../../research/mb2-neural/c21/STUDIO-UX.md).
