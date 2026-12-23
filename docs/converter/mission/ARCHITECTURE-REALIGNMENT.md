# BCE — Architecture Realignment Master Plan (ARMP-001)

**22.12.2026 · PLAN READY / IMPLEMENTATION NOT_RUN · baseline `c925bb0af81189037eac3ae13d0d48bdf4b97a88`**

Mandat: AGD BCE ARCHITECTURE REALIGNMENT MASTER PLAN. Exclusiv AcoBenny/BCE-Studio, development/bce-llm-converter. Aceasta este o decizie de planificare, nu o certificare sau o autorizație de build. Adoptarea tehnică a unei modificări cere probele lotului. Fără implementare, CI, costuri, merge sau Stable în această sesiune.

## 1. Sursa de adevăr și limitele planului

1. [Misiunea aprobată](../MISSION.md), [cele 60 de fișe ASTRA](README.md), [contractele](CONTRACTS.md) și [decizia de recuperare ASTRA](ASTRA-SCOPE-RECOVERY.md) rămân normative pentru dependențe, P/N, praguri și acceptare. Baseline ASTRA e5db2f15d3d7c8b3e22f775a3ef18f41957083b1; auditul anterior a confirmat identitatea celor 60 de rânduri la c925bb0. Nu redefinim numitorul progresului.
2. Originea cognitivă: [R01–R10](../../../research/bce-executable-memory/CHECKPOINT.md), MB1–MB4 din CHECKPOINT la dd1380b77c5aba5d81b697bf79c795a438378817, apoi BCE-FCR015 și BCE-022-R2; MB2 este conversia neuronală reală, MB3 resurse, MB4 produsul Windows. Nici conversia neurală nu înlocuiește cogniția originală, nici prototipul simbolic nu dovedește conversia unui LLM.
3. ADR-001–003 sunt constatările auditului anterior reutilizate aici, nu un verdict independent. Referințele de cod de mai jos sunt la baseline-ul exact; Graphify indică impactul, codul și contractele decid. Diferența dintre ceva prezent în repo, inclus în manifest, accesibil în UI și executat/verificat efectiv este obligatorie în toate rapoartele.
4. Development First / Certification Last: pregătire și probe interne eligibile; HOLD_REFERENCE, KQ strict, EOS real, O2/O3, G01 independent, 21C3, R1/R2, UHQ fizic, 25A–E, custodie și drepturi rămân obligatorii **pentru acceptarea aplicabilă**, nu scurtături și nu motive de a bloca o lucrare tehnic independentă. Guardian ARCHIVED_OPTIONAL. Fără infrastructură obligatorie nouă.

## 2. Reconcilieri ADR și arhitectură țintă

| ADR | Realitate observată | Decizie de plan |
|---|---|---|
| ADR-001 runtime | Arena wrapper fixează --engine reference; native engine.exe lipsește din payload; lansatorul are ramură native, R2 are adapter BCE/1 și surse Rust. | Rust este candidatul de execuție pentru motorul cognitiv nativ; R2 Python rămâne referință explicită și cale validă de dezvoltare. Fără fallback silențios, fără native disponibil fictiv; Rust eligibil numai după identificare exactă și paritate. Nu îl declarăm decoder neuronal. |
| ADR-002 memorie/cogniție | FCR015 (pilot FCR014/013/012, Carrier, C3) și Arena R2 (store.db, revizii) sunt trasee distincte; importul verificat al codului nu le conectează semantic. | Main Brain coordonează explicit capabilități, Second Brain este un catalog logic de spații cu proprietar, nu o bază monolitică. Reutilizare prin contracte tipate și dovezi, fără migrare forțată. |
| ADR-003 neural/hybrid | C17 decodează CPU NumPy din Brain; C19 reutilizează rezultate exacte cu identitatea profilului; C18 este domeniu finit. Nu există extragere generală de cogniție din LLM demonstrată. | C17 rămâne executor neuronal autorizat pe profilul său. Hybrid nu scrie adevăr simbolic implicit. Cognitive Compiler admite doar programe cu dovadă în domeniu; C24 controlează generalizarea. |

### Traseele finale propuse (nu afirmații despre fluxuri deja conectate)

