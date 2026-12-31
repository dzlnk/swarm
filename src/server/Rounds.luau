--!strict
-- Łączy Sim z Robloxem: gracze i ich postacie, lobby z portalami i rundy.
-- Każda arena, na której ktoś gra, ma własny Sim. Atrybuty i zdarzenia: docs/KONTRAKT.md.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Sim = require(Shared:WaitForChild("Sim"))
local Snapshot = require(Shared:WaitForChild("Snapshot"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))
local Economy = require(script.Parent:WaitForChild("Economy"))
local GemView = require(script.Parent:WaitForChild("GemView"))
local Profiles = require(script.Parent:WaitForChild("Profiles"))
local World = require(script.Parent:WaitForChild("World"))

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local EnemiesRemote = Remotes:WaitForChild("Enemies") :: UnreliableRemoteEvent
local FxRemote = Remotes:WaitForChild("Fx") :: RemoteEvent
local BossIntroRemote = Remotes:WaitForChild("BossIntro") :: RemoteEvent
local OfferRemote = Remotes:WaitForChild("Offer") :: RemoteEvent
local ResultsRemote = Remotes:WaitForChild("Results") :: RemoteEvent
local NoticeRemote = Remotes:WaitForChild("Notice") :: RemoteEvent

local STEP = Config.StepSeconds
local MAX_STEPS_PER_FRAME = 4
local MAX_FAILURES = 40
local FALL_Y = -20
local ARENA_MARGIN = 12
local LOST_SECONDS = 2
local LOBBY_SPEED = 26
local LOBBY_RESPAWN_SECONDS = 1.5
-- Pozycję postaci podaje klient, więc Sim przyjmuje ruch tylko trochę szybszy niż
-- bieg. Niewykorzystany zapas z tylu sekund pokrywa zacięcia sieci.
local SPEED_SLACK = 1.3
local LAG_SECONDS = 2
-- Postać upada kawałek na ziemię, więc wysocy gracze nie utkną w podłodze.
local REVIVE_Y = 4
-- Tuż po powrocie do lobby portal nie działa; potem trzeba na niego wejść od nowa.
local PORTAL_WAIT_SECONDS = 1.5
local PORTAL_MARGIN = 1
local PORTAL_HEIGHT = 9
local PORTAL_EVERY_STEPS = 3
local SLOW_SECONDS = 1
-- Pakiety z wrogami bywają gubione, więc po wyjściu z areny pustą listę wysyłamy kilka razy.
local EMPTY_SNAPSHOTS = 20

type Phase = "Lobby" | "Playing" | "Dead" | "Results"
type Ready = (x: number, z: number) -> ()
type Loadout = { [string]: number }

-- Z Sim używamy tylko tego; reszta pól jest jego sprawą.
type SimPlayer = {
	id: number,
	x: number,
	z: number,
	yaw: number,
	hp: number,
	alive: boolean,
	deadFor: number,
	respawnAsked: boolean?,
	levels: { [string]: number },
	stats: { maxHp: number, speed: number },
	level: number,
	xp: number,
	offer: { string }?,
	offerSerial: number,
	kills: number,
}
type Run = {
	arena: Config.Arena,
	origin: Vector3,
	sim: any,
	gems: GemView.GemView,
	failures: number,
	barred: { [number]: number }, -- kto wyszedł z trwającej rundy i do kiedy nie wróci
}
type Entry = {
	player: Player,
	slot: number,
	phase: Phase,
	run: Run?,
	resultsLeft: number,
	-- Dorobek bieżącej rundy.
	runMoney: number,
	cleared: number,
	bestBefore: number,
	countedKills: number,
	loot: { string },
	unlocked: string?,
	loadout: Loadout?,
	-- Portale: na którym gracz teraz stoi i od kiedy znowu działają.
	portal: BasePart?,
	portalReadyAt: number,
	emptySnapshots: number,
	-- Postać.
	humanoid: Humanoid?,
	root: BasePart?,
	diedConnection: RBXScriptConnection?,
	died: boolean,
	jumpPower: number,
	jumpHeight: number,
	-- Zamówione miejsce postaci; `pending` do chwili, gdy postać tam stanie.
	place: () -> CFrame,
	ready: Ready,
	pending: boolean,
	loading: boolean,
	deadFor: number,
	outsideFor: number,
	moveBudget: number,
	openOffer: number?,
	lastSerial: number,
}

local Rounds = {}

local entries: { [Player]: Entry } = {}
local runs: { [string]: Run } = {}
local sequence = 0
local clock = 0
local slowWait = 0
local portals: { { arena: string, part: BasePart } } = {}

local function setAttribute(target: Instance, name: string, value: any)
	if target:GetAttribute(name) ~= value then
		target:SetAttribute(name, value)
	end
