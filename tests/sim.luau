--!strict
-- Testy zasad gry: lune run tests/sim.luau
-- Używają tylko publicznego API i stałego ziarna, bez przeszkód na mapie.
local process = require("@lune/process")
local Config = require("../src/shared/Config")
local Sim = require("../src/shared/Sim")
local Snapshot = require("../src/shared/Snapshot")
local Upgrades = require("../src/shared/Upgrades")

-- Balans gry często się zmienia, a tu sprawdzamy zasady, nie liczby. Dlatego testy
-- mają własne, stałe wartości. Prawdziwe wartości ocenia tests/balance.luau.
for _, upgrade in Upgrades.List do
	local base, raised = Upgrades.stats({}) :: any, Upgrades.stats({ [upgrade.id] = 1 }) :: any
	local changed = false
	for name, value in base do
		changed = changed or raised[name] ~= value
	end
	assert(changed, `ulepszenie {upgrade.id} nic nie zmienia`)
end
Config.Player.pickup = 9
Config.Player.respawnSeconds = 20
Config.Player.hurtSeconds = 0
Config.EnemyAttackSeconds = 0.8
Config.EnemyHpPerMinute = 0.4
Config.EnemyDamagePerMinute = 0.12
Config.StartEnemies = 0
Config.SpawnPerSecond = 0.9
Config.SpawnPerMinute = 0.4
Config.ExtraPlayerSpawn = 0.6
Config.ExtraPlayerEnemyHp = 0
Config.ExtraPlayerBossHp = 0.7
Config.Enemies.Walker.hp = 20
Config.Enemies.Walker.damage = 8
Config.Enemies.Runner.damage = 6
Config.Enemies.Boss.hp = 900
function Config.xpForLevel(level: number): number
	return 5 + (level - 1) * 5
end
function Upgrades.stats(levels: Upgrades.Levels): Upgrades.Stats
	local function lv(id: string): number
		return levels[id] or 0
	end
	local power = 1 + 0.25 * lv("damage")
	return {
		maxHp = Config.Player.hp + 25 * lv("hp"),
		speed = Config.Player.speed * (1 + 0.08 * lv("speed")),
		pickup = Config.Player.pickup * (1 + 0.4 * lv("pickup")),
		regen = lv("regen"),
		armor = 2 * lv("armor"),
		boltDamage = 10 * power,
		boltCooldown = 0.65 * 0.85 ^ lv("rate"),
		boltCount = 1 + lv("count"),
		boltPierce = lv("pierce"),
		bladeCount = lv("blades"),
		bladeRadius = 8,
		bladeDamage = 12 * power,
		auraRadius = if lv("aura") > 0 then 8 + 1.5 * lv("aura") else 0,
		auraDamage = 3 * lv("aura") * power,
	}
end

local DT = Config.StepSeconds
local spawnPerSecond, spawnPerMinute = Config.SpawnPerSecond, Config.SpawnPerMinute

local function rng(seed: number): () -> number
	local state = seed
	return function()
		state = (state * 48271) % 2147483647
		return state / 2147483647
	end
end

local function near(got: number, want: number, what: string, tolerance: number?)
	if math.abs(got - want) > (tolerance or 1e-6) then
		error(`{what}: jest {got}, powinno być {want}`, 2)
	end
end

local function same(got: any, want: any, what: string)
	if got ~= want then
		error(`{what}: jest {got}, powinno być {want}`, 2)
	end
end

local function count(map: { [any]: any }): number
	local n = 0
	for _ in map do
		n += 1
	end
	return n
end

local function levelSum(levels: Upgrades.Levels): number
	local n = 0
	for _, level in levels do
		n += level
	end
	return n
end

-- Runda bez samoczynnych fal: test sam wstawia wrogów.
local function quiet(seed: number?): Sim.Sim
	Config.SpawnPerSecond, Config.SpawnPerMinute = 0, 0
	return Sim.new(rng(seed or 7))
end

local function run(sim: Sim.Sim, seconds: number)
	for _ = 1, math.round(seconds / DT) do
		sim:step(DT)
	end
