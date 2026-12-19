# Resurse și calificare hardware universală

[Mission Control](README.md) · [Contracte și abrevieri](CONTRACTS.md) · [Misiune](../MISSION.md) · [Dovezi](../CHECKPOINT.md)

**Obiectiv** — Se măsoară ciclul complet pe sarcini echivalente. Un dispozitiv selectează politica de lucru, iar modelul de date rămâne portabil.

**19.12.2026 · U2 are probe pe o singură gazdă și simulări distincte. U1 fizic, portabilitatea și afirmațiile de performanță rămân de verificat.** Vezi [starea de reluare](../CHECKPOINT.md#reluare-2026-12-19). Pentru deciziile ulterioare citește ultima intrare din [CHECKPOINT](../CHECKPOINT.md). Fișele păstrează criteriile P/N. Însemnările datate se aplică numai la revizia și domeniul lor.

[U1](C23-UHQ.md#u1) · [U2](C23-UHQ.md#u2) · [23A](C23-UHQ.md#23a) · [23B](C23-UHQ.md#23b) · [U3](C23-UHQ.md#u3) · [23C](C23-UHQ.md#23c)

## Un singur protocol, trei tipuri de afirmații

**U1** folosește un dispozitiv de referință, de exemplu Lenovo Legion. **U2** separă portabilitatea demonstrată de simularea limitelor. **U3** selectează politici eligibile folosind resursele detectate. Păstrează o rută CPU. C17 la punctul de plecare este CPU. Lipsa unui GPU calificat nu împiedică produsul CPU și nici nu autorizează o afirmație despre accelerare.

Înregistrează pentru fiecare probă identificatorul sarcinii, modelul și hash-ul, dispozitivul descris fără identificatori personali, memoria disponibilă inițială, politica energetică, procesele, metodele de măsură, intervalul de eșantionare, starea cache și starea termică dacă este observabilă. Notează separat maximul raportat de sistem și maximul eșantionat. Un vârf foarte scurt se poate pierde între două măsurări.

| Cost dominant observat în 23A | Prima schimbare admisă în 23B | Contraexemplu obligatoriu |
|---|---|---|
| Hash sau deschideri repetate | Reutilizează sesiunea verificată din 21B6. Evaluează un index de integritate doar dacă problema persistă. | Date schimbate, fișier înlocuit, acces concurent, lipsa unei rădăcini de încredere. |
| Citiri mici și deplasări | Unește numai intervalele validate, mărește progresiv fereastra în buget. | Intrări nerepetate și presiune pe memorie. Măsoară octeții irosiți. |
| Dequantizare repetată | Refolosește blocuri imuabile cu identitate completă și limită explicită. | Model schimbat și acces ciclic ce evacuează cache-ul înainte de reutilizare. |
| Prefill costisitor | Grupează doar cereri compatibile, limitează așteptarea și izolează KV. | Lungimi inegale, mascare, anularea unei singure cereri, latența interactivă. |
| KV sau activări dominante | Pagini private ori dimensiune mai mică a blocului de lucru sub aceeași precizie. | Ultima poziție, fragmentare, cereri concurente și recuperare după oprire. |

**Decizie de adoptare.** Stabilește dinainte metrica principală, limitele celorlalte și numărul de probe permis. Păstrează perechi echivalente, rezultate brute și variabilitate. Timpul până la primul token include frontierele declarate. Pentru debit după prima emisie folosește intervalul dintre prima și ultima și numărul de intervale, cu mai puțin de două emisii marchează indisponibil. Raportează distinct costul inițial, cererile unice, repetările și opririle. Pentru n utilizări compară costul inițial plus suma costurilor observate. Niciun factor de accelerare când sarcinile sau limitele diferă material.

Dacă fidelitatea scade, memoria depășește bugetul ori avantajul este incert, păstrează politica simplă și proba negativă. 23B este condițional. Nu efectua o optimizare nesusținută ca să bifezi o etapă. 23C cere un profil calificat pentru treapta concretă. Un aparat fizic este obligatoriu doar pentru rezultatele fizice revendicate.

## U1

**UHQ-001. Stabilește proba fizică de referință**

**Depinde de** [G01](AUDIT-001.md#g01). Gazdă și pachet permise, scop limitat la binarul identificat.

**Probe** — înregistrare U1-P/N, domeniu hardware

**Locuri de verificat** — N/c20/LEGION-QUALIFICATION.md · N/c11/c11b-evidence/ · E/legion.py metrics · N/uhq/ propus

**Intrare** — Identifică precis pachetul disponibil și dreptul de testare pe dispozitiv. C11B, C20 și C25 au scopuri distincte.

1. Descrie sistemul, versiunea Windows, starea alimentării, RAM liber, volume, CPU, GPU și backend disponibil. Redactează identificatorii personali.
2. Folosește protocolul adecvat binarului disponibil numai cu autorizare. C11B acoperă clasificarea, C20 sintetic doar după build, proba reală necesită artefact eligibil.
3. Salvează separat starea înainte, în timpul și după sarcină și confirmă revenirea resurselor. Refolosește capturile compatibile la 25D.

**Caz concret** — Identifică binarul și ruta exactă din raport înainte de orice probă fizică. Verifică la final că logurile partajabile nu conțin nume de gazdă sau căi private.

- **U1-P · Acceptare.** Raportul spune precis ce hardware, versiune și operație au fost observate și ce lipsește.
- **U1-N · Control negativ.** O probă C11B nu trece drept conversie C25. Un runner Windows nu este o măsurătoare fizică Legion.

**Dovadă de predat** — Fișă de referință sau NOT_TESTED cu motiv. Fără cerință de marcă în runtime.

**La eșec** — Dacă dispozitivul lipsește, păstrează restanța fizică și continuă lucrările independente.

[Înapoi la tablou](README.md)

## U2

**UHQ-002. Verifică portabilitatea aceleiași reprezentări**

**Depinde de** [21B8](C21-B.md#21b8). Pentru afirmații fizice, gazdele și același Brain admis. [Riscuri A06](AUDIT-001.md).

**Probe** — înregistrare U2-P/N, domeniu hardware

**Locuri de verificat** — N/uhq/matrix.md propus · E/resource_plan.py · E/studio_product.py available_ram

**Intrare** — Același Brain, aceiași parametri și configurații realmente diferite unde există acces.

1. Definește cazurile CPU fără GPU, RAM restrânsă, memorie mai mare, disc lent, backend indisponibil și valori neobservabile. Separă simulările de gazde reale.
2. Pentru fiecare gazdă verifică Inspect, admitere, Run, oprire, restaurare și digestul neschimbat al Brain. Nu copia cache de rezultate drept stare portabilă.
3. Înregistrează separat diferențele de viteză și de fidelitate. Elimină orice selecție bazată pe marcă sau numele mașinii.

**Caz concret** — Folosește aceeași identitate Brain pe două configurații documentate. O resursă absentă trebuie să producă alegerea unei politici permise sau refuz explicabil.

- **U2-P · Acceptare.** Același artefact eligibil rulează fără reconversie pe gazdele declarate, ori dă un refuz determinist când bugetul lipsește.
- **U2-N · Control negativ.** O gazdă necunoscută sau GPU lipsă nu activează backend necalificat. Simularea nu extinde lista fizică de suport.

**Dovadă de predat** — Matrice gazdă/profil/mod, cu lipsurile de acoperire.

**La eșec** — Restrânge suportul declarat la configurațiile demonstrate și păstrează CPU explicit.

[Înapoi la tablou](README.md)

## 23A

**Măsoară înainte de a optimiza**

**Depinde de** [21C3](C21-C.md#21c3). [Riscuri A03, A05, A12](AUDIT-001.md).

**Probe** — înregistrare 23A-P/N, domeniu benchmark

**Locuri de verificat** — E/legion.py metrics · E/operation_report.py · N/c23/benchmark/ propus

**Intrare** — Primul profil calificat și referința sa. Reutilizează măsurătorile 21C compatibile.

1. Fixează numărul de cereri, prompturi noi și repetate, seed, context, tokeni, threaduri, backend și starea cache. Compară separat prefill, decode și ciclu de viață complet.
2. Folosește procese distincte pentru vârfuri și ordine alternată în buget. Înregistrează conversia, hash, pornirea, prima emisie, tokeni pe secundă, CPU, RAM, privat, VRAM, octeți logici, I/O fizic observabil și spațiu temporar.
3. Raportează toate eșecurile și distribuția măsurătorilor permise. Compară cu llama.cpp pe același GGUF și PyTorch doar pe reprezentare comparabilă. Fără control de cache marchează starea necunoscută.

**Caz concret** — Calculează timpul per fază și totalul din aceleași marcaje. Arată suprapunerile pentru a evita însumarea dublă. Marchează explicit orice contor indisponibil.

- **23A-P · Acceptare.** Este posibilă refacerea fiecărui raport din datele brute, cu aceiași numitori și costul pregătirii separat.
- **23A-N · Control negativ.** Citirile logice ori read_bytes zero nu se transformă în viteză NVMe. Un singur eșantion rămâne exploratoriu.

**Dovadă de predat** — Tabel de bază pentru aceleași sarcini, plus cea mai costisitoare fază identificată.

**La eșec** — Dacă nu există comparator acceptabil, publică numai valori absolute disponibile. Nu promite accelerație.

**Fișe care folosesc direct rezultatul** — [23B](C23-UHQ.md#23b) · [U3](C23-UHQ.md#u3) · [H4](HYBRID.md#h4) · [Înapoi la tablou](README.md)

## 23B

**Optimizează doar sursa de cost demonstrată**

**Depinde de** [23A](C23-UHQ.md#23a). 23A identifică o pierdere măsurată. Altfel se omite motivat. [Riscuri A03](AUDIT-001.md).

**Probe** — înregistrare 23B-P/N, domeniu benchmark

**Locuri de verificat** — E/brain_session.py · E/brain_container.py · E/adaptive_decoder.py · E/resource_plan.py

**Intrare** — Un singur cost dominant din 23A. Folosește regulile de selecție de pe această pagină.

1. Alege o singură ipoteză măsurabilă. Pentru verificare pe blocuri cere o rădăcină de încredere, intervale complete, identitate și verificare înaintea consumului. Pentru I/O compară coalescență și cache oprit.
2. Pentru prefill repetitiv încearcă loturi limitate cu mascare și KV separat. Pentru KV mare compară pagini pe cerere și eliberare. Nu schimba simultan precizia și strategia I/O.
3. Compară ruta de bază și varianta cu sarcină identică. Include pregătirea indexului, hituri, ratări, anulare, schimbare de revizie și eliberarea memoriei.

**Caz concret** — Dezactivează optimizarea printr-o singură alegere de politică și compară aceeași intrare. Prima abatere de fidelitate oprește adoptarea.

- **23B-P · Acceptare.** Adoptă doar o variantă care trece fidelitatea și obiectivul stabilit, fără depășirea celorlalte bugete. Măsoară separat timpul și RAM.
- **23B-N · Control negativ.** Coruperea unui bloc, coadă saturată, ultim tile parțial sau două cereri diferite nu permit folosirea de date incorecte. Un câștig doar în contoare nu justifică adoptarea.

**Dovadă de predat** — Decizie de activare pe profil ori rezultat negativ păstrat cu dovadă.

**La eșec** — Revino la ruta de bază și păstrează varianta dezactivată. Nu combina două regresii sperând că se anulează.

[Înapoi la tablou](README.md)

## U3

**UHQ-003. Selectează politica permisă de resurse**

**Depinde de** [23A](C23-UHQ.md#23a) · [21A5](C21-A.md#21a5). Folosește dovezile U1 și U2 pentru orice afirmație despre dispozitivele respective. [Riscuri A06](AUDIT-001.md).

**Probe** — înregistrare U3-P/N, domeniu hardware

**Locuri de verificat** — E/resource_plan.py · E/adaptive_decoder.py Governor · E/studio_product.py admit

**Intrare** — Capabilități detectate local, date măsurate 23A și politici candidate. Folosește U1/U2 când există, fără presupuneri despre gazda curentă.

1. Elimină backendurile indisponibile sau necalificate. Calculează profilurile eligibile după rezervă și sarcină. Oferă Automat, RAM redus și Viteză doar cu explicația costului.
2. La egalitate alege politica simplă dovedită. Dacă există GPU eligibil include transferuri, RAM partajată, VRAM, sincronizare și verificare numerică separată.
3. La presiune redu întâi cache și prefetch în limitele validate. Oprește controlat dacă nu încape. Schimbarea backendului ori preciziei cere plan nou și informare înainte de execuție.

**Caz concret** — Simulează disponibil ridicat, la limită, sub limită și necunoscut. Păstrează aceleași cerințe de ieșire în toate cazurile.

- **U3-P · Acceptare.** Aceeași cerere și aceleași resurse produc aceeași decizie explicabilă. Fișierul Brain rămâne portabil.
- **U3-N · Control negativ.** Simulează dispariția memoriei disponibile, lipsa unui contor și backend incompatibil. Nu apare buclă de comutare sau micșorare ascunsă a cererii.

**Dovadă de predat** — Dovadă de admitere, decizie și motivul fiecărui refuz, separat de calificarea fizică.

**La eșec** — Blochează politica experimentală și oferă profilul CPU sigur când este eligibil.

**Fișe care folosesc direct rezultatul** — [23C](C23-UHQ.md#23c) · [Înapoi la tablou](README.md)

## 23C

**Crește dimensiunea numai după admitere și verifică fiecare nivel**

**Depinde de** [U3](C23-UHQ.md#u3). 21C3 sau 22F aplicabil fiecărei trepte. 23B numai dacă este adoptat. [Riscuri A06](AUDIT-001.md).

**Probe** — înregistrare 23C-P/N, domeniu benchmark

**Locuri de verificat** — N/c23/tiers/ propus · N/uhq/matrix.md · matricea 22F

**Intrare** — Profil eligibil din 21C3 sau 22F, referință și buget propriu nivelului. Reutilizează 23B numai dacă a fost acceptat.

1. Avansează de la cel mai mic model util la aproximativ 1B, 4B, 7B în măsura în care există modele permise și resurse. Calculează mai întâi discul tranzitoriu și scenariul KV cel mai mare permis.
2. La fiecare treaptă verifică identitatea, un caz scurt și limita declarată, apoi compară la sarcină echivalentă. Include scăderea memoriei după închidere și recuperarea sub presiune.
3. Actualizează tabelul real de suport. Dacă o treaptă eșuează, identifică limita matematică, hardware sau de implementare și păstrează nivelul mai mic.

**Caz concret** — Pentru fiecare treaptă începe cu admiterea pe hârtie și pe datele gazdei. Un refuz la 4B nu permite presupunerea unui succes la 7B.

- **23C-P · Acceptare.** Fiecare treaptă publicată are rezultate proprii, interval de memorie și restricții de context.
- **23C-N · Control negativ.** Un caz de 2,82 MB, o estimare de sub 1 GiB sau o rulare pe alt GPU nu se extrapolează la 7B.

**Dovadă de predat** — Plafon măsurat pe configurația disponibilă. Treptele neautorizate rămân în așteptare.

**La eșec** — Oprește escaladarea la eșecul admiterii. Un nivel mare indisponibil nu anulează produsul pentru profilurile mici.

[Înapoi la tablou](README.md)


**19.12.2026 · U2 INTERNAL_ONE_HOST_PROFILE_MATRIX.** [Actual profile evidence](../../../research/mb2-neural/c21/internal-f32/numerical-execution/u2-result.json): same exact Brain on one Linux host, real budgets 1/8 MiB, paired output/counters identical, estimated arrays 229600 B and KV 19200 B on both; unknown/zero RAM simulated refusal and unqualified GPU refusal. Not distinct hosts or physical portability/RSS qualification; original U2 obligations preserved.


## 2026-12-19 | H1/U2 PRODUCT DEVELOPMENT — INTERNAL SCOPED PASS / CERTIFICATION UNCHANGED

> Istoric de execuție. Propunerea H2/H3 din acest lot privește ruta hibridă. [Ordinea de lucru](README.md#ordinea-recomandată) păstrează prioritatea Studio și proba de excludere în R1.
Parent `721d0d9d0dfcb1bb3912c48b788c285f9c1172d9`. [H1/U2 evidence](../../../research/mb2-neural/c24/H1-U2.md). H1 internal source/fixture PASS scoped: 4 confirmed red defects, 12/12 focused checks (including exact private Stories260K Brain and public fixture A→B→A with injected completion), 7/7 affected C19 regressions. Explicit executable selection, existing event journal generation, stale completion and finite quarantine blocked, rollback and export/restore preserve schema/history, prior runtime stamp remains ineligible. C19 source experimental and excluded from frozen distribution; native UI/package not run. U2 prior 1/8 MiB same-host matrix preserved; new real C17 profile reopen, actual token cancellation and new 3-token request TOKEN_LIMIT, estimated arrays 212704 B and KV 5120 B, source and Brain SHA unchanged, no physical portability claim. Numerical exploration closed absent new evidence, strict KQ 2e-5 and 27/400 fail remain. No CI, $0 incremental, no reconversion, no Stable. HOLD_REFERENCE/O2/O3 independent/R2 preserved, Guardian ARCHIVED_OPTIONAL; formal 14/60, 14/33 unchanged. Next H2/H3 technical work per original prerequisites; U2 second physical host and eligible package still outstanding.