end

local function notice(player: Player, kind: "info" | "good" | "bad", text: string)
	NoticeRemote:FireClient(player, kind, text)
end

-- Kłopot z zapisem lub nagrodą nie może zatrzymać kroku gry.
local lastWarning = -math.huge
local function guard(what: string, fn: (...any) -> ...any, ...: any): any
	local ok, result = xpcall(fn, debug.traceback, ...)
	if ok then
		return result
	end
	if clock - lastWarning > 1 then
		lastWarning = clock
		warn(`{what}: {result}`)
	end
	return nil
end

local function isInRun(entry: Entry, run: Run): boolean
	return entry.run == run and (entry.phase == "Playing" or entry.phase == "Dead")
end

local function simPlayerOf(entry: Entry): SimPlayer?
	local run = entry.run
	if run and isInRun(entry, run) then
		return run.sim.players[entry.player.UserId]
	end
	return nil
end

-- Postacie ----------------------------------------------------------------

local function nothing() end

local function isUsable(entry: Entry): boolean
	local humanoid, root = entry.humanoid, entry.root
	return humanoid ~= nil
		and root ~= nil
		and entry.player.Character ~= nil
		and not entry.died
		and humanoid.Health > 0
		and root:IsDescendantOf(workspace)
end

local function moveTo(entry: Entry, where: CFrame)
	local character = entry.player.Character
	local root = entry.root
	if not character or not root then
		error("brak postaci do przeniesienia")
	end
	root.AssemblyLinearVelocity = Vector3.zero
	character:PivotTo(where)
	entry.outsideFor = 0
end

local function settle(entry: Entry)
	local where = entry.place()
	moveTo(entry, where)
	entry.ready(where.X, where.Z)
	entry.pending = false
	entry.deadFor = 0
	entry.moveBudget = Config.Player.speed * SPEED_SLACK * LAG_SECONDS
end

local function dropCharacter(entry: Entry)
	if entry.diedConnection then
		entry.diedConnection:Disconnect()
		entry.diedConnection = nil
	end
	entry.humanoid = nil
	entry.root = nil
end

local function adoptCharacter(entry: Entry)
	local character = entry.player.Character
	if not character then
		error("postać się nie pojawiła")
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:WaitForChild("HumanoidRootPart", 5)
	if not humanoid or not root or not root:IsA("BasePart") then
		error("postać jest niekompletna")
	end
	dropCharacter(entry)
	entry.humanoid = humanoid
	entry.root = root
	entry.died = false
	entry.jumpPower = humanoid.JumpPower
	entry.jumpHeight = humanoid.JumpHeight
	entry.diedConnection = humanoid.Died:Once(function()
		if entry.humanoid ~= humanoid then
			return
		end
		entry.died = true
		local run = entry.run
		if run and simPlayerOf(entry) then
			run.sim:killPlayer(entry.player.UserId)
		end
	end)
end

-- Jedyna droga zmiany miejsca postaci. LoadCharacterAsync czeka, więc na gracza
-- działa najwyżej jedna pętla, a po wczytaniu liczy się ostatnie zamówienie.
local function requestSpawn(entry: Entry, place: () -> CFrame, ready: Ready)
	entry.place = place
	entry.ready = ready
	entry.pending = true
	if entry.loading then
		return
	end
	if isUsable(entry) and pcall(settle, entry) then
		return
	end
	entry.loading = true
	local player = entry.player
	task.spawn(function()
		local delay = 1
		while entry.pending and entries[player] == entry do
			local ok, problem = xpcall(function()
				player:LoadCharacterAsync()
				if entries[player] ~= entry then
					return
				end
				adoptCharacter(entry)
				if entries[player] == entry then
					settle(entry)
				end
			end, debug.traceback)
			if not ok and entries[player] == entry then
				warn(`Nie udało się wczytać postaci {player.Name}: {problem}`)
				task.wait(delay)
				delay = math.min(delay * 2, 8)
			end
		end
		entry.loading = false
		if entries[player] ~= entry then
			dropCharacter(entry)
			if player.Character then
				player.Character:Destroy()
			end
		end
	end)
end

local function placeInLobby(entry: Entry)
	entry.portal = nil
	requestSpawn(entry, function()
		return World.getLobbySpawn(entry.slot)
	end, function()
		entry.portalReadyAt = clock + PORTAL_WAIT_SECONDS
	end)
end

