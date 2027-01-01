--!strict
--!native
--!optimize 2
-- Cała logika rundy na jednej arenie: fale, wrogowie, bossowie, broń, XP i ulepszenia.
-- Celowo nie używa żadnych obiektów Robloxa, dzięki czemu można ją testować
-- poza Studio (tests/sim.luau). Serwer podaje pozycje graczy i odczytuje events.
-- Wszystkie pozycje są względem środka areny.
local Config = require("./Config")
local Navigation = require("./Navigation")
local Upgrades = require("./Upgrades")

export type Loadout = Upgrades.Loadout
export type Player = {
	id: number,
	x: number,
	z: number,
	yaw: number, -- jak w CFrame.Angles(0, yaw, 0), przód = -Z
	hp: number,
	alive: boolean,
	shield: number,
	hurtTimer: number,
	lastHurt: number, -- siła ciosu, po którym trwa hurtTimer
	deadFor: number,
	respawnAsked: boolean,
	loadout: Loadout,
	levels: Upgrades.Levels,
	stats: Upgrades.Stats,
	level: number,
	xp: number,
	owed: number,
	offer: { string }?,
	offerSerial: number,
	kills: number,
	swordTimer: number,
	boltTimer: number,
	auraTimer: number,
}
export type Enemy = {
	id: number,
	kind: string,
	def: Config.EnemyType,
	x: number,
	z: number,
	hp: number,
	maxHp: number,
	damage: number,
	attackTimer: number,
	strikeAt: number?, -- kiedy zaczęty cios dosięgnie `victim`
	victim: Player?,
	bladeTimers: { [number]: number },
	dead: boolean,
	summoned: boolean,
	busyUntil: number, -- stoi: rzuca, przygotowuje atak
	fuseAt: number?, -- wybuchowy: kiedy wybuchnie
	sees: boolean, -- plujący: czy ma gracza na linii strzału
	knockX: number,
	knockZ: number,
	knockFree: number,
	attackIndex: number, -- boss: ostatni atak z listy
	nextAttack: number,
	dashX: number,
	dashZ: number,
	dashLeft: number,
	-- Omijanie budynków; nieużywane, gdy nie ma przeszkód.
	class: number, -- klasa rozmiaru, w której wróg teraz się porusza
	chase: Player?, -- idzie prosto na tego gracza...
	aimX: number?, -- ...albo do tego punktu
	aimZ: number,
	lostSince: number?,
	lastX: number, -- pozycja na początku kroku
	lastZ: number,
	markX: number, -- wykrywanie zatoru: skąd i od kiedy wróg się nie ruszył
	markZ: number,
	markTime: number,
	ghostUntil: number,
	watchX: number, -- to samo na dłuższą metę: kto utknął na dobre, zostaje przeniesiony
	watchZ: number,
	watchTime: number,
}
export type Bolt = {
	id: number,
	owner: Player,
	x: number,
	z: number,
	dx: number,
	dz: number,
	life: number,
	pierce: number,
	range: number, -- ile zostało do ściany
	hit: { [Enemy]: boolean },
}
export type Gem = { id: number, x: number, z: number, xp: number, heal: boolean }
-- Zapowiedziane obrażenia: lądują w chwili `at`.
export type Hazard = {
	type: "slam" | "charge" | "rain" | "summon" | "spit",
	owner: Enemy,
	x: number,
	z: number,
	x2: number,
	z2: number,
	radius: number, -- "charge": pełna szerokość pasa
	at: number,
	damage: number,
}
export type Telegraph = { id: number, type: string, x: number, z: number, radius: number, x2: number, z2: number, seconds: number }
export type Events = {
	shots: { { id: number, x: number, z: number, dx: number, dz: number } },
	ended: { number },
	kills: { { id: number, kind: string, x: number, z: number, scale: number } },
	attacks: { number },
	swings: { { userId: number, yaw: number } },
	hits: { { id: number, damage: number, crit: boolean } },
	hurt: { { userId: number, damage: number } },
	telegraphs: { Telegraph },
	spits: { { x: number, z: number, tx: number, tz: number, seconds: number, radius: number } },
	explosions: { { x: number, z: number, radius: number } },
	money: { { x: number, z: number, amount: number, userId: number } },
	levelUp: { number },
	gemsAdded: { Gem },
	gemsChanged: { Gem },
	gemsTaken: { { gem: Gem, player: number } },
	died: { number },
	respawn: { number },
	bossSpawn: { id: number, kind: string, x: number, z: number }?,
	bossKilled: { { kind: string, wave: number } },
	waveStarted: number?,
	waveCleared: number?,
}
export type Options = {
	random: () -> number,
	arena: string,
	obstacles: { Navigation.Obstacle }?,
	bossSpawn: { x: number, z: number }?, -- domyślnie środek areny
}

local Sim = {}
Sim.__index = Sim

Sim.BoltSpeed = 70
Sim.BoltLife = 1
Sim.BoltRange = 60
Sim.BladeTurnSeconds = 2
Sim.SpitRadius = 4
Sim.ExplodeRadius = 8
Sim.FuseSeconds = 0.9
Sim.WaveHeal = 0.1 -- część zdrowia po zwykłej fali
Sim.BossHeal = 0.35 -- i po bossie

local BLADE_REACH = 1.8
local AURA_SECONDS = 0.5
local AIM_STEPS = 4 -- co ile kroków wróg wybiera drogę od nowa
local LOST_SECONDS = 3
local JAM_SECONDS = 1.5
local GHOST_SECONDS = 2
local BLOCKED_FIRE_SECONDS = 0.1
local MAX_HITS = 60 -- liczb obrażeń w jednym kroku

local BURSTS = 7
local BURST_SECONDS = 1.4
local STRIKE_SECONDS = 0.25 -- od początku ciosu do obrażeń
local RUSH_DISTANCE = 45 -- dalej wrogowie biegną szybciej
local HURRY_SECONDS = 15 -- tyle po ostatniej grupie cała fala przyspiesza
local FAR_DISTANCE = 75 -- a kto jest dalej niż tyle, pojawia się bliżej
local WATCH_SECONDS = 7

local KNOCK = 1.8
local KNOCK_SECONDS = 0.7

local SPIT_RANGE = 28
local SPIT_KEEP = 13
local SPIT_SECONDS = 2.8
local FUSE_DISTANCE = 5

local BITE_PART = 0.7 -- zwykły cios bossa; zapowiedziane ataki są mocniejsze
local SLAM_PART = 1.6
local CHARGE_PART = 1.5
local RAIN_PART = 1
local RAIN_RADIUS = 6
local SUMMON_RADIUS = 5
local DASH_SPEED = 100
local CHARGE_LENGTH = 52
local MAX_MINIONS = 14

local function newEvents(): Events
	return {
		shots = {},
		ended = {},
		kills = {},
		attacks = {},
		swings = {},
		hits = {},
		hurt = {},
		telegraphs = {},
		spits = {},
		explosions = {},
		money = {},
		levelUp = {},
		gemsAdded = {},
		gemsChanged = {},
		gemsTaken = {},
		died = {},
		respawn = {},
		bossSpawn = nil,
		bossKilled = {},
		waveStarted = nil,
		waveCleared = nil,
	}
end