```mermaid
flowchart TD
  A[Arena UI / CLI / service] --> M[Main Brain: dispatch explicit + capability gate]
  M --> R[R2 symbolic contract]
  R --> E[Rust BCE/1 dacă admis]
  R --> P[Python reference când selectat explicit]
  M --> F[FCR015 cognitive programs / Carrier]
  M --> N[C17 neural executor]
  M --> H[Hybrid H1-H4]
  H --> N
  H --> O[Exact observation cache C19]
  E --> S[R2 revision store]
  P --> S
  F --> T[FCR grammar/evidence + C3 fragments]
  G[GGUF original read-only] --> I[Inspect / rights / IR / compiler]
  I --> B[Brain artifact: manifest / shards]
  B --> N
  C[Cognitive Compiler C18 / C24] --> F
  S --> K[Second Brain: logical namespace and provenance]
  T --> K
  B --> K
  O --> K
```

Săgețile spre catalog înseamnă inventar/identitate/revizie, nu scriere directă sau transfer automat. C18 poate publica doar program finit în domeniul său după admitere; C24C→24D pentru programe extrase dintr-o sursă reală. Nu există săgeată de la text neuronal direct la adevărul simbolic. Guvernanța și admiterea sunt pe rutele existente, nu un proces sau microserviciu nou. Graphify/UPI sunt instrumente de proiect, nu dependențe de runtime instalat.

### Autoritate și proprietate pe componente

| Componentă | Autoritate țintă / limite | Reutilizare / locație la baseline |
|---|---|---|
| Arena | Unicul punct de intrare nou pentru produs; UI nu decide adevărul, scrierea sau verdictul de model. | app/launch.py, start_center.py, arena_service.py, arena_converter.py, arena_workspace.py. |
| Main Brain | Rol logic de coordonare și selectare explicită, starea operației, profil, anulare, explicarea refuzurilor; nu DB nou. | Arena service, contractele R2, FCR015/studio.py; consolidează dispatch existent înainte de a introduce un obiect nou. |
| Motor Rust | Candidat de calcul simbolic RSM/proof via BCE/1; autoritate asupra rezultatului doar în domeniul admis al runtime-ului, nu asupra fluxului neural. | BCE-011-D/src/main.rs, Cargo.toml, BCE-011-A/B; BCE-022-R2/adapter_r2.py, session_r2.py, cognition_r2.py. Python nu se elimină. |
| RSM | Adresare recursivă și index al cunoașterii simbolice; limitele R2/Arena sunt declarate, nu extinse arbitrar. | BCE-009/core.py, adaptive.py, runtime.py; index și dict reîncărcate în RAM, nu pretindem SSD-only. |
| Second Brain | Persistență, identitate, revizie, recuperare; fiecare namespace/record are un singur proprietar de scriere. | Arena workspace CURRENT/store.db; FCR memory.db/cognitive-memory.db; Brain immutable; C19 registry. |
| SSD-first / ELRAM | Autoritate de admitere și buget pe operație; păstrează sursa persistentă și limitează memoria activă. Nu promite RAM sub 1 GiB sau GPU fără măsurare fizică. | FCR015/adaptive_memory.py; MB2 brain_container.py, brain_session.py, adaptive_decoder.py; 21A5/UHQ. |
| SPARK | Activare/calcul selectiv, cache de dovadă/fragment exact; nu adevăr nou prin cache. | BCE-009/runtime.py, FCR015/carrier_spark.py; reutilizare invalidată la schimbare revizie/contract. |
| Carrier Ripple | Transport/colectare de indicii tipate cu traseu de dovadă și deduplicare; autoritate limitată la rezolvarea demonstrată. | FCR015/carrier_spark.py, studio.py; nu boost generic al decoderului. |
| AHCL | Învățare macro–micro, rafinare contraexemple; domeniu/utilitate măsurate. | FCR012–014 pilot și FCR015; C18 progressive_compiler.py pentru funcții finite, C24C numai după intrări admise. |
| CCC | Consolidare/compoziție structurală verificabilă; echivalență înainte de înlocuire. | FCR015 adaptive_memory, C18 internare structurală; fără deducere din simpla repetare de text. |
| Cognitive Compiler | Separat de convertorul GGUF; produce program executabil cu domeniu, sursă, oracle/evidence și refuz. | FCR015 studio.py, FCR014 pilot, C18 progressive_compiler.py (finit), C24A–E (real). |
| GGUF / C17 | Convertor inventariază, verifică drepturi, compilează IR/reprezentare separată; C17 este executor neuronal utilizabil fără original în domeniul calificat. | MB2 studio_product.py → adaptive_decoder.generate → llama_decoder; NumPy/CPU; BrainReader + KV. Fără port Rust impus. |
| Hybrid | Selectare profil, observații exacte cu identitate și conflict, rollback; adevăr simbolic numai prin admisie separată. | studio_product.run, C19 Registry.text, arena_converter.py activate/registry/rollback/invalidate; H1–H4. |
| Python/NumPy | Dependențe private, pin, provenance/license; referință R2, UI, orchestrare și C17 sunt distincte. | app/pins.json, app/converter-pins.json, C25 assembly, build receipts. Nu sunt în sine deviație; eliminare condiționată de beneficiu și paritate. |
| Installer / diagnostic | Manifestul de custodie decide exact ce poate fi lansat; verificare, diagnostic și uninstall numai obiecte deținute. | research/mb2-neural/c25/arena_installer_entry.py, assembly, lifecycle/installer_cli; C25 scope contract, build_governance.py. |

