# BCE Genesis Portable CPU · Windows x64

**Preliminar. RC și Stable în așteptare.** Pachetul este pregătit în Cloud, fără model, cu Python privat. Acest ghid descrie comenzile pentru o calificare autorizată. Nu folosi laptopul personal înainte de Stable. Nu transfera rezultate de pe alte versiuni.

## Integritate

- [Inventarul de referință](PORTABLE-CPU-LOOKUP-INVENTORY.json) identifică 901 fișiere și sursa `44168f9bba9aa784d69560f3fa250e6cc35f7e9d`.
- SHA-256 pentru `manifest.json` este `b682829864b695f628e0ee80753f06a2d72bc67b83524409b1cb759fa486ec53`.
- Arhiva privată de pregătire are 64.468.128 de octeți și SHA-256 `4254c77ab5fd09ef9415f7dbf1f6ae3d0381ae7693ec9dfaef1076db4b5f1d0b`. În Cloud am verificat CRC, lista exactă și digestul fiecărui fișier. Arhiva conține fișierele în ordine lexicografică și manifestul, fără compresie, cu data ZIP fixă 1980-01-01. Ghidul rămâne separat.

Înainte de pornire verifică arhiva față de digestul independent. Extrage într-un director privat nou. Din checkout-ul de încredere, cu un Python 3.12 extern, verifică arborele înainte de a folosi executabilele incluse.

```powershell
python -I -B -S .github/genesis/g21_lookup_delivery.py "C:\BCE\PortableCPU"
```

Calea este un exemplu. Continuă numai cu inventar exact, manifest identic și verificare externă reușită. Pentru Rapid alege explicit un GGUF local verificat, în afara pachetului și a stocării private, pe același volum identificat ca LocalAppData. SSD este preferat. Numai pentru CPU local, valoarea CIM UInt16 zero verificată poate fi admisă ca UNKNOWN. HDD, erorile și asocierile ambigue opresc pornirea.

## Pornire, verificare și oprire

Din directorul pachetului, într-o consolă privată, pornește serviciul. Poți omite argumentul pentru a introduce calea la solicitare.

```powershell
.\Start_BCE_Genesis_Harness.cmd --rapid "C:\Modele\SmolLM2-135M-Instruct-Q8_0.gguf"
```

La `BCE_HARNESS_READY`, păstrează consola deschisă. Folosește într-o a doua consolă privată căile exacte afișate pentru sesiunea curentă. Pentru verificare folosește valoarea `session_file`, iar pentru oprire valoarea `owner_file`.

```powershell
.\Probe_BCE_Genesis_Harness.cmd "<calea către session.json>"
.\Stop_BCE_Genesis_Harness.cmd "<calea către owner.json>"
```

Probe confirmă configurarea. Admiterea resurselor se face la fiecare cerere. Pentru agentul local folosește adresa loopback `base_url`, rolul `Rapid` și cheia API din `session.json`. Nu transmite agentului fișierul de owner. Nu copia credențialele în loguri, chat sau argumente. Trimite o singură cerere activă și nu repeta automat o cerere anulată.

După Stop, așteaptă ieșirea cu cod 0 și confirmarea curățării în prima consolă. Verifică absența celor două fișiere temporare și a directorului sesiunii. La HOLD, carantină, stare incertă sau fișiere rămase, oprește utilizarea și izolează mediul. Nu refolosi credențiale, nu șterge date și nu modifica permisiuni. Păstrează numai diagnosticul sanitizat. La 32 de observații, oprește cererile până la aprobarea administrării retenției. Observațiile sunt consultative.
