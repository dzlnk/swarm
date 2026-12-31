--!strict
-- Łączy Sim z Robloxem: gracze i ich postacie, fazy gry, zdarzenia dla klientów.
-- Opis atrybutów i zdarzeń: docs/ARCHITEKTURA.md.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Sim = require(Shared:WaitForChild("Sim"))
local Snapshot = require(Shared:WaitForChild("Snapshot"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))
local GemView = require(script.Parent:WaitForChild("GemView"))
local World = require(script.Parent:WaitForChild("World"))

local State = ReplicatedStorage:WaitForChild("State")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local EnemiesRemote = Remotes:WaitForChild("Enemies") :: UnreliableRemoteEvent
local FxRemote = Remotes:WaitForChild("Fx") :: RemoteEvent
local OfferRemote = Remotes:WaitForChild("Offer") :: RemoteEvent
local ChooseRemote = Remotes:WaitForChild("Choose") :: RemoteEvent

local STEP = Config.StepSeconds
local MAX_STEPS_PER_FRAME = 4
local MAX_FAILURES = 40
local FALL_Y = -20
local ARENA_MARGIN = 12
local LOST_SECONDS = 2
local LOBBY_RESPAWN_SECONDS = 1.5
-- Pozycję postaci podaje klient, więc Sim przyjmuje ruch tylko trochę szybszy niż
-- bieg. Niewykorzystany zapas z tylu sekund pokrywa zacięcia sieci.
local SPEED_SLACK = 1.3
local LAG_SECONDS = 2
-- Postać upada kawałek na ziemię, więc wysocy gracze nie utkną w podłodze.
local REVIVE_Y = 4