local function placeInArena(entry: Entry, run: Run)
	requestSpawn(entry, function()
		return World.getSpawn(run.arena.id, entry.slot)
	end, function(x, z)
		if runs[run.arena.id] ~= run or not isInRun(entry, run) then
			return
		end
		local loadout = Economy.loadout(entry.player) :: any
		local simPlayer: SimPlayer =
			run.sim:addPlayer(entry.player.UserId, x - run.origin.X, z - run.origin.Z, loadout)
		entry.loadout = loadout
		entry.countedKills = simPlayer.kills
		-- Numery ofert rosną między rundami, więc spóźniony wybór
		-- z poprzedniej rundy nigdy nie pasuje do nowej oferty.
		simPlayer.offerSerial = math.max(simPlayer.offerSerial, entry.lastSerial)
	end)
end

local function isBlocked(run: Run, x: number, z: number, margin: number): boolean
	for _, rect in World.getObstacles(run.arena.id) do
		if x > rect.minX - margin and x < rect.maxX + margin and z > rect.minZ - margin and z < rect.maxZ + margin then
			return true
		end
	end
	return false
end

local function besideTeammate(entry: Entry, run: Run): CFrame
	local limit = Config.ArenaHalfSize - 3
	for id, mate: SimPlayer in run.sim.players do
		if mate.alive and id ~= entry.player.UserId then
			local start = math.random() * 2 * math.pi
			for i = 0, 7 do
				local angle = start + i * math.pi / 4
				local x = math.clamp(mate.x + math.cos(angle) * 5, -limit, limit)
				local z = math.clamp(mate.z + math.sin(angle) * 5, -limit, limit)
				if not isBlocked(run, x, z, 2) then
					return CFrame.new(run.origin + Vector3.new(x, REVIVE_Y, z))
				end
			end
			return CFrame.new(run.origin + Vector3.new(mate.x, REVIVE_Y, mate.z))
		end
	end
	return World.getSpawn(run.arena.id, entry.slot)
end

local function respawn(entry: Entry, run: Run)
	requestSpawn(entry, function()
		return besideTeammate(entry, run)
	end, function(x, z)
		if runs[run.arena.id] == run and isInRun(entry, run) then
			run.sim:revive(entry.player.UserId, x - run.origin.X, z - run.origin.Z)
		end
	end)
end

-- Stan widoczny dla klienta -----------------------------------------------

local function syncOffer(entry: Entry, simPlayer: SimPlayer?)
	if simPlayer and simPlayer.offer then
		local serial = simPlayer.offerSerial
		if entry.openOffer ~= serial then
			entry.openOffer = serial
			entry.lastSerial = serial
			OfferRemote:FireClient(entry.player, serial, simPlayer.offer)
		end
	elseif entry.openOffer then
		local serial = entry.openOffer
		entry.openOffer = nil
		OfferRemote:FireClient(entry.player, serial, {})
	end
end

local function clearLevels(player: Player)
	for _, upgrade in Upgrades.List do
		setAttribute(player, "Lv_" .. upgrade.id, nil)
	end
end

local function resetAttributes(entry: Entry)
	local player = entry.player
	setAttribute(player, "Wave", 0)
	setAttribute(player, "WaveKills", 0)
	setAttribute(player, "WaveNeed", 1)
	setAttribute(player, "Boss", "")
	setAttribute(player, "BossHp", 0)
	setAttribute(player, "Paused", false)
	setAttribute(player, "Hp", Config.Player.hp)
	setAttribute(player, "MaxHp", Config.Player.hp)
	setAttribute(player, "Level", 1)
	setAttribute(player, "Xp", 0)
	setAttribute(player, "XpNeed", Config.xpForLevel(1))
	setAttribute(player, "Kills", 0)
	setAttribute(player, "RespawnIn", 0)
	setAttribute(player, "Speed", LOBBY_SPEED)
	setAttribute(player, "RunMoney", 0)
	clearLevels(player)
end

local function isPaused(run: Run): boolean
	return run.sim:isPaused() or (run.sim.introLeft or 0) > 0
end

local function syncAttributes(entry: Entry, run: Run, simPlayer: SimPlayer, paused: boolean)
	local player, sim = entry.player, run.sim
	local respawnIn = 0
	if not simPlayer.alive then
		respawnIn = math.max(1, math.ceil(Config.Player.respawnSeconds - simPlayer.deadFor))
	end
	local boss = sim.boss
	setAttribute(player, "Wave", math.max(1, sim.wave))
	setAttribute(player, "WaveKills", sim.waveKills)
	setAttribute(player, "WaveNeed", math.max(1, sim.waveNeed))
	-- Najpierw życie, żeby pasek nowego bossa nie mignął pusty.
	setAttribute(player, "BossHp", if boss then math.clamp(math.ceil(boss.hp / boss.maxHp * 200) / 200, 0, 1) else 0)
	setAttribute(player, "Boss", if boss then boss.kind else "")
	setAttribute(player, "Paused", paused)
	setAttribute(player, "MaxHp", math.ceil(simPlayer.stats.maxHp))
	setAttribute(player, "Hp", math.max(0, math.ceil(simPlayer.hp)))
	setAttribute(player, "XpNeed", Config.xpForLevel(simPlayer.level))
	setAttribute(player, "Level", simPlayer.level)
	setAttribute(player, "Xp", math.floor(simPlayer.xp))
	setAttribute(player, "Kills", simPlayer.kills)
	setAttribute(player, "RespawnIn", respawnIn)
	setAttribute(player, "Speed", simPlayer.stats.speed)
	setAttribute(player, "RunMoney", math.floor(entry.runMoney))
	for id, level in simPlayer.levels do
		setAttribute(player, "Lv_" .. id, level)
	end
	entry.phase = if simPlayer.alive then "Playing" else "Dead"
	setAttribute(player, "Phase", entry.phase)
