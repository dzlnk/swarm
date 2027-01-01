--!strict
-- Testy zasad gry: lune run tests/sim.luau
-- Używają tylko publicznego API i stałego ziarna, bez przeszkód na mapie.
local process = require("@lune/process")
local Config = require("../src/shared/Config")
local Sim = require("../src/shared/Sim")
local Snapshot = require("../src/shared/Snapshot")
local Upgrades = require("../src/shared/Upgrades")

-- Najpierw prawdziwe liczby: każde ulepszenie coś zmienia i rośnie razem z zestawem.
for _, upgrade in Upgrades.List do
	local before, after = { bolts = 1 }, { bolts = 1 } :: Upgrades.Levels
	after[upgrade.id] = (after[upgrade.id] or 0) + 1
	local base, raised = Upgrades.stats(before) :: any, Upgrades.stats(after) :: any
	local changed = false
	for name, value in base do
		changed = changed or raised[name] ~= value
	end
	assert(changed, `ulepszenie {upgrade.id} nic nie zmienia`)
	assert(#upgrade.text <= 60, `za długi opis: {upgrade.id}`)
end

-- Balans często się zmienia, a tu sprawdzamy zasady, więc liczby są tu stałe.
Config.EasyStart.damage = 1
Config.Player.hp = 100
Config.Player.pickup = 9
Config.Player.respawnSeconds = 20
Config.Player.hurtSeconds = 0.6
Config.Player.swordReach = 9
Config.Player.swordArc = 150
Config.Player.swordSeconds = 0.5
Config.Player.critChance = 0
Config.EnemyAttackSeconds = 1
Config.HpPerWave = 1.05
Config.DamagePerWave = 1.03
Config.MoneyPerWave = 1.03
Config.HealDropChance = 0
Config.WavePauseSeconds = 2
Config.Enemies.Walker.hp = 20
Config.Enemies.Walker.damage = 8
Config.Enemies.Walker.money = 2
Config.Enemies.Runner.damage = 6
Config.Enemies.Brute.hp = 110
function Config.xpForLevel(level: number): number
	return 5 + (level - 1) * 5
end

local DT = Config.StepSeconds
local MAX_LEVELS = 0
for _, upgrade in Upgrades.List do
	MAX_LEVELS += upgrade.max
end

local function rng(seed: number): () -> number
	local state = seed
	return function()
		state = (state * 48271) % 2147483647
		return state / 2147483647
	end
end

local function near(got: number, want: number, what: string, tolerance: number?)
	if not (math.abs(got - want) <= (tolerance or 1e-6)) then
		error(`{what}: jest {got}, powinno być {want}`, 2)
	end
end

local function same(got: any, want: any, what: string)
	if got ~= want then
		error(`{what}: jest {got}, powinno być {want}`, 2)
	end
end

local function levelSum(levels: Upgrades.Levels): number
	local n = 0
	for _, level in levels do
		n += level
	end
	return n
end

local function gear(changes: { [string]: number }): Upgrades.Loadout
	local loadout = table.clone(Upgrades.BaseLoadout) :: any
	for name, value in changes do
		loadout[name] = value
	end
	return loadout
end

-- Runda bez samoczynnych fal: test sam wstawia wrogów.
local function quiet(seed: number?, arena: string?): Sim.Sim
	local sim = Sim.new({ random = rng(seed or 7), arena = arena or "City" })
	sim.waveTimer = math.huge
	return sim
end

-- Zaraz ruszy fala `wave`.
local function before(wave: number, seed: number?, arena: string?): Sim.Sim
	local sim = quiet(seed, arena)
	sim.wave, sim.waveTimer = wave - 1, 0
	return sim
end

local function run(sim: Sim.Sim, seconds: number)
	for _ = 1, math.round(seconds / DT) do
		sim:step(DT)
	end
end

local function give(player: Sim.Player, levels: Upgrades.Levels)
	player.levels = levels
	player.stats = Upgrades.stats(levels, player.loadout)
end

-- Gracz nietykalny i bez miecza, żeby mierzyć jedną broń naraz.
local function dummy(sim: Sim.Sim, id: number, x: number, z: number, loadout: Upgrades.Loadout?): Sim.Player
	local player = sim:addPlayer(id, x, z, loadout)
	player.shield = math.huge
	player.swordTimer = math.huge
	return player
end

local function still(enemy: Sim.Enemy): Sim.Enemy
	enemy.busyUntil = math.huge
	return enemy
end

local function killAll(sim: Sim.Sim, player: Sim.Player)
	for _, enemy in sim.enemies do
		enemy.x, enemy.z = player.x, player.z - 3
		enemy.hp = 0.001
	end
	player.swordTimer, player.yaw = 0, 0
	player.stats.swordReach = 20
	sim:step(DT)
	player.swordTimer = math.huge
end

local nextGem = 1000000
local function gem(sim: Sim.Sim, x: number, z: number, xp: number, isHeal: boolean?)
	nextGem += 1
	table.insert(sim.gems, { id = nextGem, x = x, z = z, xp = xp, heal = isHeal == true })
end

local tests: { { name: string, run: () -> () } } = {}
local function test(name: string, body: () -> ())
	table.insert(tests, { name = name, run = body })
end

-- Miecz -------------------------------------------------------------------

test("miecz: tnie sam, tylko w zasięgu i łuku przed graczem", function()
	-- yaw jak w CFrame.Angles(0, yaw, 0): 0 patrzy na -Z, pi/2 na -X.
	local cases = {
		{ 0, 0, -8, true },
		{ 0, 0, 8, false },
		{ 0, 0, -10.5, true }, -- brzeg wroga (promień 1,6)
		{ 0, 0, -10.7, false },
		{ math.pi / 2, -8, 0, true },
		{ math.pi / 2, 8, 0, false },
		{ -math.pi / 2, 8, 0, true },
		{ math.pi, 0, 8, true },
		{ 0, 7, -1, true }, -- 82°, ale brzeg wchodzi w łuk 75°
		{ 0, 7, 2, false },
	}
	for i, case in cases :: { { any } } do
		local sim = quiet()
		local player = dummy(sim, 1, 0, 0)
		player.yaw, player.swordTimer = case[1], 0
		local enemy = still(sim:spawnEnemy("Walker", case[2], case[3]))
		sim:step(DT)
		same(enemy.hp < 20, case[4], `przypadek {i}`)
		same(#sim.events.swings, if case[4] then 1 else 0, `zamach {i}`)
		same(#sim.events.hits, if case[4] then 1 else 0, `trafienie {i}`)
	end
end)

test("miecz: wszyscy w łuku, rytm, nagrody", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	local mate = dummy(sim, 2, 100, 0, gear({ money = 3 }))
	player.swordTimer = 0
	for i = -2, 2 do
		local enemy = still(sim:spawnEnemy("Walker", i * 3, -5))
		enemy.hp, enemy.knockFree = 1000, math.huge
	end
	sim:step(DT)
	same(#sim.events.hits, 5, "trafieni")
	same(sim.events.hits[1].damage, 10, "liczba obrażeń")
	run(sim, 5)
	same(#sim.events.swings, 11, "cięcia w 5 s")
	for _, enemy in sim.enemies do
		enemy.hp = 1
	end
	sim:takeEvents()
	run(sim, 0.5)
	same(player.kills, 5, "zabójstwa")
	same(mate.kills, 0, "zabójstwa kolegi")
	same(#sim.events.kills, 5, "zdarzenia")
	same(sim.events.kills[1].kind, "Walker", "rodzaj")
	same(#sim.events.money, 10, "pieniądze dla każdego gracza")
	for _, entry in sim.events.money do
		same(entry.amount // 1, entry.amount, "całe pieniądze")
		near(entry.amount, if entry.userId == 2 then 6 else 2, "kwota", 1)
	end
end)

test("odrzut: lekki, z przerwą, boss stoi", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	player.swordTimer = 0
	local walker = still(sim:spawnEnemy("Walker", 0, -5))
	local boss = still(sim:spawnEnemy("Butcher", 6, -4))
	walker.hp = 1e6
	run(sim, 0.5)
	assert(walker.z < -5.8 and walker.z > -8, `odrzut {walker.z}`)
	near(boss.z, -4, "boss", 0.2)
end)

test("krytyki i kradzież życia", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	give(player, { lifesteal = 4 })
	player.stats.critChance = 1
	player.hp = 50
	player.swordTimer = 0
	local a = still(sim:spawnEnemy("Brute", 0, -5))
	local b = still(sim:spawnEnemy("Brute", 5, -5))
	sim:step(DT)
	near(a.hp, 90, "krytyk")
	near(b.hp, 90, "krytyk")
	same(sim.events.hits[1].crit, true, "znacznik")
	near(player.hp, 51.6, "leczenie raz na cięcie")
end)

-- Pozostałe bronie --------------------------------------------------------

test("pociski dopiero z ulepszeniem", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	local enemy = still(sim:spawnEnemy("Walker", 20, 0))
	run(sim, 2)
	same(#sim.events.shots, 0, "strzały bez ulepszenia")
	give(player, { bolts = 1 })
	sim:step(DT)
	same(#sim.events.shots, 1, "strzał")
	run(sim, 0.5)
	near(enemy.hp, 13, "życie po trafieniu")
	same(#sim.events.ended, 1, "zakończone pociski")
end)

test("przebicie, salwa i długi krok", function()
	for pierce = 0, 2 do
		local sim = quiet()
		local player = dummy(sim, 1, 0, 0)
		give(player, { bolts = 1, pierce = pierce })
		local enemies = {}
		for i = 1, 4 do
			table.insert(enemies, still(sim:spawnEnemy("Brute", 16 + 6 * i, 0)))
		end
		sim:step(0.2)
		player.boltTimer = math.huge
		for _ = 1, 6 do
			sim:step(0.2)
		end
		for i, enemy in enemies do
			same(enemy.hp < 110, i <= pierce + 1, `przebicie {pierce}, wróg {i}`)
		end
		same(#sim.bolts, 0, "pociski na końcu")
	end
	local sim = quiet()
	give(dummy(sim, 1, 0, 0), { bolts = 5 })
	still(sim:spawnEnemy("Brute", 30, 0))
	sim:step(DT)
	same(#sim.events.shots, 5, "salwa do jednego wroga")
end)

test("ostrza i aura: rytm, zasięg, wspólna liczba obrażeń", function()
	for _, blades in { 1, 5 } do
		local sim = quiet()
		local player = dummy(sim, 1, 0, 0)
		give(player, { blades = blades })
		local boss = still(sim:spawnEnemy("Butcher", 8, 0))
		run(sim, 10)
		near((boss.maxHp - boss.hp) / 9, 5 * blades, `trafienia przy {blades}`, 0.55 * blades + 1)
	end
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	give(player, { aura = 1, blades = 1 })
	local boss = still(sim:spawnEnemy("Butcher", 8, 0))
	local outside = still(sim:spawnEnemy("Walker", 0, 30))
	sim:step(DT)
	near(outside.hp, 20, "poza aurą")
	same(#sim.events.hits, 1, "jedna liczba na wroga")
	near(boss.maxHp - boss.hp, 10.5, "ostrze i aura")
end)

test("ulepszenia rosną z zestawem", function()
	local small, big = Upgrades.stats({ damage = 4, bolts = 1, blades = 1, aura = 1 }), nil :: any
	big = Upgrades.stats({ damage = 4, bolts = 1, blades = 1, aura = 1 }, gear({ swordDamage = 1000, power = 5 }))
	for _, name in { "swordDamage", "boltDamage", "bladeDamage", "auraDamage" } do
		near(big[name], (small :: any)[name] * 500, name, 1e-3)
	end
	near(small.swordDamage, 20, "miecz")
	near(Upgrades.stats({ hp = 5 }, gear({ health = 900, healthMult = 3 })).maxHp, 6000, "zdrowie")
end)

-- XP i ulepszenia ---------------------------------------------------------

test("kilka poziomów naraz, mnożnik exp, levelUp", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	gem(sim, 0, 0, 4)
	sim:step(DT)
	same(sim:isPaused(), false, "pauza przy 4 XP")
	gem(sim, 0, 0, 28) -- razem 32 = 5 + 10 + 15 + 2
	sim:step(DT)
	same(player.level, 4, "poziom")
	same(player.xp, 2, "reszta XP")
	same(#sim.events.levelUp, 1, "levelUp")
	for i = 1, 3 do
		same(player.offerSerial, i, "numer oferty")
		same(sim:isPaused(), true, "pauza")
		same(sim:choose(1, 1), true, "wybór")
	end
	same(sim:isPaused(), false, "koniec pauzy")
	same(levelSum(player.levels), 3, "zdobyte ulepszenia")
	local other = quiet()
	local smart = dummy(other, 1, 0, 0, gear({ exp = 3 }))
	gem(other, 0, 0, 5)
	other:step(DT)
	same(smart.level, 3, "poziom z mnożnikiem 3")
end)

test("oferty: różne, bez maksymalnych, przebicie po pociskach, na końcu bez limitu", function()
	local random = rng(11)
	for _ = 1, 100 do
		local levels: Upgrades.Levels = {}
		local total = 0
		while true do
			local offer = Upgrades.roll(levels, random)
			if offer[1] == "might" then
				same(total, MAX_LEVELS, "suma maksymalnych poziomów")
				same(table.concat(offer, ","), "might,heal", "oferta zapasowa")
				break
			end
			assert(#offer >= 1 and #offer <= 3, "długość oferty")
			local seen = {}
			for _, id in offer do
				assert(not seen[id], "powtórka w ofercie")
				seen[id] = true
				assert((levels[id] or 0) < Upgrades.ById[id].max, `{id} jest już na maksimum`)
				assert(id ~= "pierce" or levels.bolts, "przebicie bez pocisków")
			end
			levels[offer[1]] = (levels[offer[1]] or 0) + 1
			total += 1
		end
	end
end)

test("choose odrzuca śmieci od klienta", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	same(sim:choose(1, 1), false, "wybór bez oferty")
	same(sim:choose(99, 1), false, "nieznany gracz")
	gem(sim, 0, 0, 5)
	sim:step(DT)
	local garbage: { any } = { 0 / 0, 1.5, 0, -1, 4, math.huge, -math.huge, "1", "damage", true, {}, buffer.create(1) }
	for _, value in garbage do
		same(sim:choose(1, value), false, `wybór {value}`)
	end
	same(sim:choose(1, nil), false, "wybór nil")
	same(sim:choose(1, 2), true, "dobry wybór")
	same(sim:choose(1, 2), false, "spóźniony drugi wybór")
	same(levelSum(player.levels), 1, "ulepszenia")
end)

test("pauza: solo bez limitu, w drużynie wybiera sama", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	local enemy = sim:spawnEnemy("Walker", 60, 0)
	gem(sim, 0, 0, 5)
	sim:step(DT)
	local time, x = sim.time, enemy.x
	run(sim, 120)
	same(sim:isPaused(), true, "pauza")
	same(sim.time, time, "czas")
	same(enemy.x, x, "wróg")

	local team = quiet()
	local a, b = dummy(team, 1, 0, 0), dummy(team, 2, 50, 0)
	gem(team, 0, 0, 30)
	team:step(DT)
	run(team, Config.CoopChoiceSeconds - 0.2)
	same(team:isPaused(), true, "pauza przed limitem")
	run(team, 0.4)
	same(team:isPaused(), false, "pauza po limicie")
	same(levelSum(a.levels) + levelSum(b.levels), 6, "ulepszenia")
	gem(team, 0, 0, 20)
	team:step(DT)
	run(team, Config.CoopChoiceSeconds - 0.2)
	same(team:isPaused(), true, "nowa oferta ma pełny czas")
	team:choose(1, 1)
	team:removePlayer(2)
	same(team:isPaused(), false, "wyjście z otwartą ofertą nie blokuje")
end)

test("wspólne XP i równy poziom dołączającego", function()
	for _, xp in { 3, 37, 500, 20000 } do
		local sim = quiet(xp)
		local a, b = dummy(sim, 1, 0, 0), dummy(sim, 2, 100, 0)
		sim:killPlayer(2)
		gem(sim, 0, 0, xp)
		sim:step(DT)
		same(b.level, a.level, "poziom martwego kolegi")
		local late = sim:addPlayer(3, 0, 50)
		same(late.level, a.level, "poziom dołączającego")
		same(late.xp, a.xp, "XP dołączającego")
		same(late.offer, nil, "oferta dołączającego")
		same(levelSum(late.levels), late.level - 1, "ulepszenia dołączającego")
		near(late.hp, late.stats.maxHp, "życie dołączającego")
	end
end)

test("kryształy: słaby magnes nie blokuje mocnego, nadmiar bez straty XP", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	give(dummy(sim, 2, 30, 0), { pickup = 3 })
	gem(sim, 12, 0, 1)
	sim:step(DT)
	same(sim.events.gemsTaken[1].player, 2, "kto zebrał")

	local crowd = quiet()
	local player = dummy(crowd, 1, 0, 0)
	give(player, { aura = 5, damage = 8 })
	player.stats.pickup = 0
	for _ = 1, 40 do
		for n = 1, 10 do
			crowd:spawnEnemy("Walker", n, 5).hp = 1
		end
		run(crowd, 0.6)
	end
	same(player.kills, 400, "zabójstwa")
	local xp = 0
	for _, item in crowd.gems do
		xp += item.xp
	end
	same(xp, 400, "XP na ziemi")
	same(#crowd.gems, Config.MaxGems, "liczba kryształów")
	assert(#crowd.events.gemsChanged > 0, "brak zdarzeń łączenia")
end)

-- Obrażenia gracza, śmierć ------------------------------------------------

test("cios: najpierw attacks, potem obrażenia minus obrona; można odskoczyć", function()
	local cases = { { 0, 8 }, { 0.25, 6 }, { 0.99, 1 } } -- obrona najwyżej 0,9, cios najmniej 1
	for _, case in cases do
		local sim = quiet()
		local player = dummy(sim, 1, 0, 0, gear({ defense = case[1] }))
		sim:spawnEnemy("Walker", 2, 0)
		run(sim, 1)
		near(player.hp, 100, "życie pod tarczą")
		player.shield = 0
		sim:step(DT)
		same(#sim.events.attacks, 1, "początek ciosu")
		near(player.hp, 100, "obrażenia nie od razu")
		run(sim, 0.4)
		near(player.hp, 100 - case[2], `obrona {case[1]}`)
		same(sim.events.hurt[1].damage, case[2], "zdarzenie hurt")
	end
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	player.shield = 0
	sim:spawnEnemy("Walker", 2, 0)
	sim:step(DT)
	player.x = -8
	run(sim, 0.4)
	near(player.hp, 100, "odskok")
end)

test("tłum bije po kolei, liczy się najsilniejszy", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	player.shield = 0
	for _, spot in { { "Runner", -2, 0 }, { "Walker", 2, 0 }, { "Runner", 0, 2 }, { "Runner", 0, -2 } } :: { { any } } do
		sim:spawnEnemy(spot[1], spot[2], spot[3])
	end
	run(sim, 0.5)
	near(player.hp, 92, "jeden cios Walkera zamiast czterech")
	run(sim, 3)
	assert(player.hp >= 100 - 8 * 6, `za szybkie obrażenia: {player.hp}`)
end)

test("regeneracja, apteczka i zmiana zestawu w procentach", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0, gear({ health = 9900 }))
	give(player, { regen = 5 })
	player.hp = 5000
	run(sim, 5)
	near(player.hp, 7000, "regeneracja", 0.01)
	player.stats.regen = 0
	player.hp = 1000
	gem(sim, 0, 0, 0, true)
	sim:step(DT)
	near(player.hp, 1000 + 1e4 * Config.HealPart, "apteczka z ziemi")
	player.hp = 5000
	sim:setLoadout(1, gear({ health = 19900 }))
	near(player.stats.maxHp, 20000, "nowe maksimum")
	near(player.hp, 10000, "ten sam procent")
	sim:setLoadout(99, gear({}))
	player.offer = { "hp" }
	sim:choose(1, 1)
	near(player.hp, 14000, "życie rośnie razem z maksimum")
	player.offer = { "heal" }
	sim:choose(1, 1)
	near(player.hp, 24000, "nie ponad maksimum")
	sim:killPlayer(1)
	player.offer = { "heal" }
	sim:choose(1, 1)
	near(player.hp, 0, "martwemu nie dodaje")
end)

test("śmierć, jedna prośba o odrodzenie, odrodzenie, przegrana", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	local b = dummy(sim, 2, 100, 0)
	sim:killPlayer(2)
	sim:killPlayer(2)
	same(#sim.events.died, 1, "zdarzenia śmierci")
	run(sim, Config.Player.respawnSeconds - 0.2)
	same(#sim.events.respawn, 0, "za wczesna prośba")
	run(sim, 10)
	same(#sim.events.respawn, 1, "liczba próśb")
	sim:revive(2, 10, 20)
	same(b.alive, true, "żyje")
	near(b.hp, 100 * Config.Player.respawnHp, "życie po odrodzeniu")
	near(b.shield, Config.Player.shieldSeconds, "tarcza po odrodzeniu")
	sim:killPlayer(1)
	run(sim, 1)
	same(sim.result, nil, "jeden żyje")
	b.shield, b.hp, b.swordTimer = 0, 5, math.huge
	sim:spawnEnemy("Walker", 12, 20)
	run(sim, 0.5)
	same(b.alive, false, "wróg zabił drugiego")
	near(b.hp, 0, "życie nie spada poniżej zera")
	same(sim.result, "lose", "wynik")
	local time = sim.time
	run(sim, 1)
	same(sim.time, time, "czas po końcu")
end)

test("pusta arena", function()
	local sim = quiet()
	run(sim, 1)
	same(sim.time, 0, "czas bez graczy")
	give(sim:addPlayer(1, 0, 0), { bolts = 1 })
	sim:spawnEnemy("Walker", 20, 0)
	run(sim, 0.1) -- zostaje pocisk w locie
	sim:removePlayer(1)
	run(sim, 1)
	same(sim.result, nil, "wynik po wyjściu wszystkich")
	sim:addPlayer(2, 0, 0)
	run(sim, 1)
	same(sim:playerCount(), 1, "gracze")
end)

-- Plujący i wybuchowy -----------------------------------------------------

test("plujący trzyma dystans, a plucie da się ominąć", function()
	for _, dodge in { false, true } do
		local sim = quiet()
		local player = dummy(sim, 1, 0, 0)
		local enemy = sim:spawnEnemy("Spitter", 45, 0)
		local spits = 0
		for _ = 1, 10 / DT do
			player.shield = 0
			sim:step(DT)
			local events = sim:takeEvents()
			for _, spit in events.spits do
				spits += 1
				near(spit.tx, player.x, "cel")
				assert(spit.seconds >= 0.7 and spit.seconds < 1.5, "czas lotu")
				if dodge then
					player.z += 6 -- mniej niż gracz przebiega w czasie lotu
				end
			end
		end
		assert(spits >= 2 and spits <= 5, `plucia: {spits}`)
		near(player.hp < 100 and 1 or 0, dodge and 0 or 1, "trafienie")
		assert(enemy.x > 12 and enemy.x < 29, `odległość {enemy.x}`)
	end
end)

test("wybuchowy: lont, ucieczka, bez nagrody; zabity w porę nie wybucha", function()
	local function start(): (Sim.Sim, Sim.Player, Sim.Enemy)
		local sim = quiet(7, "Inferno")
		local player = dummy(sim, 1, 0, 0, gear({ health = 1e6 }))
		player.shield = 0
		local enemy = sim:spawnEnemy("Bomber", 4, 0)
		sim:step(DT)
		same(#sim.events.telegraphs, 1, "zapowiedź")
		same(sim.events.telegraphs[1].id, enemy.id, "numer")
		return sim, player, enemy
	end
	local sim, player = start()
	run(sim, Sim.FuseSeconds + 0.1)
	same(#sim.events.explosions, 1, "wybuch")
	near(player.stats.maxHp - player.hp, Config.Enemies.Bomber.damage * Config.Arenas.Inferno.power, "obrażenia", 0.01)
	same(#sim.enemies, 0, "wróg zniknął")
	same(#sim.events.kills, 1, "zdarzenie dla renderera")
	same(#sim.events.money + player.kills + #sim.gems, 0, "bez nagrody")
	sim, player = start()
	player.x = -12
	run(sim, 1.2)
	near(player.hp, player.stats.maxHp, "ucieczka")
	local enemy
	sim, player, enemy = start()
	enemy.hp, player.swordTimer, player.yaw = 1, 0, -math.pi / 2
	run(sim, 1.5)
	same(#sim.events.explosions, 0, "zabity nie wybucha")
	same(player.kills, 1, "nagroda")
end)

-- Fale --------------------------------------------------------------------

test("fala: rozmiar, grupy w około 10 s, licznik, przerwa, leczenie", function()
	for _, wave in { 1, 24, 90 } do
		for players = 1, 4, 3 do
			local sim = before(wave)
			local player = dummy(sim, 1, 0, 0)
			for id = 2, players do
				dummy(sim, id, id * 4, 0)
			end
			sim:step(DT)
			same(sim.events.waveStarted, wave, "początek fali")
			local need = math.round(Config.waveSize(wave) * (1 + 0.6 * (players - 1)))
			same(sim.waveNeed, need, "rozmiar")
			run(sim, 1)
			assert(#sim.enemies < need, "nie wszyscy naraz")
			run(sim, 10)
			same(math.min(need, Config.MaxEnemies), #sim.enemies, "wszyscy po 11 s")
			while not sim.events.waveCleared do
				sim:takeEvents()
				player.hp = 50
				killAll(sim, player)
				sim.gems = {}
				for _, mate in sim.players do
					mate.offer, mate.owed = nil, 0
				end
				assert(sim.time < 60, "fala się nie kończy")
			end
			same(sim.events.waveCleared, wave, "koniec fali")
			same(sim.waveKills, need, "licznik")
			near(player.hp, 60, "leczenie po fali", 0.01)
			sim:takeEvents()
			run(sim, Config.WavePauseSeconds - 0.1)
			same(sim.events.waveStarted, nil, "przerwa")
			run(sim, 0.15)
			same(sim.events.waveStarted, wave + 1, "następna fala")
			same(sim.waveKills, 0, "nowy licznik")
		end
	end
end)

test("tylko wrogowie tej areny i od swojej fali, nowy zawsze na start", function()
	for arena, data in Config.Arenas do
		for _, wave in { 1, 4, 10, 15, 60 } do
			local sim = before(wave, wave, arena)
			dummy(sim, 1, 0, 0)
			run(sim, 12)
			local seen = {}
			for _, enemy in sim.enemies do
				seen[enemy.kind] = true
				assert(table.find(data.enemies, enemy.kind), `{enemy.kind} w {arena}`)
				assert(enemy.def.from <= wave, `{enemy.kind} za wcześnie`)
				near(enemy.maxHp, enemy.def.hp * data.power * Config.HpPerWave ^ (wave - 1), "życie", enemy.maxHp * 1e-9)
				near(enemy.damage, enemy.def.damage * data.power * Config.DamagePerWave ^ (wave - 1), "cios", enemy.damage * 1e-9)
			end
			for _, kind in data.enemies do
				assert(Config.Enemies[kind].from ~= wave or seen[kind], `brak nowego: {kind}`)
			end
		end
	end
end)

test("maruderzy sami przychodzą do gracza", function()
	local sim = before(10)
	local player = dummy(sim, 1, -140, -140)
	run(sim, 12)
	for i, enemy in sim.enemies do
		enemy.x, enemy.z = 140, 140 - i
	end
	player.shield = 0
	player.stats.maxHp, player.hp = 1e9, 1e9
	run(sim, 16)
	for _, enemy in sim.enemies do
		local distance = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2)
		assert(distance < 32, `{enemy.kind} został daleko: {distance}`)
	end
end)

test("pieniądze: arena, fala i premia gracza", function()
	local sim = quiet(5, "Inferno")
	sim.wave = 40
	local player = dummy(sim, 1, 0, 0, gear({ money = 2.5 }))
	still(sim:spawnEnemy("Burned", 0, -5))
	killAll(sim, player)
	near(sim.events.money[1].amount, 2 * Config.Arenas.Inferno.money * Config.MoneyPerWave ^ 40 * 2.5, "kwota", 1)
	-- Mała premia średnio się liczy mimo zaokrąglania.
	local poor = quiet(5)
	local one = dummy(poor, 1, 0, 0, gear({ money = 1.1 }))
	local sum = 0
	for _ = 1, 2000 do
		still(poor:spawnEnemy("Walker", 0, -5))
		killAll(poor, one)
		one.offer, one.owed = nil, 0
		for _, entry in poor:takeEvents().money do
			sum += entry.amount
		end
	end
	near(sum / 2000, 2.2, "średnia", 0.05)
end)

-- Bossowie ----------------------------------------------------------------

test("boss: co 25 fal, sam, wejście zatrzymuje grę, nagroda", function()
	for i, wave in { 25, 50, 75, 100, 125 } do
		local sim = before(wave)
		local player, mate = dummy(sim, 1, 0, 0), dummy(sim, 2, 5, 0)
		sim:step(DT)
		local spawned = sim.events.bossSpawn
		local boss = sim.boss
		assert(spawned and boss, "brak bossa")
		same(spawned.kind, ({ "Butcher", "Mutant", "Plague", "Titan", "Butcher" })[i], "rodzaj")
		same(spawned.id, boss.id, "numer")
		same(#sim.enemies, 1, "sam na początku")
		same(sim.waveNeed, 1, "waveNeed")
		near(boss.maxHp, boss.def.hp * Config.HpPerWave ^ (wave - 1) * (1 + Config.ExtraPlayerBossHp), "życie dla dwóch", 1e-3)
		assert(math.sqrt(boss.x ^ 2 + boss.z ^ 2) > 20, "za blisko gracza")
		same(sim:isPaused(), true, "wejście")
		near(sim.introLeft, Config.BossIntroSeconds, "czas wejścia")
		local x, time = boss.x, sim.time
		player.owed = 1 -- karta czeka na koniec wejścia
		run(sim, Config.BossIntroSeconds - 0.1)
		same(sim:isPaused(), true, "wejście trwa")
		same(player.offer, nil, "bez kart w trakcie wejścia")
		same(boss.x, x, "boss stoi")
		same(sim.time, time, "czas stoi")
		run(sim, 0.15)
		same(sim.introLeft, 0, "koniec wejścia")
		assert(player.offer, "karta po wejściu")
		sim:choose(1, 1)
		run(sim, 1)
		assert(boss.x ~= x or boss.busyUntil > sim.time, "boss rusza")
		sim:spawnEnemy("Walker", 60, 60).summoned = true
		gem(sim, 130, 130, 3)
		sim:takeEvents()
		player.offer, player.owed, mate.offer = nil, 0, nil
		killAll(sim, player)
		same(#sim.events.bossKilled, 1, "zdarzenie")
		same(sim.events.bossKilled[1].wave, wave, "fala")
		same(#sim.enemies, 0, "przywołani giną razem z nim")
		same(sim.events.waveCleared, wave, "koniec fali")
		same(sim.boss, nil, "pole boss")
		local xp = sim.totalXp
		for _ = 1, (Config.WavePauseSeconds + 0.2) / DT do
			while player.offer or mate.offer do
				sim:choose(1, 1)
				sim:choose(2, 1)
			end
			sim:step(DT)
		end
		assert(sim.totalXp >= xp + 3, "kryształy lecą do graczy")
		same(sim.wave, wave + 1, "następna fala")
	end
end)

test("boss blisko punktu startu, gdy ten jest wolny", function()
	local sim = Sim.new({ random = rng(3), arena = "Frost", bossSpawn = { x = 10, z = -40 } })
	sim.wave = 24
	dummy(sim, 1, 0, 0)
	sim:step(DT)
	local spawned = assert(sim.events.bossSpawn)
	same(spawned.kind, "Yeti", "rodzaj")
	same(spawned.z, -40, "miejsce")
end)

-- Uruchamia jeden atak i zwraca zapowiedzi.
local function attack(kind: string, name: string, distance: number, players: number?): (Sim.Sim, Sim.Player, Sim.Enemy, { Sim.Telegraph })
	local sim = quiet(4)
	local player = dummy(sim, 1, 0, 0, gear({ health = 1e6 }))
	for id = 2, players or 1 do
		dummy(sim, id, 20 * id, 10)
	end
	player.shield = 0
	local boss = sim:spawnEnemy(kind, distance, 0)
	boss.attackTimer = math.huge
	boss.nextAttack = 0
	boss.attackIndex = (table.find(boss.def.attacks :: any, name) :: number) - 1
	sim:step(DT)
	boss.nextAttack = math.huge
	local list = sim:takeEvents().telegraphs
	assert(#list > 0, `brak ataku {name}`)
	for _, item in list do
		same(item.type, name, "rodzaj zapowiedzi")
		same(item.id, boss.id, "numer")
	end
	return sim, player, boss, list
end

test("slam: obrażenia dokładnie po czasie, można wybiec", function()
	local sim, player, boss, list = attack("Titan", "slam", 8)
	local slam = list[1]
	run(sim, slam.seconds - 0.1)
	near(player.hp, player.stats.maxHp, "przed czasem")
	run(sim, 0.15)
	near(player.stats.maxHp - player.hp, boss.damage * 1.6, "trafienie", 1e-6)
	-- Najgorszy przypadek: gracz w środku koła ma czas reakcji i zdąży uciec.
	for _, kind in { "Butcher", "Titan", "Hellhound", "Overlord" } do
		for _, hp in { 1, 0.01 } do
			local fight = quiet()
			dummy(fight, 1, 0, 0)
			local other = fight:spawnEnemy(kind, 9, 0)
			other.hp *= hp
			other.nextAttack, other.attackIndex = 0, table.find(other.def.attacks :: any, "slam") :: number - 1
			fight:step(DT)
			local item = fight.events.telegraphs[1]
			assert(item.seconds - item.radius / Config.Player.speed >= 0.38, `{kind}: za mało czasu`)
		end
	end
end)

test("charge: prosta linia, boss przebiega, unik w bok", function()
	for _, dodge in { false, true } do
		local sim, player, boss, list = attack("Yeti", "charge", 30)
		local line = list[1]
		near(line.x, boss.x, "początek")
		assert(line.x2 < -5, "sięga za gracza")
		run(sim, line.seconds - 0.1)
		near(boss.x, line.x, "stoi do startu", 0.01)
		if dodge then
			player.z = 8
		end
		run(sim, 0.8)
		near(boss.x, line.x2, "koniec szarży", 0.5)
		same(player.hp < player.stats.maxHp, not dodge, "trafienie")
	end
end)

test("rain: kręgi wokół każdego gracza, unik; summon: zwykli wrogowie", function()
	for _, dodge in { false, true } do
		local sim, player, _, list = attack("Plague", "rain", 30, 3)
		same(#list, 12, "kręgi")
		local last = 0
		for _, circle in list do
			last = math.max(last, circle.seconds)
			assert(circle.seconds >= 1, "czas ucieczki")
		end
		if dodge then
			player.x = -60
		end
		run(sim, last + 0.1)
		same(player.hp < player.stats.maxHp, not dodge, "trafienie")
		same(#sim.hazards, 0, "wszystko spadło")
	end
	local sim, _, boss, list = attack("Mutant", "summon", 30)
	same(#list, 4, "miejsca")
	run(sim, 1.5)
	same(#sim.enemies, 5, "przywołani")
	for _, enemy in sim.enemies do
		assert(enemy == boss or (enemy.summoned and enemy.def.style ~= "boss"), "zwykły wróg")
	end
	same(sim.waveKills, 0, "nie liczą się do fali")
end)

test("śmierć bossa kasuje zapowiedziane ataki", function()
	local sim, player, boss = attack("Titan", "slam", 8)
	sim.boss = boss
	boss.hp, player.swordTimer, player.yaw = 1, 0, -math.pi / 2
	run(sim, 2)
	same(#sim.events.bossKilled, 1, "zabity")
	near(player.hp, player.stats.maxHp, "bez trafienia")
end)

test("boss używa wszystkich ataków i przyspiesza przy małym zdrowiu", function()
	for kind, def in Config.Enemies do
		if def.style ~= "boss" then
			continue
		end
		local counts = {}
		for i, part in { 1, 0.05 } do
			local sim = quiet(9)
			local player = dummy(sim, 1, 0, 0)
			local boss = sim:spawnEnemy(kind, 35, 0)
			boss.hp *= part
			counts[i] = 0
			local seen, last = {}, -1
			for step = 1, 60 / DT do
				-- Gracz krąży i co jakiś czas odskakuje.
				player.x, player.z = 25 * math.cos(step / 60), 25 * math.sin(step / 60)
				sim:step(DT)
				for _, item in sim:takeEvents().telegraphs do
					seen[item.type] = true
					if sim.time > last then
						counts[i] += 1
						last = sim.time
					end
				end
				same(boss.x == boss.x, true, "pozycja")
			end
			for _, name in def.attacks :: { string } do
				assert(seen[name], `{kind} nie użył {name}`)
			end
		end
		assert(counts[1] >= 10, `{kind}: za rzadkie ataki ({counts[1]})`)
		assert(counts[2] > counts[1] * 1.15, `{kind}: nie przyspiesza ({counts[1]} i {counts[2]})`)
	end
end)

-- Migawka i cała runda ----------------------------------------------------

test("migawka: brzegi areny, zdrowie, rozmiar, wszystkie rodzaje", function()
	local kinds, ids = {}, {}
	for kind, def in Config.Enemies do
		assert(not ids[def.id] and def.id <= 255, "numer rodzaju")
		ids[def.id] = kind
		table.insert(kinds, kind)
	end
	local enemies = {}
	local half = Config.ArenaHalfSize
	for n = 1, Config.MaxEnemies do
		local x = if n % 2 == 0 then half else -half
		table.insert(enemies, {
			id = 65535 - n,
			def = Config.Enemies[kinds[n % #kinds + 1]],
			hp = n * 1e6,
			maxHp = 120e6,
			x = x,
			z = -x + n / 7 * math.sign(x),
		})
	end
	enemies[1].hp = 0.001
	local data = Snapshot.write(4294967295, enemies)
	assert(buffer.len(data) <= 1000, `za duży pakiet: {buffer.len(data)}`)
	local sequence, entries = Snapshot.read(data)
	same(sequence, 4294967295, "numer")
	same(#entries, #enemies, "liczba")
	for i, entry in entries do
		same(entry.id, enemies[i].id, "id")
		same(entry.kind, enemies[i].def.id, "rodzaj")
		near(entry.x, enemies[i].x, "x", 0.0051)
		near(entry.z, enemies[i].z, "z", 0.0051)
		near(entry.health, enemies[i].hp / 120e6, "zdrowie", 1 / 255)
		assert(entry.health > 0, "żywy wróg ma pasek większy od zera")
	end
	local empty, none = Snapshot.read(Snapshot.write(3, {}))
	same(empty, 3, "numer pustej")
	same(#none, 0, "pusta migawka")
end)

local function fullRun(seed: number, arena: string, players: number, from: number, to: number): string
	local random = rng(seed + 1)
	local sim = Sim.new({ random = rng(seed), arena = arena })
	sim.wave = from - 1
	for id = 1, players do
		sim:addPlayer(id, id * 3, 0, gear({ power = 3 * Config.Arenas[arena].power * 1.05 ^ from }))
	end
	local kills, credited, steps, started = 0, 0, 0, 0
	local expected = from
	local trace = {}
	while sim.wave <= to do
		steps += 1
		assert(steps < 20 * 3000, `runda się nie kończy: fala {sim.wave}, wrogów {#sim.enemies}, wynik {sim.result}, pauza {sim:isPaused()}, czas {sim.time}`)
		for id, player in sim.players do
			player.hp, player.shield = player.stats.maxHp, 0.2
			local angle = sim.time * 0.15 + id * 1.6
			player.x, player.z = math.cos(angle) * (30 * id + 15), math.sin(angle) * (30 * id + 15)
			player.yaw = steps * 0.1
			if player.offer then
				sim:choose(id, math.floor(random() * #player.offer) + 1)
			end
		end
		sim:step(DT)
		local events = sim:takeEvents()
		if events.waveStarted then
			same(events.waveStarted, expected, "kolejność fal")
			started = sim.time
			kills = 0
		end
		kills += #events.kills
		if events.waveCleared then
			same(events.waveCleared, expected, "zakończona fala")
			expected += 1
			if Config.isBossWave(events.waveCleared) then
				same(#events.bossKilled, 1, "boss")
			else
				same(kills, sim.waveNeed, "zabici w fali")
			end
			table.insert(trace, `{sim.wave}:{math.round(sim.time)}:{sim.totalXp}`)
		end
		assert(sim.time - started < 200, `fala {sim.wave} stanęła`)
		assert(#sim.enemies <= Config.MaxEnemies, "za dużo wrogów")
		assert(#events.hits <= 60, "za dużo liczb obrażeń")
		if steps % 20 == 0 then
			local seen = {}
			for _, enemy in sim.enemies do
				assert(not enemy.dead and enemy.hp > 0, "martwy wróg na liście")
				assert(not seen[enemy.id], "powtórzone id wroga")
				seen[enemy.id] = true
				assert(math.abs(enemy.x) <= 150 and math.abs(enemy.z) <= 150, "wróg poza areną")
			end
			assert(buffer.len(Snapshot.write(steps, sim.enemies)) <= 1000, "za duży pakiet")
		end
	end
	for _, player in sim.players do
		credited += player.kills
	end
	assert(credited > 0, "nikt nic nie zabił")
	return table.concat(trace, " ")
end

test("fale po kolei na każdej arenie, także po setnej", function()
	fullRun(1, "City", 1, 1, 27)
	fullRun(2, "Frost", 4, 48, 52)
	fullRun(3, "Inferno", 2, 98, 126)
end)

test("to samo ziarno daje tę samą rundę", function()
	local first = fullRun(9, "Inferno", 2, 22, 26)
	same(first, fullRun(9, "Inferno", 2, 22, 26), "przebieg")
	assert(first ~= fullRun(10, "Inferno", 2, 22, 26), "ziarno nic nie zmienia")
end)

local failed = 0
for _, item in tests do
	local ok, message = pcall(item.run)
	if not ok then
		failed += 1
		print(`BŁĄD  {item.name}\n      {message}`)
	end
end
print(`Testy gry: {#tests - failed} z {#tests} w porządku.`)
if failed > 0 then
	process.exit(1)
end
