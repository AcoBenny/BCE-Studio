# Registru, contradicții și recuperare

[Mission Control](README.md) · [Contracte și abrevieri](CONTRACTS.md) · [Misiune](../MISSION.md) · [Dovezi](../CHECKPOINT.md)

**Obiectiv** — Nicio observație nesigură nu devine răspuns confirmat. Motorul neuronal direct rămâne disponibil independent.

**19.12.2026 · H1 are dovezi interne delimitate. H2–H4 sunt necesare pentru admiterea rutei hibride. Prima variantă neuronală permite excluderea verificată a C19.** Vezi [starea de reluare](../CHECKPOINT.md#reluare-2026-12-19). Pentru deciziile ulterioare citește ultima intrare din [CHECKPOINT](../CHECKPOINT.md). Fișele păstrează criteriile P/N. Însemnările datate se aplică numai la revizia și domeniul lor.

[H1](HYBRID.md#h1) · [H2](HYBRID.md#h2) · [H3](HYBRID.md#h3) · [H4](HYBRID.md#h4)

## Reguli înainte de integrare

Păstrează ruta neuronală directă ca opțiune independentă. H4 decide eligibilitatea tehnică înaintea ambalării. 25C–25D pot apoi verifica o rută izolată pe candidatul autorizat, fără a o oferi implicit utilizatorului. Dacă aceasta ar cere schimbarea binarului după test, păstrează ruta exclusă din versiunea curentă și tratează schimbarea ca versiune nouă. O potrivire exactă reproduce o observație. Adevărul semantic cere altă probă. Fără H1–H4 aplicabile și probă separată în executabilul distribuit, reutilizarea C19 rămâne inactivă în acel executabil.

**Identitate.** Include profilul, revizia activată explicit, Brain, runtime, versiunea contractului, familia, tokenizerul, forma canonică completă a cererii, limitele și toate opțiunile care pot schimba rezultatul. Verifică separat generația activării la deschidere și la confirmare. Exclude cererile nedeterministe de la reutilizare exactă în lipsa unei echivalențe dovedite. Fără consimțământ pentru persistență, evită scrierea textului și a indiciilor reversibile.

| Stare și eveniment | Stare următoare | Efect admis |
|---|---|---|
| Fără selecție sau model diferit la Run | Neschimbată | Propune selecție explicită. Nu activa automat. |
| Selecție B validată, apoi revenire A | A activă, generație nouă | Run B nu reactivează B. Un răspuns întârziat din generația veche nu se publică. |
| Fără observații, succes complet X | PENDING(X) | Ipoteză neuronală directă. Nicio reutilizare. |
| PENDING(X), încă un succes X din execuție directă distinctă | VERIFIED(X) | Permite doar potrivirea exactă eligibilă începând cu cererea următoare. Două citiri din cache nu sunt probe. |
| PENDING sau VERIFIED, rezultat Y diferit ori refuz determinist contradictoriu | CONFLICT | Conservă ambele probe, retrage previzualizarea, blochează reutilizarea. |
| Refuz determinist inițial | Observație de refuz separată | Păstrează istoricul. Un succes incompatibil ulterior intră în carantină. |
| Anulare, presiune temporară, excepție ori tranzacție eșuată | Neschimbată | Nicio confirmare suplimentară. Nu converti o eroare tehnică în contradicție semantică. |
| CONFLICT, apoi X sau rollback | CONFLICT pe revizia afectată | Rezolvare explicită cu dovadă nouă și versiune nouă. Nu șterge istoricul. |
| Invalidare ori schimbare incompatibilă de runtime | Neeligibilă | Invalidează dependenții, protejează jurnalul și cere reevaluare. |

Verifică întâi tranzițiile cu evenimente controlate. Apoi combină tranzacția, mesajul terminal unic și comportamentul UX4. Compară cu o execuție directă pe cereri identice, verificând și ruta raportată. La pierderea încrederii în baza locală, pune copia deoparte și rulează direct doar printr-o rută permisă și clar afișată. Nu folosi același registru neverificat ca sursă de recuperare.

## H1

[Implementare și limite H1](../../../research/mb2-neural/c24/H1-U2.md). Refolosește remedierea de registru. [Integrarea comenzii în fereastra principală](STUDIO.md#ux3) se verifică prin UX3, fără a deschide dezvoltarea H2/H3.

**Separă selectarea modelului, rularea și revenirea la versiunea anterioară**

**Depinde de** [21B8](C21-B.md#21b8). [Riscuri A08](AUDIT-001.md).

**Probe** — nume propus dacă lipsește modulul existent `N/c24/test_registry.py`

**Locuri de verificat** — E/hybrid_engine.py Registry.activate, head, rollback, invalidate · E/studio_product.py run · E/studio.py freg

**Intrare** — Două revizii A și B valide în același profil, o revizie invalidată și un Brain doar structural.

1. Verifică schema executabilă înainte de schimbarea reviziei active. Distinge profil gol, model selectat diferit, revizie invalidă și schimbare de runtime.
2. Activează numai printr-o acțiune explicită, inclusiv la prima asociere. Run folosește revizia selectată și nu schimbă pointerul. Leagă operația de o generație care crește la fiecare schimbare.
3. Păstrează istoricul, contradicțiile și invalidările la revenire. Dacă schema se extinde, migrează o copie, verifică și păstrează originalul până la rezultat confirmat.

**Caz concret** — Activează A, activează B, revino la A, apoi încearcă Run B și o confirmare întârziată din B. Generația A rămâne activă.

- **H1-P · Acceptare.** După B→rollback A, o cerere pentru B cere selectare explicită, iar A rămâne activ. Revenirea voluntară la o revizie validă funcționează.
- **H1-N · Control negativ.** Model incompatibil, revizie invalidată sau schimbare A→B→A în cursul unei operații nu validează rezultatul vechi.

**Dovadă de predat** — Jurnal cu acțiune, generație, revizie anterioară și următoare, fără prompt.

**La eșec** — Păstrează registrul anterior în citire și oferă separat ruta neuronală. Nicio reactivare implicită.

**Fișe care folosesc direct rezultatul** — [H2](HYBRID.md#h2) · [H3](HYBRID.md#h3) · [Înapoi la tablou](README.md)

## H2

**Rezolvă contradicțiile înainte de publicarea rezultatului**

**Depinde de** [H1](HYBRID.md#h1). [Riscuri A08](AUDIT-001.md).

**Probe** — nume propus dacă lipsește modulul existent `N/c24/test_registry.py`

**Locuri de verificat** — E/hybrid_engine.py Registry.text, entry, direct_text · E/neural_generation.py on_token · E/studio.py poll

**Intrare** — Tabelul stărilor de pe această pagină. Testează întâi cu rezultate injectate, fără model.

1. Separă refuzul determinist al modelului de anulare, lipsă temporară de resurse și eroare tehnică. Compară aceeași cerere canonică pe aceeași generație.
2. Actualizează PENDING, VERIFIED și CONFLICT într-o singură tranzacție cu reverificarea generației. O schimbare de rezultat sau refuz determinist contradictoriu pune observația în carantină.
3. În ruta hibridă reține textul până la confirmare ori afișează explicit provizoriu. Nu permite copierea, memorarea sau exportul ca răspuns acceptat înaintea confirmării. La conflict retrage previzualizarea.

**Caz concret** — Aplică X, anulare, X pe o cheie și X, refuz determinist, X pe alta. Compară starea, jurnalul și textul vizibil după fiecare eveniment.

- **H2-P · Acceptare.** Succes X, succes X, cerere identică produce reutilizare exactă. Anularea nu creează conflict sau a doua observație.
- **H2-N · Control negativ.** X, refuz determinist, X nu devine VERIFIED. X, Y, rollback păstrează conflictul. Schimbarea generației înainte de commit elimină publicarea.

**Dovadă de predat** — Tranziții verificate și eveniment terminal unic pentru fiecare cerere, cu adevărul semantic necunoscut.

**La eșec** — Dezactivează reutilizarea și afișarea provizorie până la remediere. Nu șterge probe contradictorii.

**Fișe care folosesc direct rezultatul** — [H4](HYBRID.md#h4) · [24D](C24.md#24d) · [Înapoi la tablou](README.md)

## H3

**Leagă baza de profil, controlează spațiul și restaurarea**

**Depinde de** [H1](HYBRID.md#h1) · [21A7](C21-A.md#21a7). [Riscuri A08, A09](AUDIT-001.md).

**Probe** — nume propus dacă lipsește modulul existent `N/c24/test_registry.py`

**Locuri de verificat** — E/studio_product.py registry_check, Profile.export, restore, registry · E/hybrid_engine.py runtime, log · E/profile_backup.py ca reper

**Intrare** — Registru local de test, versiune veche, copie proprie, profil secundar, bugete pentru arhive și jurnal.

1. Validează schema, legăturile dintre revizii, stări, numărători, chei și amprentele atât la restaurare cât și la deschidere. Distinge integritatea de proveniența autentificată. Tratează copia neverificată ca neeligibilă pentru reutilizare.
2. Rezervă spațiu pentru invalidare și recuperare chiar la saturare. Asigură refuzul scrierilor noi fără pierdere de istoric. Delimitează opțiunea privată de salvare a prompturilor și opțiunea fără persistență.
3. Copiază într-o zonă separată cu limite de dimensiune și listă de fișiere admise. Restaurează numai într-un profil nou, validează înainte de activare și tratează schimbarea de gazdă ca motiv de reverificare.

**Caz concret** — Restaurează într-un profil gol o copie validă, apoi o copie cu revizie lipsă și digest intern recalculat. Verifică identitatea externă și absența efectelor asupra profilului original.

- **H3-P · Acceptare.** Backupul autorizat se reface fără să modifice profilul existent. Raportul public nu conține prompturi. La limită utilizatorul poate încă invalida și exporta.
- **H3-N · Control negativ.** Arhivă duplicată, cale externă, digest necredibil, schemă străină, profil greșit ori întrerupere în timpul restaurării lasă profilul curent neschimbat.

**Dovadă de predat** — Matrice de restaurare, variantă fără istoric și dovadă de separare a profilurilor, artefactelor Brain și grafului vechi.

**La eșec** — Revino la ultima copie verificată. Păstrează doar diagnostic local dacă încrederea sau bugetul sunt insuficiente.

**Fișe care folosesc direct rezultatul** — [H4](HYBRID.md#h4) · [24D](C24.md#24d) · [Înapoi la tablou](README.md)

## H4

**Decide când merită reutilizarea exactă**

**Depinde de** [H2](HYBRID.md#h2) · [H3](HYBRID.md#h3) · [23A](C23-UHQ.md#23a). Pentru pachet C19, calificare suplimentară la 25C–25D. [Riscuri A12](AUDIT-001.md).

**Probe** — înregistrare H4-P/N, domeniu benchmark

**Locuri de verificat** — E/hybrid_engine.py text, finite · E/studio_product.py run · N/c24/registry/ propus

**Intrare** — Loturi distincte cu cereri noi, repetări reale, intrări apropiate, conflicte și restart. C17 direct și indexul exact sunt comparatori.

1. Măsoară deschiderea, integritatea, indexul, jurnalul, ratările și execuțiile evitate pe același lot. Separă C18 finit de text și costul la rece de cel la cald.
2. Compară rezultatul complet cu ruta neuronală directă. Separă potrivirea exactă de o funcție capabilă de generalizare. Selectează politica înainte de răspuns, conform scopului declarat.
3. Activează numai pe profilurile unde avantajul total e demonstrat. În distribuția Windows păstrează C19 inactiv până există probă frozen distinctă și identitate de runtime compatibilă.

**Caz concret** — Folosește loturi cu zero repetări, repetări exacte și cereri ce diferă printr-un singur parametru. Compară separat numărul de execuții și durata întregii operații.

- **H4-P · Acceptare.** Toate hiturile valide corespund cererii și reviziei exacte. Un lot cu puține repetări poate rămâne pe execuția directă.
- **H4-N · Control negativ.** Buget, prompt, context, digest, reguli de stop, tokenizer sau backend diferite nu reutilizează nejustificat. Nicio observație repetată nu devine adevăr semantic.

**Dovadă de predat** — Decizie per profil cu prag de rentabilitate și cost complet, inclusiv rezultate negative.

**La eșec** — Lasă C17 direct drept opțiune explicită și menține izolarea registrului.

**Fișe care folosesc direct rezultatul** — [24E](C24.md#24e) · [Înapoi la tablou](README.md)


**19.12.2026 · H1 next technical scope after internal B8 evidence.** Source inspection of studio_product.run shows implicit C19 activate on missing head; Registry.same checks revision id without monotonic generation (A→B→A risk). Original H1 explicitly forbids these behaviors. Establish focused P/N before implementing common explicit activation/generation, preserve existing registry and compatibility, no frozen C19 admission. [B8 technical evidence](../../../research/mb2-neural/c21/internal-f32/numerical-execution/b8-result.json). Not an H1 PASS or independent qualification.


## 2026-12-19 | H1/U2 PRODUCT DEVELOPMENT — INTERNAL SCOPED PASS / CERTIFICATION UNCHANGED

> Istoric de execuție. Propunerea H2/H3 din acest lot privește ruta hibridă. [Ordinea de lucru](README.md#ordinea-recomandată) păstrează prioritatea Studio și proba de excludere în R1.
Parent `721d0d9d0dfcb1bb3912c48b788c285f9c1172d9`. [H1/U2 evidence](../../../research/mb2-neural/c24/H1-U2.md). H1 internal source/fixture PASS scoped: 4 confirmed red defects, 12/12 focused checks (including exact private Stories260K Brain and public fixture A→B→A with injected completion), 7/7 affected C19 regressions. Explicit executable selection, existing event journal generation, stale completion and finite quarantine blocked, rollback and export/restore preserve schema/history, prior runtime stamp remains ineligible. C19 source experimental and excluded from frozen distribution; native UI/package not run. U2 prior 1/8 MiB same-host matrix preserved; new real C17 profile reopen, actual token cancellation and new 3-token request TOKEN_LIMIT, estimated arrays 212704 B and KV 5120 B, source and Brain SHA unchanged, no physical portability claim. Numerical exploration closed absent new evidence, strict KQ 2e-5 and 27/400 fail remain. No CI, $0 incremental, no reconversion, no Stable. HOLD_REFERENCE/O2/O3 independent/R2 preserved, Guardian ARCHIVED_OPTIONAL; formal 14/60, 14/33 unchanged. Next H2/H3 technical work per original prerequisites; U2 second physical host and eligible package still outstanding.
