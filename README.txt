ZPW KON02 — Poprawiony program wykrywania osob HOG + SVM

DLACZEGO POPRAWKA?
W poprzednim programie detekcja byla wykonywana dla 1024, 640 i 320 px,
ale ramki zapisywano TYLKO przy szerokosci 640 px. Wynik 2 wykrycia
przy 1024 px pozostawal niewidoczny. Podglad kamery pokazywal obraz bez ramek.

CO ZMIENIONO?
- Po nacisnieciu spacji i wykonaniu obliczen pojawia sie OKNO Z WYNIKAMI.
- Program zapisuje PNG z ramkami dla KAZDEJ rozdzielczosci.
- Zapisuje porownanie_wynikow.png (wszystkie rozdzielczosci obok siebie).
- wynik_osoby.png teraz zawiera obraz 1024 px (zamiast 640 px).
- Parametry HOG + SVM i NMS sa takie same jak w poprzedniej wersji.
- Wyniki nadal trafiaja do pliku pomiary.csv.

JAK URUCHOMIC?
1. Wypakuj wykrywanie_osob.py z ZIP i skopiuj do folderu
   C:\Users\slaza\ZPW-KON02
   Potwierdz zastapienie starszego pliku, jesli Windows zapyta.
2. W PowerShell wykonaj JEDNA linie:
   Set-Location "$env:USERPROFILE\ZPW-KON02"; & ".\.venv\Scripts\python.exe" ".\wykrywanie_osob.py"
3. W oknie kamery nacisnij SPACJE.
4. Po obliczeniach pojawi sie okno "Wynik wykrywania osob".
   Nacisnij ESC, aby je zamknac.
5. Pliki wynikowe sa w folderze:
   C:\Users\slaza\ZPW-KON02\wyniki

WAZNE
- HOG + SVM wykrywa glownie pelne sylwetki ludzi (nie same twarze).
- Przy kamerze laptopa pokazujacej tylko glowe i tors wyniki 0 sa mozliwe.
- Wykrycia moga byc falszywe: np. 2 ramki nie gwarantuja 2 prawdziwych osob.
- Aby przetestowac na fotografii, mozna uzyc:
   & "$env:USERPROFILE\ZPW-KON02\.venv\Scripts\python.exe" "$env:USERPROFILE\ZPW-KON02\wykrywanie_osob.py" --image "C:\pelna\sciezka\do\zdjecia.jpg"
- Przy kazdym uruchomieniu pliki w folderze wyniki sa nadpisywane.
- Pomiar ms/klatke dotyczy samego detektora, nie pelnego strumienia z kamery.