end

local function syncBody(entry: Entry, maxHp: number, hp: number, speed: number, frozen: boolean)
	local humanoid = entry.humanoid
	if not humanoid or entry.died or humanoid.Health <= 0 then
		return
	end
	humanoid.MaxHealth = maxHp
	humanoid.Health = hp
	humanoid.WalkSpeed = if frozen then 0 else speed
	humanoid.JumpPower = if frozen then 0 else entry.jumpPower
	humanoid.JumpHeight = if frozen then 0 else entry.jumpHeight
end

local function publish(entry: Entry)
	local run = entry.run
	local simPlayer = simPlayerOf(entry)
	syncOffer(entry, simPlayer)
	if run and simPlayer then
		local paused = isPaused(run)
		syncAttributes(entry, run, simPlayer, paused)
		if simPlayer.alive then
			syncBody(entry, simPlayer.stats.maxHp, simPlayer.hp, simPlayer.stats.speed, paused)
		elseif not entry.pending and entry.humanoid and entry.humanoid.Health > 0 then
			entry.humanoid.Health = 0
		end
	else
		syncBody(entry, Config.Player.hp, Config.Player.hp, LOBBY_SPEED, entry.phase ~= "Lobby")
	end
end

-- Wejście, wynik i powrót -------------------------------------------------

local function enterLobby(entry: Entry)
	entry.phase = "Lobby"
	entry.run = nil
	entry.emptySnapshots = EMPTY_SNAPSHOTS
	syncOffer(entry, nil)
	resetAttributes(entry)
	setAttribute(entry.player, "Arena", "")
	setAttribute(entry.player, "Phase", "Lobby")
	placeInLobby(entry)
end

local function newRun(arena: Config.Arena): Run
	local bossX, bossZ = World.getBossSpawn(arena.id)
	local origin = Vector3.new(arena.origin.x, arena.origin.y, arena.origin.z)
	return {
		arena = arena,
		origin = origin,
		sim = Sim.new({
			random = math.random,
			arena = arena.id,
			obstacles = World.getObstacles(arena.id),
			bossSpawn = { x = bossX, z = bossZ },
		}),
		gems = GemView.new(origin),
		failures = 0,
		barred = {},
	}
end

local function sendIntro(entry: Entry, run: Run, boss: { id: number, kind: string, x: number, z: number }, seconds: number)
	BossIntroRemote:FireClient(entry.player, {
		id = boss.id,
		kind = boss.kind,
		x = boss.x,
		z = boss.z,
		seconds = seconds,
	})
end

local function joinArena(entry: Entry, arena: Config.Arena)
	local player = entry.player
	local run = runs[arena.id]
	if not run then
		run = newRun(arena)
		runs[arena.id] = run
	else
		for _, mate in entries do
			if mate ~= entry and isInRun(mate, run) then
				notice(mate.player, "info", `{player.DisplayName} joined the fight!`)
			end
		end
	end
	local profile = Profiles.get(player)
	entry.phase = "Playing"
	entry.run = run
	entry.runMoney = 0
	entry.cleared = 0
	entry.countedKills = 0
	entry.bestBefore = (profile and profile.best[arena.id]) or 0
	entry.loot = {}
	entry.unlocked = nil
	resetAttributes(entry)
	setAttribute(player, "Speed", Config.Player.speed)
	setAttribute(player, "Wave", math.max(1, run.sim.wave))
	setAttribute(player, "Arena", arena.id)
	setAttribute(player, "Phase", "Playing")
	guard("Licznik rund", Economy.count, player, "runs", 1)
	placeInArena(entry, run)
	-- Kto wchodzi w trakcie wejścia bossa, widzi resztę animacji.
	local boss, left = run.sim.boss, run.sim.introLeft or 0
	if boss and left > 1 then
		sendIntro(entry, run, boss, left)
	end
end

