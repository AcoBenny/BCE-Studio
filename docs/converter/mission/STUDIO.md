# Studio pentru începători

[Mission Control](README.md) · [Contracte și abrevieri](CONTRACTS.md) · [Misiune](../MISSION.md) · [Dovezi](../CHECKPOINT.md)

**Obiectiv** — Un utilizator alege un model, vede dacă încape și obține un Brain separat pe care îl poate deschide din nou.

**19.12.2026 · UX1–UX2 au probe locale. UX3 se redeschide pentru integrarea noii comenzi H1. UX4–UX5 au probe interne și UX6 are dovezi pentru widgeturi, cu verificări de utilizare rămase.** Vezi [starea de reluare](../CHECKPOINT.md#reluare-2026-12-19). Pentru deciziile ulterioare citește ultima intrare din [CHECKPOINT](../CHECKPOINT.md). Fișele păstrează criteriile P/N. Însemnările datate se aplică numai la revizia și domeniul lor.

[UX1](STUDIO.md#ux1) · [UX2](STUDIO.md#ux2) · [UX3](STUDIO.md#ux3) · [UX4](STUDIO.md#ux4) · [UX5](STUDIO.md#ux5) · [UX6](STUDIO.md#ux6)

[Următorul lot de integrare](README.md#următorul-lot) · [Trasee și ajutor existente](../../../research/mb2-neural/c21/STUDIO-UX.md) · [Rezultate Windows pe date sintetice](../../../research/mb2-neural/c21/PRODUCT-EXECUTION.md)

## Experiența propusă

Păstrează aplicația Tk și serviciile existente pentru primul produs. Un singur ecran central își schimbă conținutul după [starea serviciului](CONTRACTS.md). Navigarea păstrează **Acasă**, **Modelele mele** și **Setări**. Secțiunea **Avansat** grupează diagnosticele, datele tehnice, arhivarea și instrumentele vechi. C9/C10 rămân accesibile cu denumirea sarcinii lor. Nicio opțiune experimentală indisponibilă nu devine implicită.

| Moment | Ce vede utilizatorul | Acțiunea principală | Dacă întâmpină o problemă |
|---|---|---|---|
| Prima pornire | „Transformă un model de pe calculator într-un fișier BCE. Originalul rămâne la locul lui.” | **Alege modelul** | Alternativă vizibilă **Am deja un Brain**. Pentru o întrerupere existentă alege din nou originalul; după verificarea sursei și drepturilor apar **Recuperează checkpoint** și **Recuperează Brain publicat**. Descoperirea de către participant rămâne probă UX6. |
| Alegere | Nume, format citit, progresul verificării și mesajul „Verific dacă îl poți folosi pe acest calculator.” | Verificare automată după selecție | **Alege alt fișier**. Director doar pentru colecții acceptate. |
| Rezultat | „Poți genera text” sau „Pot citi fișierul, dar lipsește suportul pentru …”. Destinație, disc necesar și liber, memorie estimată, profil Automat. | **Convertește** doar dacă este permis | **Schimbă destinația**, **Vezi ce lipsește** sau **Alege alt model**. Nicio descărcare automată. |
| Conversie | Faza curentă, progres în unități reale, locul salvării. „Poți continua mai târziu după salvarea progresului.” | **Pauză** când există checkpoint | **Oprește** explică efectul asupra lucrării parțiale. Nu confunda o cerere de oprire cu oprirea confirmată. |
| Pauză confirmată | „Progres salvat. Păstrează fișierul original până la terminare.” | **Reia** | Dacă lipsesc date, **Găsește originalul** și verifică identitatea înainte de reluare. |
| Verificare finală | Validare automată a fișierului și rezultat separat pentru posibilitatea de a rula | **Deschide Brain** după succes | La eșec arată conservarea originalului și acțiunea sigură. Nicio recomandare de ignorare a verificării. |
| Utilizare | Modelul activ, tipul sarcinii, câmp simplu de intrare și rezultat lizibil | **Generează** ori acțiunea sarcinii, apoi **Oprește** | Textul incomplet se marchează ca atare. Pentru memorie insuficientă oferă profil eligibil și costul modificării. |
| Revenire | Bibliotecă locală cu nume, dimensiune, ultima stare, căutare și acțiuni secundare | **Deschide** | Pentru fișier mutat oferă **Localizează**. Pentru fișier schimbat explică diferența și blochează utilizarea vechii aprobări. |

**Ierarhie.** Titlu cu verb, o propoziție despre efect, un buton principal, cel mult două acțiuni secundare vizibile. Ascunde detaliile suplimentare într-un panou extensibil. Păstrează butonul Înapoi și starea selecției când este sigur. Arată traseul „Alege → Verifică → Convertește → Folosește”. Validarea și încărcarea rămân accesibile individual pentru un Brain existent. Fără obligativitatea citirii JSON-ului sau copierii unui SHA pentru un Brain propriu cu identitate verificată.

## Ajutorul pentru fiecare comandă

Propunere inițială reglabilă după observarea utilizatorilor. La **800 ms** de staționare arată un text scurt lângă control. La o trecere de 300 ms nu apare nimic. Anulează temporizatorul la mutare, schimbare de ecran sau închidere. Permite deplasarea pe explicație și citirea ei fără închidere prematură. Nu acoperi comanda, progresul ori eroarea. **?** cu nume accesibil „Ajutor pentru …”, focalizare, F1, clic sau atingere deschid același conținut persistent. Esc închide și întoarce focalizarea. Nu porni acțiunea asociată. Pentru comenzi indisponibile păstrează motivul vizibil și ajutorul accesibil separat.

| Control | Text scurt propus | În panoul detaliat |
|---|---|---|
| Alege modelul / Inspect | „Citesc detaliile modelului fără să îl modific.” | Ce fișiere sunt acceptate, alegerea folderului și durata verificării. |
| Verifică / Prepare | „Verific dacă modelul poate fi folosit și dacă ai spațiu.” | Ce înseamnă citibil, compatibil, calificat și indisponibil. |
| Profil / Automat | „Aleg o variantă potrivită memoriei disponibile.” | RAM, disc, context, viteză și costul profilului cu RAM redus. |
| Destinație | „Aici salvez un fișier nou.” | Spațiul temporar, numele liber și cum schimbi discul. |
| Convertește | „Creez un Brain separat. Păstrez originalul.” | Diferența dintre conversie, arhivare și comprimare. |
| Pauză / Reia | „Salvez progresul, apoi poți continua.” | Momentul sigur, necesitatea originalului și recuperarea după închidere. |
| Oprește | „Opresc operația curentă.” | Efectul specific asupra conversiei, rezultatului incomplet și datelor existente. |
| Validează | „Verific dacă fișierul este întreg.” | Integritate, origine și compatibilitate sunt afișate distinct. |
| Deschide / Localizează | „Deschid un Brain deja creat sau mutat.” | Cum se verifică identitatea separată pentru un fișier primit. |
| Generează / Clasifică | „Folosesc modelul ales pe acest calculator.” | Tip de intrare, limite, confidențialitate și posibilitatea unui răspuns incorect. |
| Elimină din listă | „Ascund intrarea. Fișierul rămâne pe disc.” | Cum se readaugă. Ștergerea fizică rămâne în afara acțiunii. |
| Raport / Backup | „Raportul explică rezultatul. Copia poate conține date private.” | Previzualizare, ce se exportă și cum restaurezi în profil separat. |
| Istoric / Revenire | „Revin la o versiune disponibilă.” | Ce se păstrează, versiunea activă și efectul asupra reutilizării în modul eligibil. |
| Avansat / Arhivează | „Păstrez datele într-un container.” | Explică lipsa execuției garantate. Nu prezenta arhiva drept Brain utilizabil. |

Pentru orice control nou adaugă în aceeași fișă identificatorul, numele accesibil, efectul, riscul, pasul următor și mesajul de indisponibilitate. Verifică existența intrării pentru fiecare comandă, inclusiv în Setări. Reutilizează textul aceleiași acțiuni în toate ecranele.

## Probe UX6 și 25D

- **Prima utilizare.** Un începător pornește din Acasă, alege un model acceptat, schimbă destinația, convertește și obține un rezultat. Se verifică dacă poate indica unde au rămas originalul și Brain-ul.
- **Recuperare.** Întrerupe după o confirmare salvată, închide, redeschide, prezintă întâi un original greșit apoi pe cel corect. Finalizează și deschide din bibliotecă în absența accesului la original.
- **Refuz util.** Încearcă un tip neacceptat, apoi spațiu insuficient simulat și o copie alterată. Utilizatorul trebuie să poată explica problema, să găsească ajutorul și să aleagă o acțiune sigură.

Măsoară separat finalizarea fără intervenție, pașii greșiți, ezitările, solicitările de ajutor și erorile cu risc de pierdere. Orice suprascriere, succes fals sau acțiune ireversibilă neclară blochează livrarea. Cere finalizare fără asistență pentru scenariile promise și documentează câți participanți au existat. Nu extrapola dintr-un singur participant.

Păstrează accentele safir, cu fundal închis Pure Black și opțiune luminoasă. Verifică textul normal la contrast propus ≥4,5:1, focusul și elementele esențiale ≥3:1. Verifică tastatura completă, ordine Tab/Shift+Tab, Enter, Esc, etichete și simboluri independente de culoare. Probe propuse la 1024×768, 1366×768 și 1920×1080, scalări 100%, 125%, 150% și 200% unde sunt disponibile. La spațiu mic cere rearanjare, text împărțit pe rânduri și acțiuni accesibile prin derulare. Înregistrează configurațiile reale distinct de simulări. Verifică separat afișarea reală, accesibilitatea cu tehnologie asistivă disponibilă și utilizarea fizică a pachetului.

## UX1

**17.12.2026 · PASS sursă/sintetic.** Calificarea interacțiunii native, a rezoluțiilor/DPI și a tehnologiei asistive rămâne NOT_RUN. Vezi STUDIO-UX.md. 

**Stabilește o singură navigare și o stare de ecran**

**Depinde de** [21A1](C21-A.md#21a1).

**Probe** — nume propus dacă lipsește modulul existent `N/c21/test_studio.py`

**Locuri de verificat** — E/studio.py main, operate · E/studio_view_state.py propus

**Intrare** — Stările și tranzițiile din CONTRACTS. Folosește date simulate etichetate pentru proiectarea ecranelor.

1. Construiește întâi modelul de ecran independent de Tk, cu pas curent, acțiune principală, mesaj, informații avansate și id-ul operației.
2. Grupează intrările în Acasă, Modelele mele și Setări. Mută fluxurile specializate în Avansat, cu acces la vechile funcții. Păstrează serviciile existente și identificatorii rutelor.
3. Fă din starea serviciului singura sursă de activare a butoanelor. Schimbarea fișierului nu păstrează aprobarea anterioară.

**Caz concret** — Treci prin SELECTED, READY, schimbarea fișierului și un eveniment READY întârziat. Butonul de conversie rămâne inactiv pentru noul fișier.

- **UX1-P · Acceptare.** Un începător poate indica acțiunea următoare în fiecare stare. Pentru model inexistent poate alege o sursă, iar pentru un Brain deja verificat poate deschide biblioteca.
- **UX1-N · Control negativ.** Nu există două acțiuni principale concurente, intrare în Run prin selecția unui simplu fișier sau etichetă de succes înainte de verificare.

**Dovadă de predat** — Tabel stare→acțiune și inventarul funcțiilor vechi cu destinațiile noi.

**La eșec** — Păstrează navigarea veche accesibilă dacă o funcție încă nu are corespondent.

**Fișe care folosesc direct rezultatul** — [UX2](STUDIO.md#ux2) · [UX3](STUDIO.md#ux3) · [Înapoi la tablou](README.md)

## UX2

**17.12.2026 · PASS sursă/sintetic.** Calificarea interacțiunii native, a rezoluțiilor/DPI și a tehnologiei asistive rămâne NOT_RUN. Vezi STUDIO-UX.md. La data acestei probe admiterea 21A3 era deschisă. Admiterea structurală ulterioară păstrează controlul drepturilor locale în serviciu.

**Concentrează alegerea, inspecția și confirmarea într-un singur flux**

**Depinde de** [UX1](STUDIO.md#ux1) · [21A6](C21-A.md#21a6) · [21A7](C21-A.md#21a7). [Riscuri A04](AUDIT-001.md).

**Probe** — nume propus dacă lipsește modulul existent `N/c21/test_studio.py`

**Locuri de verificat** — E/studio.py flow_tab, inspected, fprepare · E/studio_view_state.py · E/studio_product.py Profile

**Intrare** — Stările UX1 și rezultatul verificării 21A6.

1. Oferă profil local implicit la prima utilizare, creat numai la acțiunea utilizatorului. Permite fișier sau director pentru formatele eligibile, fără scanarea întregului calculator.
2. Afișează numele, operațiile disponibile, compatibilitatea, spațiul suplimentar, memoria estimată, destinația nouă și păstrarea originalului. Calculul SHA este automat, verificabil în Detalii.
3. Propune un nume liber, cere confirmarea destinației și revalidează înainte de scriere. Dacă lipsește ceva, afișează rezolvarea specifică. Arhivarea structurală este separată în Avansat.

**Caz concret** — Încearcă fișier, director neeligibil, destinație ocupată și profil cu resurse insuficiente. Pentru fiecare verifică acțiunea vizibilă și absența unui dialog tehnic obligatoriu.

- **UX2-P · Acceptare.** Fluxul obișnuit nu cere copiere de hash, editare JSON, creare manuală de profil sau alegerea C17/C19.
- **UX2-N · Control negativ.** Refuzul licenței neclare, discul insuficient și schimbarea sursei păstrează selecția vizibilă și blochează doar operația incompatibilă.

**Dovadă de predat** — Exemplele de ecran ajung în aceleași stări la clic, Enter și alegerea din bibliotecă.

**La eșec** — Dacă automatizarea profilului nu este sigură, oferă dialogul de creare explicit. Nu rescrie setările existente.

**Fișe care folosesc direct rezultatul** — [UX4](STUDIO.md#ux4) · [Înapoi la tablou](README.md)

## UX3

**Redeschidere punctuală la revizia 858bb03.** Urmărește eticheta nouă din Avansat până la cheia de ajutor. Verifică martorul static existent, pornirea întregii ferestre și accesul la explicație fără declanșarea comenzii. Menține refuzul cheilor necunoscute. Proba de cititor de ecran rămâne distinctă.

**17.12.2026 · PASS sursă/sintetic.** Calificarea interacțiunii native, a rezoluțiilor/DPI și a tehnologiei asistive rămâne NOT_RUN. Vezi STUDIO-UX.md. 

**Adaugă ajutor scurt, explicabil și accesibil**

**Depinde de** [UX1](STUDIO.md#ux1).

**Probe** — nume propus dacă lipsește modulul existent `N/c21/test_help.py`

**Locuri de verificat** — E/studio.py controale și dialoguri · E/studio_help.py propus

**Intrare** — Catalogul funcțiilor din această pagină. Un identificator de ajutor per funcție.

1. Leagă aceeași descriere de hover întârziat, focalizare, F1 și butonul vizibil cu semnul întrebării. Anulează timerul vechi când se schimbă controlul.
2. Deschide detaliul persistent la clic ori tastatură. Poziționează-l în zona vizibilă, păstrează ordinea focusului și închide la Esc. Oferă oprirea hoverului din Setări.
3. Folosește propoziții scurte în română, cu efectul, riscul și pasul următor. Mesajele critice sunt vizibile permanent și nu depind de ajutor.

**Caz concret** — Testează 300 ms, peste 800 ms, deplasarea pe alt control, F1, Esc și oprirea hoverului. La închiderea ferestrei nu trebuie să rămână o explicație programată.

- **UX3-P · Acceptare.** Fiecare acțiune vizibilă inclusiv cea dezactivată are explicație accesibilă. Butonul funcționează fără mouse, iar cititorul de ecran are nume și descriere verificabile.
- **UX3-N · Control negativ.** Trecerea rapidă peste multe butoane, redimensionarea sau închiderea paginii nu lasă fereastră rătăcită, timer activ ori focus pierdut.

**Dovadă de predat** — Matrice control→text→shortcut și probe pentru hover, tastatură și fereastră îngustă.

**La eșec** — Dezactivează doar hoverul problematic. Păstrează butonul și ajutorul accesibil local.

**Fișe care folosesc direct rezultatul** — [UX5](STUDIO.md#ux5) · [Înapoi la tablou](README.md)

## UX4

**18.12.2026 · INTERNAL_RESTART_WINDOWS_NATIVE_PASS.** Explicit checkpoint picker after fresh source inspection/rights confirmation and published Brain reconciliation; resume-only ticket/journal/prefix. Three new local tests PASS, four new Windows Native methods PASS run50389896452. No actual user/OS picker interaction certified. [Evidence](../../../research/mb2-neural/c21/PRODUCT-EXECUTION.md). Original acceptance unchanged.

**18.12.2026 · INTERNAL_SOURCE_SYNTHETIC.** Shared worker, typed ticket progress/token ordering and explicit pause request/confirmation; same-session resume exercised through service. Restart checkpoint picker and native/physical UX evidence remain open. [Evidence](../../../research/mb2-neural/c21/PRODUCT-EXECUTION.md).

**Leagă progresul, pauza, anularea și recuperarea**

**Depinde de** [UX2](STUDIO.md#ux2) · [21B8](C21-B.md#21b8). [Riscuri A08](AUDIT-001.md).

**Probe** — nume propus dacă lipsește modulul existent `N/c21/test_studio.py`

**Locuri de verificat** — E/studio.py submit, poll, close, frun · E/studio_view_state.py

**Intrare** — Evenimentele serviciului și id-ul unic al operației. GUI actual are deja coadă și worker.

1. Rulează munca lungă în worker. Actualizează Tk numai din firul UI. Acceptă evenimente doar pentru operația și profilul active și limitează frecvența actualizărilor de progres.
2. Arată faza și octeții reali. Folosește indicator nedeterminat dacă totalul lipsește. Deosebește cererea de pauză, confirmarea jurnalului, anularea generării și refuzul.
3. Închide în siguranță după confirmarea opririi. La redeschidere oferă Reluare sau Recuperare numai după verificarea stării. Orice ieșire parțială rămâne marcată provizoriu.

**Caz concret** — Livrează evenimente de progres în ordine inversă și un eveniment de succes după anulare. Confirmă că ecranul rămâne în ultima stare validă.

- **UX4-P · Acceptare.** Întreruperea în copiere lasă o reluare utilizabilă. Un clic repetat nu creează al doilea worker. Interfața răspunde în timpul verificărilor lungi.
- **UX4-N · Control negativ.** Un eveniment vechi după schimbarea profilului nu actualizează interfața. Eroarea nu apare drept Finalizat. Închiderea nu pierde checkpointul.

**Dovadă de predat** — Secvențe de evenimente și verificarea operării cu tastatura inclusiv în timpul conversiei.

**La eșec** — Blochează pornirile noi până la stare terminală. Dacă un worker nu răspunde, nu forța publicarea.

**Fișe care folosesc direct rezultatul** — [UX5](STUDIO.md#ux5) · [Înapoi la tablou](README.md)

## UX5

**18.12.2026 · INTERNAL_SOURCE_SYNTHETIC.** Explicit profile-local library, trusted digest on each open, verified relocation, forget reference only, redacted report. No native/participant or independent claim. [Evidence](../../../research/mb2-neural/c21/PRODUCT-EXECUTION.md).

**Bibliotecă, deschidere fără original și rapoarte sigure**

**Depinde de** [UX4](STUDIO.md#ux4) · [UX3](STUDIO.md#ux3). [Riscuri A09](AUDIT-001.md).

**Probe** — nume propus dacă lipsește modulul existent `N/c21/test_studio.py`

**Locuri de verificat** — E/studio.py Load Brain, Run, freport, fbackup · E/studio_product.py Profile, save_report

**Intrare** — Brain-uri proprii cu dovadă de custodie și un Brain importat din altă locație.

1. Înregistrează doar artefactele acceptate explicit. Arată nume, dimensiune, operație, profil și ultima verificare. Acțiunile Elimină din listă și ștergerea fizică rămân distincte. Nu adăuga ștergere automată.
2. La încărcare folosește dovada locală de încredere ori verifică referința furnizată. Un fișier mutat poate fi reasociat după verificare. Prezintă intrarea potrivită sarcinii și butonul Oprește.
3. Afișează rezultatul în text normal. Mută JSON, digesturile, ruta și resursele în Detalii. Separă raportul redactat de backupul privat și explică exact ce include fiecare.

**Caz concret** — Mută o copie a Brain-ului în alt director. Localizează, verifică hash-ul, elimină din listă și verifică existența fișierului. Repetă cu o copie alterată care trebuie refuzată.

- **UX5-P · Acceptare.** După repornire utilizatorul deschide Brain fără GGUF. Rezultatul aparține profilului activ și exportul implicit este redactat.
- **UX5-N · Control negativ.** Un Brain străin cu hash propriu, o intrare dispărută sau o copie de profil fără Brain nu primește statut verificat prin simpla listare.

**Dovadă de predat** — Dovadă pentru prima deschidere, repornire, relocare, fișier modificat și export.

**La eșec** — Revenire la alegerea manuală și verificarea explicită. Nu recrea sau șterge modelul în fundal.

**Fișe care folosesc direct rezultatul** — [UX6](STUDIO.md#ux6) · [21C1](C21-C.md#21c1) · [Înapoi la tablou](README.md)

## UX6

**18.12.2026 · WINDOWS NATIVE GUI WIDGET PROBE PASS.** Native Tk widget test PASS run50388178270; keyboard/DPI/accessibility/participant and installed-package acceptance remain NOT_RUN. [Evidence](../../../research/mb2-neural/c21/PRODUCT-EXECUTION.md).

**Validează folosirea de către o persoană fără experiență tehnică**

**Depinde de** [UX5](STUDIO.md#ux5).

**Probe** — înregistrare UX6-P/N, domeniu visual

**Locuri de verificat** — N/c21/ux/ propus · N/c20/test_product.py ca reper · E/studio.py numai pentru defectele observate

**Intrare** — Scenariile de utilizare și dimensiunile de pe această pagină. Separă evaluarea interfeței sursă de proba pe instalator.

1. Verifică tranzițiile ecranului și focusul prin teste locale permise. Verifică separat geometria vizibilă, textul tăiat și suprapunerile pe GUI real când este disponibil.
2. Parcurge cele trei scenarii fără terminal sau instrucțiuni tehnice. Notează primul loc unde utilizatorul ezită, mesajul văzut și acțiunea aleasă.
3. Păstrează înregistrări redactate pe mediu și metodă. La lipsa Windows sau utilizatorului marchează explicit proba restantă pentru 25D.

**Caz concret** — Dă utilizatorului numai obiectivul, fără indicarea butoanelor. Notează separat succesul, ajutorul necesar și primul loc unde nu a putut continua.

- **UX6-P · Acceptare.** Parcursul disponibil se termină fără ajutor extern, fără riscul suprascrierii originalului și fără căutarea manuală a digestelor proprii.
- **UX6-N · Control negativ.** Un callback apelat direct nu primește statut de interacțiune fizică. Dacă elementele sunt ascunse la DPI mare, proba vizuală rămâne deschisă.

**Dovadă de predat** — Decizie pe fiecare scenariu și nivel de dovadă. Datele fizice pot rămâne în așteptare până la C25.

**La eșec** — Corectează mecanismul de layout sau mesajul comun și repetă numai scenariile afectate.

**Fișe care folosesc direct rezultatul** — [21C2](C21-C.md#21c2) · [Înapoi la tablou](README.md)


**19.12.2026 · UX5 INTERNAL_REAL_SERVICE (10/10).** [Actual restart and relocation evidence](../../../research/mb2-neural/c21/internal-f32/root-cause/ux5-result.json): separate OS process, exact existing Brain copy re-associated without conversion, missing/altered refused; 4/4 real generation, exact receipt, cross-profile export refused, redacted report, forget leaves bytes intact. Historical Windows/UX6 scopes unchanged; no physical user, accessibility, DPI or installed-package verdict.