### Contract minim de interoperabilitate (propunere, fără schemă nouă obligatorie)

- Adaptor reutilizează tipurile/receipts existente; pentru traversarea graniței declară namespace, obiect/ID, revizie/digest, tip de operație, profil/runtime, drepturi, domeniu, evidence refs, stare și motiv. Dacă un echivalent există, refolosește-l. Nu executa text ca program și nu promova output probabilistic în fapt.
- Autoritate: R2 deține fapte tipate Arena; FCR deține gramatică/ipoteze/evidence proprii și programe admise; C3 deține fragmente exacte; Brain deține artefacte neurale imuabile, C19 observații de execuție (nu fapte). Orice import între acestea este derivat cu proveniență și validare explicită; originalul rămâne autoritate. Două afirmații incompatibile => conflict/UNKNOWN/HOLD, nu câștigă ultimul write. Nu introduce sincronizare bidirecțională automată.
- Mai întâi catalog/adaptor read-only și probe de identitate; scrierea inter-domeniu doar dacă necesară unui caz real și prin API deja calificat, versiune/staging/rollback, fără acces SQL direct între subsisteme. Fără schimbare de schema/migrare în același lot cu integrarea motorului.
- Politica runtime: selectat explicit + disponibil + identitate aprobată + profil compatibil + admis resurse; refuz înainte de efecte dacă lipsește unul. Baza de adevăr e contractul executabil, UI oglindește capabilitățile. Un runtime experimental poate exista în source mode fără a deveni selectable în distribuție.
- Fiecare rută returnează rezultat tipat (fapt/dovadă, program finit, rezultat neural sau observație) + proveniență, resurse observate vs estimate, refuz și handle de recuperare. Niciun HOLD mascat de fallback. Confidențialitate implicită la Hybrid; export/import/restore păstrează owner și revizie.

## 3. Dovezi protejate; separarea produselor

- MB1-Final distribuție istorică calificată în domeniul său (custodie f8928cd60b948593d4e7b42a6b909d1900fb4c52), FCR015 și R2 separat. Nu rescriem/ștergem. Testele sintetice și istorice sunt martori valabili doar sub identitate/contract neschimbat, nu cumul numeric artificial.
- WQ04/WQ05 29/29 PASS pe Windows la 109ffc9 (run 51038319028), 9 probe istorice ale EXE; pachetul offline 6 build + 12 lifecycle PASS run 51041574767 la 5b165b13. Manifest 4440 fișiere; ZIP runner 49,497,562 bytes SHA256 5482ca9828667a1c6fea3edcc3b38a75af0212ebab5bb97ec537b772e0a468b7. Nu este în custodie pentru descărcare. Nu suma rezultate suprapuse. Readiness Center != sesiune interactivă persistentă; 128 notices != aprobare independentă de licențe. Avertisment API-set păstrat. Nu retragem dovezile valide și nu pretindem că acoperă native Rust sau programe FCR neconectate.
- O1 structural/fixture/rezultate interne C17, H1–H4 și C18 finit: domeniu exact, HOLD_REFERENCE/KQ/EOS/O2/O3 reale, 21C3 și R2 intacte. UHQ laptop Lenovo Legion Windows 11 / RTX 3070 8 GiB / RAM utilizabil ~15.73 GiB fizic NOT_RUN. Nu atribui GPU sau capacitate mare.
- Două ținte: (E) Arena experimentală cu rutele efectiv admise, owner-only dacă drepturile și custodia permit, etichetă limitări; (T) BCE complet realiniat, doar după scope-ul real, dovezi și porți ASTRA aplicabile. E nu așteaptă un algoritm opțional nerelevant, dar necesită propriile porți independente de distribuție. T nu este sinonim cu E. Niciuna nu este Stable. Nu construi din nou doar pentru arhitectura de pe hârtie.

