# Jak zbudowana jest gra

Serwer liczy całą grę w `src/shared/Sim.luau` (20 kroków na sekundę, bez obiektów Robloxa).
Klient tylko rysuje i wysyła wybór ulepszenia. Teksty w grze są po polsku.

## Jednostki i miejsca

- 1 jednostka = 1 stud. Podłoże jest płaskie, jego wierzch ma Y = 0. Sim używa tylko X i Z.
- Miasto: 300 × 300 studów wokół (0, 0, 0). Lobby: środek w (0, 0, 600).
- `Workspace.Map` i `Workspace.Lobby` pochodzą z `assets/*.rbxmx`. Gdy ich brak, `World.luau` buduje zastępcze.
- `Map.Obstacles`: niewidoczne prostopadłościenne Part-y (obrót co 90°), które zombie omijają.
- `Map.Spawns`, `Lobby.Spawns`: Part-y, przy których stają gracze.

## Stan widoczny dla klienta

Atrybuty `ReplicatedStorage.State`:

| Atrybut | Znaczenie |
|---|---|
| `Phase` | `"Lobby"`, `"Playing"`, `"Won"`, `"Lost"` |
| `Countdown` | sekundy do startu rundy (Lobby) lub powrotu do lobby (Won/Lost) |
| `Time` | pełne sekundy rundy |
| `Paused` | gra czeka na wybór ulepszenia |

Atrybuty każdego `Player`: `Alive`, `Hp`, `MaxHp`, `Level`, `Xp`, `XpNeed`, `Kills`,
`RespawnIn` (sekundy, 0 gdy żyje), `Speed` oraz `Lv_<id>` dla każdego ulepszenia (brak = 0).
Poza rundą `Alive` to `false`, a `Lv_*` są usunięte.

## Zdarzenia (`ReplicatedStorage.Remotes`)

| Nazwa | Kierunek | Treść |
|---|---|---|
| `Enemies` (zawodne) | serwer → klient | bufor z `Snapshot.write`, każdy krok; pełna lista żywych wrogów |
| `Fx` | serwer → klient | `{ shots = {{id,x,z,dx,dz}}, ended = {id}, kills = {{x,z,scale}}, taken = {{x,z,xp,heal,userId}}, boss = bool }` |
| `Offer` | serwer → klient | `(serial: number, ids: {string})`; pusta lista zamyka okno wyboru |
| `Choose` | klient → serwer | `(serial: number, index: number)` |

Kryształy XP to Part-y w `Workspace.Gems`, tworzone przez serwer.

## Moduły klienta

`src/client/Main.client.luau` wywołuje `start()` każdego modułu: `EnemyRenderer`, `WeaponFx`,
`CameraRig`, `Hud`, `UpgradeCards`.

Własny model wroga: włóż `Model` o nazwie `Walker`, `Runner`, `Tank` lub `Boss` z ustawionym
`PrimaryPart` do `ReplicatedStorage.EnemyModels`. Przód modelu to przód `PrimaryPart`. Skrypty i stawy są usuwane,
a ręce postaci R6 i R15 podnoszą się do przodu. Rozmiar ustaw w samym modelu. Gdy modelu brak, gra
rysuje zombie z klocków. Modele w `EnemyModels` są tylko w projekcie Roblox, a nie w tym repozytorium.
