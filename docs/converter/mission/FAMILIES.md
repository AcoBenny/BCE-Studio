# Extinderea către alte tipuri de modele

[Mission Control](README.md) · [Contracte și abrevieri](CONTRACTS.md) · [Misiune](../MISSION.md) · [Dovezi](../CHECKPOINT.md)

**Obiectiv** — Fiecare nouă categorie are un adaptor de intrare, o operație completă și o probă proprie. Această direcție nu condiționează instalatorul C25.

**Planificat · NOT_RUN.** Pașii și probele descriu lucrul viitor. Aplică [procedura comună](README.md) în limitele aprobării primite.

[F1](FAMILIES.md#f1) · [F2](FAMILIES.md#f2) · [F3](FAMILIES.md#f3) · [F4](FAMILIES.md#f4) · [F5](FAMILIES.md#f5) · [F6](FAMILIES.md#f6)

## Ce înseamnă compatibilitatea largă

Ținta este ca aceeași aplicație să recunoască tot mai multe familii, să spună ce poate face cu fiecare și să extindă numai componenta lipsă. Extensia fișierului singură nu stabilește modul de folosire. Un serviciu exclusiv online, ponderi inaccesibile, un format criptat fără acces legal, operații proprietare necunoscute ori o licență incompatibilă pot face conversia indisponibilă. Nu promite conversia oricărui model arbitrar.

**Pregătire încă din 21A1.** Separă identificatorul formatului, descrierea grafului, operatorii, porturile de intrare și ieșire, preprocesarea, starea, sarcina și politica de resurse. Lasă câmpurile specifice decoderului în profilul lui. Implementează o abstracție suplimentară numai după apariția unei diferențe reale în al doilea caz.

| Ce aduce fișierul | Ce trebuie rezolvat prima dată | Ce se poate păstra |
|---|---|---|
| Același graf în alt container | F2 cu inventar și mapare la aceleași roluri | Operatorii și evaluatorul, dacă semantica este identică. |
| Aceleași ponderi cu altă sarcină | F3, F5 sau F6 cu prelucrarea și rezultatul potrivit | Citirea, custodia, admisia și componentele numerice echivalente. |
| Experți, adaptoare, grafuri declarative | F4, fiecare mecanism ca profil separat | Stocarea, identitatea, operatorii deja verificați și raportarea. |
| Mai multe modalități | F5 după calificarea fiecărei componente necesare | Graful de text eligibil și fluxul comun de recuperare. |

**Reguli pentru toate fișele F.** Pornește din 22A cu matricea existentă. Selectează doar fișele ce descriu diferența. Folosește F2 înaintea celor care depind de noul format, F4 înaintea sarcinilor ce cer operatorul nou și califică componentele simple înainte de compoziție. O singură funcție nouă per experiment, cu integrare comună dacă două modificări sunt inseparabile. Pentru fiecare profil repetă numai porțile aplicabile din 21B1, 21C1–21C2, 22F și UX6 cu criteriile sarcinii. Recalifică diferența R1–25E înainte de distribuirea unei versiuni noi.

Tratează fișierele ca date. Nu executa cod din model, serializări nesigure, template-uri arbitrare sau pluginuri descoperite în folderul utilizatorului. O componentă lipsă conduce la un motiv de refuz și o instrucțiune precisă. Pentru formate doar identificabile oferă raport de inventar. Aceste extinderi sunt propuneri după nucleul C21, fără a reține primul instalator util.

## F1

**Separă suportul unui format de suportul unei sarcini**

**Depinde de** [22A](C22.md#22a).

**Probe** — înregistrare F1-P/N, domeniu matrix

**Locuri de verificat** — E/model_inventory.py · E/model_plan.py · E/conversion_contracts.py · N/families/ propus

**Intrare** — O cerere de extindere reală și un exemplu de intrare și ieșire însoțit de drepturi și referință. Poate fi proiectată separat de livrarea C25.

1. Clasifică sarcina și definește numele, tipurile și limitele porturilor de intrare, stare și ieșire. Definește preprocesarea, postprocesarea și comportamentul la intrări externe domeniului.
2. Separă cititorul de format, graful, operatorii, artefactele auxiliare și adaptorul Studio. O sarcină nouă nu trebuie să moștenească obligatoriu KV, chat sau generare autoregresivă.
3. Adaugă descriptor declarativ versionat în registrul intern după verificare. Enumeră operațiile, dispozitivele și licențele în catalogul comun.

**Caz concret** — Compară o cerere de text cu o clasificare de imagini. A doua nu trebuie să ceară tokenizer, fereastră de conversație sau KV dacă graful nu le folosește.

- **F1-P · Acceptare.** Două sarcini în același format ajung la adaptoarele potrivite. Același graf în două formate folosește aceleași calcule dacă semantica și valorile coincid.
- **F1-N · Control negativ.** Extensia, metadata neverificată sau un fișier de cod furnizat lângă model nu activează operatori. Formatul necunoscut rămâne neacceptat.

**Dovadă de predat** — Specificație pe format, familie și sarcină, cu toate dependențele și proba de autonomie.

**La eșec** — Revino la inventariere fără execuție. Nu introduce cod extern pentru a ocoli o lipsă.

**Fișe care folosesc direct rezultatul** — [F2](FAMILIES.md#f2) · [F3](FAMILIES.md#f3) · [F4](FAMILIES.md#f4) · [F5](FAMILIES.md#f5) · [F6](FAMILIES.md#f6) · [Înapoi la tablou](README.md)

## F2

**Extinde SafeTensors și pachetele locale cu mai multe componente**

**Depinde de** [F1](FAMILIES.md#f1). 22D dacă se reutilizează suportul de fragmente deja calificat.

**Probe** — nume propus dacă lipsește modulul existent `N/families/test_custody.py`

**Locuri de verificat** — E/brain_container.py safe_ir · E/contextual_compiler.py ca referință · E/model_inventory.py · N/families/safetensors/ propus

**Intrare** — Folder local autorizat cu configurație, tokenizer sau procesor, eventual index și ponderi. C14 acoperă structural F32, C9 o configurație fixă.

1. Leagă toate fișierele prin rol, identitate, digest și rădăcină sigură. Verifică discrepanțele de tip, ordine de axe, endianness, forme și tensori partajați.
2. Mapează fiecare tensor la graful verificat prin descriptori și transfer pe blocuri. Nu extinde alocarea integrală a matricii int8 din C9 la modele mari.
3. Include în Brain fiecare componentă indispensabilă redistribuibilă în scopul local permis. Verifică rezultatul sub izolare față de folder, folosind criteriile sarcinii.

**Caz concret** — Înlocuiește într-o copie un singur fișier de configurare păstrând ponderile. Identitatea pachetului trebuie să se schimbe înainte de admitere.

- **F2-P · Acceptare.** Configurația eligibilă trece diferențial și după izolarea întregului director. C9 rămâne reproductibil pe ruta veche.
- **F2-N · Control negativ.** Index către o cale externă, tokenizer absent sau componentă care cere cod distant refuză profilul complet.

**Dovadă de predat** — Hartă fișier→rol→hash→operator și limitele de transfer.

**La eșec** — Păstrează inspecția structurală. Nu atribui sens neuronal unei colecții de tensori neidentificați.

[Înapoi la tablou](README.md)

## F3

**Integrează encodere, clasificare și embeddings**

**Depinde de** [F1](FAMILIES.md#f1). F2 și F4 dacă sarcina depinde de ele.

**Probe** — nume propus dacă lipsește modulul existent `N/families/test_graph.py`

**Locuri de verificat** — E/contextual_operator.py · E/adaptive_contextual.py · E/model_families.py · E/studio.py panoul de rezultat

**Intrare** — Model de clasificare ori encoder cu pooling, vocabular și semnificația ieșirilor cunoscute. Aplică F2 dacă intrarea o cere.

1. Definește padding, mască, lungime, pooling, normalizare și etichete. Refolosește batch și dequantizare doar unde valorile coincid cu referința.
2. Expune separat vector, clasificare și scor. Alege probe pentru diferența vectorială, ordonare, argmax, acoperire și OOD conform sarcinii.
3. Compară cererea singură și în lot de lungimi diferite. Verifică autonomia și interfața fără a afișa butoane de generare irelevante.

**Caz concret** — Procesarea individuală și lotul cu padding trebuie să păstreze rezultatele în toleranțe și ordinea ieșirilor pentru fiecare element.

- **F3-P · Acceptare.** Împachetarea nu modifică ieșirea per exemplu peste limitele înghețate și ordinea se păstrează.
- **F3-N · Control negativ.** Dublurile, paddingul, textul gol, vocabularul neacoperit și clasele necunoscute nu produc rezultate transferate între cereri.

**Dovadă de predat** — Profil distinct pentru fiecare operație și dovada diferențială individuală.

**La eșec** — Dezactivează numai capul ori poolingul care a eșuat. Păstrează celelalte operații verificate.

[Înapoi la tablou](README.md)

## F4

**Extinde grafurile complexe, experții și adaptoarele de ponderi**

**Depinde de** [F1](FAMILIES.md#f1). F2 dacă formatul o cere. Bază acceptată pentru adaptoare.

**Probe** — nume propus dacă lipsește modulul existent `N/families/test_graph.py`

**Locuri de verificat** — E/model_families.py · E/tensor_layout.py · E/resource_plan.py · N/families/graphs/ propus

**Intrare** — Un singur tip nou pe iterație. Pentru adaptoare este necesară identitatea exactă a bazei. Pentru graf declarativ se cere lista operatorilor și versiunilor.

1. Pentru graf extern mapează operatorii acceptați la IR și limitează formele dinamice. Pentru MoE fixează scorurile, top-k, departajarea, greutățile și experții. Pentru adaptoare fixează baza, rangul și ordinea compunerii.
2. Dimensionează separat scenariul maxim, inclusiv experții solicitați și transferurile. Orice materializare trebuie să creeze o destinație separată și să respecte drepturile.
3. Compară ramurile intermediare și ieșirea finală cu referința fiecărei variante. Păstrează modul autonom numai dacă toate dependențele sunt incluse legal.

**Caz concret** — Alege un singur caz. Pentru MoE verifică egalitatea scorurilor la ultima poziție top-k, pentru adaptor o bază greșită, pentru graf o versiune necunoscută.

- **F4-P · Acceptare.** Alegerea experților sau efectul adaptorului este reproductibil pe cazurile declarate și rezultatul se reface fără sursă externă.
- **F4-N · Control negativ.** Operator personalizat, bază diferită, expert lipsă sau formă peste limită produc refuz înaintea execuției afectate.

**Dovadă de predat** — O calificare per variantă, cu ramuri neacoperite explicit excluse.

**La eșec** — Dezactivează doar profilul complex. Nu emula un expert lipsă printr-un decoder dens.

[Înapoi la tablou](README.md)

## F5

**Adaugă viziune, audio și combinații multimodale**

**Depinde de** [F1](FAMILIES.md#f1). F2–F4 după componența modelului.

**Probe** — înregistrare F5-P/N, domeniu reference

**Locuri de verificat** — E/conversion_contracts.py · E/model_families.py · E/studio.py · N/families/modalities/ propus

**Intrare** — O modalitate și o sarcină pe iterație. Califică separat encoderele înainte de a conecta o proiecție multimodală.

1. Definește formatele, limitele de pixeli sau durată, rata audio, canalele, normalizarea și ordinea componentelor. Impune decodare locală în limite înainte de alocări mari.
2. Verifică numeric ieșirile fiecărui procesor, ale encoderului și ale proiectorului, apoi alinierea secvențelor, măștilor și textului dacă există.
3. Plasează un control adecvat în Studio și o probă completă pentru intrare locală. Nu activa implicit microfon, cameră sau salvarea datelor.

**Caz concret** — Testează un exemplu valid, unul cu dimensiune declarată peste limită și unul cu o componentă absentă. Verifică absența capturii automate.

- **F5-P · Acceptare.** Vectorii, clasele sau transcrierile satisfac criteriile fixate pe cazurile controlate, iar componentele rămân autonome după izolare.
- **F5-N · Control negativ.** Fișier corupt, raport de dimensiuni excesiv, proiector greșit, modalitate absentă ori limbă neacceptată nu produc o interpretare inventată.

**Dovadă de predat** — Dovadă per modalitate și dovadă separată de integrare, cu confidențialitate și resurse.

**La eșec** — Oferă numai modalitățile calificate individual și dezactivează combinația neverificată.

[Înapoi la tablou](README.md)

## F6

**Admite sarcini generative sau alte motoare printr-o probă completă**

**Depinde de** [F1](FAMILIES.md#f1). F2–F5 după caz. Fiecare operație cere propriul profil și oracol.

**Probe** — înregistrare F6-P/N, domeniu reference

**Locuri de verificat** — N/families/ propus · registrul local de sarcini · adaptorul dedicat

**Intrare** — Caz de utilizare și model identificat, de exemplu difuzie cu encoder, denoiser și decodor, ori un predictor tabular. Nu se presupune că modelul este un LLM.

1. Fixează contractul specific. La difuzie include scheduler, seed, pași, ghidare, latent și decodor. La predicție include ordinea coloanelor, transformări, lipsuri și unități.
2. Compară reprezentările intermediare și rezultatul final. Pentru ieșiri stocastice stabilește protocol pe seeduri și toleranțe înainte de rezultate. Pentru tabele include categorii noi și ordine schimbată.
3. Aplică aceleași reguli de buget, anulare, izolare, catalog, actualizare și distribuție. Adaugă în Studio doar operația demonstrată, apoi reia 22F pe profilul nou.

**Caz concret** — Pentru difuzie verifică un pas intermediar cu seed fix și oprirea. Pentru tabele schimbă ordinea coloanelor și verifică maparea explicită ori refuzul.

- **F6-P · Acceptare.** O intrare locală permisă parcurge fluxul integral și întoarce tipul de ieșire promis în bugetul declarat.
- **F6-N · Control negativ.** Dependență de serviciu extern, operator opac, date lipsă ori criterii nedefinite mențin profilul neacceptat. Un fișier citit nu este dovada sarcinii.

**Dovadă de predat** — Fișă de suport cu limite, date de evaluare și dovada de recuperare. Orice familie nouă reia F1.

**La eșec** — Păstrează fișierele originale și marchează suportul planificat. Nu schimba comportamentul adaptoarelor existente.

[Înapoi la tablou](README.md)