-- Runda bez graczy znika razem z kryształami.
local function closeIfEmpty(run: Run)
	if runs[run.arena.id] ~= run then
		return
	end
	for _, entry in entries do
		if isInRun(entry, run) then
			return
		end
	end
	runs[run.arena.id] = nil
	run.gems:clear()
end

-- Po tym gracz nie jest już w rundzie; `entry.run` zostaje, żeby dalej widział arenę.
local function showResults(entry: Entry, run: Run)
	local player = entry.player
	local simPlayer: SimPlayer? = run.sim.players[player.UserId]
	entry.phase = "Results"
	entry.resultsLeft = Config.ResultsSeconds
	syncOffer(entry, nil)
	setAttribute(player, "RunMoney", math.floor(entry.runMoney))
	setAttribute(player, "RespawnIn", 0)
	setAttribute(player, "Paused", false)
	setAttribute(player, "Boss", "")
	clearLevels(player)
	setAttribute(player, "Phase", "Results")
	ResultsRemote:FireClient(player, {
		arena = run.arena.id,
		wave = entry.cleared,
		best = math.max(entry.bestBefore, entry.cleared),
		isRecord = entry.cleared > entry.bestBefore,
		kills = if simPlayer then simPlayer.kills else 0,
		level = if simPlayer then simPlayer.level else 1,
		money = math.floor(entry.runMoney),
		loot = entry.loot,
		unlocked = entry.unlocked,
	})
end

local function countKills(entry: Entry, simPlayer: SimPlayer?)
	if simPlayer and simPlayer.kills > entry.countedKills then
		local fresh = simPlayer.kills - entry.countedKills
		entry.countedKills = simPlayer.kills
		guard("Licznik zabitych", Economy.count, entry.player, "kills", fresh)
	end
end

local function finishRun(run: Run)
	if runs[run.arena.id] == run then
		runs[run.arena.id] = nil
	end
	run.gems:clear()
	local waiting = {}
	for _, entry in entries do
		if isInRun(entry, run) then
			if run.sim.players[entry.player.UserId] then
				showResults(entry, run)
			else
				-- Postać jeszcze się wczytuje: ten gracz nie zdążył zagrać, więc zaczyna nową rundę.
				table.insert(waiting, entry)
			end
		end
	end
	for _, entry in waiting do
		joinArena(entry, run.arena)
	end
end

-- Bez tego martwy gracz wracałby od razu z pełnym życiem: Exit i znowu Play.
local function removeFromSim(run: Run, userId: number)
	if run.sim.players[userId] then
		run.barred[userId] = clock + Config.Player.respawnSeconds
		run.sim:removePlayer(userId)
	end
end

local function leaveRun(entry: Entry, run: Run)
	local simPlayer: SimPlayer? = run.sim.players[entry.player.UserId]
	if not simPlayer then
		enterLobby(entry) -- postać jeszcze się wczytuje, nie ma czego podsumować
		closeIfEmpty(run)
		return
	end
	countKills(entry, simPlayer)
	showResults(entry, run)
	removeFromSim(run, entry.player.UserId)
	closeIfEmpty(run)
end

-- Krok gry ----------------------------------------------------------------

local function feedPlayer(entry: Entry, run: Run, simPlayer: SimPlayer)
	if entry.pending then
		return
	end
	local sim, origin = run.sim, run.origin
	if not simPlayer.alive then
		-- Sprawdzamy stan, nie samo zdarzenie `respawn`, więc nic nie zginie po błędzie.
		if simPlayer.respawnAsked then
			respawn(entry, run)
		end
		return
	end
	local root = entry.root
	if not root or not isUsable(entry) or root.Position.Y < origin.Y + FALL_Y then
		sim:killPlayer(simPlayer.id)
		return
	end
	local position = root.Position - origin
	local half = Config.ArenaHalfSize
	local topSpeed = simPlayer.stats.speed * SPEED_SLACK
	if not isPaused(run) then
		entry.moveBudget = math.min(entry.moveBudget + topSpeed * STEP, topSpeed * LAG_SECONDS)
	end
	local reach = math.max(math.abs(position.X), math.abs(position.Z))
	-- Tuż po przeniesieniu klient może jeszcze przysłać stare miejsce (lobby).
	-- Porównanie jest fałszywe także dla NaN.
	-- W środku budynku może być tylko ktoś, kto przeszedł przez ścianę.
	if
		reach <= half + ARENA_MARGIN
		and position.X == position.X
		and position.Z == position.Z
		and not isBlocked(run, position.X, position.Z, -1)
	then
		entry.outsideFor = 0
		local dx = math.clamp(position.X, -half, half) - simPlayer.x
		local dz = math.clamp(position.Z, -half, half) - simPlayer.z
		local distance = math.sqrt(dx * dx + dz * dz)
		if distance > 0 then
			local move = math.min(distance, entry.moveBudget)
			entry.moveBudget -= move
			simPlayer.x += dx / distance * move
			simPlayer.z += dz / distance * move
		end
	else
		entry.outsideFor += STEP
		if entry.outsideFor >= LOST_SECONDS then
			local where = World.getSpawn(run.arena.id, entry.slot)
			moveTo(entry, where)
			simPlayer.x, simPlayer.z = where.X - origin.X, where.Z - origin.Z
		end
	end
	local look = root.CFrame.LookVector
	-- Leżąca postać nie ma kierunku; NaN też nie przejdzie.
	if look.X * look.X + look.Z * look.Z > 0.01 then
		simPlayer.yaw = math.atan2(-look.X, -look.Z)
	end