type Phase = "Lobby" | "Playing" | "Won" | "Lost"
type Ready = (x: number, z: number) -> ()
type Entry = {
	player: Player,
	slot: number,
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

local entries: { [Player]: Entry } = {}
local phase: Phase = "Lobby"
local countdown: number = Config.IntermissionSeconds
local round: Sim.Sim? = nil
local sequence = 0

local function setAttribute(target: Instance, name: string, value: any)
	if target:GetAttribute(name) ~= value then
		target:SetAttribute(name, value)
	end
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
		if round and phase == "Playing" then
			round:killPlayer(entry.player.UserId)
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

local function sendToLobby(entry: Entry)
	requestSpawn(entry, function()
		return World.getLobbySpawn(entry.slot)
	end, nothing)
end

local function sendToArena(entry: Entry, sim: Sim.Sim)
	requestSpawn(entry, function()
		return World.getArenaSpawn(entry.slot)
	end, function(x, z)
		if round == sim and phase == "Playing" then
			local simPlayer = sim:addPlayer(entry.player.UserId, x, z)
			-- Numery ofert rosną między rundami, więc spóźniony wybór
			-- z poprzedniej rundy nigdy nie pasuje do nowej oferty.
			simPlayer.offerSerial = entry.lastSerial
		end
	end)
end

local function isBlocked(x: number, z: number): boolean
	for _, rect in World.getObstacles() do
		if x > rect.minX - 2 and x < rect.maxX + 2 and z > rect.minZ - 2 and z < rect.maxZ + 2 then
			return true
		end
	end
	return false
end

local function besideTeammate(entry: Entry, sim: Sim.Sim): CFrame
	local limit = Config.ArenaHalfSize - 3
	for id, mate in sim.players do
		if mate.alive and id ~= entry.player.UserId then
			local start = math.random() * 2 * math.pi
			for i = 0, 7 do
				local angle = start + i * math.pi / 4
				local x = math.clamp(mate.x + math.cos(angle) * 5, -limit, limit)
				local z = math.clamp(mate.z + math.sin(angle) * 5, -limit, limit)
				if not isBlocked(x, z) then
					return CFrame.new(x, REVIVE_Y, z)
				end
			end
			return CFrame.new(mate.x, REVIVE_Y, mate.z)
		end
	end
	return World.getArenaSpawn(entry.slot)
end

local function respawn(entry: Entry, sim: Sim.Sim)
	requestSpawn(entry, function()
		return besideTeammate(entry, sim)
	end, function(x, z)
		if round == sim and phase == "Playing" then
			sim:revive(entry.player.UserId, x, z)
		end
	end)
end

-- Stan widoczny dla klienta -----------------------------------------------

local function syncOffer(entry: Entry, simPlayer: Sim.Player?)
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

local function resetAttributes(player: Player)
	setAttribute(player, "Alive", false)
	setAttribute(player, "Hp", Config.Player.hp)
	setAttribute(player, "MaxHp", Config.Player.hp)
	setAttribute(player, "Level", 1)
	setAttribute(player, "Xp", 0)
	setAttribute(player, "XpNeed", Config.xpForLevel(1))
	setAttribute(player, "Kills", 0)
	setAttribute(player, "RespawnIn", 0)
	setAttribute(player, "Speed", Config.Player.speed)
	clearLevels(player)
end

local function syncAttributes(player: Player, simPlayer: Sim.Player)
	local respawnIn = 0
	if not simPlayer.alive then
		respawnIn = math.max(1, math.ceil(Config.Player.respawnSeconds - simPlayer.deadFor))
	end
	setAttribute(player, "Alive", simPlayer.alive)
	setAttribute(player, "Hp", math.max(0, math.ceil(simPlayer.hp)))
	setAttribute(player, "MaxHp", simPlayer.stats.maxHp)
	setAttribute(player, "Level", simPlayer.level)
	setAttribute(player, "Xp", simPlayer.xp)
	setAttribute(player, "XpNeed", Config.xpForLevel(simPlayer.level))
	setAttribute(player, "Kills", simPlayer.kills)
	setAttribute(player, "RespawnIn", respawnIn)
	setAttribute(player, "Speed", simPlayer.stats.speed)
	for id, level in simPlayer.levels do
		setAttribute(player, "Lv_" .. id, level)
	end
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

local function publish()
	local sim = round
	local paused = phase == "Playing" and sim ~= nil and sim:isPaused()
	setAttribute(State, "Phase", phase)
	setAttribute(State, "Countdown", if phase == "Playing" then 0 else math.max(0, math.ceil(countdown)))
	setAttribute(State, "Time", if sim then math.floor(sim.time) else 0)
	setAttribute(State, "Paused", paused)

	for player, entry in entries do
		local simPlayer = if sim then sim.players[player.UserId] else nil
		if simPlayer and phase == "Playing" then
			syncAttributes(player, simPlayer)
			syncOffer(entry, simPlayer)
		else
			syncOffer(entry, nil)
		end
		if not simPlayer then
			syncBody(entry, Config.Player.hp, Config.Player.hp, Config.Player.speed, false)
		elseif simPlayer.alive then
			syncBody(entry, simPlayer.stats.maxHp, math.ceil(simPlayer.hp), simPlayer.stats.speed, paused)
		elseif not entry.pending and entry.humanoid and entry.humanoid.Health > 0 then
			entry.humanoid.Health = 0
		end
	end

	-- Także poza rundą: pakiety bywają gubione, a pusta lista ma w końcu dotrzeć.
	sequence += 1
	EnemiesRemote:FireAllClients(Snapshot.write(sequence, if sim then sim.enemies else {}))
end

-- Fazy --------------------------------------------------------------------

local function enterLobby()
	round = nil
	phase = "Lobby"
	countdown = Config.IntermissionSeconds
	GemView.clear()
	for player, entry in entries do
		resetAttributes(player)
		sendToLobby(entry)
	end
end

local function startRound()
	local sim = (Sim.new :: any)(math.random, World.getObstacles()) :: Sim.Sim
	GemView.clear()
	round = sim
	phase = "Playing"
	for _, entry in entries do
		sendToArena(entry, sim)
	end
end

local function finishRound(won: boolean)
	phase = if won then "Won" else "Lost"
	countdown = Config.ResultsSeconds
	-- Poziom i zabici zostają do powrotu do lobby, żeby pokazać wynik.
	for player in entries do
		setAttribute(player, "Alive", false)
		setAttribute(player, "RespawnIn", 0)
		clearLevels(player)
	end
end

-- Krok gry ----------------------------------------------------------------

local function feedPlayer(entry: Entry, sim: Sim.Sim, simPlayer: Sim.Player)
	if entry.pending then
		return
	end
	if not simPlayer.alive then
		-- Sprawdzamy stan zamiast zdarzenia `respawn`, więc nic nie zginie po błędzie.
		if simPlayer.respawnAsked then
			respawn(entry, sim)
		end
		return
	end
	local root = entry.root
	if not root or not isUsable(entry) or root.Position.Y < FALL_Y then
		sim:killPlayer(simPlayer.id)
		return
	end
	local position = root.Position
	local half = Config.ArenaHalfSize
	local topSpeed = simPlayer.stats.speed * SPEED_SLACK
	if not sim:isPaused() then
		entry.moveBudget = math.min(entry.moveBudget + topSpeed * STEP, topSpeed * LAG_SECONDS)
	end
	local reach = math.max(math.abs(position.X), math.abs(position.Z))
	-- Tuż po przeniesieniu klient może jeszcze przysłać stare miejsce (lobby).
	-- Porównanie jest fałszywe także dla NaN.
	if reach <= half + ARENA_MARGIN and position.X == position.X and position.Z == position.Z then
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
			local where = World.getArenaSpawn(entry.slot)
			moveTo(entry, where)
			simPlayer.x, simPlayer.z = where.X, where.Z
		end
	end
end

local function sendFx(events: Sim.Events)
	if
		#events.shots == 0
		and #events.ended == 0
		and #events.kills == 0
		and #events.gemsTaken == 0
		and not events.boss
	then
		return
	end
	local taken = {}
	for _, item in events.gemsTaken do
		local gem = item.gem
		table.insert(taken, { x = gem.x, z = gem.z, xp = gem.xp, heal = gem.heal, userId = item.player })
	end
	FxRemote:FireAllClients({
		shots = events.shots,
		ended = events.ended,
		kills = events.kills,
		taken = taken,
		boss = events.boss,
	})
end

local function stepLobby()
	if next(entries) == nil then
		countdown = Config.IntermissionSeconds
		return
	end
	for _, entry in entries do
		if not entry.pending then
			local root = entry.root
			if not root or not isUsable(entry) then
				entry.deadFor += STEP
				if entry.deadFor >= LOBBY_RESPAWN_SECONDS then
					sendToLobby(entry)
				end
			elseif root.Position.Y < FALL_Y then
				sendToLobby(entry)
			end
		end
	end
	countdown -= STEP
	if countdown <= 0 then
		startRound()
	end
end

local function stepRound(sim: Sim.Sim)
	for player, entry in entries do
		local simPlayer = sim.players[player.UserId]
		if simPlayer then
			feedPlayer(entry, sim, simPlayer)
		end
	end
	sim:step(STEP)
	local events = sim:takeEvents()
	GemView.apply(events)
	sendFx(events)
	if sim.result then
		finishRound(sim.result == "win")
	end
end

local function step()
	local sim = round
	if phase == "Lobby" then
		stepLobby()
	elseif phase == "Playing" and sim then
		stepRound(sim)
	else
		countdown -= STEP
		if countdown <= 0 then
			enterLobby()
		end
	end
	publish()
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

local function onPlayerAdded(player: Player)
	if entries[player] or player.Parent ~= Players then
		return
	end
	local slot = freeSlot()
	if not slot then
		player:Kick(`Ta gra jest już pełna (najwyżej {Config.MaxPlayers} graczy). Spróbuj wejść za chwilę!`)
		return
	end
	local entry: Entry = {
		player = player,
		slot = slot,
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
	resetAttributes(player)
	if phase == "Playing" and round then
		sendToArena(entry, round)
	else
		sendToLobby(entry)
	end
end

local function onPlayerRemoving(player: Player)
	local entry = entries[player]
	if not entry then
		return
	end
	entries[player] = nil
	dropCharacter(entry)
	if round then
		round:removePlayer(player.UserId)
	end
	if next(entries) == nil then
		enterLobby()
	end
end

local function onChoose(player: Player, serial: unknown, index: unknown)
	local entry, sim = entries[player], round
	if not entry or not sim or phase ~= "Playing" then
		return
	end
	-- `% 1` odrzuca ułamki, NaN i nieskończoność.
	if type(serial) ~= "number" or type(index) ~= "number" or index % 1 ~= 0 then
		return
	end
	local simPlayer = sim.players[player.UserId]
	if not simPlayer or not simPlayer.offer or simPlayer.offerSerial ~= serial then
		return
	end
	if sim:choose(player.UserId, index) then
		syncOffer(entry, simPlayer)
	end
end

-- Start -------------------------------------------------------------------

World.setup()
GemView.setup()
publish()

Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(onPlayerRemoving)
ChooseRemote.OnServerEvent:Connect(onChoose)
for _, player in Players:GetPlayers() do
	onPlayerAdded(player)
end

local accumulator = 0
local failures = 0

RunService.Heartbeat:Connect(function(dt: number)
	accumulator = math.min(accumulator + dt, MAX_STEPS_PER_FRAME * STEP)
	while accumulator >= STEP do
		accumulator -= STEP
		local ok, problem = xpcall(step, debug.traceback)
		if ok then
			failures = 0
			continue
		end
		-- Pojedynczy błąd nie zatrzymuje gry; gdy krok psuje się ciągle, wracamy do lobby.
		if failures % MAX_FAILURES == 0 then
			warn(`Błąd w kroku gry: {problem}`)
		end
		failures += 1
		if failures % MAX_FAILURES == 0 then
			warn("Krok gry ciągle się nie udaje, wracam do lobby.")
			local reset, resetProblem = xpcall(enterLobby, debug.traceback)
			if not reset then
				warn(`Nie udało się wrócić do lobby: {resetProblem}`)
			end
		end
	end
end)
