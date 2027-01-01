# Swarm

Symulator na Roblox dla 1–4 graczy: walcz mieczem z falami zombie, zarabiaj pieniądze, pokonuj bossów i odblokowuj nowe areny.

## Jak zagrać w Roblox Studio

1. Zainstaluj [Roblox Studio](https://create.roblox.com/) i zaloguj się.
2. Pobierz [swarm.rbxl](https://github.com/dzlnk/swarm/raw/HEAD/swarm.rbxl) i otwórz go dwuklikiem.
3. Naciśnij **F5** i wejdź w portal miasta.

Kilku graczy na próbę: wybierz tryb **Server & Clients** z listy obok przycisku Play, ustaw liczbę graczy i naciśnij Play.

## Zasady

- Ruch: WASD, gałka na telefonie lub na padzie. Miecz uderza sam w to, na co patrzy kamera.
- Fale nie mają końca. Co 25 fal przychodzi boss, a fala 100 odblokowuje następną arenę: City, Frost, Inferno.
- Na nowym poziomie wybierasz 1 z 3 ulepszeń, które działają do końca rundy.
- Pieniądze za zombie i łup z bossów zostają na stałe. W lobby kupujesz za nie miecze, zbroje i ulepszenia pieniędzy, exp, szczęścia, siły i zdrowia.
- Czerwony przycisk **Exit** (klawisz X) kończy rundę bez straty pieniędzy.

## Zanim opublikujesz grę

- W Game Settings włącz **Enable Studio Access to API Services**, jeśli postęp ma się zapisywać także w Studio.
- Ustaw maksymalnie 4 graczy na serwer.
- Produkty za Robuxy: utwórz je na stronie Roblox i wpisz ich numery oraz ceny w `src/shared/Products.luau`. Numer 0 pokazuje w sklepie „Soon”.

## Zmiany

- Areny, fale i wrogowie: `src/shared/Config.luau`. Miecze i zbroje: `Items.luau`. Stałe ulepszenia: `Perma.luau`. Ulepszenia w rundzie: `Upgrades.luau`. Dźwięki: `Sounds.luau`.
- Mapa i lobby: [assets/README.md](assets/README.md). Modele mieczy i zbroi: `tools/build_gear.luau`.
- Budowa gry: [docs/ARCHITEKTURA.md](docs/ARCHITEKTURA.md).

`swarm.rbxl` powstaje z kodu poleceniem `rojo build -o swarm.rbxl` ([Rojo 7](https://rojo.space/)). Zmiany zrobione tylko w Studio nie trafiają same do repozytorium.

Testy ([Lune](https://github.com/lune-org/lune)): `lune run tests/sim.luau`, `tests/navigation.luau`, `tests/economy.luau`, `tests/smoke.luau`, `tests/balance.luau`.