end

local FX_LISTS = {
	"shots",
	"ended",
	"kills",
	"attacks",
	"swings",
	"hits",
	"hurt",
	"telegraphs",
	"spits",
	"explosions",
	"money",
	"levelUp",
}

local function sendFx(run: Run, events: any)
	local payload: { [string]: any } = {}
	for _, name in FX_LISTS do
		local list = events[name]
		if list and #list > 0 then
			payload[name] = list
		end
	end
	if #events.gemsTaken > 0 then
		local taken = {}
		for _, item in events.gemsTaken do
			local gem = item.gem
			table.insert(taken, { x = gem.x, z = gem.z, xp = gem.xp, heal = gem.heal, userId = item.player })
		end
		payload.taken = taken
	end
	payload.wave = events.waveStarted
	payload.waveCleared = events.waveCleared
	if next(payload) == nil then
		return
	end
	for player, entry in entries do
		if entry.run == run then
			FxRemote:FireClient(player, payload)
		end
	end
end

local function payOut(entry: Entry, run: Run, events: any)
	local player = entry.player
	local earned = 0
	for _, item in events.money do
		if item.userId == player.UserId then
			earned += item.amount
		end
	end
	if earned > 0 then
		entry.runMoney += earned
		guard("Pieniądze", Economy.addMoney, player, earned)
	end
	countKills(entry, run.sim.players[player.UserId])
	for _, killed in events.bossKilled do
		guard("Licznik bossów", Economy.count, player, "bossKills", 1)
		-- Powtórki zamieniają się w pieniądze, więc też liczą się do zarobku rundy.
		local profile = Profiles.get(player)
		local before = if profile then profile.money else 0
		local items = guard("Łup z bossa", Economy.bossLoot, player, run.arena.id, killed.wave)
		for _, item in items or {} do
			table.insert(entry.loot, item)
		end
		if profile then
			entry.runMoney += math.max(0, profile.money - before)
		end
	end
	if events.waveCleared then
		entry.cleared = math.max(entry.cleared, events.waveCleared)
		local unlocked = guard("Rekord fali", Economy.recordWave, player, run.arena.id, events.waveCleared)
		entry.unlocked = unlocked or entry.unlocked -- komunikat wysyła Economy
	end
end

local function stepRun(run: Run)
	local sim = run.sim
	local present = false
	for player, entry in entries do
		if isInRun(entry, run) then
			local simPlayer = sim.players[player.UserId]
			if simPlayer then
				present = true
				feedPlayer(entry, run, simPlayer)
			end
		end
	end
	if not present then
		return -- pierwszy gracz jeszcze się wczytuje
	end
	sim:step(STEP)
	local events = sim:takeEvents()
	for player, entry in entries do
		if isInRun(entry, run) and sim.players[player.UserId] then
			payOut(entry, run, events)
		end
	end
	run.gems:apply(events)
	sendFx(run, events)
	local boss = events.bossSpawn
	if boss then
		for _, entry in entries do
			if entry.run == run and entry.phase ~= "Results" then
				sendIntro(entry, run, boss, Config.BossIntroSeconds)
			end
		end
	end
	if sim.result then
		finishRun(run)
	end
end

-- Lobby -------------------------------------------------------------------

local function canPlay(player: Player, arenaId: string): (Config.Arena?, string)
	local arena = Config.Arenas[arenaId]
	if not arena then
		return nil, "Unknown arena"
	end
	local profile = Profiles.get(player)
	if not profile then
		return nil, "Your progress is still loading"
	end
	if not profile.unlocked[arenaId] then
		for _, before in Config.Arenas do
			if before.next == arenaId then
				return nil, `Clear wave {Config.UnlockWave} in {before.name} to unlock {arena.name}!`
			end
		end
		return nil, `{arena.name} is locked`
	end
	local run = runs[arenaId]
	local wait = if run then (run.barred[player.UserId] or 0) - clock else 0
	if wait > 0 then
		return nil, `This fight is still going. You can rejoin in {math.ceil(wait)}s`
	end
	return arena, ""