## 4. Batch-uri Instant — contract executabil la reluare

Aceste AR sunt un overlay de remediere, nu fișe suplimentare de acceptare ASTRA. Fiecare lot este limitat la o singură diferență funcțională, o graniță sau un pachet de consumatori direcți. Ordinea de mai jos evită schimbarea repetată a UI, pinurilor și manifestului. Pentru fiecare P/N: dovadă observată, exact SHA, fixture și rezultat, NOT_RUN dacă absent; test negativ nu se declară PASS fără execuție. La fiecare lot citește numai CHECKPOINT tail, cardul AR, fișele ASTRA legate, subgraful proaspăt și fișierele afectate. Fișierele indicate sunt puncte de investigație, nu mandat de schimbare a tuturor. Dacă un lot depășește contextul Instant, separă subpasul la prima graniță stabilă, nu începe următorul lot.

### AR01 — Contract de capabilități și dispatch onest (prima lucrare)
- ASTRA: 21A1/A2/A7, UX1/3, R1. Intrare c925bb0 + acest plan; ADR-001/002/003. Dependențe: niciun runtime nou.
- Citire: app/launch.py, start_center.py, arena_service.py, arena_converter.py, app/pins.json, app/converter-pins.json, C25 arena_installer_entry.py și c25_scope.py. Identifică allowlist, proprietarul rutelor, caller GUI/CLI/service, diferența source/installed și disponibilitatea binarului. Folosește capabilitățile existente, fără framework separat.
- Implementare viitoare: fă selecția/afișarea coerentă cu disponibilitatea și manifestul; refuz explicit native absent/identitate greșită; păstrează reference explicit și GGUF/C17/Hybrid existente. Nu modifica Rust, schema, algoritmi sau build.
- P: selectare reference, rutele actuale și stările admise se propagă; N: native absent, rută nepermisă, runtime neconcordant, profil restaurat nu ocolește gate. Probe doar la frontieră. Output: matrice route → owner → availability → effect, pin changes minim dacă sunt necesare, receipt diferit numai unde s-a schimbat contractul. Revert localizat; dacă nu există defect confirmat, consemnează NO_CHANGE și continuă AR02.

### AR02 — Paritatea BCE/1 și native Rust (sursă, apoi opt-in nativ)
- ASTRA: 21A1/A7, R1; original BCE-011-D / BCE-022-R2. Depinde AR01 contract; build nativ separat autorizat dacă nu există binar exact.
- Citire: research/bce-executable-memory/BCE-011-D/{Cargo.toml,src/main.rs}, dependențe BCE-011-A/B, BCE-022-R2/{adapter_r2.py,session_r2.py,cognition_r2.py}, app/launch.py. Inventariază protocol, request IDs, shutdown, date/revizie, limite; refolosește martorii Rust istorici fără a-i aplica binarului lipsă.
- AR02a: parity contract + fixtures mici de query, import, contradiction, proof, revoke, recovery; golden reference existent. P: rezultate semantice/dovezi echivalente în domeniul comun; N: timeout, terminare, protocol incompatibil, date invalide, fără efecte laterale. AR02b numai dacă executabil cu SHA/provenance și probe disponibile: conectați native opt-in în același dispatch, fără fallback; măsoară lifecycle și izolarea. No Rust port C17. Dacă build necesar dar neautorizat: PARK AR02b; AR03–07 pot continua. Niciun native admis până la probe. Revert selecția nativă, păstrează referința.

