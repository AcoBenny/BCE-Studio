# BCE-Studio | Execuția locală Windows

**Stare pilot** — HOLD. Sursă verificată `64d923f97e736f50085937f34ae554e79135cceb`. Windows 11 x64, build 26300. Executarea a pornit într-un checkout separat al aceleiași revizii. Calificarea istorică SDM-009 rămâne aplicabilă propriului build.

- 105 bloburi congelate verificate, 0 restaurate. Rezultatul generatorului R2.1 a corespuns inventarului congelat. Derivarea SDM și parserul PowerShell au trecut.
- Fixture-uri Python din etapa rulată, 52 trecute din 54, 2 sărite din cauza creării de symlink. Patru verificări DOM Node au trecut. Rularea separată a suitei Defender a înregistrat 12 cazuri reușite și o eroare în cazul care cere crearea unui hardlink. Detectarea preflight Defender a ieșit cu cod 0. Dovada Defender în procesele pachetului rămâne obligatorie.
- Rust 1.100.1 MSVC x64, commit `20ddd01716a87c0fcf06ae4752d85a4abc15bcdf`, a fost descărcat și verificat. CPython 3.14.11 embeddable a trecut verificarea SHA-256 și inspecția PE pentru 33 de fișiere native. Setul blocat de 39 de crate-uri a fost încărcat, verificat offline și a trecut poarta de licențe și notificări pentru candidatul privat.
- Terminalul Codex a refuzat elevarea bootstrapperului Microsoft semnat. Nu a fost detectat un toolchain MSVC x64 cu SDK utilizabil. Două probe independente de folder au confirmat `WinError 5` la crearea unui hardlink în sandbox. Buildul engine-ului, calificarea exactă a pachetului, pornirea interactivă și publicarea în Downloads sunt restante. Niciun ZIP a fost raportat ca livrat.

La reluare, verifică instanța Visual Studio și permisiunea de hardlink ca utilizator standard. Rulează pilotul de la checkpoint-ul exact, conservă testele originale și publică o dovadă nouă pentru rezultatele observate.