end

local function isOnPad(position: Vector3, pad: BasePart): boolean
	local cframe, size = pad.CFrame, pad.Size
	local right, up, look = cframe.RightVector, cframe.UpVector, cframe.LookVector
	-- Połowa rozmiaru w osiach świata, więc pad może być obrócony lub być walcem.
	local halfX = (math.abs(right.X) * size.X + math.abs(up.X) * size.Y + math.abs(look.X) * size.Z) / 2
	local halfY = (math.abs(right.Y) * size.X + math.abs(up.Y) * size.Y + math.abs(look.Y) * size.Z) / 2
	local halfZ = (math.abs(right.Z) * size.X + math.abs(up.Z) * size.Y + math.abs(look.Z) * size.Z) / 2
	local offset = position - cframe.Position
	return math.abs(offset.X) <= halfX + PORTAL_MARGIN
		and math.abs(offset.Z) <= halfZ + PORTAL_MARGIN
		and offset.Y >= -halfY - 1
		and offset.Y <= halfY + PORTAL_HEIGHT
end

local function checkPortals(entry: Entry, position: Vector3)
	local current: BasePart? = nil
	local arenaId = ""
	for _, portal in portals do
		if isOnPad(position, portal.part) then
			current, arenaId = portal.part, portal.arena
			break
		end
	end
	if current == entry.portal then
		return
	end
	if not current or clock < entry.portalReadyAt then
		entry.portal = current
		return
	end
	if not Profiles.get(entry.player) then
		return -- spróbujemy znowu, gdy zapis się wczyta
	end
	entry.portal = current
	local arena, reason = canPlay(entry.player, arenaId)
	if arena then
		joinArena(entry, arena)
	else
		notice(entry.player, "bad", reason)
	end
end

local function stepLobby(entry: Entry)
	if entry.pending then
		return
	end
	local root = entry.root
	if not root or not isUsable(entry) then
		entry.deadFor += STEP
		if entry.deadFor >= LOBBY_RESPAWN_SECONDS then
			placeInLobby(entry)
		end
		return
	end
	local position = root.Position
	if position.Y < FALL_Y then
		placeInLobby(entry)
	elseif sequence % PORTAL_EVERY_STEPS == 0 then
		checkPortals(entry, position)
	end
end

-- Raz na sekundę: dopalacze z czasem, zmiany ekwipunku i mnożników.
local function sameLoadout(a: Loadout?, b: Loadout): boolean
	if not a then
		return false
	end
	for key, value in b do
		if a[key] ~= value then
			return false
		end
	end
	return true
end

local function refresh(entry: Entry)
	local player = entry.player
	local profile = Profiles.get(player)
	if not profile then
		return
	end
	setAttribute(player, "Sword", profile.sword)
	setAttribute(player, "Armor", profile.armor)
	local run = entry.run
	if run and simPlayerOf(entry) then
		local loadout = Economy.loadout(player) :: any
		if not sameLoadout(entry.loadout, loadout) then
			entry.loadout = loadout
			run.sim:setLoadout(player.UserId, loadout)
		end
	end
end

local function slowStep()
	for player, entry in entries do
		local run = entry.run
		if run and entry.phase == "Playing" and simPlayerOf(entry) and not isPaused(run) then
			guard("Dopalacze", Economy.tick, player, SLOW_SECONDS)
		end
		guard("Ekwipunek", refresh, entry)
	end
end

local function step()
	sequence += 1
	clock += STEP
	for _, entry in entries do
		if entry.phase == "Lobby" then
			guard("Lobby", stepLobby, entry)
		elseif entry.phase == "Results" then
			entry.resultsLeft -= STEP
			if entry.resultsLeft <= 0 then
				guard("Powrót do lobby", enterLobby, entry)
			end
		end
	end

	-- Kopia, bo runda może się w kroku skończyć i zacząć od nowa. Błąd jednej nie rusza innych.
	for _, run in table.clone(runs) do
		local ok, problem = xpcall(stepRun, debug.traceback, run)
		if ok then
			run.failures = 0
			continue
		end
		if run.failures % MAX_FAILURES == 0 then
			warn(`Błąd w rundzie {run.arena.id}: {problem}`)
		end
		run.failures += 1
		if run.failures >= MAX_FAILURES then
			warn(`Runda {run.arena.id} ciągle się nie udaje, kończę ją.`)
			for _, entry in entries do
				if isInRun(entry, run) then
					notice(entry.player, "bad", "Something went wrong in this run. Your money is safe.")
				end
			end
			guard("Koniec zepsutej rundy", finishRun, run)
		end
	end

	slowWait += STEP
	if slowWait >= SLOW_SECONDS then
		slowWait -= SLOW_SECONDS
		slowStep()
	end

	local packets: { [Run]: buffer } = {}
	for player, entry in entries do
		guard("Stan gracza", publish, entry)
		local run = entry.run
		if run then
			local packet = packets[run]
			if not packet then
				packet = Snapshot.write(sequence, run.sim.enemies)
				packets[run] = packet
			end
			EnemiesRemote:FireClient(player, packet)
		elseif entry.emptySnapshots > 0 then
			entry.emptySnapshots -= 1
			EnemiesRemote:FireClient(player, Snapshot.write(sequence, {}))
		end
	end
