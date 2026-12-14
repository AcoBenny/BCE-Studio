BCE Cognitive Studio | UX Recovery | candidat experimental
============================================================
START_BCE.cmd este noua intrare Chat First. Extrage tot ZIP-ul intr-un director nou.
Reutilizeaza sursele pe care le-ai folosit la MB2, in Downloads sau langa START_BCE.cmd:
BCE-Studio-222902a02fba39cc211f1aabec52ea82d82ece5e.zip
https://github.com/AcoBenny/BCE-Studio/archive/222902a02fba39cc211f1aabec52ea82d82ece5e.zip
Python Windows x64 3.12+ si VC runtime existente raman necesare. Nu descarca, instaleaza,
compileaza sau porneste niciun model automat. Motorul original este inclus.

1. Dublu click START_BCE.cmd. Browserul local deschide Chat.
   Scrie Salut, cum te numesti? (mesaj de identificare al aplicatiei, fara LLM).
2. Brain Manager -> Creeaza creier demo (explicit; fapte sintetice, nu datele tale).
   Revino in Chat, Cognitiv, apasa Incearca o intrebare cognitiva, Trimite.
   Exemplu: Care este puterea circuitului pump? (rezultat asteptat 48 W; NU e rezultat
   masurat al acestei versiuni). Motorul real si dovezile vor fi verificate pe Windows.
3. Pentru conversatie libera: porneste separat un server local compatibil, cu un model
   deja incarcat pe CPU si fara acces cloud. Brain Manager detecteaza serverele existente
   pe loopback 8080, 11434, 1234, 9931; confirma modelul CPU offline si selecteaza-l.
   Ollama: numai modele rezidente GGUF care raporteaza zero VRAM. Alte servere:
   aliasul si procesul sunt observate, nu greutatile sau plasarea, declarate de utilizator.
   Nu cauta fisiere GGUF pe intreg discul, nu porneste sau descarca modele si nu
   configureaza accelerarea GPU. Nu trimite automat inferenta la detectare.
   Chat LLM: istoric limitat la sesiune, niciun tool, raspuns necertificat nativ.
   Creierul cognitiv: interogari deterministe RO/EN suportate de parserul existent.
   Fara fallback automat la LLM si fara promisiune de intelegere generala offline
   cand nu exista LLM. Conectare optionala a unui laborator BCL izolat, doar citire.

Developer Lab: test determinist sau pilot combinat. Nu este necesar pentru chat.
Campurile tehnice sunt validate inainte de trimitere. O valoare invalida ramane
editabila; poti anula configurarea. Pilotul combinat pastreaza o incercare pe sesiune.
START_QUALIFICATION.cmd este instrumentul MB2 original, separat, neschimbat.
Resursele globale RAM/commit/GPU/storage nu sunt bugete reale ale motorului GPU.
Niciun rezultat fizic nou sau LLM real nu a fost executat in mediul de dezvoltare.
Pentru feedback: captura Chat/Brain Manager si raportul local relevant (fara date personale).
Rapoartele sunt in %USERPROFILE%/BCE-Cognitive-Reports. Nimic nu se uploadeaza automat.
