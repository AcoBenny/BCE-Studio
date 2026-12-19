# BCE Mission Control · de la audit la instalator

[Misiunea aprobată](../MISSION.md) · [Registrul de execuție](../CHECKPOINT.md) · [Cele 12 constatări](AUDIT-001.md) · [Contracte și erori](CONTRACTS.md) · [Studio](STUDIO.md)

**18 decembrie 2026 · DEZVOLTARE · 60 de fișe · C21-A 7/7 în domeniul declarat, 21B6–21B7 și UX1–UX3 PASS sursă/sintetic; 21B1 HOLD_REFERENCE.** Punct de plecare documentar `e59002ae7c5191ee00d374d1a50119b72cce72a1`. Ramura de lucru este `development/bce-llm-converter`. Acest director descompune [MISSION.md](../MISSION.md) în instrucțiuni. Deciziile de execuție și probele rămân în [CHECKPOINT.md](../CHECKPOINT.md).

**DECIZIE ACTIVĂ · 18.12.2026 · DEVELOPMENT FIRST / CERTIFICATION LAST.** Mandat explicit proprietar: dezvoltare internă eligibilă GO, inclusiv comparații diferențiale și inferență pe Stories260K existent numai dacă octeții exacți și drepturile de evaluare sunt disponibile. HOLD_REFERENCE, O2/O3 independent și R2 rămân porți obligatorii pentru certificare, nu pentru implementarea sau testarea internă eligibilă. Nu se transformă un PASS intern în PASS independent. **Strict Scope:** păstrează cele 60 de fișe, dependențele tehnice originale, pragurile și probele P/N. **Fix on Discovery:** repară defectele confirmate în același lot și repetă numai proba afectată. **Non-Blocking Development:** separă blocajele tehnice de obligațiile externe; continuă lucrările independente de ele, nu sari peste dependențe tehnice inexistente. Guardian ARCHIVED_OPTIONAL; nicio infrastructură obligatorie nouă. GitHub Actions Free prioritar, Paid numai justificat tehnic și verificat înainte, plafon total 5 USD pentru campanie; fără redistribuire, reconversie nejustificată, autocertificare sau Stable. Freeze-ul independent autentic precedă autorizarea separată O3; toate criteriile ASTRA și R2 păstrate. Această decizie supersedează doar ordinea/limitările de dezvoltare istorice care condiționează implementarea de O2.

[Rezultatul lotului C21](../../../research/mb2-neural/c21/PRODUCT-EXECUTION.md). O1 structural DONE; 21B1–B5 formal HOLD_REFERENCE; B8/UX4/UX5 implementare și probe interne Windows Native PASS în domeniul sintetic, inclusiv restart 4/4 PASS run50389896452 (9 metode istorice reutilizate, 4 distincte noi); UX6 widgeturi Tk native PASS, participant fizic, tehnologie asistivă și pachet HOLD. 14/60 și 14/33 rămân numărătorii formali până la verdictul aplicabil. Perechea exactă Stories260K GGUF + Brain din O1 a fost recuperată la 19.12.2026 din workspace privat anterior, SHA-256 confirmate, fără reconversie. [Comparația reală internă](../../../research/mb2-neural/c21/real-conversion/internal-differential/README.md): B2 tokenizer nativ și B5 generare/anulare scoped PASS; B3/B4 logits/top3 PASS, KQ intermediar față de float64 depășește pragul pe un caz comun, comparație F32 upstream focalizată necesară. Nu modifica precizia/pragurile fără dovadă; fără replay. UX6 fizic/instalator rămâne separat.

**Ținta concretă.** Utilizatorul descarcă un instalator Windows, îl pornește offline, alege un model compatibil, vede înaintea copierii dacă va funcționa, obține separat un Brain și îl folosește după repornire fără acces la modelul inițial. La incompatibilitate află motivul și pasul sigur. Originalul rămâne intact.