### AR03 — Second Brain: identitate, ownership, namespace
- ASTRA 21A1/A7, UX5, H3, 25B. Depinde AR01, nu AR02b. Citire: app/arena_workspace.py, arena_service.py, BCE-022-R2/cognition_r2.py, FCR015/studio.py & adaptive_memory.py, app/arena_converter.py, MB2 brain_session.py și C19 registry.
- Mapează proprietarii și schemele/reviziile reale, expune read-only identitate și provenance prin API existente. Verifică că Arena/R2 și FCR/C3/Brain/C19 nu se suprascriu. Nu combina DB, nu migra date, nu scrie duplicate. Main Brain va referi handle tipat/namespace, nu path brut neverificat.
- P: redeschidere/revizii/restore izolat pe fixture existent; N: cross-namespace write, digest străin, acces după revoke/rollback, coliziune path. Output contract și receipt, lista rutelor de scriere; control de ownership rămâne C25. Revert adaptor/catalog, date originale intacte.

### AR04 — FCR015 în Main Brain printr-un adaptor real
- ASTRA 21A1/A7, UX1/3/5, R1; MB1/FCR012–015. Depinde AR01+03; AR02b nu este necesar pentru calea reference. Citire FCR015/studio.py, carrier_spark.py, adaptive_memory.py, FCR014 pilot, Arena service și verified_sources.
- Alege un singur workflow original: import structurat/query/explain/unknown/conflict sau program Carrier tipat, cu API existent și provenance. AR04a adaptor source-mode, reutilizează pilot și fixture. AR04b declară capabilitatea în Arena numai dacă API/owner/storage valid; nu dublăm UI FCR sau adăugăm acces arbitrar la module. Nu pretinde că R2 și FCR răspund identic în toate domeniile.
- P: capăt-la-capăt către funcția FCR reală; rezultat, indiciile și revizia apar în receipt, persist/reopen; N: contradicție, necunoscut, domeniu neadmis, proveniență invalidă, fără schimbări în store-ul R2. Output trace cu handler efectiv executat. Revert adaptor/rută, păstrează artefactele MB1/FCR.

### AR05 — RSM/Carrier/SPARK/AHCL/CCC: reutilizare demonstrabilă
- ASTRA 24C/D/E, H2/3/4; original FCR015. Depinde AR03+04 pentru rutele Arena. Citește BCE-009/{core.py,adaptive.py,runtime.py}, FCR015/{carrier_spark.py,adaptive_memory.py,studio.py}, FCR pilot. Nu modifica algoritm calitativ fără defect sau beneficiu demonstrat.
- Alege un caz finit existent (Carrier goal, C3 register/consolidate/mask, macro–micro cu contraexemplu), folosește dovada exactă și cache cu same identity; expune capacitatea ca program limitat, numai dacă diferență de utilitate. ID-uri separate pentru RSM, Carrier, SPARK, AHCL, CCC: deployed / callable / executed / HOLD cu motiv. P: witness identic, dedup/contraexemplu/equivalence conform domeniului, invalidare pe revizie; N: falsa potrivire, cache vechi, conflict, consolidare schimbă sens. Dacă nu ajută: păstrează prototipul și marchează EXCLUDED din fluxul respectiv, nu elimină cercetarea.
- Nu numi această probă 24D/24E PASS fără 24C/H2/H3/H4 și condițiile de fișă. Nu introduce aceste module în bucla decoderului fără necesitate. Revert doar integrarea nouă.