function Sim.new(options: Options)
	local obstacles = options.obstacles
	assert(Config.Arenas[options.arena], "nieznana arena")
	return setmetatable({
		random = options.random,
		arena = Config.Arenas[options.arena],
		bossPoint = options.bossSpawn or { x = 0, z = 0 },
		nav = (if obstacles and #obstacles > 0 then Navigation.new(obstacles) else nil) :: Navigation.Navigation?,
		steps = 0,
		time = 0,
		result = nil :: "lose"?,
		players = {} :: { [number]: Player },
		enemies = {} :: { Enemy },
		bolts = {} :: { Bolt },
		gems = {} :: { Gem },
		hazards = {} :: { Hazard },
		events = newEvents(),
		hitEntries = {} :: { [Enemy]: { id: number, damage: number, crit: boolean } },
		-- Fale
		wave = 0,
		waveKills = 0,
		waveNeed = 0,
		fighting = false,
		waveTimer = 0, -- przerwa przed następną falą
		toSpawn = 0,
		burstSize = 0,
		burstTimer = 0,
		lastBurst = 0,
		relocateAt = 0,
		vacuum = false, -- po bossie wszystkie kryształy lecą do graczy
		boss = nil :: Enemy?,
		introLeft = 0,
		totalXp = 0,
		choiceTimer = 0,
		lastId = 0,
		lastEnemyId = 0,
	}, Sim)
end

export type Sim = typeof(Sim.new({ random = math.random, arena = "City" }))

function Sim.takeEvents(self: Sim): Events
	local events = self.events
	self.events = newEvents()
	table.clear(self.hitEntries)
	return events
end

function Sim.playerCount(self: Sim): number
	local n = 0
	for _ in self.players do
		n += 1
	end
	return n
end

function Sim.aliveCount(self: Sim): number
	local n = 0
	for _, player in self.players do
		if player.alive then
			n += 1
		end
	end
	return n
end

-- Czeka na wybór ulepszenia albo trwa wejście bossa.
function Sim.isPaused(self: Sim): boolean
	if self.introLeft > 0 then
		return true
	end
	for _, player in self.players do
		if player.offer then
			return true
		end
	end
	return false
end

local function newId(self: Sim): number
	self.lastId += 1
	return self.lastId
end

-- Osobny licznik: numer wroga ma w Snapshot 16 bitów, a same pociski mogą
-- zużyć tyle numerów w jednej rundzie.
local function newEnemyId(self: Sim): number
	self.lastEnemyId = self.lastEnemyId % 65535 + 1
	return self.lastEnemyId
end

-- XP i ulepszenia ---------------------------------------------------------

local function heal(player: Player, part: number)
	if player.alive then
		player.hp = math.min(player.stats.maxHp, player.hp + part * player.stats.maxHp)
	end
end

local function apply(player: Player, id: string)
	if id == "heal" then
		heal(player, Upgrades.HealPart)
		return
	end
	local before = player.stats.maxHp
	player.levels[id] = (player.levels[id] or 0) + 1
	player.stats = Upgrades.stats(player.levels, player.loadout)
	if player.alive then
		player.hp += player.stats.maxHp - before
	end
end

local function gainXp(player: Player, amount: number)
	player.xp += amount * player.loadout.exp
	while player.xp >= Config.xpForLevel(player.level) do
		player.xp -= Config.xpForLevel(player.level)
		player.level += 1
		player.owed += 1
	end
end

local function refreshOffer(self: Sim, player: Player)
	-- Karty nie zasłaniają wejścia bossa: czekają na jego koniec.
	if not player.offer and player.owed > 0 and self.introLeft <= 0 then
		player.owed -= 1
		player.offer = Upgrades.roll(player.levels, self.random)
		player.offerSerial += 1
	end
end

-- Zwraca true, jeśli wybór był prawidłowy. `index` pochodzi od klienta.
function Sim.choose(self: Sim, playerId: number, index: unknown): boolean
	local player = self.players[playerId]
	if not player or not player.offer or type(index) ~= "number" then
		return false
	end
	local id = player.offer[index]
	if not id then
		return false
	end
	player.offer = nil
	apply(player, id)
	refreshOffer(self, player)
	return true
end

-- XP jest wspólne: każdy kryształ liczy się całej drużynie (z mnożnikiem każdego gracza).
local function teamXp(self: Sim, amount: number)
	self.totalXp += amount
	for id, player in self.players do
		local level = player.level
		gainXp(player, amount)
		if player.level > level then
			table.insert(self.events.levelUp, id)
		end
		refreshOffer(self, player)
	end
end

-- Gracze ------------------------------------------------------------------

function Sim.addPlayer(self: Sim, id: number, x: number, z: number, loadout: Loadout?): Player
	local levels = {}
	local gear = table.clone(loadout or Upgrades.BaseLoadout)
	local stats = Upgrades.stats(levels, gear)
	local player: Player = {
		id = id,
		x = x,
		z = z,
		yaw = 0,
		hp = stats.maxHp,
		alive = true,
		shield = Config.Player.shieldSeconds,
		hurtTimer = 0,
		lastHurt = 0,
		deadFor = 0,
		respawnAsked = false,
		loadout = gear,
		levels = levels,
		stats = stats,
		level = 1,
		xp = 0,
		owed = 0,
		offer = nil,
		offerSerial = 0,
		kills = 0,
		swordTimer = 0,
		boltTimer = 0,
		auraTimer = 0,
	}
	self.players[id] = player
	-- Kto dołącza w trakcie, dostaje poziom drużyny z losowymi ulepszeniami,
	-- żeby reszta nie musiała czekać na jego wybory.
	gainXp(player, self.totalXp)
	while player.owed > 0 do
		player.owed -= 1
		apply(player, Upgrades.roll(player.levels, self.random)[1])
	end
	return player
end

-- Zmiana miecza, zbroi, stałych ulepszeń albo wzmocnień; procent zdrowia zostaje.
function Sim.setLoadout(self: Sim, id: number, loadout: Loadout)
	local player = self.players[id]
	if not player then
		return
	end
	local part = player.hp / player.stats.maxHp
	player.loadout = table.clone(loadout)
	player.stats = Upgrades.stats(player.levels, player.loadout)
	player.hp = part * player.stats.maxHp
end

function Sim.removePlayer(self: Sim, id: number)
	self.players[id] = nil
end

function Sim.killPlayer(self: Sim, id: number)
	local player = self.players[id]
	if player and player.alive then
		player.alive = false
		player.hp = 0
		player.deadFor = 0
		player.respawnAsked = false
		table.insert(self.events.died, id)
	end
end

function Sim.revive(self: Sim, id: number, x: number, z: number)
	local player = self.players[id]
	if player and not player.alive then
		player.alive = true
		player.x, player.z = x, z
		player.hp = player.stats.maxHp * Config.Player.respawnHp
		player.shield = Config.Player.shieldSeconds
	end
end

-- Po ciosie przez hurtSeconds liczy się tylko nadwyżka mocniejszego ciosu, więc
-- tłum bije po kolei, a drobne ugryzienie nie chroni przed uderzeniem bossa.
local function hurtPlayer(self: Sim, player: Player, damage: number)
	if not player.alive or player.shield > 0 then
		return
	end
	local dealt = math.max(1, damage * (1 - player.stats.defense))
	if player.hurtTimer > 0 then
		local extra = dealt - player.lastHurt
		if extra <= 0 then
			return
		end
		player.lastHurt = dealt
		dealt = extra
	else
		player.hurtTimer = Config.Player.hurtSeconds
		player.lastHurt = dealt
	end
	player.hp -= dealt
	table.insert(self.events.hurt, { userId = player.id, damage = math.ceil(dealt) })
	if player.hp <= 0 then
		self:killPlayer(player.id)
	end
end

local function nearestPlayer(self: Sim, x: number, z: number): (Player?, number)
	local best: Player? = nil
	local bestSquared = math.huge
	for _, player in self.players do
		if player.alive then
			local dx, dz = player.x - x, player.z - z
			local squared = dx * dx + dz * dz
			if squared < bestSquared then
				best, bestSquared = player, squared
			end
		end
	end
	return best, math.sqrt(bestSquared)
end

-- Pojawianie się wrogów ---------------------------------------------------

local function fitClass(nav: Navigation.Navigation, enemy: Enemy)
	enemy.class = Navigation.classFor(enemy.def.radius)
	while enemy.class > 1 and not nav:isClear(enemy.class, enemy.x, enemy.z) do
		enemy.class -= 1
	end
end

function Sim.spawnEnemy(self: Sim, kind: string, x: number, z: number): Enemy
	local def = Config.Enemies[kind]
	local nav = self.nav
	if nav and not nav:isClear(1, x, z) then
		local outX, outZ = nav:pushOut(Navigation.classFor(def.radius), x, z)
		if not outX then
			outX, outZ = nav:goal(1, { x = x, z = z, alive = true })
		end
		x, z = outX or x, if outX then outZ else z
	end
	local grown = math.max(self.wave, 1) - 1
	local hp = def.hp * self.arena.power * Config.HpPerWave ^ grown
	local extraHp = if def.style == "boss" then Config.ExtraPlayerBossHp else Config.ExtraPlayerEnemyHp
	hp *= 1 + extraHp * math.max(0, self:playerCount() - 1)
	local damage = def.damage * self.arena.power * Config.DamagePerWave ^ grown
	if self.arena.power == 1 and grown < Config.EasyStart.untilWave - 1 then
		damage *= Config.EasyStart.damage + (1 - Config.EasyStart.damage) * grown / (Config.EasyStart.untilWave - 1)
	end
	local enemy: Enemy = {
		id = newEnemyId(self),
		kind = kind,
		def = def,
		x = x,
		z = z,
		hp = hp,
		maxHp = hp,
		damage = damage,
		attackTimer = 0,
		strikeAt = nil,
		victim = nil,
		bladeTimers = {},
		dead = false,
		summoned = false,
		busyUntil = 0,
		fuseAt = nil,
		sees = false,
		knockX = 0,
		knockZ = 0,
		knockFree = 0,
		attackIndex = 0,
		nextAttack = self.time + 1.5,
		dashX = 0,
		dashZ = 0,
		dashLeft = 0,
		class = 1,
		chase = nil,
		aimX = nil,
		aimZ = 0,
		lostSince = nil,
		lastX = x,
		lastZ = z,
		markX = x,
		markZ = z,
		markTime = self.time,
		ghostUntil = 0,
		watchX = x,
		watchZ = z,
		watchTime = self.time,
	}
	if nav then
		fitClass(nav, enemy)
	end
	table.insert(self.enemies, enemy)
	return enemy
end

-- Miejsce w odległości min..max od losowego żywego gracza, z którego da się dojść.
-- `side`: kierunek, z którego nadchodzi cała grupa.
local function spawnPoint(self: Sim, kind: string, min: number, max: number, side: number?): (number, number)
	local nav = self.nav
	local class = Navigation.classFor(Config.Enemies[kind].radius)
	local alive = {}
	for _, player in self.players do
		if player.alive then
			table.insert(alive, player)
		end
	end
	local target = alive[math.floor(self.random() * #alive) + 1]
	if not target then
		return 0, 0
	end
	local limit = Config.ArenaHalfSize - 4
	local near = min * 0.8
	local bestX, bestZ, bestDistance = 0, 0, -1
	-- Przy ścianie punkt może wypaść za blisko gracza, więc próbujemy kilka razy.
	for try = 1, 8 do
		local angle = self.random() * 2 * math.pi
		if side and try <= 4 then
			angle = side + (self.random() - 0.5) * 1.6
		end
		local range = min + self.random() * (max - min)
		local x = math.clamp(target.x + math.cos(angle) * range, -limit, limit)
		local z = math.clamp(target.z + math.sin(angle) * range, -limit, limit)
		if nav then
			local outX, outZ = nav:pushOut(class, x, z)
			if not outX or not nav:route(class, outX, outZ, self.players, self.time) then
				continue
			end
			x, z = outX, outZ
		end
		local _, distance = nearestPlayer(self, x, z)
		if distance > bestDistance then
			bestX, bestZ, bestDistance = x, z, distance
		end
		if distance >= near then
			break
		end
	end
	if nav and bestDistance < near then
		local x, z = nav:randomNode(class, self.players, self.time, near, max, self.random)
		if x then
			return x, z
		end
	end
	return bestX, bestZ
end

-- Przenosi wroga, który utknął albo został daleko, bliżej graczy.
local function relocate(self: Sim, enemy: Enemy)
	enemy.x, enemy.z = spawnPoint(self, enemy.kind, Config.SpawnMinDistance, Config.SpawnMaxDistance)
	enemy.lastX, enemy.lastZ = enemy.x, enemy.z
	enemy.chase, enemy.aimX, enemy.lostSince = nil, nil, nil
	enemy.markX, enemy.markZ, enemy.markTime = enemy.x, enemy.z, self.time
	enemy.watchX, enemy.watchZ, enemy.watchTime = enemy.x, enemy.z, self.time
	enemy.strikeAt, enemy.dashLeft = nil, 0
	if self.nav then
		fitClass(self.nav, enemy)
	end
end

local function rollKind(self: Sim): string
	-- Kolejność z listy areny, żeby testy z tym samym ziarnem dawały ten sam wynik.
	local total = 0
	local kinds = self.arena.enemies
	for _, kind in kinds do
		local def = Config.Enemies[kind]
		if self.wave >= def.from then
			total += def.weight
		end
	end
	local roll = self.random() * total
	for _, kind in kinds do
		local def = Config.Enemies[kind]
		if self.wave >= def.from then
			roll -= def.weight
			if roll < 0 then
				return kind
			end
		end
	end
	return kinds[1]
end

-- Kryształy, pieniądze, śmierć wroga --------------------------------------

local function dropGem(self: Sim, x: number, z: number, xp: number, isHeal: boolean)
	if not isHeal and #self.gems >= Config.MaxGems then
		-- Za dużo kryształów na ziemi: dołóż XP do ostatniego zwykłego.
		for i = #self.gems, 1, -1 do
			local gem = self.gems[i]
			if not gem.heal then
				gem.xp += xp
				table.insert(self.events.gemsChanged, gem)
				return
			end
		end
	end
	local gem: Gem = { id = newId(self), x = x, z = z, xp = xp, heal = isHeal }
	table.insert(self.gems, gem)
	table.insert(self.events.gemsAdded, gem)
end

local killEnemy: (Sim, Enemy, Player?) -> ()

local function killBoss(self: Sim, boss: Enemy, by: Player?)
	self.boss = nil
	self.vacuum = true
	self.waveKills = 1
	table.clear(self.hazards)
	table.insert(self.events.bossKilled, { kind = boss.kind, wave = self.wave })
	-- Przywołani giną razem z bossem, więc fala nie ciągnie się dalej.
	for _, enemy in self.enemies do
		killEnemy(self, enemy, by)
	end
end

-- `by` = nil: wróg sam się wysadził, bez nagrody.
function killEnemy(self: Sim, enemy: Enemy, by: Player?)
	if enemy.dead then
		return
	end
	local def = enemy.def
	enemy.dead = true
	enemy.hp = 0
	table.insert(self.events.kills, { id = enemy.id, kind = enemy.kind, x = enemy.x, z = enemy.z, scale = def.height / 5.5 })
	if not enemy.summoned and def.style ~= "boss" then
		self.waveKills += 1
	end
	if by then
		by.kills += 1
		local worth = def.money * self.arena.money * Config.MoneyPerWave ^ self.wave
		for id, player in self.players do
			-- Losowe zaokrąglenie: małe premie też się liczą.
			local amount = math.floor(worth * player.loadout.money + self.random())
			if amount > 0 then
				table.insert(self.events.money, { x = enemy.x, z = enemy.z, amount = amount, userId = id })
			end
		end
		dropGem(self, enemy.x, enemy.z, def.xp, false)
		if def.style == "boss" or self.random() < Config.HealDropChance then
			local x = enemy.x + 2
			local nav = self.nav
			if nav and not (nav:isClear(1, x, enemy.z) and nav:isLineClear(1, enemy.x, enemy.z, x, enemy.z)) then
				x = enemy.x
			end
			dropGem(self, x, enemy.z, 0, true)
		end
	end
	if self.boss == enemy then
		killBoss(self, enemy, by)
	end
end

local function hurtEnemy(self: Sim, enemy: Enemy, damage: number, by: Player, crit: boolean)
	if enemy.dead then
		return
	end
	-- Kilka trafień tego samego wroga naraz to jedna liczba na ekranie.
	local entry = self.hitEntries[enemy]
	if entry then
		entry.damage += math.ceil(damage)
		entry.crit = entry.crit or crit
	elseif #self.events.hits < MAX_HITS then
		local new = { id = enemy.id, damage = math.ceil(damage), crit = crit }
		self.hitEntries[enemy] = new
		table.insert(self.events.hits, new)
	end
	enemy.hp -= damage
	if enemy.hp <= 0 then
		killEnemy(self, enemy, by)
	end
end

-- Trafienie z szansą na cios krytyczny.
local function strike(self: Sim, player: Player, enemy: Enemy, damage: number)
	local crit = self.random() < player.stats.critChance
	hurtEnemy(self, enemy, if crit then damage * player.stats.critDamage else damage, player, crit)
end

-- Fale --------------------------------------------------------------------

local function spawnBoss(self: Sim)
	local kind = Config.bossFor(self.arena.id, self.wave)
	local x, z = self.bossPoint.x, self.bossPoint.z
	local _, distance = nearestPlayer(self, x, z)
	-- Nie na głowie gracza ani na drugim końcu areny.
	if distance < 24 or distance > 70 then
		x, z = spawnPoint(self, kind, 32, 48)
	end
	local boss = self:spawnEnemy(kind, x, z)
	self.boss = boss
	self.introLeft = Config.BossIntroSeconds
	for i = #self.bolts, 1, -1 do
		table.insert(self.events.ended, self.bolts[i].id)
		self.bolts[i] = nil
	end
	self.events.bossSpawn = { id = boss.id, kind = kind, x = boss.x, z = boss.z }
end

local function startWave(self: Sim)
	self.wave += 1
	self.waveKills = 0
	self.fighting = true
	self.events.waveStarted = self.wave
	self.lastBurst = self.time
	if Config.isBossWave(self.wave) then
		self.waveNeed = 1
		self.toSpawn = 0
		spawnBoss(self)
		return
	end
	local scale = 1 + Config.ExtraPlayerEnemies * (self:playerCount() - 1)
	self.waveNeed = math.max(1, math.round(Config.waveSize(self.wave) * scale))
	self.toSpawn = self.waveNeed
	self.burstSize = math.ceil(self.waveNeed / BURSTS)
	self.burstTimer = 0
end

local function spawnBurst(self: Sim, dt: number)
	if self.toSpawn <= 0 then
		return
	end
	self.burstTimer -= dt
	if self.burstTimer > 0 then
		return
	end
	self.burstTimer += BURST_SECONDS
	local side = self.random() * 2 * math.pi
	local first = self.toSpawn == self.waveNeed
	for i = 1, math.min(self.burstSize, self.toSpawn, Config.MaxEnemies - #self.enemies) do
		local kind = rollKind(self)
		if first and i == 1 then
			-- Nowy rodzaj zawsze pokazuje się w swojej pierwszej fali.
			for _, other in self.arena.enemies do
				if Config.Enemies[other].from == self.wave then
					kind = other
				end
			end
		end
		self.toSpawn -= 1
		self:spawnEnemy(kind, spawnPoint(self, kind, Config.SpawnMinDistance, Config.SpawnMaxDistance, side))
	end
	self.lastBurst = self.time
end

local collectGems: (Sim, boolean) -> ()

local function runWaves(self: Sim, dt: number)
	if self.fighting then
		spawnBurst(self, dt)
		return
	end
	self.waveTimer -= dt
	if self.waveTimer > 1e-6 then
		return
	end
	if self.vacuum then
		self.vacuum = false
		collectGems(self, true)
		if self:isPaused() then
			return -- najpierw wybór ulepszeń, potem nowa fala
		end
	end
	startWave(self)
end

local function endWave(self: Sim)
	if not self.fighting or self.toSpawn > 0 or #self.enemies > 0 then
		return
	end
	self.fighting = false
	self.waveTimer = Config.WavePauseSeconds
	self.waveKills = self.waveNeed
	self.events.waveCleared = self.wave
	table.clear(self.hazards)
	for _, player in self.players do
		heal(player, if Config.isBossWave(self.wave) then Sim.BossHeal else Sim.WaveHeal)
	end
end

-- Zapowiedziane ataki -----------------------------------------------------

local function telegraph(
	self: Sim,
	owner: Enemy,
	kind: "slam" | "charge" | "rain" | "summon",
	x: number,
	z: number,
	radius: number,
	seconds: number,
	damage: number,
	x2: number?,
	z2: number?
)
	table.insert(self.hazards, {
		type = kind,
		owner = owner,
		x = x,
		z = z,
		x2 = x2 or x,
		z2 = z2 or z,
		radius = radius,
		at = self.time + seconds,
		damage = damage,
	})
	table.insert(self.events.telegraphs, {
		id = owner.id,
		type = kind,
		x = x,
		z = z,
		radius = radius,
		x2 = x2 or x,
		z2 = z2 or z,
		seconds = seconds,
	})
end

local function hurtCircle(self: Sim, x: number, z: number, radius: number, damage: number)
	for _, player in self.players do
		if (player.x - x) ^ 2 + (player.z - z) ^ 2 <= radius * radius then
			hurtPlayer(self, player, damage)
		end
	end
end

local function landHazards(self: Sim)
	local hazards = self.hazards
	for i = #hazards, 1, -1 do
		local hazard = hazards[i]
		if not hazard or self.time < hazard.at - 1e-6 then
			continue
		end
		table.remove(hazards, i)
		if hazard.type == "charge" then
			local dx, dz = hazard.x2 - hazard.x, hazard.z2 - hazard.z
			local length = math.sqrt(dx * dx + dz * dz)
			dx, dz = dx / length, dz / length
			for _, player in self.players do
				local rx, rz = player.x - hazard.x, player.z - hazard.z
				local along = rx * dx + rz * dz
				if along >= 0 and along <= length and math.abs(rx * dz - rz * dx) <= hazard.radius / 2 then
					hurtPlayer(self, player, hazard.damage)
				end
			end
			hazard.owner.dashX, hazard.owner.dashZ, hazard.owner.dashLeft = dx, dz, length
		elseif hazard.type == "summon" then
			if #self.enemies < Config.MaxEnemies then
				self:spawnEnemy(rollKind(self), hazard.x, hazard.z).summoned = true
			end
		else
			hurtCircle(self, hazard.x, hazard.z, hazard.radius, hazard.damage)
		end
	end
end

-- Jak daleko w danym kierunku zmieści się cały boss.
local function chargeLength(self: Sim, boss: Enemy, dx: number, dz: number): number
	local nav = self.nav
	local limit = Config.ArenaHalfSize - 2
	local best = 0
	for length = 4, CHARGE_LENGTH, 4 do
		local x, z = boss.x + dx * length, boss.z + dz * length
		if math.abs(x) > limit or math.abs(z) > limit then
			break
		end
		if nav and not (nav:isClear(boss.class, x, z) and nav:isLineClear(boss.class, boss.x, boss.z, x, z)) then
			break
		end
		best = length
	end
	return best
end

-- Zaczyna atak, jeśli ma teraz sens. Czas zapowiedzi zawsze starcza na ucieczkę.
local function startBossAttack(self: Sim, boss: Enemy, name: string, target: Player, distance: number, tempo: number): boolean
	local def = boss.def
	local random = self.random
	if name == "slam" then
		local radius = def.radius + 8
		if distance > radius + 9 then
			return false
		end
		-- Uderza przed siebie, w stronę gracza.
		local shift = math.min(distance, 9)
		local dx, dz = 0, 0
		if distance > 0.01 then
			dx, dz = (target.x - boss.x) / distance * shift, (target.z - boss.z) / distance * shift
		end
		local seconds = math.max(1.4 / tempo, 1.05)
		telegraph(self, boss, "slam", boss.x + dx, boss.z + dz, radius, seconds, boss.damage * SLAM_PART)
		boss.busyUntil = self.time + seconds + 0.4
	elseif name == "charge" then
		-- Szarżuje na najdalszego gracza, do którego ma prostą drogę.
		local bestDistance, bestX, bestZ, bestLength = 3, 0, 0, 0
		for _, player in self.players do
			local dx, dz = player.x - boss.x, player.z - boss.z
			local far = math.sqrt(dx * dx + dz * dz)
			if player.alive and far > bestDistance and far <= CHARGE_LENGTH + 8 then
				dx, dz = dx / far, dz / far
				local length = chargeLength(self, boss, dx, dz)
				if length >= math.max(math.min(far - 2, CHARGE_LENGTH), 8) then
					bestDistance, bestX, bestZ, bestLength = far, dx, dz, length
				end
			end
		end
		if bestLength == 0 then
			return false
		end
		local length = math.min(bestLength, bestDistance + 14)
		local seconds = math.max(1.2 / tempo, 0.9)
		telegraph(
			self,
			boss,
			"charge",
			boss.x,
			boss.z,
			2 * def.radius + 2,
			seconds,
			boss.damage * CHARGE_PART,
			boss.x + bestX * length,
			boss.z + bestZ * length
		)
		boss.busyUntil = self.time + seconds + length / DASH_SPEED + 0.5
	elseif name == "rain" then
		if distance > 90 then
			return false
		end
		local circles = if tempo > 1.3 then 6 else 4
		for _, player in self.players do
			if player.alive then
				for i = 1, circles do
					local x, z = player.x, player.z
					if i > 1 then
						local angle, range = random() * 2 * math.pi, 5 + random() * 13
						x += math.cos(angle) * range
						z += math.sin(angle) * range
					end
					-- Pierwszy krąg spada na gracza, następne coraz później.
					telegraph(self, boss, "rain", x, z, RAIN_RADIUS, 1.1 + 0.25 * (i - 1), boss.damage * RAIN_PART)
				end
			end
		end
		boss.busyUntil = self.time + 1.2
	else
		local living = 0
		for _, enemy in self.enemies do
			living += if enemy.summoned then 1 else 0
		end
		local free = math.min(MAX_MINIONS - living, Config.MaxEnemies - #self.enemies)
		local count = math.min(free, 4 + 2 * (self:playerCount() - 1))
		if count < 2 then
			return false
		end
		local turn = random() * 2 * math.pi
		local nav = self.nav
		for i = 1, count do
			local angle = turn + i / count * 2 * math.pi
			local range = def.radius + 6 + random() * 5
			local x, z = boss.x + math.cos(angle) * range, boss.z + math.sin(angle) * range
			local limit = Config.ArenaHalfSize - 4
			x, z = math.clamp(x, -limit, limit), math.clamp(z, -limit, limit)
			if nav and not (nav:isClear(1, x, z) and nav:isLineClear(1, boss.x, boss.z, x, z)) then
				x, z = boss.x, boss.z
			end
			telegraph(self, boss, "summon", x, z, SUMMON_RADIUS, 1.3, 0)
		end
		boss.busyUntil = self.time + 1.5
	end
	return true
end

local function bossTempo(boss: Enemy): number
	return 1 + 0.6 * (1 - boss.hp / boss.maxHp)
end

local function thinkBoss(self: Sim, boss: Enemy, target: Player, distance: number)
	local attacks = boss.def.attacks
	if not attacks or self.time < boss.nextAttack or self.time < boss.busyUntil or boss.dashLeft > 0 then
		return
	end
	local tempo = bossTempo(boss)
	for step = 1, #attacks do
		local index = (boss.attackIndex + step - 1) % #attacks + 1
		if startBossAttack(self, boss, attacks[index], target, distance, tempo) then
			boss.attackIndex = index
			boss.strikeAt = nil
			boss.nextAttack = boss.busyUntil + 2.4 / tempo
			return
		end
	end
	boss.nextAttack = self.time + 0.3
end

-- Ruch wrogów -------------------------------------------------------------

-- Wybiera, dokąd wróg ma iść: prosto na gracza albo drogą wokół budynków.
local function chooseAim(self: Sim, nav: Navigation.Navigation, enemy: Enemy, nearest: Player)
	local x, z = enemy.x, enemy.z
	enemy.chase, enemy.aimX = nil, nil
	local own = Navigation.classFor(enemy.def.radius)
	for class = own, 1, -1 do
		if nav:isClear(class, x, z) then
			local seen: Player? = nil
			local seenDistance = math.huge
			for _, player in self.players do
				if player.alive then
					local distance = math.sqrt((player.x - x) ^ 2 + (player.z - z) ^ 2)
					if distance < seenDistance then
						local goalX, goalZ = nav:goal(class, player)
						if goalX and nav:isLineClear(class, x, z, goalX, goalZ) then
							seen, seenDistance = player, distance
						end
					end
				end
			end
			if seen ~= nearest then
				local aimX, aimZ, length = nav:route(class, x, z, self.players, self.time)
				if aimX and length < seenDistance * 0.9 then
					enemy.class, enemy.aimX, enemy.aimZ = class, aimX, aimZ
					enemy.lostSince = nil
					return
				end
			end
			if seen then
				enemy.class, enemy.chase = class, seen
				enemy.lostSince = nil
				return
			end
		else
			-- Przeciśnięty wróg wraca do pełnego rozmiaru, gdy tylko ma gdzie.
			local outX, outZ = nav:pushOut(class, x, z)
			if outX and math.abs(outX - x) + math.abs(outZ - z) <= 2 * enemy.def.radius then
				local lower = class - 1
				while lower > 1 and not nav:isClear(lower, x, z) do
					lower -= 1
				end
				if
					lower >= 1
					and nav:isLineClear(lower, x, z, outX, outZ)
					and nav:route(class, outX, outZ, self.players, self.time)
				then
					enemy.class, enemy.aimX, enemy.aimZ = lower, outX, outZ
					enemy.lostSince = nil
					return
				end
			end
		end
	end

	-- Żadnej drogi (np. gracz jest w zamkniętym miejscu): po chwili wróg pojawia
	-- się od nowa tam, skąd może dojść.
	enemy.lostSince = enemy.lostSince or self.time
	if self.time - enemy.lostSince >= LOST_SECONDS then
		enemy.lostSince = nil
		relocate(self, enemy)
	end
end

local function walkAround(self: Sim, nav: Navigation.Navigation, enemy: Enemy, nearest: Player, speed: number, dt: number)
	local chase = enemy.chase
	local lostChase = chase and not (chase.alive and self.players[chase.id] == chase)
	if (self.steps + enemy.id) % AIM_STEPS == 0 or lostChase or not (chase or enemy.aimX or enemy.lostSince) then
		chooseAim(self, nav, enemy, nearest)
		chase = enemy.chase
	end
	local aimX, aimZ = enemy.aimX, enemy.aimZ
	if chase then
		aimX, aimZ = nav:goal(enemy.class, chase)
		if not aimX then
			aimX, aimZ = chase.x, chase.z
		end
	end
	if not aimX then
		return
	end
	local dx, dz = aimX - enemy.x, aimZ - enemy.z
	local distance = math.sqrt(dx * dx + dz * dz)
	local move = math.min(speed * dt, distance)
	if distance > 0 then
		enemy.x += dx / distance * move
		enemy.z += dz / distance * move
	end
	if not chase and distance - move < 0.1 then
		enemy.aimX = nil
	end
	-- Dwóch wrogów może się nawzajem spychać z wąskiego przejścia bez końca.
	-- Kto w drodze stoi za długo, przez chwilę przenika przez innych.
	if chase or math.abs(enemy.x - enemy.markX) + math.abs(enemy.z - enemy.markZ) > 2 then
		enemy.markX, enemy.markZ, enemy.markTime = enemy.x, enemy.z, self.time
	elseif self.time - enemy.markTime > JAM_SECONDS then
		enemy.markTime = self.time + GHOST_SECONDS
		enemy.ghostUntil = self.time + GHOST_SECONDS
	end
end

-- Po ruchu i rozpychaniu: wróg nigdy nie kończy kroku w ścianie ani za nią.
local function keepOutside(nav: Navigation.Navigation, enemy: Enemy)
	local oldX, oldZ = enemy.lastX, enemy.lastZ
	local class, x, z = enemy.class, enemy.x, enemy.z
	if nav:isClear(class, x, z) then
		if nav:isLineClear(class, oldX, oldZ, x, z) then
			return
		end
	else
		local outX, outZ = nav:pushOut(class, x, z)
		if outX and nav:isLineClear(class, oldX, oldZ, outX, outZ) then
			enemy.x, enemy.z = outX, outZ
			return
		end
	end
	if nav:isClear(class, x, oldZ) and nav:isLineClear(class, oldX, oldZ, x, oldZ) then
		enemy.z = oldZ
	elseif nav:isClear(class, oldX, z) and nav:isLineClear(class, oldX, oldZ, oldX, z) then
		enemy.x = oldX
	else
		enemy.x, enemy.z = oldX, oldZ
	end
end

local function walk(self: Sim, enemy: Enemy, target: Player, distance: number, speed: number, dt: number)
	if self.nav then
		walkAround(self, self.nav, enemy, target, speed, dt)
	elseif distance > 0 then
		local move = math.min(speed * dt, distance)
		enemy.x += (target.x - enemy.x) / distance * move
		enemy.z += (target.z - enemy.z) / distance * move
	end
end

-- Czy między wrogiem a graczem nie ma ściany.
local function seesPlayer(self: Sim, x: number, z: number, target: Player, distance: number): boolean
	local nav = self.nav
	if not nav or distance < 0.01 then
		return true
	end
	return nav:rayLength(x, z, (target.x - x) / distance, (target.z - z) / distance, distance) >= distance
end

local function moveSpitter(self: Sim, enemy: Enemy, target: Player, distance: number, speed: number, hurry: boolean, dt: number)
	if (self.steps + enemy.id) % AIM_STEPS == 0 then
		enemy.sees = distance <= SPIT_RANGE and seesPlayer(self, enemy.x, enemy.z, target, distance)
	end
	if not enemy.sees or distance > SPIT_RANGE then
		walk(self, enemy, target, distance, speed, dt)
		return
	end
	enemy.watchTime = self.time
	enemy.markTime = self.time
	if enemy.attackTimer <= 0 then
		enemy.attackTimer = SPIT_SECONDS * (0.85 + 0.3 * self.random())
		enemy.busyUntil = self.time + 0.5
		local seconds = 0.7 + distance / 45
		table.insert(self.events.attacks, enemy.id)
		table.insert(self.events.spits, {
			x = enemy.x,
			z = enemy.z,
			tx = target.x,
			tz = target.z,
			seconds = seconds,
			radius = Sim.SpitRadius,
		})
		table.insert(self.hazards, {
			type = "spit",
			owner = enemy,
			x = target.x,
			z = target.z,
			x2 = target.x,
			z2 = target.z,
			radius = Sim.SpitRadius,
			at = self.time + seconds,
			damage = enemy.damage,
		})
	elseif hurry then
		-- Pod koniec fali podchodzi, żeby gracz nie musiał go gonić.
		if distance > 8 then
			walk(self, enemy, target, distance, speed, dt)
		end
	elseif distance < SPIT_KEEP and distance > 0.01 then
		enemy.x -= (target.x - enemy.x) / distance * speed * 0.7 * dt
		enemy.z -= (target.z - enemy.z) / distance * speed * 0.7 * dt
	elseif distance > SPIT_RANGE - 4 then
		walk(self, enemy, target, distance, speed, dt)
	end
end

local function moveExploder(self: Sim, enemy: Enemy, target: Player, distance: number, speed: number, dt: number)
	local fuseAt = enemy.fuseAt
	if fuseAt then
		if self.time >= fuseAt - 1e-6 then
			table.insert(self.events.explosions, { x = enemy.x, z = enemy.z, radius = Sim.ExplodeRadius })
			killEnemy(self, enemy, nil)
			hurtCircle(self, enemy.x, enemy.z, Sim.ExplodeRadius, enemy.damage)
		end
	elseif distance <= FUSE_DISTANCE and target.shield <= 0 then
		enemy.fuseAt = self.time + Sim.FuseSeconds
		table.insert(self.events.attacks, enemy.id)
		-- Bez wpisu w hazards: wybuch przepada, gdy gracz zdąży go zabić.
		table.insert(self.events.telegraphs, {
			id = enemy.id,
			type = "slam",
			x = enemy.x,
			z = enemy.z,
			radius = Sim.ExplodeRadius,
			x2 = enemy.x,
			z2 = enemy.z,
			seconds = Sim.FuseSeconds,
		})
	elseif distance > FUSE_DISTANCE * 0.8 then
		walk(self, enemy, target, distance, speed, dt)
	end
end

local function moveMelee(self: Sim, enemy: Enemy, target: Player, distance: number, speed: number, dt: number)
	local reach = enemy.def.radius + Config.Player.radius
	if distance > reach * 0.8 then
		walk(self, enemy, target, distance, speed, dt)
	end
	if distance <= reach + 0.5 and enemy.attackTimer <= 0 and target.shield <= 0 and not enemy.strikeAt then
		enemy.attackTimer = Config.EnemyAttackSeconds
		enemy.strikeAt = self.time + STRIKE_SECONDS
		enemy.victim = target
		table.insert(self.events.attacks, enemy.id)
	end
end

local function dash(enemy: Enemy, dt: number)
	local move = math.min(DASH_SPEED * dt, enemy.dashLeft)
	enemy.dashLeft -= move
	enemy.x += enemy.dashX * move
	enemy.z += enemy.dashZ * move
	if enemy.dashLeft <= 0.01 then
		enemy.dashLeft = 0
		enemy.chase, enemy.aimX = nil, nil
	end
end

-- Cios zaczęty wcześniej: trafia, jeśli gracz nie zdążył odskoczyć.
local function landStrike(self: Sim, enemy: Enemy)
	local victim = enemy.victim
	enemy.strikeAt, enemy.victim = nil, nil
	if victim and victim.alive and self.players[victim.id] == victim then
		local reach = enemy.def.radius + Config.Player.radius + 1.5
		if (victim.x - enemy.x) ^ 2 + (victim.z - enemy.z) ^ 2 <= reach * reach then
			hurtPlayer(self, victim, enemy.damage * (if enemy.def.style == "boss" then BITE_PART else 1))
		end
	end
end

local function moveEnemies(self: Sim, dt: number)
	local enemies = self.enemies
	local limit = Config.ArenaHalfSize - 2
	local nav = self.nav
	self.steps += 1
	local waited = if self.toSpawn > 0 then 0 else self.time - self.lastBurst
	local hurry = waited > HURRY_SECONDS
	-- Im dłużej trwa końcówka fali, tym szybsi są ostatni.
	local rage = if hurry then math.min(1.3 + 0.01 * (waited - HURRY_SECONDS), 1.8) else 1

	for _, enemy in enemies do
		enemy.lastX, enemy.lastZ = enemy.x, enemy.z
		enemy.attackTimer -= dt
		if enemy.strikeAt and self.time >= enemy.strikeAt - 1e-6 then
			landStrike(self, enemy)
		end
		if enemy.knockX ~= 0 or enemy.knockZ ~= 0 then
			enemy.x += enemy.knockX * 0.4
			enemy.z += enemy.knockZ * 0.4
			enemy.knockX *= 0.6
			enemy.knockZ *= 0.6
			if math.abs(enemy.knockX) + math.abs(enemy.knockZ) < 0.05 then
				enemy.knockX, enemy.knockZ = 0, 0
			end
		end
		local target, distance = nearestPlayer(self, enemy.x, enemy.z)
		if enemy.dead or not target then
			continue
		end
		local style = enemy.def.style
		if enemy.dashLeft > 0 then
			dash(enemy, dt)
			continue
		end
		if style == "boss" then
			thinkBoss(self, enemy, target, distance)
		end
		if self.time < enemy.busyUntil then
			enemy.markTime, enemy.watchTime = self.time, self.time
			continue
		end

		local speed = enemy.def.speed
		if style == "boss" then
			speed *= bossTempo(enemy) * (if distance > RUSH_DISTANCE then 1.8 else 1)
		else
			speed *= math.max(rage, if distance > RUSH_DISTANCE then 1.6 else 1)
		end
		if style == "spit" then
			moveSpitter(self, enemy, target, distance, speed, hurry, dt)
		elseif style == "explode" then
			moveExploder(self, enemy, target, distance, speed, dt)
		else
			moveMelee(self, enemy, target, distance, speed, dt)
		end

		if distance < 20 or math.abs(enemy.x - enemy.watchX) + math.abs(enemy.z - enemy.watchZ) > 5 then
			enemy.watchX, enemy.watchZ, enemy.watchTime = enemy.x, enemy.z, self.time
		end
		local lost = self.time - enemy.watchTime > WATCH_SECONDS
			or (hurry and distance > FAR_DISTANCE and style ~= "boss")
		if lost and not enemy.dead and self.time >= self.relocateAt then
			self.relocateAt = self.time + 0.2 -- po jednym, bo szukanie miejsca kosztuje
			relocate(self, enemy)
		end
	end

	-- Rozpychanie, żeby wrogowie nie stali w jednym punkcie.
	local time = self.time
	for i = 1, #enemies do
		local a = enemies[i]
		local ax, az, ar = a.x, a.z, a.def.radius
		for j = i + 1, #enemies do
			local b = enemies[j]
			local dx, dz = b.x - ax, b.z - az
			local gap = ar + b.def.radius
			local squared = dx * dx + dz * dz
			if
				squared < gap * gap
				and time >= a.ghostUntil
				and time >= b.ghostUntil
				and a.dashLeft == 0
				and b.dashLeft == 0
			then
				local distance = math.sqrt(squared)
				if distance < 0.01 then
					dx, dz, distance = 0.01 * (i % 2 * 2 - 1), 0.01, 0.0141
				end
				local total = ar ^ 2 + b.def.radius ^ 2
				local push = (gap - distance) * 0.4 / distance
				local shareA = b.def.radius ^ 2 / total
				ax -= dx * push * shareA
				az -= dz * push * shareA
				b.x += dx * push * (1 - shareA)
				b.z += dz * push * (1 - shareA)
			end
		end
		a.x, a.z = ax, az
	end
	for _, enemy in enemies do
		enemy.x = math.clamp(enemy.x, -limit, limit)
		enemy.z = math.clamp(enemy.z, -limit, limit)
		if nav then
			keepOutside(nav, enemy)
		end
	end
end

-- Broń --------------------------------------------------------------------

-- Miecz tnie sam, gdy tylko ktoś jest w zasięgu przed graczem.
local function swingSword(self: Sim, player: Player): boolean
	local stats = player.stats
	local frontX, frontZ = -math.sin(player.yaw), -math.cos(player.yaw)
	local half = math.rad(stats.swordArc) / 2
	local targets: { Enemy } = {}
	for _, enemy in self.enemies do
		local dx, dz = enemy.x - player.x, enemy.z - player.z
		local radius = enemy.def.radius
		local reach = stats.swordReach + radius
		local squared = dx * dx + dz * dz
		if enemy.dead or squared > reach * reach then
			continue
		end
		local distance = math.sqrt(squared)
		if distance > radius then
			-- Wystarczy, że w łuk wchodzi brzeg wroga, nie jego środek.
			local angle = math.acos(math.clamp((dx * frontX + dz * frontZ) / distance, -1, 1))
			if angle - math.asin(radius / distance) > half then
				continue
			end
			local nav = self.nav
			local gap = distance - radius
			if nav and nav:rayLength(player.x, player.z, dx / distance, dz / distance, gap) < gap then
				continue
			end
		end
		table.insert(targets, enemy)
	end
	if #targets == 0 then
		return false
	end
	table.insert(self.events.swings, { userId = player.id, yaw = player.yaw })
	for _, enemy in targets do
		strike(self, player, enemy, stats.swordDamage)
		if not enemy.dead and enemy.def.style ~= "boss" and self.time >= enemy.knockFree then
			local dx, dz = enemy.x - player.x, enemy.z - player.z
			local distance = math.max(math.sqrt(dx * dx + dz * dz), 0.01)
			local push = KNOCK * math.min((1.6 / enemy.def.radius) ^ 2, 1) / distance
			enemy.knockX, enemy.knockZ = dx * push, dz * push
			enemy.knockFree = self.time + KNOCK_SECONDS
		end
	end
	heal(player, stats.lifesteal)
	return true
end

local function fire(self: Sim, player: Player): boolean
	-- Kolejne pociski w salwie lecą w kolejnych najbliższych wrogów.
	local targets = {}
	for _, enemy in self.enemies do
		local distance = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2)
		if not enemy.dead and distance <= Sim.BoltRange then
			table.insert(targets, { enemy = enemy, distance = distance })
		end
	end
	if #targets == 0 then
		return false
	end
	table.sort(targets, function(a, b)
		return a.distance < b.distance
	end)
	local nav = self.nav
	if nav then
		local visible = {}
		for _, target in targets do
			local dx = (target.enemy.x - player.x) / target.distance
			local dz = (target.enemy.z - player.z) / target.distance
			if target.distance < 0.01 or nav:rayLength(player.x, player.z, dx, dz, target.distance) >= target.distance then
				table.insert(visible, target)
				if #visible >= player.stats.boltCount then
					break
				end
			end
		end
		if #visible == 0 then
			player.boltTimer = BLOCKED_FIRE_SECONDS
			return false
		end
		targets = visible
	end
	local reach = Sim.BoltSpeed * Sim.BoltLife * 1.1
	for i = 1, player.stats.boltCount do
		local extra = (i - 1) // #targets
		local pick = targets[(i - 1) % #targets + 1]
		local target = pick.enemy
		local straight = math.atan2(target.z - player.z, target.x - player.x)
		local angle = straight
		-- Mniej wrogów niż pocisków: nadmiarowe lecą lekko w bok.
		angle += 0.12 * extra * (if extra % 2 == 0 then 1 else -1)
		local range = math.huge
		if nav then
			range = nav:rayLength(player.x, player.z, math.cos(angle), math.sin(angle), reach)
			if range < pick.distance then
				angle = straight
				range = nav:rayLength(player.x, player.z, math.cos(angle), math.sin(angle), reach)
			end
			if range >= reach then
				range = math.huge
			end
		end
		local bolt: Bolt = {
			id = newId(self),
			owner = player,
			x = player.x,
			z = player.z,
			dx = math.cos(angle),
			dz = math.sin(angle),
			life = Sim.BoltLife,
			pierce = player.stats.boltPierce,
			range = range,
			hit = {},
		}
		table.insert(self.bolts, bolt)
		table.insert(self.events.shots, { id = bolt.id, x = bolt.x, z = bolt.z, dx = bolt.dx, dz = bolt.dz })
	end
	return true
end

local function moveBolts(self: Sim, dt: number)
	for i = #self.bolts, 1, -1 do
		local bolt = self.bolts[i]
		local travel = math.min(Sim.BoltSpeed * dt, bolt.range)
		local gone = false
		-- Sprawdzamy cały odcinek przebyty w tym kroku, żeby nie przeskoczyć wroga.
		local touched = {}
		for _, enemy in self.enemies do
			if not enemy.dead and not bolt.hit[enemy] then
				local rx, rz = enemy.x - bolt.x, enemy.z - bolt.z
				local along = math.clamp(rx * bolt.dx + rz * bolt.dz, 0, travel)
				local ox, oz = rx - bolt.dx * along, rz - bolt.dz * along
				local reach = enemy.def.radius + 0.5
				if ox * ox + oz * oz <= reach * reach then
					table.insert(touched, { enemy = enemy, along = along })
				end
			end
		end
		table.sort(touched, function(a, b)
			return a.along < b.along
		end)
		for _, touch in touched do
			bolt.hit[touch.enemy] = true
			strike(self, bolt.owner, touch.enemy, bolt.owner.stats.boltDamage)
			if bolt.pierce <= 0 then
				gone = true
				break
			end
			bolt.pierce -= 1
		end
		bolt.x += bolt.dx * travel
		bolt.z += bolt.dz * travel
		bolt.life -= dt
		bolt.range -= travel
		if bolt.range <= 0 then
			gone = true
		end
		if gone or bolt.life <= 0 then
			table.remove(self.bolts, i)
			if gone then
				table.insert(self.events.ended, bolt.id)
			end
		end
	end
end

local function playerWeapons(self: Sim, player: Player, dt: number)
	local stats = player.stats
	player.swordTimer -= dt
	if player.swordTimer <= 0 then
		local late = math.max(player.swordTimer, -dt)
		player.swordTimer = if swingSword(self, player) then late + stats.swordSeconds else 0
	end

	if stats.boltCount > 0 then
		player.boltTimer -= dt
		if player.boltTimer <= 0 then
			local late = player.boltTimer
			player.boltTimer = 0
			if fire(self, player) then
				player.boltTimer = late + stats.boltCooldown
			end
		end
	end

	local auraHits = false
	if stats.auraRadius > 0 then
		player.auraTimer -= dt
		if player.auraTimer <= 0 then
			player.auraTimer += AURA_SECONDS
			auraHits = true
		end
	end

	if stats.bladeCount == 0 and not auraHits then
		return
	end
	for _, enemy in self.enemies do
		local distance = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2)
		if auraHits and distance <= stats.auraRadius + enemy.def.radius then
			hurtEnemy(self, enemy, stats.auraDamage, player, false)
		end
		-- Ostrza: wróg na torze obrywa tak często, jak mija go kolejne ostrze.
		if stats.bladeCount > 0 and math.abs(distance - stats.bladeRadius) <= BLADE_REACH + enemy.def.radius then
			if self.time >= (enemy.bladeTimers[player.id] or 0) then
				enemy.bladeTimers[player.id] = self.time + Sim.BladeTurnSeconds / stats.bladeCount
				strike(self, player, enemy, stats.bladeDamage)
			end
		end
	end
end

-- `all`: zbiera kryształy z całej areny (po bossie), apteczki zostają.
function collectGems(self: Sim, all: boolean)
	local xp = 0
	for i = #self.gems, 1, -1 do
		local gem = self.gems[i]
		local player, distance = nearestPlayer(self, gem.x, gem.z)
		-- Najbliższy gracz może mieć słaby magnes, więc sprawdzamy też pozostałych.
		if player and distance > player.stats.pickup and not (all and not gem.heal) then
			player = nil
			for _, other in self.players do
				local reach = other.stats.pickup
				if other.alive and (other.x - gem.x) ^ 2 + (other.z - gem.z) ^ 2 <= reach * reach then
					player = other
					break
				end
			end
		end
		if player then
			table.remove(self.gems, i)
			table.insert(self.events.gemsTaken, { gem = gem, player = player.id })
			if gem.heal then
				heal(player, Config.HealPart)
			else
				xp += gem.xp
			end
		end
	end
	if xp > 0 then
		teamXp(self, xp)
	end
end

-- Główny krok -------------------------------------------------------------

function Sim.step(self: Sim, dt: number)
	local count = self:playerCount()
	if self.result or count == 0 then
		return
	end

	if self:aliveCount() == 0 then
		self.result = "lose"
		return
	end

	if self.introLeft > 0 then
		self.introLeft = math.max(0, self.introLeft - dt)
		if self.introLeft < 1e-6 then
			self.introLeft = 0
			for _, player in self.players do
				player.shield = math.max(player.shield, 1)
				refreshOffer(self, player)
			end
		end
		return
	end

	if self:isPaused() then
		if count > 1 then
			self.choiceTimer += dt
			if self.choiceTimer >= Config.CoopChoiceSeconds then
				for id, player in self.players do
					while player.offer do
						self:choose(id, math.floor(self.random() * #player.offer) + 1)
					end
				end
			end
		end
		return
	end

	self.choiceTimer = 0
	self.time += dt

	runWaves(self, dt)
	if self:isPaused() then
		return
	end

	for id, player in self.players do
		if player.alive then
			player.shield = math.max(0, player.shield - dt)
			player.hurtTimer = math.max(0, player.hurtTimer - dt)
			heal(player, player.stats.regen * dt)
		else
			player.deadFor += dt
			if player.deadFor >= Config.Player.respawnSeconds and not player.respawnAsked then
				player.respawnAsked = true
				table.insert(self.events.respawn, id)
			end
		end
	end

	moveEnemies(self, dt)
	landHazards(self)
	moveBolts(self, dt)
	for _, player in self.players do
		if player.alive then
			playerWeapons(self, player, dt)
		end
	end
	for i = #self.enemies, 1, -1 do
		if self.enemies[i].dead then
			table.remove(self.enemies, i)
		end
	end
	collectGems(self, false)
	if self:aliveCount() == 0 then
		self.result = "lose"
		return
	end
	endWave(self)
end

return Sim
