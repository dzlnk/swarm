# Jak zbudowana jest gra

Dokładny opis atrybutów, zdarzeń i formatów jest w [KONTRAKT.md](KONTRAKT.md). Teksty w grze są po angielsku.

## Serwer (`src/server`)

- `Rounds`: osobna runda dla każdej areny, w której ktoś gra. Portale, śmierć, wyniki i wyjście.
- `Profiles`: zapis postępu w DataStore z blokadą sesji. Bez dostępu do DataStore w Studio postęp trwa do końca testu.
- `Economy`: zakupy, łup, skrzynka dnia i produkty za Robuxy. Każdy zakup sprawdza serwer.
- `Leaderboards`: tablice w lobby. `World`: areny, lobby, miejsca startu. Gdy brakuje pliku mapy, `WorldFallback` buduje zastępczą.

## Obliczenia (`src/shared`)

`Sim.luau` liczy walkę 20 razy na sekundę bez obiektów Robloxa, dlatego testy działają poza Studio.
Używa tylko X i Z względem środka areny. `Navigation` prowadzi zombie wokół `Obstacles`, a `Snapshot` pakuje ich pozycje do 1000 bajtów.

## Klient (`src/client`)

- `CameraRig`: kamera zza ramienia. `ArenaView`: wczytuje wygląd jednej areny naraz.
- `EnemyRenderer`: rysuje wrogów przez `EnemyRig`, jeśli ich modele są w `EnemyCatalog`, a w innym razie przez klockowe `BlockRig`.
- `BossShow`, `BossIntro`, `BossAura`: wejścia bossów, ostrzeżenia na ziemi i aura.
- `GearView`, `WeaponFx`: miecze, zbroje i efekty walki. `Data`, `Audio`: profil gracza i dźwięk.
- `gui/`: wszystkie okna, badania do nich w [GUI-RESEARCH.md](GUI-RESEARCH.md).