### AR06 — GGUF/C17/Hybrid: frontiere, nu rescriere
- ASTRA 21A4–7, 21B6–8, UX2/4/5, H1–H4, R1. Depinde AR01+03, independent de AR02b/04 dacă stocarea respectă contractul. Citire app/arena_converter.py, MB2 studio_product.py, adaptive_decoder.py, llama_decoder.py, brain_container.py, brain_session.py, C19 Registry. Compară cu WQ04/05, fără replay.
- Numai dacă există diferență: unifică raportarea/identitatea runtime, sursă imuabilă, Brain și profile, cancel/resume; C17 execută direct, H1 selectează explicit; H2–H3 refuză contradicții/profil străin și mențin private-by-default; H4 reuse exact doar la condițiile originale. C19 outputs remain observation, truth=None; fără învățare automată. C17 numeric/real EOS nu este calificat prin această integrare.
- P: fixture minuscul deja existent inspect→convert→source-free run și hybrid select/reuse/rollback dacă frontiera schimbată; N: original modificat, profil/digest străin, cache invalidat, lipsă sursă la convert, contradicție, refuz fără write. Păstrează NumPy și CPU; optimizează numai la AR08. Revert diferența de frontieră. Dacă nimic rupt confirmat: NO_CHANGE.

### AR07 — Cognitive Compiler: demonstrație finită și admiterea reală separată
- ASTRA C24A–E, H2–4, F1–6. AR07a depinde AR03/04/05 pentru fluxul cognitiv, AR06 pentru comparație; surse FCR015 studio.py, MB2 progressive_compiler.py C18, cardul C24. Finit: expune doar dacă domeniul integer/ReLU sau gramatica fixture este declarat și util; program + inputs + oracle/digest + limite, fără a-l confunda cu convertorul GGUF.
- P: program autonom pe hold-out permis, explicație și contraproba macro–micro; N: input out-of-domain, reacție la contraexemplu, nesatisfacerea echivalenței => HOLD/refuz, fără fallback mascat. Nu forța C18 în Arena dacă nu oferă caz de utilizare și P/N (păstrează sursa).
- AR07b = C24A→B→C, apoi 24D după H2/H3 și 24E după H4, cu profil real 21C3, sursă competentă, causalitate, oracle independent și cost. PARK până la intrări și autorizare. C24D decide integrarea Carrier/CCC/SPARK, nu o promite înainte. Nu extinde F1–6 fără 22A și toate criteriile lor. Revert numai publicarea programului, sursa neuronală rămâne.

### AR08 — SSD-first / ELRAM și resource governor
- ASTRA 21A5, U1/U2, 23A/B/U3/23C. Depinde AR01/03 și pentru fiecare traseu numai AR02/04/06 aplicabil. Citește FCR015/adaptive_memory.py, RSM încărcare index, MB2 adaptive_decoder.py/brain_container.py, guvernanța existentă. Nu îmbina cache-uri cu modele semantice diferite.
- AR08a: definește/adaptează aceeași admitere conceptuală cu envelope pe operație, RAM RSS/working set, private bytes, VRAM dacă observabil, mapping/page faults, KV/cache, disc/staging și concurență; măsurat vs estimat; fără descărcare model. P: fixture buget permis și refund/resume; N: buget insuficient, concurență/excepții, fail closed și fără abandon date.
- AR08b: U1/U2/23A fizic și profil admis separat; optimizează RSM index paging/mmap, C3, C17 tiles sau alt bottleneck numai dacă 23B identifică pierderea; cost/beneficiu echivalent și posibil rollback. Nicio promisiune GPU, SSD-only, sub-GB ori 4–7B. PARK măsurătorile fizice până la gazdă/autorizare; nu repetă simulări. 23C numai după U3 și criterii.

### AR09 — One-Click: closure și diagnostic (o singură asamblare când eligibil)
- ASTRA R1/25A–E, UX3/5/6. Depinde AR01 și cardurile alese efectiv pentru scope E ori T; AR02b este obligatoriu doar dacă native inclus, FCR doar pe ruta admisă. Verifică C25 scope/assembly, pins, arena_installer_entry.py, lifecycle și installer_cli, build_governance.py; nu genera pachete între AR01–08.
- AR09a: incremental pin/manifest closure conform rutei reale, exclude inaccesibil testat, private Python/NumPy și dacă admis motor Rust PE/digest/protocol, notice/provenance diferențiale. Nu masca warning API-set. Diagnostic afișează runtime/backend/profil, revizie, refuz, resurse și starea exactă, fără manual PASS obligatoriu. Workspace separat, fără instalare globală.
- AR09b: numai când autorizat, build exact o dată și calificare Windows native a căilor schimbate plus closure/install/actual EXE launch/diagnose/uninstall, setup offline fără Python extern, cont standard, păstrarea datelor; persistent interactive session e probă distinctă. P: manifest/provenance/ownership, N: alterare, rută excluded inclusiv GUI/CLI/service/restore, dependență lipsă, uninstall/recover. Teste de performanță neafectate nu se replay. Failure prima divergență, stop, revert source diff, nu rebuild loop.
- E existent: reviewer independent pentru provenance, actual notices, warning, drepturi/distribuție owner-only, custodie; numai dacă admis, autorizare pentru recuperare/build și livrare exact SHA. R2/25A–E T rămân distincte. Fără artefact din evidence ZIP pretins ca installer.

