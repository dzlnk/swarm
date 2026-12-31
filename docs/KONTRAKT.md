# Contract for the simulator rebuild (v2)

Read together with `src/shared/Config.luau`, `Items.luau`, `Perma.luau`, `Products.luau`. Colours in data modules are `{ r, g, b }` 0-255. All text a player sees is English (the user's choice). All sizes in studs. Server max 4 players, but several arenas can run at once on one server.

## Who owns what

| Part | Owner thread | Files |
|---|---|---|
| Sword and armor models, rules, server, saving, camera, audio, player weapon effects, integration, Roblox Studio | game code | `src/shared/*` (except `Looks`, `EnemyCatalog`, `Text`), `assets/Gear.rbxmx`, `src/server/*`, `src/client/*.luau` (except the zombie files), `default.project.json`, `tests/` |
| Lobby and 3 arenas | map | `assets/Lobby.rbxmx`, `assets/arenas/City.rbxmx`, `Frost.rbxmx`, `Inferno.rbxmx`, `src/shared/Looks.luau`, `assets/blender/` |
| Zombies, bosses, their animations, boss intros and auras | zombie | `src/shared/EnemyCatalog.luau`, `src/client/EnemyRig.luau`, `src/client/BossIntro.luau`, `src/client/BossAura.luau` and mesh/texture assets |
| All GUI | GUI | `src/client/gui/**`, `src/shared/Text.luau` |

Branch from `claude/project-thread-2n4u92`, push only to your own branch, only your own files, and message the game code thread with the commit when something is ready (partial deliveries are welcome). Nobody but the game code thread touches the Studio project. Need a contract change? Propose it to the game code thread.

Uploads: original meshes, textures and icons may be uploaded to the user's account through Studio (only our own work, from `swarm-gra\upload`). Every asset needs a working fallback without it (plain colour, block model, emoji), because an upload can be refused. Animations are pose data in code.

## Flow

Lobby -> walk into an arena portal (or press Play in the GUI) -> endless waves -> death or red Exit button -> results -> lobby. Money is saved immediately. Boss every 25 waves. Reaching the end of wave 100 unlocks the next arena: City -> Frost -> Inferno.
Wave n ends when all its zombies are dead. In a boss wave the bar shows the boss's health.

## Player attributes (set by the server, read by any client)

| Attribute | Meaning |
|---|---|
| `Phase` | `"Lobby"`, `"Playing"`, `"Dead"` (waits for team revive), `"Results"` |
| `Arena` | `""` in the lobby, else `"City"`, `"Frost"`, `"Inferno"` |
| `Wave`, `WaveKills`, `WaveNeed` | current wave and progress for the bar; boss waves: `WaveNeed` = 1 |
| `Boss` | `""` or the kind name of the living boss |
| `BossHp` | 0..1 |
| `Paused` | true while the run waits for an upgrade choice or a boss intro |
| `Hp`, `MaxHp`, `Level`, `Xp`, `XpNeed`, `Kills`, `RespawnIn`, `Speed`, `Lv_<id>` | as in v1, only during a run |
| `RunMoney` | money earned in this run |
| `Sword`, `Armor` | equipped item ids (other clients draw them) |

Local-only attributes on LocalPlayer (set by client modules, never replicated): `UiOpen` = true while any window needs the mouse (camera frees the cursor); `Cinematic` = true while a boss intro controls the camera (CameraRig and HUD step aside).

## Remotes (`ReplicatedStorage.Remotes`)

| Name | Direction | Payload |
|---|---|---|
| `Enemies` (unreliable) | S->C | `Snapshot.write` buffer, 20/s, only the arena you are in; positions relative to the arena origin |
| `Fx` | S->C | table, any field may be missing, positions relative to the arena origin: `shots`, `ended`, `kills = {{id,kind,x,z,scale}}`, `taken`, `attacks = {enemyId}` (enemy starts a hit now), `swings = {{userId, yaw}}`, `hits = {{id, damage, crit}}`, `hurt = {{userId, damage}}`, `telegraphs = {{id, type, x, z, radius, x2, z2, seconds}}`, `spits = {{x, z, tx, tz, seconds}}`, `explosions = {{x, z, radius}}`, `money = {{x, z, amount, userId}}`, `levelUp = {userId}`, `wave = number` (a wave starts) |
| `BossIntro` | S->C | `{ id, kind, x, z, seconds }`; the run stands still for `seconds` (Config.BossIntroSeconds) |
| `Offer` / `Choose` | S->C / C->S | as in v1: `(serial, {upgradeId})`, empty list closes; `(serial, index)` |
| `Profile` | S->C | the whole saved profile (below), after joining and after every change |
| `Results` | S->C | `{ arena, wave, best, isRecord, kills, level, money, loot = {itemId}, unlocked = arenaId? }` |
| `Loot` | S->C | `{ itemId, isNew, money }` boss loot for you (duplicate = `isNew=false` and `money`) |
| `Notice` | S->C | `(kind: "info" | "good" | "bad", text)` |
| `Action` (RemoteFunction) | C->S | `(name, argument)` -> `(ok: boolean, reason: string?)`. Names: `"play"` arenaId, `"exit"`, `"buy"` itemId, `"equip"` itemId, `"perma"` permaId, `"robux"` productKey (server opens the prompt), `"setting"` `{key, value}`, `"daily"` |

Telegraph types: `"slam"` (circle), `"charge"` (line from x,z to x2,z2 of width `radius`), `"rain"` (circle), `"summon"` (circle). Damage lands when `seconds` have passed.

## Profile

```lua
{
	money = 0,
	swords = { wood = true }, armors = { cloth = true },
	sword = "wood", armor = "cloth",
	perma = { money = 0, exp = 0, luck = 0, power = 0, health = 0 },
	best = { City = 0, Frost = 0, Inferno = 0 },
	unlocked = { City = true },
	boosts = { money2 = 0 }, -- seconds left, counted while playing
	kills = 0, bossKills = 0, runs = 0,
	dailyAt = 0, -- unix time of the last free chest
	settings = { music = 1, sfx = 1, shake = true },
	saved = true, -- false: saving is unavailable in this session
}
```

## Client services (game code thread)

- `src/client/Data.luau`: `Data.profile()` -> latest profile or nil; `Data.onProfile(fn)` calls fn now (if known) and after each change, returns a disconnect function; `Data.action(name, argument)` -> ok, reason (yields).
- `src/client/Audio.luau`: `Audio.play(name, position?)`, `Audio.music(name)`. Unknown names are silent. Names: `ui_click ui_open ui_close ui_buy ui_error ui_equip ui_hover level_up card_pick wave_start wave_clear money gem swing hit crit kill hurt death shoot explode spit boss_warning boss_intro boss_roar boss_slam boss_charge boss_death loot unlock portal step_lobby`; music: `lobby City Frost Inferno boss results`. Ask for more names when needed.

`src/client/Main.client.luau` calls `start()` of `gui/App` and of my modules, once after joining.

## GUI

`src/client/gui/App.luau` exports `start()`, `open(panel: string)` and `close()`. Panels: `Swords`, `Armors`, `Upgrades`, `RobuxShop`, `Inventory`, `Arenas`, `Settings`. The game calls `open` when the player walks onto a lobby pad.
HUD in a run: progress bar at the top, wave number, red Exit button (ask to confirm), HP, level and XP, money, boss bar, crosshair-free centre, upgrade cards, respawn, results. Phone and gamepad too. Robux buttons with `Products.List[key].id == 0` show "Soon" and do nothing. Item pictures: ViewportFrame with models from `ReplicatedStorage.Gear`.

## Lobby and arenas

`assets/Lobby.rbxmx` centred at (0, 0, 600), about 200 x 200, root Folder: `Spawns` (4+ Parts), everything else free. Interactive pads: flat Parts with string attribute `Panel` (a panel name, or `Daily` for the free chest every 20 hours) or `Arena` (arena id, the portal). Each portal also has a Part `PortalGate`, about 10 x 12, with the same `Arena` attribute, which I tint locked/unlocked. Parts named `Screen` with attribute `Board` = `Waves` or `Kills` get my leaderboard on the Front face. Models with number attributes `Spin` (degrees per second) or `Bob` (studs) are animated by me on the client.

`assets/arenas/City.rbxmx`, `Frost.rbxmx`, `Inferno.rbxmx`: root Folder, built around `Config.Arenas[id].origin`, 300 x 300, ground top Y = 0. `Obstacles` (invisible boxes, multiples of 90 degrees, height 30+), `Spawns` (4), `BossSpawn`, `ZombieSpawns`; open streets at least 14 wide; a 60-stud circle in the middle stays free. Colliding ground in the folder `Ground`; all visuals in `Visual`, anchored, CanCollide false. Only the visuals of your arena are loaded on the client; the camera collides with `Obstacles`. Budget 4000 parts per arena, 3000 for the lobby. The camera is close behind the player at eye height, so facades and details at 0-12 studs matter, roofs hardly.

MaterialVariants `Studs`, `Planks`, `Tiles` (BaseMaterial Plastic) are created in MaterialService from the map thread's PNGs.
`src/shared/Looks.luau` returns `{ Lobby = look, City = look, ... }`, `look = { Lighting = {props}, Atmosphere = {props}, ColorCorrection = {props}, Bloom = {props}, Sky = {props}? }`; I apply it when the player changes place.

## Enemies

Keys and ids: `Config.Enemies` (4 regular kinds and 4 bosses per arena). `EnemyCatalog[key]` holds looks only (height, mesh and texture ids); hp, speed, damage, radius and attacks stay in Config. Regular kinds 6 to 8 rigid MeshParts, bosses up to about 20.

- `EnemyRig.new(key)`; `rig:play(clip)`; `rig:pose(rootCFrame, dt, parts, cframes)` appends to my BulkMoveTo arrays; `rig:flash(on)`; `rig:destroy()`. rootCFrame stands on the ground, front = -Z. Rigs are pooled: `rig:reset()`. Clips: `idle walk attack hit death spawn`; bosses also `roar slam charge rain summon intro`.
- `BossIntro.play(key, groundCFrame, options)`: client only, `Config.BossIntroSeconds` long, sets the local attribute `Cinematic` while it holds the camera, always gives it back. `options.onCue(name, position)` for sounds, `options.elapsed` for late starts; returns a skip function.
- `BossAura.attach(rig)` / `detach(rig)`: lasting aura during the fight.
- I own EnemyRenderer (snapshots, pooling, telegraph circles, spits, explosions) and call the above. Until a mesh loads, or if one fails, the block zombie is shown.

## Gear (game code thread)

`assets/Gear.rbxmx`: `Swords` and `Armors`, one Model per id in `Items`, loaded as `ReplicatedStorage.Gear`. The GUI may clone them into ViewportFrames (PrimaryPart set, front = -Z).