end

-- Gracze ------------------------------------------------------------------

local function freeSlot(): number?
	local used: { [number]: boolean } = {}
	for _, entry in entries do
		used[entry.slot] = true
	end
	for slot = 1, Config.MaxPlayers do
		if not used[slot] then
			return slot
		end
	end
	return nil
end

-- Zwraca false, gdy nie ma miejsca i gracz został wyrzucony.
function Rounds.join(player: Player): boolean
	if entries[player] then
		return true
	end
	local slot = freeSlot()
	if not slot then
		player:Kick(`This server is full ({Config.MaxPlayers} players max). Try again in a moment!`)
		return false
	end
	local entry: Entry = {
		player = player,
		slot = slot,
		phase = "Lobby",
		run = nil,
		resultsLeft = 0,
		runMoney = 0,
		cleared = 0,
		bestBefore = 0,
		countedKills = 0,
		loot = {},
		unlocked = nil,
		loadout = nil,
		portal = nil,
		portalReadyAt = 0,
		emptySnapshots = 0,
		humanoid = nil,
		root = nil,
		diedConnection = nil,
		died = false,
		jumpPower = 0,
		jumpHeight = 0,
		place = function()
			return World.getLobbySpawn(slot)
		end,
		ready = nothing,
		pending = false,
		loading = false,
		deadFor = 0,
		outsideFor = 0,
		moveBudget = 0,
		openOffer = nil,
		lastSerial = 0,
	}
	entries[player] = entry
	setAttribute(player, "Sword", "wood")
	setAttribute(player, "Armor", "cloth")
	enterLobby(entry)
	return true
end

function Rounds.leave(player: Player)
	local entry = entries[player]
	if not entry then
		return
	end
	local run = entry.run
	if run and isInRun(entry, run) then
		countKills(entry, run.sim.players[player.UserId])
		removeFromSim(run, player.UserId)
	end
	entries[player] = nil
	dropCharacter(entry)
	if run then
		closeIfEmpty(run)
	end
end

-- Po wczytaniu zapisu i po każdej zmianie ekwipunku lub ulepszeń.
function Rounds.refresh(player: Player)
	local entry = entries[player]
	if entry then
		guard("Ekwipunek", refresh, entry)
	end
end

function Rounds.choose(player: Player, serial: unknown, index: unknown)
	local entry = entries[player]
	local run = entry and entry.run
	-- `% 1` odrzuca ułamki, NaN i nieskończoność.
	if not entry or not run or type(serial) ~= "number" or type(index) ~= "number" or index % 1 ~= 0 then
		return
	end
	local simPlayer = simPlayerOf(entry)
	if not simPlayer or not simPlayer.offer or simPlayer.offerSerial ~= serial then
		return
	end
	if run.sim:choose(player.UserId, index) then
		syncOffer(entry, simPlayer)
	end
end

function Rounds.action(player: Player, name: string, argument: unknown): (boolean, string?)
	local entry = entries[player]
	if not entry then
		return false, "Not ready yet"
	end
	if name == "play" then
		if type(argument) ~= "string" then
			return false, "Unknown arena"
		elseif entry.phase == "Playing" or entry.phase == "Dead" then
			return false, "You are already in a run"
		end
		-- Działa też z ekranu wyników („zagraj jeszcze raz”).
		local arena, reason = canPlay(player, argument)
		if not arena then
			return false, reason
		end
		joinArena(entry, arena)
		return true, nil
	elseif name == "exit" then
		local run = entry.run
		if entry.phase == "Results" then
			enterLobby(entry) -- drugi raz: pomija resztę wyników
			return true, nil
		elseif not run then
			return false, "You are not in a run"
		end
		leaveRun(entry, run)
		return true, nil
	end
	return false, "Unknown action"
end

function Rounds.start()
	GemView.setup()
	portals = World.portals()
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt: number)
		accumulator = math.min(accumulator + dt, MAX_STEPS_PER_FRAME * STEP)
		while accumulator >= STEP do
			accumulator -= STEP
			guard("Krok gry", step)
		end
	end)
end

return Rounds