end

local function give(player: Sim.Player, levels: Upgrades.Levels)
	player.levels = levels
	player.stats = Upgrades.stats(levels)
end

-- Gracz nietykalny i bez pistoletu, żeby mierzyć jedną broń naraz.
local function dummy(sim: Sim.Sim, id: number, x: number, z: number): Sim.Player
	local player = sim:addPlayer(id, x, z)
	player.shield = math.huge
	player.boltTimer = math.huge
	return player
end

local nextGem = 100000
local function gem(sim: Sim.Sim, x: number, z: number, xp: number, heal: boolean?)
	nextGem += 1
	table.insert(sim.gems, { id = nextGem, x = x, z = z, xp = xp, heal = heal == true })
end

local function maxed(): Upgrades.Levels
	local levels = {}
	for _, upgrade in Upgrades.List do
		levels[upgrade.id] = upgrade.max
	end
	return levels
end

local tests: { { name: string, run: () -> () } } = {}
local function test(name: string, body: () -> ())
	table.insert(tests, { name = name, run = body })
end

-- Broń --------------------------------------------------------------------

test("pocisk zadaje obrażenia, zabija i zalicza zabójstwo strzelcowi", function()
	local sim = quiet()
	local shooter = sim:addPlayer(1, 0, 0)
	local far = sim:addPlayer(2, 140, 0)
	shooter.shield = math.huge
	local enemy = sim:spawnEnemy("Walker", 20, 0)
	sim:step(DT)
	same(#sim.events.shots, 1, "strzały")
	shooter.boltTimer = math.huge
	run(sim, 0.5)
	near(enemy.hp, 10, "życie po jednym trafieniu")
	same(#sim.events.ended, 1, "zakończone pociski")
	shooter.boltTimer = 0
	run(sim, 0.5)
	same(enemy.dead, true, "wróg martwy")
	same(#sim.enemies, 0, "wrogowie")
	same(shooter.kills, 1, "zabójstwa strzelca")
	same(far.kills, 0, "zabójstwa drugiego")
	same(#sim.events.kills, 1, "zdarzenia zabójstw")
end)

test("przebicie trafia dokładnie o tylu wrogów więcej", function()
	for pierce = 0, 2 do
		local sim = quiet()
		local player = sim:addPlayer(1, 0, 0)
		give(player, { pierce = pierce })
		local enemies = {}
		for i = 1, 4 do
			table.insert(enemies, sim:spawnEnemy("Walker", 16 + 5 * i, 0))
		end
		sim:step(DT)
		player.boltTimer = math.huge
		run(sim, 1.2)
		for i, enemy in enemies do
			near(enemy.hp, if i <= pierce + 1 then 10 else 20, `przebicie {pierce}, wróg {i}`)
		end
		same(#sim.bolts, 0, "pociski na końcu")
	end
end)

test("pocisk nie przeskakuje wroga przy długim kroku", function()
	local sim = quiet()
	local player = sim:addPlayer(1, 0, 0)
	local enemy = sim:spawnEnemy("Walker", 25, 0)
	sim:step(0.2)
	player.boltTimer = math.huge
	sim:step(0.2)
	sim:step(0.2)
	near(enemy.hp, 10, "życie")
end)

test("salwa: tyle pocisków, ile trzeba, także do jednego wroga", function()
	local sim = quiet()
	give(sim:addPlayer(1, 0, 0), { count = 4 })
	sim:spawnEnemy("Tank", 30, 0)
	sim:step(DT)
	same(#sim.events.shots, 5, "pociski")
end)

test("nowy pocisk nie celuje we wroga zabitego w tym samym kroku", function()
	local sim = quiet()
	local player = sim:addPlayer(1, 0, 0)
	player.shield = math.huge
	local first = sim:spawnEnemy("Walker", 3, 0)
	first.hp = 1
	sim:spawnEnemy("Walker", 0, 30)
	sim:step(DT)
	sim:takeEvents()
	player.boltTimer = 0
	sim:step(DT)
	same(first.dead, true, "pierwszy wróg martwy")
	local shot = sim.events.shots[1]
	assert(shot, "powinien paść strzał")
	near(shot.dz, 1, "kierunek na żywego wroga", 0.01)
end)

test("ostrza: rytm zależy od liczby ostrzy", function()
	for _, blades in { 1, 5 } do
		local sim = quiet()
		local player = dummy(sim, 1, 0, 0)
		give(player, { blades = blades })
		local boss = sim:spawnEnemy("Boss", 8, 0)
		run(sim, 10)
		local hits = (boss.maxHp - boss.hp) / player.stats.bladeDamage
		near(hits, 5 * blades, `trafienia przy {blades} ostrzach`, 0.11 * 5 * blades + 1)
	end
end)

test("aura rani co pół sekundy tylko w zasięgu", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	give(player, { aura = 1 })
	local boss = sim:spawnEnemy("Boss", 8, 0)
	local outside = sim:spawnEnemy("Walker", 0, 30)
	sim:step(DT)
	near(outside.hp, 20, "wróg poza aurą")
	run(sim, 10 - DT)
	near(boss.maxHp - boss.hp, 60, "obrażenia aury", 3.01)
	same(player.kills >= 1, true, "aura zalicza zabójstwo")
end)

test("mocniejsze pociski wzmacniają wszystkie bronie", function()
	local stats = Upgrades.stats({ damage = 4, aura = 1 })
	near(stats.boltDamage, 20, "pocisk")
	near(stats.bladeDamage, 24, "ostrze")
	near(stats.auraDamage, 6, "aura")
end)

-- XP i ulepszenia ---------------------------------------------------------

test("krzywa XP i kilka poziomów naraz", function()
	same(Config.xpForLevel(1), 5, "poziom 1")
	same(Config.xpForLevel(2), 10, "poziom 2")
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	gem(sim, 0, 0, 4)
	sim:step(DT)
	same(player.level, 1, "poziom przy 4 XP")
	same(sim:isPaused(), false, "pauza przy 4 XP")
	gem(sim, 0, 0, 28) -- razem 32 = 5 + 10 + 15 + 2
	sim:step(DT)
	same(player.level, 4, "poziom")
	same(player.xp, 2, "reszta XP")
	for i = 1, 3 do
		same(player.offerSerial, i, "numer oferty")
		same(sim:isPaused(), true, "pauza")
		same(sim:choose(1, 1), true, "wybór")
	end
	same(sim:isPaused(), false, "koniec pauzy")
	same(levelSum(player.levels), 3, "zdobyte ulepszenia")
end)

test("oferty: 3 różne, bez maksymalnych, na końcu apteczka", function()
	local random = rng(11)
	for _ = 1, 100 do
		local levels = {}
		for total = 0, 52 do
			local free = 0
			for _, upgrade in Upgrades.List do
				free += if (levels[upgrade.id] or 0) < upgrade.max then 1 else 0
			end
			local offer = Upgrades.roll(levels, random)
			if free == 0 then
				same(total, 52, "suma maksymalnych poziomów")
				same(table.concat(offer, ","), "heal", "oferta zapasowa")
				break
			end
			same(#offer, math.min(3, free), "długość oferty")
			local seen = {}
			for _, id in offer do
				assert(not seen[id], "powtórka w ofercie")
				seen[id] = true
				assert((levels[id] or 0) < Upgrades.ById[id].max, `{id} jest już na maksimum`)
			end
			levels[offer[1]] = (levels[offer[1]] or 0) + 1
		end
	end
end)

test("apteczka leczy do maksimum, a martwemu nie dodaje życia", function()
	local sim = quiet()
	local living, dead = dummy(sim, 1, 0, 0), dummy(sim, 2, 100, 0)
	give(living, maxed())
	give(dead, maxed())
	living.hp = living.stats.maxHp - 10
	sim:killPlayer(2)
	gem(sim, 0, 0, 5)
	sim:step(DT)
	same((dead.offer :: { string })[1], "heal", "oferta martwego")
	sim:choose(1, 1)
	sim:choose(2, 1)
	near(living.hp, living.stats.maxHp, "życie żywego")
	near(dead.hp, 0, "życie martwego")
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
	same(levelSum(player.levels), 0, "ulepszenia po śmieciach")
	same(sim:choose(1, 2), true, "dobry wybór")
	same(sim:choose(1, 2), false, "spóźniony drugi wybór")
	same(levelSum(player.levels), 1, "ulepszenia")
end)

test("solo: pauza bez limitu czasu zatrzymuje świat", function()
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
end)

test("drużyna: po limicie gra wybiera sama, także zaległe poziomy", function()
	local sim = quiet()
	local a, b = dummy(sim, 1, 0, 0), dummy(sim, 2, 50, 0)
	gem(sim, 0, 0, 30)
	sim:step(DT)
	run(sim, Config.CoopChoiceSeconds - 0.2)
	same(sim:isPaused(), true, "pauza przed limitem")
	run(sim, 0.4)
	same(sim:isPaused(), false, "pauza po limicie")
	same(levelSum(a.levels), 3, "ulepszenia A")
	same(levelSum(b.levels), 3, "ulepszenia B")
	-- Następna oferta musi dostać pełny czas od nowa.
	gem(sim, 0, 0, 20)
	sim:step(DT)
	run(sim, Config.CoopChoiceSeconds - 0.2)
	same(sim:isPaused(), true, "druga pauza")
end)

test("wyjście gracza z otwartą ofertą nie blokuje reszty", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	dummy(sim, 2, 50, 0)
	gem(sim, 0, 0, 5)
	sim:step(DT)
	sim:choose(1, 1)
	same(sim:isPaused(), true, "czekamy na drugiego")
	sim:removePlayer(2)
	same(sim:isPaused(), false, "pauza po wyjściu")
	local time = sim.time
	sim:step(DT)
	near(sim.time, time + DT, "czas płynie")
	same(sim:choose(2, 1), false, "wybór nieobecnego")
end)

test("wspólne XP i równy poziom dołączającego", function()
	for _, xp in { 3, 37, 500, 12000 } do
		local sim = quiet(xp)
		local a, b = dummy(sim, 1, 0, 0), dummy(sim, 2, 100, 0)
		sim:killPlayer(2)
		gem(sim, 0, 0, xp)
		sim:step(DT)
		same(b.level, a.level, "poziom martwego kolegi")
		same(b.xp, a.xp, "XP martwego kolegi")
		local late = sim:addPlayer(3, 0, 50)
		same(late.level, a.level, "poziom dołączającego")
		same(late.xp, a.xp, "XP dołączającego")
		same(late.offer, nil, "oferta dołączającego")
		same(late.owed, 0, "zaległe wybory dołączającego")
		same(levelSum(late.levels), math.min(52, late.level - 1), "ulepszenia dołączającego")
		for id, level in late.levels do
			assert(level <= Upgrades.ById[id].max, `{id} ponad maksimum`)
		end
		near(late.hp, late.stats.maxHp, "życie dołączającego")
	end
end)

test("słaby magnes najbliższego gracza nie blokuje mocnego", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	give(dummy(sim, 2, 30, 0), { pickup = 4 })
	gem(sim, 12, 0, 1)
	sim:step(DT)
	same(#sim.gems, 0, "kryształy")
	same(sim.events.gemsTaken[1].player, 2, "kto zebrał")
end)

-- Życie, śmierć, koniec rundy ---------------------------------------------

test("tarcza, obrażenia i pancerz (minimum 1)", function()
	local cases = { { "Walker", 0, 8 }, { "Walker", 3, 2 }, { "Runner", 3, 1 } }
	for _, case in cases do
		local kind, armor, want = case[1] :: string, case[2] :: number, case[3] :: number
		local sim = quiet()
		local player = sim:addPlayer(1, 0, 0)
		player.boltTimer = math.huge
		give(player, { armor = armor })
		sim:spawnEnemy(kind, 2, 0)
		sim:step(DT)
		near(player.hp, 100, "życie pod tarczą")
		player.shield = 0
		sim:step(DT)
		near(player.hp, 100 - want, `{kind}, pancerz {armor}`)
		sim:step(DT)
		near(player.hp, 100 - want, "przerwa między ciosami")
	end
end)

test("tłum bije po kolei, najsilniejszy pierwszy", function()
	Config.Player.hurtSeconds = 0.4
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	player.shield = 0
	sim:spawnEnemy("Runner", -2, 0)
	sim:spawnEnemy("Walker", 2, 0)
	sim:spawnEnemy("Runner", 0, 2)
	sim:step(DT)
	near(player.hp, 92, "pierwszy cios zadaje Walker")
	run(sim, 0.3)
	near(player.hp, 92, "przerwa po ciosie")
	run(sim, 0.2)
	near(player.hp, 86, "drugi cios zadaje Runner")
	Config.Player.hurtSeconds = 0
end)

test("regeneracja i większe zdrowie", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	give(player, { regen = 2 })
	player.hp = 50
	run(sim, 5)
	near(player.hp, 60, "regeneracja")
	run(sim, 60)
	near(player.hp, 100, "nie ponad maksimum")
	player.hp = 40
	player.offer = { "hp" }
	sim:choose(1, 1)
	near(player.stats.maxHp, 125, "maksimum")
	near(player.hp, 65, "życie rośnie razem z maksimum")
	gem(sim, 0, 0, 0, true)
	player.stats.regen = 0
	sim:step(DT)
	near(player.hp, 65 + Config.HealAmount, "apteczka z ziemi", 0.11)
end)

test("śmierć, jedna prośba o odrodzenie, odrodzenie", function()
	local sim = quiet()
	local a, b = dummy(sim, 1, 0, 0), dummy(sim, 2, 100, 0)
	give(b, { hp = 2 })
	sim:killPlayer(2)
	sim:killPlayer(2)
	same(#sim.events.died, 1, "zdarzenia śmierci")
	run(sim, Config.Player.respawnSeconds - 0.2)
	same(#sim.events.respawn, 0, "za wczesna prośba")
	run(sim, 10)
	same(#sim.events.respawn, 1, "liczba próśb")
	same(sim.events.respawn[1], 2, "kto się odradza")
	same(sim.result, nil, "żywy kolega gra dalej")
	sim:revive(2, 10, 20)
	same(b.alive, true, "żyje")
	near(b.hp, 150 * Config.Player.respawnHp, "życie po odrodzeniu")
	near(b.shield, Config.Player.shieldSeconds, "tarcza po odrodzeniu")
	same(b.x, 10, "miejsce")
	a.hp = 33
	sim:revive(1, 0, 0)
	near(a.hp, 33, "odrodzenie żywego nic nie robi")
	sim:takeEvents()
	sim:killPlayer(2)
	run(sim, Config.Player.respawnSeconds + 1)
	same(#sim.events.respawn, 1, "prośba po drugiej śmierci")
end)

test("przegrana dopiero, gdy wszyscy nie żyją", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	local b = sim:addPlayer(2, 100, 0)
	b.shield, b.boltTimer, b.hp = 0, math.huge, 5
	sim:killPlayer(1)
	run(sim, 1)
	same(sim.result, nil, "jeden żyje")
	sim:spawnEnemy("Walker", 102, 0)
	sim:step(DT)
	same(b.alive, false, "wróg zabił drugiego")
	near(b.hp, 0, "życie nie spada poniżej zera")
	same(sim.result, "lose", "wynik")
	local time = sim.time
	run(sim, 1)
	same(sim.time, time, "czas po końcu")
end)

test("wygrana dokładnie po RoundSeconds", function()
	local sim = quiet()
	dummy(sim, 1, 0, 0)
	sim.nextBoss = #Config.BossTimes + 1
	sim.time = Config.RoundSeconds - 1
	run(sim, 0.9)
	same(sim.result, nil, "przed czasem")
	run(sim, 0.2)
	same(sim.result, "win", "wynik")
	same(sim.time, Config.RoundSeconds, "czas")
end)

test("pusty serwer", function()
	local sim = quiet()
	run(sim, 1)
	same(sim.time, 0, "czas bez graczy")
	same(sim.result, nil, "wynik bez graczy")
	sim:addPlayer(1, 0, 0)
	sim:spawnEnemy("Walker", 20, 0)
	run(sim, 0.1) -- zostaje pocisk w locie
	sim:removePlayer(1)
	run(sim, 1)
	same(sim.result, nil, "wynik po wyjściu wszystkich")
	sim:removePlayer(1)
	sim:addPlayer(2, 0, 0)
	run(sim, 1)
	same(sim:playerCount(), 1, "gracze")
end)

test("pocisk gracza, który wyszedł, nie psuje gry", function()
	local sim = quiet()
	sim:addPlayer(1, 0, 0)
	dummy(sim, 2, 100, 0)
	local enemy = sim:spawnEnemy("Walker", 20, 0)
	sim:step(DT)
	sim:removePlayer(1)
	run(sim, 1)
	near(enemy.hp, 10, "pocisk doleciał")
end)

-- Limity ------------------------------------------------------------------

test("boss wchodzi nawet przy pełnej arenie", function()
	for i, bossTime in Config.BossTimes do
		local sim = quiet()
		dummy(sim, 1, 0, 0)
		dummy(sim, 2, 10, 0)
		sim.nextBoss = i
		for n = 1, Config.MaxEnemies do
			sim:spawnEnemy("Walker", 100 + n % 12 * 3.5, 100 + n // 12 * 3.5)
		end
		sim.time = bossTime - 1.5 * DT
		sim:step(DT)
		same(sim.events.boss, false, "za wcześnie")
		sim:step(DT)
		same(sim.events.boss, true, "zdarzenie bossa")
		same(#sim.enemies, Config.MaxEnemies, "limit wrogów")
		local boss = sim.enemies[#sim.enemies]
		same(boss.kind, "Boss", "rodzaj")
		near(boss.maxHp, 900 * (1 + 0.4 * sim.time / 60) * 1.7, "życie bossa dla dwóch graczy", 0.01)
		run(sim, 1)
		local bosses = 0
		for _, enemy in sim.enemies do
			bosses += if enemy.kind == "Boss" then 1 else 0
		end
		same(bosses, 1, "liczba bossów")
	end
end)

test("nadmiar kryształów łączy się bez straty XP", function()
	local sim = quiet()
	local player = dummy(sim, 1, 0, 0)
	give(player, { aura = 5, damage = 8 })
	player.stats.pickup = -1
	for _ = 1, 40 do
		for n = 1, 10 do
			sim:spawnEnemy(if n == 1 then "Tank" else "Walker", n, 5).hp = 1
		end
		run(sim, 0.6)
	end
	same(player.kills, 400, "zabójstwa")
	local xp, normal = 0, 0
	for _, item in sim.gems do
		xp += item.xp
		normal += if item.heal then 0 else 1
	end
	same(xp, 40 * (5 + 9), "XP na ziemi")
	assert(normal <= Config.MaxGems, `za dużo kryształów: {normal}`)
	assert(#sim.events.gemsChanged > 0, "brak zdarzeń łączenia")
end)

test("migawka: brzegi areny, zdrowie i rozmiar", function()
	local enemies = {}
	local half = Config.ArenaHalfSize
	for n = 1, Config.MaxEnemies do
		local def = Config.Enemies[({ "Walker", "Runner", "Tank", "Boss" })[n % 4 + 1]]
		local x = if n % 2 == 0 then half else -half
		table.insert(enemies, { id = 65535 - n, def = def, hp = n, maxHp = 120, x = x, z = -x + n / 7 * math.sign(x) })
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
		near(entry.health, enemies[i].hp / 120, "zdrowie", 1 / 255)
		assert(entry.health > 0, "żywy wróg ma pasek większy od zera")
	end
	local empty, none = Snapshot.read(Snapshot.write(3, {}))
	same(empty, 3, "numer pustej")
	same(#none, 0, "pusta migawka")
end)

-- Cała runda --------------------------------------------------------------

type Report = { kills: number, xp: number, peak: number, trace: string }

local function fullRound(seed: number, players: number, seconds: number, fight: boolean): Report
	Config.SpawnPerSecond, Config.SpawnPerMinute = spawnPerSecond, spawnPerMinute
	local random = rng(seed + 1)
	local sim = Sim.new(rng(seed))
	for id = 1, players do
		sim:addPlayer(id, id * 3, 0)
	end
	local xpByScale = {}
	for _, def in Config.Enemies do
		xpByScale[def.scale] = def.xp
	end
	local killedXp, kills, peak = 0, 0, 0
	local bossTimes, trace = {}, {}
	local steps = 0
	while not sim.result and sim.time < seconds do
		steps += 1
		assert(steps < seconds / DT * 3, "runda się nie kończy")
		for id, player in sim.players do
			player.shield = math.huge
			if not fight then
				player.boltTimer = math.huge
			end
			-- Gracze krążą, każdy po innym okręgu, aż do brzegów areny.
			local angle = sim.time * 0.15 + id * 1.6
			player.x, player.z = math.cos(angle) * (30 * id + 25), math.sin(angle) * (30 * id + 25)
			if player.offer then
				sim:choose(id, math.floor(random() * #player.offer) + 1)
			end
		end
		sim:step(DT)
		local events = sim:takeEvents()
		if events.boss then
			table.insert(bossTimes, sim.time)
		end
		for _, kill in events.kills do
			kills += 1
			killedXp += xpByScale[kill.scale]
		end
		assert(#sim.enemies <= Config.MaxEnemies, "za dużo wrogów")
		peak = math.max(peak, #sim.enemies)
		if steps % 20 == 0 then
			local seen, limit = {}, Config.ArenaHalfSize
			for _, enemy in sim.enemies do
				assert(not enemy.dead and enemy.hp > 0, "martwy wróg na liście")
				assert(not seen[enemy.id], "powtórzone id wroga")
				seen[enemy.id] = true
				assert(math.abs(enemy.x) <= limit and math.abs(enemy.z) <= limit, "wróg poza areną")
			end
			assert(buffer.len(Snapshot.write(steps, sim.enemies)) <= 1000, "za duży pakiet")
			local ground = 0
			for _, item in sim.gems do
				ground += item.xp
			end
			same(sim.totalXp + ground, killedXp, "bilans XP")
			table.insert(trace, `{#sim.enemies}:{kills}:{sim.totalXp}`)
		end
	end
	local credited = 0
	for _, player in sim.players do
		credited += player.kills
	end
	same(credited, kills, "suma zabójstw graczy")
	if seconds >= Config.RoundSeconds then
		same(sim.result, "win", "wynik rundy")
		same(#bossTimes, #Config.BossTimes, "liczba bossów")
		for i, time in bossTimes do
			near(time, Config.BossTimes[i], `czas bossa {i}`, DT + 0.001)
		end
	end
	return { kills = kills, xp = sim.totalXp, peak = peak, trace = table.concat(trace, " ") }
end

local summary = ""
test("cała runda czterech graczy: limity, bilans XP, bossowie, wygrana", function()
	local report = fullRound(42, 4, Config.RoundSeconds, true)
	assert(report.kills > 100, "podejrzanie mało zabójstw")
	summary = `Pełna runda na 4 graczy: {report.kills} zabitych, {report.xp} XP, najwięcej wrogów naraz: {report.peak}.`
end)

test("bez strzelania arena zapełnia się do limitu", function()
	same(fullRound(5, 4, Config.RoundSeconds, false).peak, Config.MaxEnemies, "szczyt")
end)

test("to samo ziarno daje tę samą rundę", function()
	local first, second = fullRound(9, 2, 90, true), fullRound(9, 2, 90, true)
	same(first.trace, second.trace, "przebieg")
	assert(count({ [first.trace] = true, [fullRound(10, 2, 90, true).trace] = true }) == 2, "ziarno nic nie zmienia")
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
if summary ~= "" then
	print(summary)
end
if failed > 0 then
	process.exit(1)
end