### AR10 — Calificarea și închiderea diferențelor
- ASTRA 21B1–B8, UX6, 21C1–3, R1/R2, 25C–E, UHQ fizic; depinde de traseul calificat; 22A–F/F1–6 și H4/C24E rămân extinderi condiționate.
- Independent O2 freeze/evaluator, O3 autorizare, KQ/EOS/profil real, recenzor R2 distinct, 25C–E și rights/custody; fizic Lenovo Legion și participant UX6. Nu numi planul, rezultatele interne ori recenzia aceluiași agent certificare.
- Output matrice declared→executed→evidence→accepted/excluded, exact SHA și criteriile rămase; P/N din fișele originale, nu criterii proprii. PARK doar cu trigger extern sau diferență nouă; nu bloca E deja admis independent sau extinderi tehnic independente. Stable/merge separat și neautorizat.

## 5. Ordinea optimă, impact și anti-loop

- Critical path de implementare: AR01 → AR03 → AR04 → AR05 → AR07a; ramura AR02a/b după AR01, AR06 după AR01/03, AR08a după frontierele afectate. AR09a după rutele efectiv incluse; AR09b și AR10 condiționate. AR07b, AR08b, AR10 și E rights/custody pot fi parcate cu responsabil și trigger. Nu aștepta Rust build pentru a conecta logic FCR. Nu atinge UI/API de două ori pentru aceeași frontieră; modifică shared contract înainte de consumatori, pins o singură dată pe delta necesară, manifest pe scope final.
- Mapare totală ASTRA: G01/G02 = control permanent; 21A1–7 = AR01/03/06/08; 21B1–5 = AR10, 21B6–8 = AR06/10; UX1–5 = AR01/03/04/06/09, UX6 = AR10; 21C1–3 = AR10; 22A–F/F1–6 = AR07b/10 condiționat; U1/U2/23A–C/U3 = AR08/10; H1–4 = AR06/07/10; 24A–E = AR05/07/10; R1/R2/25A–E = AR09/10. Aceasta e mapare de impact, nu înlocuire a ordinii fixe sau o nouă stare PASS.
- UPI: verifică repo/branch/HEAD, checkpoint unic, delta și Graphify receipt; ultima stare graph 413db457f9e461f066287dcb9652a40ecd03aef5 pentru sursa 5b165b13, 741 files/2 parsed/739 reused. Acest plan este docs-only: fără refresh. La cod schimbat rulează incremental doar mecanismul deja autorizat/eligibil, freshness + AST coverage/consumers; fără workflow recursiv, fără scan complet implicit. Dacă graph stale/missing, marchează și citește edges/cod direct; nu inventa acoperire.
- AEGIS Unified / AI-Psychiatry GUIDED: separă observație, ipoteză, alegere și limită; falsifică ipoteza cu P/N, detectează drift și supraîncredere. Fără verdict independent sau framework runtime rulat. Product First: user path concret > refactor. Dacă lot fără diferență confirmată, NO_CHANGE, apoi următorul eligibil; la defect local, Fix on Discovery pe prima divergență, maximum o remediere materială urmată de proba afectată în același lot, altfel PARK cu cauză și input necesar. Fără replay la SHA/inputs/contract neschimbate.
- La execuție viitoare: Free First, verifică cost/eligibilitate înainte de job; bugetul istoric USD 5 nu înseamnă sold disponibil verificat, iar această planificare nu autorizează job nou. Fără WSL, Hyper-V, modele mari, merge, Stable; fără cost/CI în această sesiune.
- Update CHECKPOINT o singură dată pe batch: AR ID + ASTRA impact, base/out SHA, capabilitate efectivă, diferență, probe ID-P/N și matrice reuse/invalidate/NOT_RUN cu motiv, risc și rollback demonstrat sau NOT_RUN, Graphify status, cost/run actual, PARK trigger/responsabil, next distinct. Dacă documentele și codul nu se potrivesc, codul/proba și contractul fixează starea, nu optimismul.
- Criteriu final de realiniere: fiecare componentă originală are rol/owner/route/probe ori EXCLUDED justificat și verificat pentru produs; nicio substituție ascunsă, nicio autoritate concurentă de scriere, nicio promisiune de model/runtime fără calificare. Includerea sau excluderea din T folosește criteriile ASTRA și decizia de scope R1/R2, nu un scor procentual nou.

