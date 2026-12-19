# Deciziile de audit și erata C17

[Mission Control](README.md) · [Contracte și abrevieri](CONTRACTS.md) · [Misiune](../MISSION.md) · [Dovezi](../CHECKPOINT.md)

**Obiectiv** — Confirmă ce anume trebuie rezolvat și ce dovadă închide fiecare constatare.

**19.12.2026 · G01 GO pentru dezvoltare prin decizia proprietarului. G02 PASS documentar. Închiderea independentă a auditului inițial se păstrează pentru R2.** Vezi [starea de reluare](../CHECKPOINT.md#reluare-2026-12-19). Pentru deciziile ulterioare citește ultima intrare din [CHECKPOINT](../CHECKPOINT.md). Fișele păstrează criteriile P/N. Însemnările datate se aplică numai la revizia și domeniul lor.

[G01](AUDIT-001.md#g01) · [G02](AUDIT-001.md#g02)

## Aplicarea constatărilor la primul instalator

Aceste reguli orientează remedierea după [bilanțul curent](../CHECKPOINT.md#reluare-2026-12-19). Recenzorul distinct din [R2](C25.md#r2) verifică toate cele 12 constatări și diferențele noi, inclusiv efectul real al excluderilor. Rândurile de mai jos nu atribuie verdicte de audit.

| Riscuri | Proba care contează pentru decizia de livrare |
|---|---|
| A01, A04 | Pe profilul anunțat, verifică eligibilitatea executabilă înainte de scriere și continuitatea identității până la Run. Un format citibil singur nu ajunge. |
| A02, A07 | Păstrează erata de 99 perechi. Cere referință separată, acoperire exactă, martor GQA discriminatoriu și rezultat pe fiecare etapă, inclusiv KQ. |
| A03, A05, A06 | Verifică imutabilitatea și costul I/O, autonomia fără original și admiterea pe resurse. Pentru viteză, compresie, GPU sau plafon RAM cere măsurători adecvate fiecărei afirmații. |
| A08, A09 | Verifică intrările din interfață, serviciu, CLI și profil restaurat. Separă C17 de registru. Păstrează trasabilitatea și confidențialitatea. Verifică pornirea chiar dacă funcția din Avansat este exclusă. |
| A10, A11, A12 | Pentru cogniție cere aport cauzal, adevăr și refuz în afara domeniului, plus cost complet față de alternative. Dacă aceste funcții se amână, verifică excluderea lor și absența afirmațiilor semantice neacoperite. |

## Dispoziție de lucru

**Dispoziția inițială, anterioară mandatului de dezvoltare.** Acesta este un registru de remediere propus din analiza critică. Identitatea recenzorului extern și închiderea formală a auditului nu se deduc din numele conversației. [Mandat](../ASTRA-AUDIT-PROMPT.md) · [dosar inițial](../ASTRA-AUDIT-DOSSIER.md) · [criterii aprobate](../MISSION.md).

Baza tehnică este `cafa67580c360aad6b6e52afa6fc437ce9c914c6`. Documentația de referință este `e59002ae7c5191ee00d374d1a50119b72cce72a1`. Identificatorii de mai jos urmăresc riscurile în plan. Fiecare rând este **deschis**. Probele din coloana a patra sunt cerințe viitoare. Severitatea privește funcția menționată. O problemă critică pentru C24 interzice afirmația cognitivă, dar permite evaluarea separată a produsului neuronal.

| ID | Impact | Ce arată sursa | Risc și proba de închidere | Fișe |
|---|---|---|---|---|
| A01 | Critic · C21 | [Decoder C15](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/llama_decoder.py#L11-L132) · Format unic, decoder dens Llama limitat, vocabular ≤8.192, prompt ASCII ≤256, dimensiune ≤1.024, maximum 16 straturi, FF ≤4.096, context ≤512. Doar F32, F16, Q4_0, Q8_0 în execuția admisă. | Un GGUF inventariat poate fi neexecutabil. Cere motive pe fiecare caracteristică și probă completă pentru o combinație reală. | [21A2](C21-A.md#21a2) · [21A3](C21-A.md#21a3) · [21A4](C21-A.md#21a4) · [21B2](C21-B.md#21b2) · [21B3](C21-B.md#21b3) · [21B4](C21-B.md#21b4) · [22F](C22.md#22f) |
| A02 | Critic · C21 | [Referința C15](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c15/test_decoder.py#L52-L78) · Cazul local cu două capete și un singur grup KV nu poate discrimina două mapări între grupuri distincte. Acordul C17 cu C16 reutilizează matematică. | Separă referința. Diferențiază grupurile 4/2 cu valori diferite, inversează deliberat două grupuri în martor și cere detectarea primei divergențe. | [21B1](C21-B.md#21b1) · [21B4](C21-B.md#21b4) · [21C1](C21-C.md#21c1) · [21C3](C21-C.md#21c3) |
| A03 | Ridicat · C23 | [BrainReader](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/brain_container.py#L135-L182) · La deschidere se verifică întregul și segmentul. Deschiderile succesive pot reciti aceiași octeți. | Măsoară fiecare cauză de I/O. Acceptă reutilizarea doar cât timp identitatea și imutabilitatea sunt demonstrabile. Verifică schimbarea fișierului între operații. | [21B6](C21-B.md#21b6) · [21B7](C21-B.md#21b7) · [23A](C23-UHQ.md#23a) · [23B](C23-UHQ.md#23b) |
| A04 | Ridicat · C21 | [Serviciu](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/studio_product.py#L161-L200) · [Prepare](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/studio.py#L597-L606) · Calitatea de candidat structural precedă verificarea completă a execuției. Prepare obține din nou identitatea. | Fișierul ales se poate schimba sau se pot copia inutil GB. Încearcă A la Inspect și B la Prepare. Nicio scriere pe ruta executabilă înainte de decizia comună. | [21A4](C21-A.md#21a4) · [21A6](C21-A.md#21a6) · [21B8](C21-B.md#21b8) · [UX2](STUDIO.md#ux2) |
| A05 | Ridicat · C21/C24 | [Writer](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/brain_container.py#L186-L238) · [C20](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c20/qualification.json#L12-L76) · Stocarea copiază date. Exemplul de 62.880 B ocupă 66.547 B în Brain. | Acces fără fișierul original și compresie sunt afirmații separate. Compară costul persistent total și maximul tranzitoriu cu sursa și alternativele. | [21A5](C21-A.md#21a5) · [21C2](C21-C.md#21c2) · [23A](C23-UHQ.md#23a) · [24E](C24.md#24e) |
| A06 | Ridicat · C21/C23 | [Governor](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/adaptive_decoder.py#L14-L68) · Rezervarea KV diferă de plafonul de admitere și de memoria procesului. Contoarele de tablouri omit costuri externe. | Compară cerere scurtă și maximă, mai multe cereri și presiune. Măsoară separat alocări, proces, cache OS și memorie video unde există. | [21A5](C21-A.md#21a5) · [21B5](C21-B.md#21b5) · [U2](C23-UHQ.md#u2) · [U3](C23-UHQ.md#u3) · [23C](C23-UHQ.md#23c) |
| A07 | Ridicat · dovezi | [Rezumat C17](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c17/README.md#L13) · [Date brute](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c17/qualification.json) · Rezumatul indică 198 decizii. Cele șase comparații conțin în total 99 poziții pereche. | Reconciliază numitorii din înregistrări, refuză dublaje și lipsuri. Corectează referințele fără rescrierea datelor. | [G02](AUDIT-001.md#g02) · [21A7](C21-A.md#21a7) · [21C1](C21-C.md#21c1) |
| A08 | Ridicat · hibrid | [Registru](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/hybrid_engine.py#L125-L170) · [Run](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/studio_product.py#L201-L214) · Selecția, învățarea și trimiterea fragmentelor către UI se întâlnesc în aceeași cerere. | Ipoteze de testat separat. Run B după rollback A, X apoi refuz apoi X, flux vizibil înainte de commit. Nicio confirmare prematură. | [H1](HYBRID.md#h1) · [H2](HYBRID.md#h2) · [H3](HYBRID.md#h3) · [UX4](STUDIO.md#ux4) |
| A09 | Ridicat · C21/C25 | [Raport și profil](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/studio_product.py#L201-L227) · [Lansare](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/studio.py#L5-L13) · Un digest local și un raport de rulare izolat nu stabilesc proveniența întregului lanț. Backupul poate conține date private în clar. | Cere identitate completă, referință separată și raport redactat. Înlocuiește în copia de test datele împreună cu digestul local. Originea trebuie să rămână neconfirmată. | [21A7](C21-A.md#21a7) · [21B6](C21-B.md#21b6) · [UX5](STUDIO.md#ux5) · [H3](HYBRID.md#h3) · [25A](C25.md#25a) · [25D](C25.md#25d) |
| A10 | Critic · C24 | [Compilator C18](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/bce-executable-memory/BCE-FCR015/progressive_compiler.py#L48-L79) · Intervențiile condiționează admiterea. Etichetele determină pragurile. Aportul structurii interne la sinteză rămâne deschis. | Compară distilarea din exemple cu extracția folosind ponderi și intervenții. Cere ca intervenția să schimbe justificat programul ales. | [24A](C24.md#24a) · [24B](C24.md#24b) · [24C](C24.md#24c) |
| A11 | Critic · C24 | [Controale C18](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c18/qualification.json#L290-L364) · [C9](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c9/README.md) · [Sursă eronată](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c18/qualification.json#L77-L109) · Excepția g=2, x=19 separă predicția 0 de eticheta 1. Sursa eronată poate fi reprodusă fidel. C9 raportează 22/24 semantic și 8/8 acceptări false în afara domeniului. | Un verificator distinct trebuie să respingă regula, chiar cu fidelitate 512/512 față de sursă și numai 510/512 față de adevăr. Cere UNKNOWN în afara domeniului. | [24A](C24.md#24a) · [24C](C24.md#24c) · [24D](C24.md#24d) · [24E](C24.md#24e) |
| A12 | Ridicat · valoare | [Protocol C19](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c19/qualify.py#L15-L35) · Patru apeluri din opt evitate pe repetări exacte ale a două cereri. Costul SQLite poate depăși costul unei operații simple. | Compară intrări unice, repetate și apropiate. Contabilizează căutarea, verificarea, ratarea, întreținerea și alternativele clasice. | [H4](HYBRID.md#h4) · [23A](C23-UHQ.md#23a) · [24D](C24.md#24d) · [24E](C24.md#24e) |

Pentru fiecare constatare coordonatorul completează **ID, decizie, responsabil, revizie, dovadă, limitare, verificator distinct, eveniment de redeschidere**. Înregistrează un caz nou dacă o constatare se desparte în mai multe cauze. Închide rândul părinte doar după toate cauzele aplicabile. O ipoteză infirmată se păstrează împreună cu proba. Un risc amânat impune excluderea verificabilă a funcției dependente.

## Erată documentară C17

Se corectează interpretarea din [README C17](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c17/README.md#L13), [dosar](https://github.com/AcoBenny/BCE-Studio/blob/e59002ae7c5191ee00d374d1a50119b72cce72a1/docs/converter/ASTRA-AUDIT-DOSSIER.md#L16) și [istoric](https://github.com/AcoBenny/BCE-Studio/blob/e59002ae7c5191ee00d374d1a50119b72cce72a1/docs/converter/CHECKPOINT.md#L405). Sursa este [qualification.json](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c17/qualification.json), obiect Git `dee5b35a437bcb20e1c0bd68451aa6f458bcb715`. Reconciliere aritmetică din JSON existent. Nicio reexecuție.

| Nivel | Politici comparate cu C16 | Selecții pereche | Emisii pe variante | Opriri speciale | Valori logits comparate |
|---|---|---:|---:|---:|---:|
| tiny | low_memory, forced_cache, auto | 3 × 14 = 42 | 36 | 6 | 420 |
| scale | aceleași trei | 3 × 19 = 57 | 57 | 0 | 570 |
| Total | 6 comparații | **99** | **93** | **6** | **990** |

Cele trei cereri se repetă pe două modele sintetice. Baza are 33 de poziții, fiecare comparată cu trei politici. 198 ar număra ambele laturi ale perechilor. Nici 99 nu înseamnă 99 de cereri independente. Verifică fiecare pereche după ID-uri, lungime, oprire, text, valori numerice și poziții KV. Cazul sub presiune rămâne separat. G02 descrie prevenirea recurenței. Rezultatele istorice brute rămân intacte.

## Ce ar schimba decizia

- Pentru C21, o combinație reală eligibilă, referință externă înghețată, verificarea numerică, integritatea și funcționarea izolată deschid doar rândul testat. A01, A02, A04, A06, A07 și A09 au prioritate. A03 și A05 cer contabilizare onestă încă de la prima conversie.
- Pentru A08 și A10–A12 păstrează motorul neuronal direct disponibil. Acordul finit, repetarea unei cereri și demonstrația unei reguli generalizabile au criterii separate în [H](HYBRID.md) și [C24](C24.md).
- Pentru orice sursă istorică absentă folosește `NOT_REVIEWED`, cu calea căutată și efectul asupra deciziei. Afirmațiile asociate rămân restrânse. Recuperează controlul original înainte de a revendica contribuția sau de a înlocui o concluzie negativă.

## G01

**Închide decizia coordonatorului pentru ASTRA-AUDIT-001**

**Depinde de** mandatul de verificare aplicabil.

**Probe** — înregistrare G01-P/N, domeniu review

**Locuri de verificat** — D/MISSION.md §9–10 · D/CHECKPOINT.md · prezenta matrice

**Intrare** — Matricea de pe această pagină, dosarul și promptul de audit. Identitatea recenzorului extern rămâne neconfirmată.

1. Fixează revizia aplicației și compară blocajele A01–A12 cu sursele indicate. Separă observația de ipoteză.
2. Obține verificarea distinctă prevăzută în §9 pe afirmațiile încă deschise. Pentru fiecare atribuie rezolvare, amânare delimitată sau HOLD cu motiv și responsabil.
3. Consemnează explicit ce se poate pregăti, ce cere permisiune și ce blochează acceptarea. Nu recertifica singur implementarea.

**Caz concret** — Ia A02 și A11. Cere câte o dovadă care ar putea infirma afirmația. Verifică dacă investigatorul și coordonatorul sunt identificabili și distincți de autorul probei evaluate.

- **G01-P · Acceptare.** Există 12 decizii, revizie, rolul verificatorului, surse și criterii de revenire. C21 poate avansa numai în limita dispoziției.
- **G01-N · Control negativ.** Un PASS sintetic, numele unui model de chat sau aceeași persoană în două roluri nu închid independența.

**Dovadă de predat** — Decizia verificabilă a coordonatorului și lista obligațiilor active.

**La eșec** — Lasă deschisă poarta formală și identifică exact dovada lipsă. Păstrează planul utilizabil.

**Fișe care folosesc direct rezultatul** — [21A1](C21-A.md#21a1) · [U1](C23-UHQ.md#u1) · [Înapoi la tablou](README.md)

## G02

**Corectează numărătoarea și previne reapariția erorii**

**Depinde de** mandatul de verificare aplicabil. [Riscuri A07](AUDIT-001.md).

**Probe** — înregistrare G02-P/N, domeniu evidence

**Locuri de verificat** — N/c17/qualification.json în citire · N/c17/qualify.py · N/c17/README.md · D/ASTRA-AUDIT-DOSSIER.md · D/CHECKPOINT.md

**Intrare** — Erata de pe această pagină și cele șase obiecte comparison. Corecția istorică se documentează separat de o eventuală schimbare ulterioară a raportorului. Pentru 21A1 este obligatorie dispoziția privind numitorii. O modificare viitoare de cod la raportor se grupează cu 21A7 după aprobare, fără a bloca decizia documentară.

1. Adună lungimea selected_ids doar din variantele comparate. Verifică perechea prin nivel, cerere și ordine, nu prin trunchiere la lista mai scurtă.
2. Derivă din aceleași rânduri totalurile pentru selecții, emisii, refuzuri, valori logits și număr de cereri distincte. Marchează presiunea separat.
3. Păstrează JSON brut identic. Publică o erată cu legături din rezumate. Generează agregatele viitoare dintr-o singură funcție de raportare.

**Caz concret** — Numără cele șase perechi de politici și niveluri. Pe o copie de lucru a datelor omite ultimul rezultat, apoi dublează unul. Ambele erori trebuie detectate chiar dacă una compensează numărul celeilalte.

- **G02-P · Acceptare.** Pentru datele arhivate rezultă 99 perechi, 93 emisii pe variante, 6 opriri speciale și 990 valori logits comparate. Presiunea rămâne separată.
- **G02-N · Control negativ.** O variantă lipsă, o ordine diferită sau dublarea referinței produce eroare de raportare, fără rerularea inferenței.

**Dovadă de predat** — Reconciliere cu identitatea fișierului inițial și tabel derivat. În acest plan există numai erata.

**La eșec** — Dacă digestul sau structura diferă, păstrează ambele versiuni și cere clarificarea provenienței în loc să ajustezi totalul.

**Fișe care folosesc direct rezultatul** — [21A1](C21-A.md#21a1) · [Înapoi la tablou](README.md)


## Execuție documentară G01–G02 · 2026-12-17

**Mandat și revizie:** proprietarul a autorizat verificarea documentară G01/G02 pe `development/bce-llm-converter`, părinte `8928d061fe33653af274409672e6bfbbb537e9b1`. Baza tehnică rămâne `cafa67580c360aad6b6e52afa6fc437ce9c914c6`. Comparația GitHub dintre bază și părinte: 4 commituri înainte, 0 în urmă; 17 fișiere afectate, toate în docs/converter; niciun modul sau rezultat brut schimbat. Intrări: §9–10 din MISSION, CHECKPOINT, dosarul și promptul ASTRA, matricea de mai sus. Proprietarul nu a autorizat execuție de model, modificări ale motorului, CI, costuri, descărcări, inferență sau promovare Stable.

### G01 · decizie documentară a coordonatorului / HOLD formal

Toate cele 12 observații au fost confruntate cu sursa tehnică indicată, în citire, la baza înghețată. Responsabilii din tabel sunt **roluri de lucru propuse**, nu specialiști care au executat verificările. Verificator distinct pentru fiecare: **NOT_VERIFIED**, comun pentru toate rândurile; niciun semn-off independent nu a fost observat în reviziile inspectate. Decizia fiecărui rând este privind traseul de remediere, nu închiderea riscului. Nu executa fișele din tabel până când dependențele și mandatul permit.

| ID | Observație verificată și limită | Decizie și responsabil propus | Condiție de închidere/redeschidere |
|---|---|---|---|
| A01 | llama_decoder.py L11–132: vocabular ≤8192, ASCII ≤256, 1024 dimensiune, 16 straturi, FF4096, context512, patru tipuri numerice, KV32MiB. Limită reală de cod, fără inventar model antrenat; nu garantează niciun model comercial. | REMEDIATE C21; arhitect inventar/decoder 21A2–4, 21B2–4. | Profil real precis + diferențe, refuz și comparație externă; redeschide la schimbare format/tokenizer/graf. |
| A02 | test_decoder.py L13–15,52–78: h=2, kv=1; decoder L154–160 folosește h//(h_count/kv_count). Testul nu discriminează grupurile multiple; nu demonstrează că formula actuală e greșită. C17 extinde același decoder, nu oracol numeric independent. | REMEDIATE C21; evaluator referință/decoder 21B1,21B4,21C1,21C3. | 4/2 cu valori distincte, martor mapare inversată, referință externă înghețată; redeschide la mapare sau schimbarea oracolului. |
| A03 | brain_container.py L135–184: digest integral și digest payload la fiecare BrainReader, apoi verificarea identității înainte/după citire. Potențial recitiri, nu valoare fizică măsurată. | REMEDIATE 21B6–7; măsurare înainte de optimizare 23A/B; custodie/I/O. | Identitate și imutabilitate, schimbare/concurență refuzate, contorizare logică și fizică distinctă; redeschide la schimbarea readerului. |
| A04 | studio_product.py L161–200, studio.py L597–606: Prepare inspectează iar și convertește înaintea validării decoderului; Convert pinned cere SHA. Risc specific rutei Prepare, nu afirmație că toate rutele ignoră digesturile. | REMEDIATE C21; serviciu/Studio 21A4/6,21B8,UX2. | Inspect A apoi Prepare B refuz, incompatibilitate zero scrieri; redeschide la flux comun/modificarea identității. |
| A05 | brain_container.py L186–238 copiază payload, adaugă manifest/footer; C20 qualification.json arată 62880→66547 B (+3667 B, aprox. 5,83%). Source-free nu înseamnă compresie. | REMEDIATE contabilizare 21A5/21C2; amână revendicarea economiei până la 23A/24E; custodie/resurse. | Cost persistent + tranzitoriu pe volum, comparație echivalentă; redeschide la format/copiere. |
| A06 | adaptive_decoder.py L14–68: plan KV pe orizont, buget de tablouri, plafon C15 integral 32 MiB retained, CPU-only. Nu este plafon RSS/VRAM; exemplul C20 nu dovedește sarcină mare. | REMEDIATE admitere 21A5/21B5; U2/U3/23C fizic pentru afirmații hardware; inginer resurse. | Scurt/maxim/concurent/presiune, măsurări separate; redeschide la context/KV/backend. |
| A07 | qualification.json C17 și qualify.py L43–51: agregare per variantă, iar zip nu garantează cardinalitate. 198 este numărarea ambelor laturi, nu perechi. G02 mai jos confirmă erata. | REMEDIATE documentar prin G02 PASS; codul raportorului rămâne 21A7 după aprobare; inginer evidențe. | G02-N detectează lipsă, dubluri, ordine; prevenția în raportor trebuie verificată ulterior. Redeschide la date/numitor schimbat. |
| A08 | hybrid_engine.py L62–100,125–170 și studio_product.py L201–214: Run poate activa automat, refuzul este conflict numai pentru VERIFIED, fragmentele sunt transmise înainte de tranzacția finală. Sunt căi statice de risc, nu defecte reproduce runtime aici. | DEFER/EXCLUDE ruta hibridă din candidatul minim până la H1–H4/UX4; inginer registru. | Run B după rollback A; X/refuz/X, evenimente stale, commit eșuat; redeschide la activare/rutare/concurență. |
| A09 | studio.py L5–13 verifică manifestul local, studio_product.py L107–121 exportă ZIP_STORED cu SQLite, L216–227 exportă obiectul primit; hash nu autentifică originea, date reversibile pot rămâne. Nu s-au observat date private efective. | REMEDIATE 21A7/21B6/UX5; H3 pentru registru, 25A/D pentru distribuție; custodie/securitate. | Înlocuire împreună cu digest local, origine necunoscută, redactare și restaurare; redeschide la manifest/export/runtime. |
| A10 | progressive_compiler.py L48–79: ablațiile și sham condiționează admiterea; macro/local/patch sunt selectate după etichete și nu după cauzalitatea intervențiilor. Contribuția inferenței cauzale la sinteză nu este demonstrată. | DEFER/EXCLUDE afirmație cognitivă; 24A–C; cercetător extracție. | Comparator distilare vs structură/intervenții, intervenția schimbă justificat programul; redeschide la protocol/teacher. |
| A11 | C18 qualification.json: wrong_teacher fidelitate 512/512, adevăr 510/512; controlul distinct heldout_exception g=2,x=19: sursă=1, candidat=0, adevăr=1, HOLD_FIDELITY. Varianta unseen_exception are adevăr=0, HOLD_SOURCE_COMPETENCE. Nu le amesteca. C9 22/24 semantic, 8/8 OOD false accepts, 4 unsupported unknown. | DEFER/EXCLUDE capabilități semantice până la 24A/C/D/E; evaluator semantic distinct. | Separă fidelitate/adevăr/OOD UNKNOWN, dovezi rezervate; redeschide la sursă/distribuție/compilator. |
| A12 | C19 qualify.py L15–35 și qualification.json: 8 cereri, două identități repetate, 4 hit-uri, 4 execuții evitate; finite 42 sarcini, direct 0,335ms, hybrid 4,268ms + activare 1,392ms. Nu generalizează la intrări noi. | DEFER/EXCLUDE reutilizarea implicită până la H4/23A/24D–E; inginer performanță. | Unice/repetate/apropiate, cost integral și comparator clasic; redeschide la workload/cache/registru. |

**G01-P:** 12/12 rânduri cu observație și dispoziție, rol, revizie, criteriu și eveniment de redeschidere; însă dovada unui reviewer distinct nu este disponibilă în documentele/lineage inspectate. Promptul și dosarul sunt mandate/ipoteze, nu raport semnat; numele Astra Maximum din conversație nu atestă identitatea sau separarea de autor. Recuperarea exhaustivă a cercetării originale rămâne NOT_REVIEWED/HOLD, nu reconstituită din memorie.

**G01-N:** verificarea adversarială a respins drept certificate independente: (i) C15/C17 PASS sintetic, (ii) numele modelului de chat și (iii) aceeași persoană/model din două roluri fără proveniență separată. Pentru A02 martorul 4/2 ar putea infirma presupunerea de matematică corectă; pentru A11 contraexemplele arhivate infirmă echivalarea fidelității cu adevărul. Nu s-au executat testele de motor propuse.

**Verdict istoric G01 HOLD (independență formală), CONDITIONAL numai pentru pregătirea delimitată; nu GO pentru calificare sau 21A1/U1.** Închiderea necesită raportul ASTRA-AUDIT-001 legat de baza exactă, identitatea/rolul unui reviewer distinct de autor și coordonator, rezultatul verificării celor 12 dispoziții și semn-off explicit; sau o nouă recenzie independentă în același domeniu. Nicio derogare de la dependență. G01 nu se închide prin încă o auto-verificare.

### G02 · PASS documentar / agregare din datele arhivate

Sursa brută: [qualification.json](https://github.com/AcoBenny/BCE-Studio/blob/cafa67580c360aad6b6e52afa6fc437ce9c914c6/research/mb2-neural/c17/qualification.json), Git blob `dee5b35a437bcb20e1c0bd68451aa6f458bcb715`, 100606 octeți, identitate observată în lista GitHub a directorului. Nicio rescriere sau rerulare de model. Compararea GitHub bază→părinte nu atingea fișierul. Citire JSON și agregare deterministă în memorie a celor două niveluri, 4 rute per nivel și 3 rezultate per rută. Identificarea rutei/nivelului prin nume, a cererii prin ordine și prompt_ids distincte; verificare cardinalitate înaintea perechilor, egalitate prompt_ids/selected_ids/generated_ids/text/stop_reason/kv_positions, forma matricei logits și diferența numerică finită per valoare, comparație cu agregatul arhivat.

| Nivel | Politică | Selecții pereche | Emisii pe variantă | Opriri speciale | Logits comparate | Δ maxim |
|---|---|---:|---:|---:|---:|---:|
| tiny | low_memory | 14 | 12 | 2 | 140 | 0 |
| tiny | forced_cache | 14 | 12 | 2 | 140 | 0 |
| tiny | auto | 14 | 12 | 2 | 140 | 0 |
| scale | low_memory | 19 | 19 | 0 | 190 | 0 |
| scale | forced_cache | 19 | 19 | 0 | 190 | 0 |
| scale | auto | 19 | 19 | 0 | 190 | 0 |
| **Total** | **6 comparații** | **99** | **93** | **6** | **990** | **0** |

6 perechi nivel/politică, 18 perechi cerere/variantă (6 configurații nivel-cerere de referință distincte, 3 texte de lucru); 198 numără ambele laturi, nu 198 de decizii independente. Presiunea separat: 3 selecții, 3 emisii, 30 logits; refuzul de buget redus este consemnat în arhiva originală, nu reexecutat.

**G02-P PASS documentar:** totalurile confirmate din înregistrări și toleranța arhivată 2e-5, delta maximă citită 0. **G02-N PASS documentar: 5/5 controale respinse** pe copii profunde în memorie, nicio editare a sursei:
- missing variant result: respins (variant length).
- duplicate replacing last (same length): respins (duplicate variant prompt id).
- swapped order: respins (tiny:low_memory:0:prompt_ids).
- duplicate reference replacing last: respins (duplicate reference prompt id).
- missing policy: respins (route lineup).

Metoda de prevenție pentru raportorul de producție rămâne la 21A7 conform fișei, cu aceleași controale; nu s-a modificat qualify.py. G02 este închis numai pentru reconcilierea documentară, nu recalificare/independență sau schimbare de cod. Orice diferență de identitate/structură redeschide G02 și se păstrează ambele surse.

**Guvernanță:** AEGIS Unified/ARA/DRP/ARD, verificare adversarială HARD RED TEAM, Anti-Loop Guard aplicate GUIDED: un mandat, ancore exacte, surse și contraexemple, două runde (sursele directe + clarificarea A11/A12 și numitorii), fără replay sau căutări în afara repo-ului; lipsa verificării independente nu poate fi rezolvată printr-o a treia auto-verificare. Runtime executabil guvernanță, review independent, teste motor, benchmark, Windows, model antrenat: NOT_RUN/HOLD. Cheltuieli Actions suplimentare 0, CI solicitat 0, descărcări modele 0, inferență 0; usage ChatGPT/Codex exact indisponibil. Dovezi istorice C9–C20 și obligațiile semantice/fizice neatinse. Starea formală este în CHECKPOINT.



### G01 · decizie ulterioară a proprietarului (17.12.2026)
Mandat explicit C21-A: **GO pentru dezvoltare**, pe constatările confirmate și G02 PASS. Supersedează numai blocarea intrării în dezvoltare din verdictul G01 anterior; acel verdict rămâne istoric. **Certificare independentă HOLD**, transferată la R2 după implementări. Recenzor distinct, baza exactă, 12/12 dispoziții, criterii, rezultate negative, raport și semn-off rămân obligatorii; auditul final trebuie să reconcilieze și ASTRA-AUDIT-001, nu doar delta. Nu se permite auto-certificare, derogare de la referința tehnică independentă, calificare reală/fizică, publicare sau Stable. G02 nemodificat.
