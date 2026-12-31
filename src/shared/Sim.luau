--!strict
-- Cała logika rundy: wrogowie, broń, XP, ulepszenia, wygrana i przegrana.
-- Celowo nie używa żadnych obiektów Robloxa, dzięki czemu można ją testować
-- poza Studio (tests/sim.luau). Serwer podaje pozycje graczy i odczytuje events.
local Config = require("./Config")
local Navigation = require("./Navigation")
local Upgrades = require("./Upgrades")

export type Player = {
	id: number,
	x: number,
	z: number,
	hp: number,
	alive: boolean,
	shield: number,
	hurtTimer: number,
	deadFor: number,
	respawnAsked: boolean,
	levels: Upgrades.Levels,
	stats: Upgrades.Stats,
	level: number,
	xp: number,
	owed: number,
	offer: { string }?,
	offerSerial: number,
	kills: number,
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
	bladeTimers: { [number]: number },
	dead: boolean,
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
export type Events = {
	shots: { { id: number, x: number, z: number, dx: number, dz: number } },
	ended: { number },
	kills: { { x: number, z: number, scale: number } },
	gemsAdded: { Gem },
	gemsChanged: { Gem },
	gemsTaken: { { gem: Gem, player: number } },
	died: { number },
	respawn: { number },
	boss: boolean,
}

local Sim = {}
Sim.__index = Sim

Sim.BoltSpeed = 70
Sim.BoltLife = 1
Sim.BoltRange = 60
Sim.BladeTurnSeconds = 2

local BLADE_REACH = 1.8
local AURA_SECONDS = 0.5
local AIM_STEPS = 4 -- co ile kroków wróg wybiera drogę od nowa
local LOST_SECONDS = 3
local JAM_SECONDS = 1.5
local GHOST_SECONDS = 2
local BLOCKED_FIRE_SECONDS = 0.1

local function newEvents(): Events
	return {
		shots = {},
		ended = {},
		kills = {},
		gemsAdded = {},
		gemsChanged = {},
		gemsTaken = {},
		died = {},
		respawn = {},
		boss = false,
	}
end

-- `obstacles`: budynki jako prostokąty równoległe do osi; bez nich arena jest pusta.
function Sim.new(random: () -> number, obstacles: { Navigation.Obstacle }?)
	return setmetatable({
		random = random,
		nav = (if obstacles and #obstacles > 0 then Navigation.new(obstacles) else nil) :: Navigation.Navigation?,
		steps = 0,
		time = 0,
		result = nil :: ("win" | "lose")?,
		players = {} :: { [number]: Player },
		enemies = {} :: { Enemy },
		bolts = {} :: { Bolt },
		gems = {} :: { Gem },
		events = newEvents(),
		totalXp = 0,
		spawnBudget = Config.StartEnemies,
		nextBoss = 1,
		choiceTimer = 0,
		lastId = 0,
		lastEnemyId = 0,
	}, Sim)
end

export type Sim = typeof(Sim.new(math.random))

function Sim.takeEvents(self: Sim): Events
	local events = self.events
	self.events = newEvents()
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

function Sim.isPaused(self: Sim): boolean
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

local function apply(player: Player, id: string)
	if id == "heal" then
		if player.alive then
			player.hp = math.min(player.stats.maxHp, player.hp + 50)
		end
		return
	end
	local before = player.stats.maxHp
	player.levels[id] = (player.levels[id] or 0) + 1
	player.stats = Upgrades.stats(player.levels)
	if player.alive then
		player.hp += player.stats.maxHp - before
	end
end

local function gainXp(player: Player, amount: number)
	player.xp += amount
	while player.xp >= Config.xpForLevel(player.level) do
		player.xp -= Config.xpForLevel(player.level)
		player.level += 1
		player.owed += 1
	end
end

local function refreshOffer(self: Sim, player: Player)
	if not player.offer and player.owed > 0 then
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

-- XP jest wspólne: każdy kryształ liczy się całej drużynie.
local function teamXp(self: Sim, amount: number)
	self.totalXp += amount
	for _, player in self.players do
		gainXp(player, amount)
		refreshOffer(self, player)
	end
end

-- Gracze ------------------------------------------------------------------

function Sim.addPlayer(self: Sim, id: number, x: number, z: number): Player
	local levels = {}
	local stats = Upgrades.stats(levels)
	local player: Player = {
		id = id,
		x = x,
		z = z,
		hp = stats.maxHp,
		alive = true,
		shield = Config.Player.shieldSeconds,
		hurtTimer = 0,
		deadFor = 0,
		respawnAsked = false,
		levels = levels,
		stats = stats,
		level = 1,
		xp = 0,
		owed = 0,
		offer = nil,
		offerSerial = 0,
		kills = 0,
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

-- Wrogowie ----------------------------------------------------------------

function Sim.spawnEnemy(self: Sim, kind: string, x: number, z: number): Enemy
	local def = Config.Enemies[kind]
	local class = Navigation.classFor(def.radius)
	local nav = self.nav
	if nav then
		if not nav:isClear(1, x, z) then
			local outX, outZ = nav:pushOut(class, x, z)
			if not outX then
				outX, outZ = nav:goal(1, { x = x, z = z, alive = true })
			end
			x, z = outX or x, if outX then outZ else z
		end
		while class > 1 and not nav:isClear(class, x, z) do
			class -= 1
		end
	end
	local minutes = self.time / 60
	local hp = def.hp * (1 + Config.EnemyHpPerMinute * minutes)
	local extraHp = if kind == "Boss" then Config.ExtraPlayerBossHp else Config.ExtraPlayerEnemyHp
	hp *= 1 + extraHp * math.max(0, self:playerCount() - 1)
	local enemy: Enemy = {
		id = newEnemyId(self),
		kind = kind,
		def = def,
		x = x,
		z = z,
		hp = hp,
		maxHp = hp,
		damage = def.damage * (1 + Config.EnemyDamagePerMinute * minutes),
		attackTimer = 0,
		bladeTimers = {},
		dead = false,
		class = class,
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
	}
	table.insert(self.enemies, enemy)
	return enemy
end

local function nearestPlayer(self: Sim, x: number, z: number): (Player?, number)
	local best: Player? = nil
	local bestDistance = math.huge
	for _, player in self.players do
		if player.alive then
			local distance = math.sqrt((player.x - x) ^ 2 + (player.z - z) ^ 2)
			if distance < bestDistance then
				best, bestDistance = player, distance
			end
		end
	end
	return best, bestDistance
end

local function spawnPoint(self: Sim, kind: string): (number, number)
	local nav = self.nav
	local class = Navigation.classFor(Config.Enemies[kind].radius)
	local alive = {}
	for _, player in self.players do
		if player.alive then
			table.insert(alive, player)
		end
	end
	local target = alive[math.floor(self.random() * #alive) + 1]
	local limit = Config.ArenaHalfSize - 4
	local bestX, bestZ, bestDistance = 0, 0, -1
	-- Przy ścianie punkt może wypaść za blisko gracza, więc próbujemy kilka razy.
	for _ = 1, 8 do
		local angle = self.random() * 2 * math.pi
		local range = Config.SpawnMinDistance + self.random() * (Config.SpawnMaxDistance - Config.SpawnMinDistance)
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
		if distance >= Config.SpawnMinDistance * 0.8 then
			break
		end
	end
	local near = Config.SpawnMinDistance * 0.8
	if nav and bestDistance < near then
		local x, z = nav:randomNode(class, self.players, self.time, near, Config.SpawnMaxDistance, self.random)
		if x then
			return x, z
		end
	end
	return bestX, bestZ
end

local function rollKind(self: Sim): string
	-- Stała kolejność, żeby testy z tym samym ziarnem dawały ten sam wynik.
	local total = 0
	local order = { "Walker", "Runner", "Tank" }
	for _, kind in order do
		local def = Config.Enemies[kind]
		if self.time >= def.from then
			total += def.weight
		end
	end
	local roll = self.random() * total
	for _, kind in order do
		local def = Config.Enemies[kind]
		if self.time >= def.from then
			roll -= def.weight
			if roll < 0 then
				return kind
			end
		end
	end
	return "Walker"
end

local function spawnWave(self: Sim, dt: number)
	local bossTime = Config.BossTimes[self.nextBoss]
	if bossTime and self.time >= bossTime then
		self.nextBoss += 1
		-- Boss pojawia się nawet przy pełnej arenie: zastępuje zwykłego wroga.
		if #self.enemies >= Config.MaxEnemies then
			for i, enemy in self.enemies do
				if enemy.kind ~= "Boss" then
					enemy.dead = true
					table.remove(self.enemies, i)
					break
				end
			end
		end
		self:spawnEnemy("Boss", spawnPoint(self, "Boss"))
		self.events.boss = true
	end

	local rate = Config.SpawnPerSecond + Config.SpawnPerMinute * self.time / 60
	rate *= 1 + Config.ExtraPlayerSpawn * (self:playerCount() - 1)
	self.spawnBudget = math.min(self.spawnBudget + rate * dt, 10)
	while self.spawnBudget >= 1 and #self.enemies < Config.MaxEnemies do
		self.spawnBudget -= 1
		local kind = rollKind(self)
		self:spawnEnemy(kind, spawnPoint(self, kind))
	end
end

local function dropGem(self: Sim, x: number, z: number, xp: number, heal: boolean)
	if not heal and #self.gems >= Config.MaxGems then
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
	local gem: Gem = { id = newId(self), x = x, z = z, xp = xp, heal = heal }
	table.insert(self.gems, gem)
	table.insert(self.events.gemsAdded, gem)
end

local function hurtEnemy(self: Sim, enemy: Enemy, damage: number, by: Player)
	if enemy.dead then
		return
	end
	enemy.hp -= damage
	if enemy.hp > 0 then
		return
	end
	enemy.dead = true
	by.kills += 1
	table.insert(self.events.kills, { x = enemy.x, z = enemy.z, scale = enemy.def.scale })
	dropGem(self, enemy.x, enemy.z, enemy.def.xp, false)
	if enemy.kind == "Boss" or self.random() < Config.HealDropChance then
		local x = enemy.x + 2
		local nav = self.nav
		if nav and not (nav:isClear(1, x, enemy.z) and nav:isLineClear(1, enemy.x, enemy.z, x, enemy.z)) then
			x = enemy.x
		end
		dropGem(self, x, enemy.z, 0, true)
	end
end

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
		enemy.x, enemy.z = spawnPoint(self, enemy.kind)
		enemy.lastX, enemy.lastZ = enemy.x, enemy.z
		enemy.class = own
		while enemy.class > 1 and not nav:isClear(enemy.class, enemy.x, enemy.z) do
			enemy.class -= 1
		end
	end
end

local function walkAround(self: Sim, nav: Navigation.Navigation, enemy: Enemy, nearest: Player, dt: number)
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
	local move = math.min(enemy.def.speed * dt, distance)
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

local function moveEnemies(self: Sim, dt: number)
	local enemies = self.enemies
	local limit = Config.ArenaHalfSize - 2
	local nav = self.nav
	self.steps += 1
	-- W jednej chwili gracza trafia tylko najsilniejszy z wrogów, którzy go dosięgli.
	local attackers: { [Player]: Enemy } = {}
	for _, enemy in enemies do
		enemy.lastX, enemy.lastZ = enemy.x, enemy.z
		enemy.attackTimer = math.max(0, enemy.attackTimer - dt)
		local target, distance = nearestPlayer(self, enemy.x, enemy.z)
		if target then
			local reach = enemy.def.radius + Config.Player.radius
			if distance <= reach * 0.8 then
				-- Już dosięga gracza, więc stoi.
			elseif nav then
				walkAround(self, nav, enemy, target, dt)
			else
				local move = math.min(enemy.def.speed * dt, distance)
				enemy.x += (target.x - enemy.x) / distance * move
				enemy.z += (target.z - enemy.z) / distance * move
			end
			if distance <= reach + 0.5 and enemy.attackTimer == 0 and target.shield <= 0 and target.hurtTimer <= 0 then
				local other = attackers[target]
				if not other or enemy.damage > other.damage then
					attackers[target] = enemy
				end
			end
		end
	end
	for player, enemy in attackers do
		enemy.attackTimer = Config.EnemyAttackSeconds
		player.hurtTimer = Config.Player.hurtSeconds
		player.hp -= math.max(1, enemy.damage - player.stats.armor)
		if player.hp <= 0 then
			self:killPlayer(player.id)
		end
	end
	-- Rozpychanie, żeby wrogowie nie stali w jednym punkcie.
	for i = 1, #enemies do
		local a = enemies[i]
		for j = i + 1, #enemies do
			local b = enemies[j]
			local dx, dz = b.x - a.x, b.z - a.z
			local gap = a.def.radius + b.def.radius
			local squared = dx * dx + dz * dz
			if squared < gap * gap and self.time >= a.ghostUntil and self.time >= b.ghostUntil then
				local distance = math.sqrt(squared)
				if distance < 0.01 then
					dx, dz, distance = 0.01 * (i % 2 * 2 - 1), 0.01, 0.0141
				end
				local total = a.def.radius ^ 2 + b.def.radius ^ 2
				local push = (gap - distance) * 0.4 / distance
				local shareA = b.def.radius ^ 2 / total
				a.x -= dx * push * shareA
				a.z -= dz * push * shareA
				b.x += dx * push * (1 - shareA)
				b.z += dz * push * (1 - shareA)
			end
		end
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

local function fire(self: Sim, player: Player)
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
			hurtEnemy(self, touch.enemy, bolt.owner.stats.boltDamage, bolt.owner)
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
	player.boltTimer -= dt
	if player.boltTimer <= 0 then
		local late = player.boltTimer
		player.boltTimer = 0
		if fire(self, player) then
			player.boltTimer = late + stats.boltCooldown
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
			hurtEnemy(self, enemy, stats.auraDamage, player)
		end
		-- Ostrza: wróg na torze obrywa tak często, jak mija go kolejne ostrze.
		if stats.bladeCount > 0 and math.abs(distance - stats.bladeRadius) <= BLADE_REACH + enemy.def.radius then
			if self.time >= (enemy.bladeTimers[player.id] or 0) then
				enemy.bladeTimers[player.id] = self.time + Sim.BladeTurnSeconds / stats.bladeCount
				hurtEnemy(self, enemy, stats.bladeDamage, player)
			end
		end
	end
end

local function collectGems(self: Sim)
	local xp = 0
	for i = #self.gems, 1, -1 do
		local gem = self.gems[i]
		local player, distance = nearestPlayer(self, gem.x, gem.z)
		-- Najbliższy gracz może mieć słaby magnes, więc sprawdzamy też pozostałych.
		if player and distance > player.stats.pickup then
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
				player.hp = math.min(player.stats.maxHp, player.hp + Config.HealAmount)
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
	if self.time >= Config.RoundSeconds then
		self.time = Config.RoundSeconds
		self.result = "win"
		return
	end

	for id, player in self.players do
		if player.alive then
			player.shield = math.max(0, player.shield - dt)
			player.hurtTimer = math.max(0, player.hurtTimer - dt)
			player.hp = math.min(player.stats.maxHp, player.hp + player.stats.regen * dt)
		else
			player.deadFor += dt
			if player.deadFor >= Config.Player.respawnSeconds and not player.respawnAsked then
				player.respawnAsked = true
				table.insert(self.events.respawn, id)
			end
		end
	end

	spawnWave(self, dt)
	moveEnemies(self, dt)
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
	collectGems(self)
	if self:aliveCount() == 0 then
		self.result = "lose"
	end
end

return Sim