## 6. Reluare

**NEXT AR01 — Capability Contract & Truthful Runtime Dispatch**, numai după solicitarea de execuție. La reluare verifică HEAD și CHECKPOINT; folosește prioritar Instant. Restul AR sunt planificate NOT_RUN. Fluxul experimental E de review drepturi/custodie rămâne independent și nu trebuie repetat din motive de realiniere. Acest document păstrează originalul și propune autoritățile țintă (Rust simbolic opt-in calificat, Main/Second Brain logice, namespaces fără migrare, C17 neural CPU explicit); acestea nu constituie rezultate tehnice observate sau autorizare de distribuție.


## 7. Execution handoff — 2026-12-23 (status overlay, original plan preserved)

AR01–AR09a implementation records and scope remain in Mission Control/CHECKPOINT. AR09b owner-authorized experimental delivery PASS; exact Windows candidate publicly downloadable, 18/18 package stages, 34/34 installed diagnostic, 12/12 owner experimental admission. [Final receipt](AR09B-FINAL-RECEIPT.json) and [qualification](AR09B-WINDOWS-QUALIFICATION.md). Rust R2.1 unchanged; C17/Hybrid remain distinct; no real-model qualification. NEXT AR10 physical/independent completion parked until actual target-machine evidence and distinct authorization. Original 60 ASTRA, HOLD_REFERENCE/O2/O3/R2 obligations, independent judgment and Stable gates unchanged. Historical plan above is not a new execution order.

## 2026-12-23 | Physical recovery — owner report / PLAN READY

User physical feedback for experimental release: blank CMD on Install and Launch, later Center/browser accessible, confusing technical controls/manual SHA/profile; UX acceptance FAIL. Owner reports Gemma4 E2B Q4_0 (label, not full tensor type proof), 2,841,481,184 bytes, 541 tensors, FULL_SHA256, inspection 15.889s, INSPECTED but UNSUPPORTED_FEATURE and RIGHTS_UNAVAILABLE, plan_id null, no Brain, no conversion/generation; process observations unavailable. [Redacted physical receipt](AR09B-PHYSICAL-RECEIPT.json). Scoped hosted 34/34/18/18/6/6/12/12 unchanged, not physical or real-model qualification. [AR09c/d physical recovery plan and exact compatibility matrix](AR09C-D-PHYSICAL-RECOVERY.md): C13 structural only; C21 planner/C14/ModelPlan/C15 decoder dense single-shard Llama only, F32/F16/Q4_0/Q8_0 subset; CPU fp32 and strict geometry/tokenizer limits; same gate through C17 and Hybrid, Rust symbolic separate. Rights exact SHA catalog of two identities, no self-hash authority. UI projection drops diagnostic reasons; inspect not instrumented by existing measured helper. Source verified against released manifest. NEXT AR09c.1 visual install/launch/repair entry, then c.2 unified Dashboard/Converter/Models/Chat and c.3 measured diagnostics; d.1 versioned family contract, d.2 first small real-model permitted path, d.3 Gemma4 adapter, d.4 targeted package after qualified first path; AR10 physical/independent; AR11 API/CLI/MCP/Hermes later. No source changes, CI, costs, replay, Rust compile, merge/Stable. Graphify source freshness retained (graph commit 0a34147a0fe20e210416426359439f90a430f759; documentation only, no reindex). Original 60 ASTRA, HOLD_REFERENCE/O2/O3/R2 retained. UPI/AEGIS/AI-Psychiatry GUIDED, no independent certification.