**Stare curentă:** [G01](AUDIT-001.md#g01) GO pentru dezvoltare, [G02](AUDIT-001.md#g02) PASS documentar; certificarea independentă rămâne HOLD până la R2. C21-A: 21A1/21A2/21A4–21A7 PASS sursă/sintetic, 21A3 PASS_LOCAL_STRUCTURAL pentru Stories260K exact; 21B6–21B7 și UX1–UX3 PASS sursă/sintetic. 14/60 fișe închise în domeniul declarat, 14/33 proxy traseu minim, nu efort. UX4 după 21B8. [Delta structură/tokenizer + 35 controale](../../../research/mb2-neural/c21/STORIES260K-COMPATIBILITY.md); [achiziție/refuz istoric](../../../research/mb2-neural/c21/STORIES260K-ADMISSION.md) păstrat. 21B2 implementare locală PASS, HOLD_REFERENCE formal. 21B1 PREPARED_DRAFT/HOLD_REFERENCE: [protocol și criterii](../../../research/mb2-neural/c21/protocol.md), [receipt](../../../research/mb2-neural/c21/REFERENCE-PREPARATION.json); evaluator independent, binar, criterii acceptate și set reținut încă neînghețate. [Drepturi Studio](../../../research/mb2-neural/c21/STUDIO-LOCAL-RIGHTS.md) [implementate și testate 76/76](../../../research/mb2-neural/c21/LOCAL-RIGHTS-IMPLEMENTATION.md), fără emiterea autorizației modelului real. Următorul pas admiterea referinței și evaluatorului numai cu mandat separat. Licență neîncorporată, refuz Studio păstrat; drepturi locale documentate, fără redistribuire. Nicio autorizare CI, descărcări, inferență, costuri, merge, release ori Stable. Aprobările vechi nu se transferă.

**21B1 · BUILD_PREPARATION_LOCAL_CONTROLS_PASS / HOLD_REFERENCE.** [Proveniență, preflight și build driver](../../../research/mb2-neural/c21/REFERENCE-BUILD-ADMISSION.md), [mandat separat nesemnat](../../../research/mb2-neural/c21/REFERENCE-EVALUATOR-MANDATE.md). Sursa exactă și CMake lipsesc local; nicio achiziție consumată din unica autorizare strictă. 10/10 noi controale Python PASS, 76 istorice reutilizate, binar/execuție/certificare NOT_RUN. Nu repeta strategia în același mediu; continuă numai după schimbarea materială a precondițiilor. Progres neschimbat.

**21B1 · 18.12.2026 · BUILD_PROBE_PASS / HOLD_REFERENCE.** [Native CPU-only build evidence](../../../research/mb2-neural/c21/REFERENCE-CI-BUILD.md): single free Ubuntu job 50244753007 PASS; 5246 tracked blobs, four static libraries, five system dependencies, model-free executable and archive digests verified. No complete evaluator capture binary or actual model context/parity; independent mandate, stage map, criteria, hidden commitment and scoped execution authority remain. No replay, no engine changes, no inference. 14/60, 14/33 unchanged.

**21B1 · 18.12.2026 · CAPTURE_SOURCE_IMPLEMENTED / HOLD_REFERENCE.** [Native capture candidate and stage map](../../../research/mb2-neural/c21/REFERENCE-CAPTURE.md): source adapter/future offline build, private evaluator launcher and strict comparison, 273 model-free C++ assertions + 12 Python test methods PASS, seven exact pinned header syntax PASS. Native capture link/run NOT_RUN; prior CPU build probe and 5246 tracked-blob checks reused. Pinned upstream context padding likely 256 for requested 128 (strict context gate refuses actual mismatch), fused SiLU unexposed, mask/GQA mapping and BF16 KQ hint effects unqualified. No relaxed criterion, model/CI/engine changes or certification. Signed evaluator/criteria/hidden custody and fresh capture binary still required. 14/60, 14/33 unchanged.

## Ordinea recomandată

| Val | Se lucrează împreună | Ce rămâne stabil după acest val |
|---|---|---|
| 0 · decizie | [G01 și G02](AUDIT-001.md) | Constatările, erata C17 și condițiile de intrare sunt delimitate. Fără recalificarea întregului istoric. |
| 1 · bază | [21A1, 21A2, 21A7](C21-A.md) și [UX1, UX3](STUDIO.md) după 21A1 | Un singur inventar, un raport, un vocabular pentru stări și ajutor. |
| 2 · selecție și admitere | [21A3–21A6](C21-A.md) și [UX2](STUDIO.md#ux2) | Se știe ce lipsește înainte de a copia sau de a modifica motorul. |
| 3 · execuție | [21B1–21B5 și 21B6–21B7](C21-B.md) | Matematica și custodia au probe independente. Se unesc în 21B8. |
| 4 · prima utilizare | [21B8](C21-B.md#21b8), [UX4–UX6](STUDIO.md#ux4), [21C1–21C3](C21-C.md) | Un model antrenat delimitat, comparat extern și folosit din Studio. |
| 5 · extindere | [22A–22F](C22.md) și [23A–23C, U1–U3](C23-UHQ.md) | Se extind profilurile și mărimile dorite exclusiv după diferența măsurată. |
| 6 · cercetare opțională pentru pachet | [H1–H4](HYBRID.md) și [24A–24E](C24.md) | Registrul și capabilitățile se activează doar dacă sunt corecte și utile. Altfel se exclude funcția. |
| 7 · audit și livrare | [R1, R2 și 25A–25E](C25.md) | Domeniu înghețat, audit independent, un candidat instalabil, verificare fizică și acces durabil. |
| Extensii | [F1–F6](FAMILIES.md) | Refolosirea nucleului pentru alte formate, grafuri, modalități și sarcini. |

**Cheie de lectură.** În 21A1, prefixul 21 indică etapa C21, litera A indică grupul de pregătire și ultima cifră identifică fișa. UX privește interfața, U calificarea hardware, H registrul hibrid, R auditul final și F familiile noi. G01 și G02 tratează deciziile de audit. Probele „P” și „N” din fiecare fișă verifică succesul și refuzul controlat.

**Drumul minim către un produs util.** Închide 0–4. În 5 și 6 înregistrează pentru fiecare afirmație dovada, excluderea verificabilă sau blocajul. Un singur profil neuronal valid poate intra în R1 cu restul funcțiilor excluse explicit conform §9. Nu aștepta toate familiile, acceleratorul GPU și cercetarea cognitivă pentru această variantă. Nu declara întregul roadmap terminat la livrarea ei.

**Lucru care se poate suprapune, când este autorizat.** U1 poate pregăti inventarul gazdei după G01. U2 și H1 pornesc cel mai devreme după 21B8. 23A și 24A pot avansa după 21C3. Dacă modelul sau referința lipsesc, păstrează 21A3 ori 21B1 în așteptare și lucrează numai pe fișele cu dependențe deja închise. Nu repeta probele istorice pentru a umple intervalul.

## Procedura pentru un singur executant

1. **Deschide exact contextul necesar.** Citește ultima intrare din CHECKPOINT, MISSION §9–10, [contractele](CONTRACTS.md), introducerea paginii și fișa activă. Verifică ramura și revizia curentă. Pentru fiecare condiție cere o dovadă la versiunea aplicabilă. Confirmă limitele aprobării. Dacă lipsește o intrare obligatorie, oprește acea ramură și numește lipsa.
2. **Fixează rezultatul înainte să editezi.** Scrie în fișa de execuție ce trebuie să treacă, ce trebuie să fie refuzat, ce este interzis să se schimbe și ce readuce starea precedentă. Localizează simbolurile proprietare, apelanții, martorul vechi și prima probă nouă. Nu modifica fixture-ul sau pragul pentru a obține rezultatul dorit.
3. **Execută o singură unitate reversibilă.** Urmează cele trei instrucțiuni în ordine. Dacă următorul pas cere o altă autorizare, oprește-te înaintea lui. Păstrează separat fiecare decizie. Grupează operațiile cu aceeași interfață în aceeași integrare, cu probe distincte. Un singur responsabil scrie în fișierul comun. Nicio rescriere totală a GUI, decoderului sau containerului pentru o diferență locală.
4. **Verifică proporțional.** Fiecare fișă are un caz concret și probe P și N. Pentru implementări adaugă mai întâi cazul care reproduce defectul ori caracterizează comportamentul de păstrat. Apoi validează cazul pozitiv, negativ și un martor per contract vechi modificat. Verifică și absența efectelor interzise. Pentru documente, recenzii și teste fizice cere observație directă adecvată. Nu transforma o simulare în rezultat fizic.
5. **Închide sau revino.** Înregistrează statutul, probele și costurile observabile. La eșec păstrează cazul minim și revino doar asupra propriei modificări, fără resetarea ramurii ori ștergerea datelor utilizatorului. O nouă încercare cere o cauză schimbată, o predicție verificabilă și autorizație aplicabilă. Confirmă diferența și citirea ulterioară din GitHub înainte de a raporta salvarea.

### Reguli împotriva reluărilor inutile

- **Construiește o dată.** Un singur parser pentru format, o politică per tokenizer, un operator per semantică numerică, o singură legare în Studio. Nu adăuga condiții după numele fișierului, modelului sau calculatorului. Caută mai întâi dacă un descriptor existent descrie deja cazul.
- **Verifică diferența.** Leagă fiecare profil de versiunile componentelor și ale probelor. Dacă se schimbă o componentă, parcurge dependențele inverse. Refolosește numai probele cu obiect, versiune, mediu și criterii încă aplicabile. O modificare comună poate justifica mai multe verificări. Un test local nu transferă automat calificarea întregului model.
- **Oprește bucla.** La un rezultat neașteptat numește prima diferență, proprietarul și observația care ar separa explicațiile. Dacă nu există o ipoteză nouă, consemnează HOLD. Nu relua achiziția, conversia ori buildul pentru a obține din întâmplare alt rezultat. Un rezultat negativ bine documentat rămâne util.

### Cum se citește și se actualizează o fișă

Starea inițială a tuturor fișelor este **PLANIFICAT · NOT_RUN** pentru execuția propusă. Acest statut nu modifică probele istorice. În index, o condiție fixă trebuie închisă în domeniul necesar. Condițiile suplimentare de pe fișă sunt obligatorii când se aplică. Un HOLD pe o intrare obligatorie blochează dependenții ei. Un rezultat științific negativ poate închide investigația fără a permite activarea funcției. Menține ultima stare prin referință la CHECKPOINT, fără două registre concurente.

| Câmp de consemnat la execuție | Conținut minim |
|---|---|
| Identitate | fișă și subpas, profil, responsabil, revizie intrare și ieșire, autorizație, dată |
| Impact | contracte afectate, consumatori, fișiere admise, excluderi, martori reutilizați și motiv |
| Probe | ID-P, ID-N, martor, valoarea așteptată, observația efectivă, numitor, metodă, revizie, cale și digest al dovezii permise |
| Decizie | NOT_RUN, IN_PROGRESS, PASS în domeniul declarat, FAIL, HOLD cu condiție de reluare ori EXCLUDED cu efect verificat |
| Continuare | prima divergență, revenire verificată, restanțe, următoarea fișă eligibilă, CI, timp, cost și consum observabil |

Pentru probe automate propune numele `test_<id>_pozitiv` și `test_<id>_negativ` în modulul de teste existent al proprietarului sau în `N/<etapa>/test_<domeniu>.py` dacă lipsește. Folosește ID-uri cu litere mici. Pentru audit, măsurători, examinări fizice și livrare păstrează fișa de observație sub aceleași ID-uri. Folosește mecanismul proiectului verificat la revizia respectivă. Nu inventa un rezultat din existența unei comenzi. Păstrează în GitHub numai dovezile permise și redactate, cu erorile incluse.

### Instrucțiune de predare pentru un model cu context redus

> Lucrează doar la fișa ID indicată și în limitele aprobării explicite. Citește §9–10 din MISSION, ultimul CHECKPOINT, CONTRACTS, introducerea paginii, fișa și deciziile dependențelor. Declară intrarea, contractul care trebuie păstrat, cazul de verificare și condiția de oprire. Verifică dacă soluția comună există înainte să introduci alta. Urmează pașii 1–3. Verifică P, N și martorii afectați. Dacă o condiție lipsește, consemnează HOLD cu pasul minim de deblocare. Nu ajusta pragurile după rezultate și nu porni etapa următoare automat. Predă revizia, probele, limitele, revenirea și următorul ID eligibil. Dacă mandatul este doar planificare, oprește-te la documentație.

## Raportare obligatorie la finalul fiecărei faze

**Regulă permanentă de lucru, aprobată de proprietar la 17 decembrie 2026.** La finalul fiecărui raport BCE (inclusiv HOLD, FAIL, audit, checkpoint, raport intermediar sau predare), încheie cu un tablou scurt, vizual, în această ordine:

1. **Poziție pe roadmap:** valul, etapa și fișa/fișele curente; rezultat și dovada asociată. Separă calificarea istorică de progresul remedierii actuale.
2. **Progres către produs:** afișează o bară de progres colorată (verde pentru închis, galben pentru activ/HOLD, gri pentru restant) și procentul aproximativ realizat/rămas. Arată separat progresul către primul instalator Windows utilizabil (domeniul minim delimitat în R1) și către roadmap-ul complet al celor 60 de fișe, inclusiv extensiile. Indică întotdeauna numărătorul, numitorul și domeniul. Nu declara produsul finalizat când numai documentația sau un test sintetic este complet.
3. **NEXT + model recomandat:** ID-ul și titlul următoarei fișe sau grupului de fișe eligibile, obiectivul concret, eventualul blocaj/autorizația necesară și cel mai economic model adecvat riscului (GPT-6.2 Instant, Medium, High sau Astra Maximum, în funcție de disponibilitate). Justifică alegerea într-o propoziție; semnalează dacă este necesar un verificator distinct. Dacă nu există o etapă eligibilă înaintea unei aprobări sau probe, precizează acțiunea minimă de deblocare. 
4. **PROMPT NEXT (obligatoriu, ultimul element al raportului):** redactează integral promptul specific următoarei faze, gata de transmis unui model nou, fără text de completat. Include prefixul AG/AGD/AGF/AGQ adecvat mandatului, repository-ul și ramura, checkpointul/commitul exact verificat, fișele eligibile, obiectivul, intrările și dovezile reutilizabile, contractele și probele P/N aplicabile, rezultatul de predat, condițiile de oprire și limitele de autorizare (CI, cost, acces la modele, inferență, merge, release, Stable). Nu inventa un commit, drepturi sau aprobări; dacă faza cere aprobare nouă, promptul o solicită explicit ori se limitează la deblocare. Formatează promptul ca buton clicuibil de continuare când interfața permite; altfel oferă textul complet ușor de copiat. Nu porni automat următoarea fază.

**Măsurarea progresului.** Folosește CHECKPOINT drept sursă unică de stare. Pentru roadmap-ul complet raportează fișele formal închise din 60 (PASS în domeniul relevant sau EXCLUDED cu efect verificat, raportate separat); folosește un procent orientativ pe baza acestora, fără a-l confunda cu efortul efectiv rămas. Pentru estimarea efortului până la produs definește domeniul și ponderile aproximative pe valuri ori pe fișe înainte de calcul, menține aceeași bază între rapoarte și explică orice revizie. Dacă ponderile nu sunt disponibile, raportează progresul pe fișe ca proxy, etichetat explicit, nu un procent inventat de produs. IN_PROGRESS, NOT_RUN, FAIL și HOLD nu sunt fișe închise; nu dubla dovezile istorice. Extensiile sau funcțiile excluse din primul instalator rămân vizibile separat, iar excluderea lor nu înseamnă implementare. Arată atât procentul realizat, cât și procentul aproximativ rămas, fără precizie falsă sau promisiuni de durată/usage.

**Politica de selecție a modelului.** GPT-6.2 Medium este alegerea implicită pentru implementarea unei fișe bine definite și verificarea locală. Instant este rezervat operațiunilor mecanice, izolate, cu criterii deterministe. High este recomandat când se modifică contracte comune, matematica decoderului, integritatea, securitatea, resursele sau când apare o divergență neprevăzută. Astra Maximum se recomandă pentru proiectare/cercetare deschisă, conversie cognitivă reală și audituri de amploare. G01/R2 păstrează independența cerută: schimbarea modelului sau a nivelului de reasoning nu dovedește independența. Recomandarea este o estimare de risc, nu o garanție de reușită ori o autorizare pentru CI, costuri, descărcări, inferență, merge sau Stable.

## Indexul complet

Ordinea vizuală grupează fișele pe domenii. Coloana de dependențe și condițiile din fișă decid ordinea efectivă. P și N sunt criterii viitoare.

### [Deciziile de audit și erata C17](AUDIT-001.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [G01](AUDIT-001.md#g01) | Închide decizia coordonatorului pentru ASTRA-AUDIT-001 | Intrare de planificare |
| [G02](AUDIT-001.md#g02) | Corectează numărătoarea și previne reapariția erorii | Intrare de planificare |

### [Alegerea modelului și verificarea înainte de conversie](C21-A.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [21A1](C21-A.md#21a1) | Fixează granițele modulare și comportamentul de păstrat | [G01](AUDIT-001.md#g01) · [G02](AUDIT-001.md#g02) |
| [21A2](C21-A.md#21a2) | Extrage un inventar sigur și reutilizabil | [21A1](C21-A.md#21a1) |
| [21A3](C21-A.md#21a3) | Alege primul candidat după diferențele dintre modele | [21A2](C21-A.md#21a2) · condiții pe fișă |
| [21A4](C21-A.md#21a4) | Construiește o singură verificare de compatibilitate | [21A2](C21-A.md#21a2) |
| [21A5](C21-A.md#21a5) | Unifică admiterea RAM, KV și disc înainte de scriere | [21A4](C21-A.md#21a4) |
| [21A6](C21-A.md#21a6) | Leagă Inspect, Prepare, Convert și Resume de aceeași sursă | [21A4](C21-A.md#21a4) · [21A5](C21-A.md#21a5) |
| [21A7](C21-A.md#21a7) | Definește proveniența și raportul unic al operației | [21A1](C21-A.md#21a1) |

### [Execuția neuronală și fișierul Brain](C21-B.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [21B1](C21-B.md#21b1) | Îngheață referința independentă și criteriile înainte de rezultate | [21A3](C21-A.md#21a3) · [21A4](C21-A.md#21a4) · [21A7](C21-A.md#21a7) · condiții pe fișă |
| [21B2](C21-B.md#21b2) | Califică tokenizarea și reconstrucția textului ca o singură unitate | [21B1](C21-B.md#21b1) |
| [21B3](C21-B.md#21b3) | Unește geometria blocurilor cu dequantizarea și citirea pe rânduri | [21B1](C21-B.md#21b1) |
| [21B4](C21-B.md#21b4) | Verifică graful decoderului inclusiv GQA cu mai multe grupuri | [21B3](C21-B.md#21b3) |
| [21B5](C21-B.md#21b5) | Leagă KV de generare, oprire și anulare | [21B2](C21-B.md#21b2) · [21B4](C21-B.md#21b4) · [21A5](C21-A.md#21a5) |
| [21B6](C21-B.md#21b6) | Măsoară verificările și reutilizează o deschidere sigură | [21A6](C21-A.md#21a6) · [21A7](C21-A.md#21a7) |
| [21B7](C21-B.md#21b7) | Finalizează reluarea, validarea și publicarea fără pierderi | [21B6](C21-B.md#21b6) |
| [21B8](C21-B.md#21b8) | Conectează serviciul complet la Studio o singură dată | [21B5](C21-B.md#21b5) · [21B7](C21-B.md#21b7) · condiții pe fișă |

### [Studio pentru începători](STUDIO.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [UX1](STUDIO.md#ux1) | Stabilește o singură navigare și o stare de ecran | [21A1](C21-A.md#21a1) |
| [UX2](STUDIO.md#ux2) | Concentrează alegerea, inspecția și confirmarea într-un singur flux | [UX1](STUDIO.md#ux1) · [21A6](C21-A.md#21a6) · [21A7](C21-A.md#21a7) |
| [UX3](STUDIO.md#ux3) | Adaugă ajutor scurt, explicabil și accesibil | [UX1](STUDIO.md#ux1) |
| [UX4](STUDIO.md#ux4) | Leagă progresul, pauza, anularea și recuperarea | [UX2](STUDIO.md#ux2) · [21B8](C21-B.md#21b8) |
| [UX5](STUDIO.md#ux5) | Bibliotecă, deschidere fără original și rapoarte sigure | [UX4](STUDIO.md#ux4) · [UX3](STUDIO.md#ux3) |
| [UX6](STUDIO.md#ux6) | Validează folosirea de către o persoană fără experiență tehnică | [UX5](STUDIO.md#ux5) |

### [Prima conversie reală verificată](C21-C.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [21C1](C21-C.md#21c1) | Efectuează comparația oarbă pe primul candidat autorizat | [21B8](C21-B.md#21b8) · [UX5](STUDIO.md#ux5) · condiții pe fișă |
| [21C2](C21-C.md#21c2) | Demonstrează utilizarea reală din Brain fără fișier extern | [21C1](C21-C.md#21c1) · [UX6](STUDIO.md#ux6) · condiții pe fișă |
| [21C3](C21-C.md#21c3) | Delimitează prima calificare și reutilizarea ei | [21C2](C21-C.md#21c2) · condiții pe fișă |

### [Compatibilitate fără modificări în cascadă](C22.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [22A](C22.md#22a) | Grupează modelele după cerințe comune și alege următoarea diferență | [21C3](C21-C.md#21c3) |
| [22B](C22.md#22b) | Extinde tokenizerul și modul conversație fără a modifica graful | [22A](C22.md#22a) |
| [22C](C22.md#22c) | Adaugă un tip numeric sau un layout mixt | [22A](C22.md#22a) |
| [22D](C22.md#22d) | Tratează un model în mai multe fișiere ca o singură sursă | [22A](C22.md#22a) |
| [22E](C22.md#22e) | Adaugă o familie de graf prin diferențe declarate | [22A](C22.md#22a) · condiții pe fișă |
| [22F](C22.md#22f) | Închide un singur rând al matricei de compatibilitate | [22A](C22.md#22a) · condiții pe fișă |

### [Resurse și calificare hardware universală](C23-UHQ.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [U1](C23-UHQ.md#u1) | UHQ-001. Stabilește proba fizică de referință | [G01](AUDIT-001.md#g01) · condiții pe fișă |
| [U2](C23-UHQ.md#u2) | UHQ-002. Verifică portabilitatea aceleiași reprezentări | [21B8](C21-B.md#21b8) · condiții pe fișă |
| [23A](C23-UHQ.md#23a) | Măsoară înainte de a optimiza | [21C3](C21-C.md#21c3) |
| [23B](C23-UHQ.md#23b) | Optimizează doar sursa de cost demonstrată | [23A](C23-UHQ.md#23a) · condiții pe fișă |
| [U3](C23-UHQ.md#u3) | UHQ-003. Selectează politica permisă de resurse | [23A](C23-UHQ.md#23a) · [21A5](C21-A.md#21a5) · condiții pe fișă |
| [23C](C23-UHQ.md#23c) | Crește dimensiunea numai după admitere și verifică fiecare nivel | [U3](C23-UHQ.md#u3) · condiții pe fișă |

### [Registru, contradicții și recuperare](HYBRID.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [H1](HYBRID.md#h1) | Separă selectarea modelului, rularea și revenirea la versiunea anterioară | [21B8](C21-B.md#21b8) |
| [H2](HYBRID.md#h2) | Rezolvă contradicțiile înainte de publicarea rezultatului | [H1](HYBRID.md#h1) |
| [H3](HYBRID.md#h3) | Leagă baza de profil, controlează spațiul și restaurarea | [H1](HYBRID.md#h1) · [21A7](C21-A.md#21a7) |
| [H4](HYBRID.md#h4) | Decide când merită reutilizarea exactă | [H2](HYBRID.md#h2) · [H3](HYBRID.md#h3) · [23A](C23-UHQ.md#23a) · condiții pe fișă |

### [Conversie cognitivă verificabilă](C24.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [24A](C24.md#24a) | Alege o capabilitate limitată și o sursă competentă | [21C3](C21-C.md#21c3) |
| [24B](C24.md#24b) | Compară contribuția efectivă a activărilor și a ponderilor | [24A](C24.md#24a) · condiții pe fișă |
| [24C](C24.md#24c) | Rafinează Macro–Micro și verifică programul autonom | [24B](C24.md#24b) |
| [24D](C24.md#24d) | Leagă programele verificate de CCC, Carrier Ripple și SPARK | [24C](C24.md#24c) · [H2](HYBRID.md#h2) · [H3](HYBRID.md#h3) · condiții pe fișă |
| [24E](C24.md#24e) | Decide adoptarea fără a bloca produsul neuronal | [24D](C24.md#24d) · [H4](HYBRID.md#h4) |

### [Audit final, instalare și livrare Windows](C25.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [R1](C25.md#r1) | Fixează conținutul candidatului înaintea auditului final | [21C3](C21-C.md#21c3) · condiții pe fișă |
| [R2](C25.md#r2) | ASTRA-AUDIT-002 înainte de C25 | [R1](C25.md#r1) · condiții pe fișă |
| [25A](C25.md#25a) | Pregătește pachetul offline fără a pierde modurile vechi | [R2](C25.md#r2) · condiții pe fișă |
| [25B](C25.md#25b) | Pregătește instalarea, actualizarea și dezinstalarea reversibile | [25A](C25.md#25a) |
| [25C](C25.md#25c) | Produce un singur candidat Windows autorizat și fixează identitatea | [25B](C25.md#25b) · condiții pe fișă |
| [25D](C25.md#25d) | Califică instalatorul exact pe Windows curat și în mâna unui începător | [25C](C25.md#25c) · condiții pe fișă |
| [25E](C25.md#25e) | Oferă descărcarea verificată și închide livrarea candidatului | [25D](C25.md#25d) · condiții pe fișă |

### [Extinderea către alte tipuri de modele](FAMILIES.md)

| Fișă | Rezultat urmărit | Dependențe fixe |
|---|---|---|
| [F1](FAMILIES.md#f1) | Separă suportul unui format de suportul unei sarcini | [22A](C22.md#22a) |
| [F2](FAMILIES.md#f2) | Extinde SafeTensors și pachetele locale cu mai multe componente | [F1](FAMILIES.md#f1) · condiții pe fișă |
| [F3](FAMILIES.md#f3) | Integrează encodere, clasificare și embeddings | [F1](FAMILIES.md#f1) · condiții pe fișă |
| [F4](FAMILIES.md#f4) | Extinde grafurile complexe, experții și adaptoarele de ponderi | [F1](FAMILIES.md#f1) · condiții pe fișă |
| [F5](FAMILIES.md#f5) | Adaugă viziune, audio și combinații multimodale | [F1](FAMILIES.md#f1) · condiții pe fișă |
| [F6](FAMILIES.md#f6) | Admite sarcini generative sau alte motoare printr-o probă completă | [F1](FAMILIES.md#f1) · condiții pe fișă |


**21B1 · 18.12.2026 · CONTRACT_CLARIFIED / CAPTURE_V2_SOURCE_READY / HOLD_REFERENCE.** [Addendum and stage matrix](../../../research/mb2-neural/c21/REFERENCE-CONTRACT-ADDENDUM.md); [evidence](../../../research/mb2-neural/c21/REFERENCE-CONTRACT-RECEIPT.json). 14/60 roadmap, 14/33 minimum count proxy unchanged. Scope remains 128 logical positions; single native build and independent evaluator gates pending.


**21B1 · 18.12.2026 · NATIVE_CAPTURE_BUILD_PASS_MODEL_FREE / HOLD_REFERENCE.** [V2 native build and readback](../../../research/mb2-neural/c21/REFERENCE-CAPTURE-V2-BUILD.md): single public standard Ubuntu job 50268807098, attempt 1 SUCCESS, 122 s window, 106.607 s driver, full compile/link and model-free SiLU/GQA precision probes PASS; 5246 pinned source blobs, four static libraries and five system dynamic dependencies. Exact candidate archived permanently in development branch, remote ZIP SHA256/CRC/manifest and ELF binary SHA verified; no Actions artifacts/cache, zero model loads/inference or extra costs expected. Actual Stories260K traces/context/mask and cross-engine canonical mapping remain NOT_RUN/independently unaccepted. G01 GO, G02 PASS, A3 PASS_LOCAL_STRUCTURAL, B1 HOLD_REFERENCE, B2 local controls/HOLD_REFERENCE, R2 HOLD. 14/60 and 14/33 unchanged. Next: BCE canonical stage export and independent evaluator evidence handoff, no model execution until separately authorized.


**19.12.2026 · INTERNAL_REAL_F32 / SOURCE_FREE_SCOPED / HOLD_REFERENCE.** [Native & source-free results](../../../research/mb2-neural/c21/internal-f32/README.md): 5120 logits pass, top3 exact, strict KQ fails 27/400 head records, first discrepancy position 1/layer 1/head 6. Real source-free Linux service/cancellation/reopen/tamper scoped evidence; natural EOS unobserved. Original C21C1/C2/C3 and UX6 criteria/dependencies unchanged, 14/60 and 14/33 unchanged; no independent verdict. G01 GO; Guardian ARCHIVED_OPTIONAL; O2/O3/R2 hold for certification, not a blanket development block.


**19.12.2026 · INTERNAL NUMERICAL ROOT CAUSE / UX5 REAL SERVICE.** [Results](../../../research/mb2-neural/c21/internal-f32/root-cause/README.md). First strict KQ failure decomposed as input propagation + F32 summation residual, exact native trace replay at 2 positions; 72 upstream stages within prior bound. Strict KQ not closed; no speculative source change or repeat diagnosis. Actual UX5 10/10 scoped service checks, 4/4 generation on relocated Brain, no physical UX6 acceptance. Formal 14/60 and 14/33 unchanged, independent HOLD_REFERENCE/O2/O3/R2 mandatory for certification.


**19.12.2026 · INTERNAL NUMERIC ALTERNATIVES / B8 + U2 TECHNICAL EVIDENCE.** [Decision](../../../research/mb2-neural/c21/internal-f32/numerical-execution/README.md). Fixed F32 worsens, wide accumulation improves but strict KQ still FAIL and 3.86x slower. Native vs F64 oracle itself fails 10/400. No production merge or tolerance change; stop repeated tuning on same case. Actual B8 11/11, U2 one Linux host two real array profiles exact output with resource refusal controls. Next H1/U2 technical prep, not independent closure. 14/60 and 14/33 unchanged, HOLD_REFERENCE/O2/O3/R2 retained.


## 2026-12-19 | H1/U2 PRODUCT DEVELOPMENT — INTERNAL SCOPED PASS / CERTIFICATION UNCHANGED
Parent `721d0d9d0dfcb1bb3912c48b788c285f9c1172d9`. [H1/U2 evidence](../../../research/mb2-neural/c24/H1-U2.md). H1 internal source/fixture PASS scoped: 4 confirmed red defects, 12/12 focused checks (including exact private Stories260K Brain and public fixture A→B→A with injected completion), 7/7 affected C19 regressions. Explicit executable selection, existing event journal generation, stale completion and finite quarantine blocked, rollback and export/restore preserve schema/history, prior runtime stamp remains ineligible. C19 source experimental and excluded from frozen distribution; native UI/package not run. U2 prior 1/8 MiB same-host matrix preserved; new real C17 profile reopen, actual token cancellation and new 3-token request TOKEN_LIMIT, estimated arrays 212704 B and KV 5120 B, source and Brain SHA unchanged, no physical portability claim. Numerical exploration closed absent new evidence, strict KQ 2e-5 and 27/400 fail remain. No CI, $0 incremental, no reconversion, no Stable. HOLD_REFERENCE/O2/O3 independent/R2 preserved, Guardian ARCHIVED_OPTIONAL; formal 14/60, 14/33 unchanged. Next H2/H3 technical work per original prerequisites; U2 second physical host and eligible package still outstanding.
