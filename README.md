# Swarm

Gra na Roblox dla 1–4 graczy: przetrwaj 10 minut w opuszczonym mieście pełnym zombie, zbieraj kryształy i wybieraj ulepszenia.

## Jak zagrać w Roblox Studio

1. Zainstaluj [Roblox Studio](https://create.roblox.com/) i zaloguj się.
2. Pobierz [swarm.rbxl](https://github.com/dzlnk/swarm/raw/HEAD/swarm.rbxl) i otwórz go dwuklikiem.
3. Naciśnij **F5**. Po 15 sekundach w lobby zaczyna się runda.

Kilku graczy na próbę: wybierz tryb **Server & Clients** z listy obok przycisku Play, ustaw liczbę graczy i naciśnij Play.

## Zasady

- Ruch: WASD, gałka na telefonie lub na padzie. Broń strzela sama.
- Kryształy dają XP całej drużynie. Na nowym poziomie wybierasz 1 z 3 ulepszeń (klik albo klawisze 1, 2, 3).
- Bossowie przychodzą w 3., 6. i 9. minucie.
- Zdrowie może spaść do zera. W drużynie wracasz po 45 sekundach, jeśli ktoś jeszcze żyje. Gdy zginą wszyscy, runda jest przegrana.

## Zmiany

- Trudność i liczby: `src/shared/Config.luau`. Ulepszenia: `src/shared/Upgrades.luau`.
- Własne modele zombie: `ReplicatedStorage.EnemyModels`, opis w [docs/ARCHITEKTURA.md](docs/ARCHITEKTURA.md).
- Mapa i lobby: [assets/README.md](assets/README.md).

`swarm.rbxl` powstaje z kodu poleceniem `rojo build -o swarm.rbxl` ([Rojo 7](https://rojo.space/)). Zmiany zrobione tylko w Studio nie trafiają same do repozytorium.

Testy ([Lune](https://github.com/lune-org/lune)): `lune run tests/sim.luau`, `tests/navigation.luau`, `tests/smoke.luau`, `tests/balance.luau`.
