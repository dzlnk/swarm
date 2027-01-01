--!strict
-- Rysuje wrogów z paczek `Remotes.Enemies`. Pozycje pokazujemy ok. 100 ms wstecz,
-- żeby ruch był płynny mimo zgubionych i spóźnionych paczek. Ciosy, trafienia
-- i śmierć przychodzą w `Remotes.Fx`. Model daje EnemyRig albo, zastępczo, BlockRig;
-- resztę widowiska (bossowie, zapowiedzi, liczby) rysuje BossShow.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Snapshot = require(Shared:WaitForChild("Snapshot"))
local BlockRig = require(script.Parent:WaitForChild("BlockRig"))
local BossShow = require(script.Parent:WaitForChild("BossShow"))

local DELAY = 0.1
local CLOCK_SNAP = 0.25
local RESTART_GAP = 40 -- paczka starsza o tyle numerów to nowy serwer, nie spóźnienie
local MAX_QUEUE = 20
local TURN_SPEED = 10
local FLASH_SECONDS = 0.1
local BOSS_FLASH_GAP = 0.28 -- boss dostaje bez przerwy, a nie może migać jak stroboskop
local HIT_GAP = 0.3
local TELEPORT = 22 -- dłuższy skok to przeniesienie wroga, nie bieg
local DEATH_SECONDS = 1.05
local BOSS_DEATH_SECONDS = 2
local MAX_DYING = 36
local FORGET_SECONDS = 2 -- tyle spóźniona paczka nie wskrzesi zabitego
local RIG_RETRY_SECONDS = 2
local MAX_FADE = 0.94
local MAX_BOSS_FADE = 0.55 -- bossa zawsze musi być widać
local PARKED = CFrame.new(0, 10000, 0) -- nieużywane modele: tańsze niż zmiana Parent

-- Jak długo klip zajmuje wroga, zanim wróci chód albo postój (sekundy po ciosie).
local AFTER: { [string]: number } = {
	attack = 0.3, hit = 0.17, spawn = 0.35, roar = 1.2, slam = 0.55, charge = 0.6, rain = 0.55, summon = 0.45, intro = 1.6,
}
local LEAD: { [string]: number } = {
	attack = 0.25, hit = 0.05, spawn = 0.45, roar = 0.4, slam = 1.2, charge = 1.05, rain = 0.8, summon = 1.1, intro = 1.1,
}

type Body = {
	rig: any, -- interfejs EnemyRig z kontraktu
	block: boolean,
	fade: number,
	faded: { BasePart },
}
type Visual = {
	id: number,
	kind: string,
	def: Config.EnemyType,
	body: Body,
	health: number,
	fromX: number,
	fromZ: number,
	toX: number,
	toZ: number,
	x: number, -- pokazywane teraz
	z: number,
	yaw: number,
	goalYaw: number,
	lookUntil: number,
	moving: boolean,
	speed: number,
	base: string,
	clip: string?,
	clipUntil: number,
	flashUntil: number, -- 0 = nie błyska
	lastFlash: number,
	lastHit: number,
	fuseFrom: number, -- 0 = nie zaraz wybuchnie
	fuseUntil: number,
	wait: number, -- czas od ostatnio policzonej pozy
}
type Dying = { visual: Visual, untilTime: number, pushX: number, pushZ: number }
type Queued = { time: number, entries: { Snapshot.Entry } }

local player = Players.LocalPlayer
local started = false

local kindNames: { [number]: string } = {}
for name, def in Config.Enemies do
	kindNames[def.id] = name
end

local folder: Folder
local arena: Config.Arena? = nil
local origin = Vector3.zero
local allowed: { [string]: boolean } = {}

local pools: { [string]: { Body } } = {}
local visuals: { [number]: Visual } = {}
local dying: { Dying } = {}
local forgotten: { [number]: number } = {}
local hidden: { [number]: boolean } = {}

local lastSequence = -1
local queue: { Queued } = {}
local fromTime, toTime, latestTime, playTime = 0, 0, 0, 0
local clockOffset = 0
local clock = 0 -- czas gry: stoi, gdy serwer czeka na wybór ulepszenia
local frame = 0

local moveParts: { BasePart } = {}
local moveCFrames: { CFrame } = {}

-- Modele ------------------------------------------------------------------

local enemyRig: any = nil
local catalog: any = nil
local broken: { [string]: boolean } = {}
local retryAt: { [string]: number } = {}

local function loadEnemyRig()
	local module = script.Parent and script.Parent:FindFirstChild("EnemyRig")
	local data = Shared:FindFirstChild("EnemyCatalog")
	if not module or not data then
		return
	end
	local ok, problem = pcall(function()
		catalog = (require :: any)(data)
		enemyRig = (require :: any)(module)
	end)
	if not ok or type(catalog) ~= "table" or type(enemyRig) ~= "table" then
		warn(`EnemyRenderer: EnemyRig nie działa, zostają klocki: {tostring(problem)}`)
		catalog, enemyRig = nil, nil
	end
end

-- Modele pobierają się chwilę, więc wczytujemy je, zanim ktoś wejdzie do walki.
local preloaded: { [string]: boolean } = {}
local function preload(id: string)
	local config = Config.Arenas[id]
	if preloaded[id] or not enemyRig or not config or type(enemyRig.load) ~= "function" then
		return
	end
	preloaded[id] = true
	task.spawn(function()
		local keys = table.clone(config.enemies)
		local waves = {}
		for wave in config.bosses do
			table.insert(waves, wave)
		end
		table.sort(waves)
		for _, wave in waves do
			table.insert(keys, config.bosses[wave])
		end
		for _, key in keys do
			if catalog[key] then
				pcall(enemyRig.load, key)
				retryAt[key] = nil
			end
		end
	end)
end

-- nil: modelu nie ma albo jeszcze się nie wczytał.
local function newEnemyRig(key: string): any
	if not enemyRig or broken[key] or not catalog[key] then
		return nil
	end
	local now = os.clock()
	if now < (retryAt[key] or 0) then
		return nil
	end
	local ok, rig = pcall(enemyRig.new, key)
	if not ok then
		broken[key] = true
		warn(`EnemyRenderer: model {key} nie działa, rysuję klocki: {rig}`)
		return nil
	end
	if not rig then
		retryAt[key] = now + RIG_RETRY_SECONDS
		return nil
	end
	-- Model może sam się podpiąć albo tylko podać `model`.
	local model = if type(rig) == "table" then rig.model else nil
	if typeof(model) == "Instance" and not model:IsDescendantOf(Workspace) then
		model.Parent = folder
	end
	return rig
end

local function takeBody(key: string): Body
	local pool = pools[key]
	local pooled = pool and pool[#pool]
	if pooled and not pooled.block then
		table.remove(pool)
		return pooled
	end
	local rig = newEnemyRig(key)
	if rig then
		-- Prawdziwy model już działa, więc klocki tego rodzaju nie są potrzebne.
		if pool then
			for _, body in pool do
				body.rig:destroy()
			end
			table.clear(pool)
		end
		return { rig = rig, block = false, fade = 0, faded = {} }
	end
	if pooled then
		table.remove(pool)
		return pooled
	end
	return { rig = BlockRig.new(key, folder), block = true, fade = 0, faded = {} }
end

local function setFade(body: Body, amount: number, first: number, most: number?)
	-- Kilka stopni wystarczy, a właściwości zmieniają się rzadziej.
	local step = math.round(amount * 5) / 5
	if step == body.fade then
		return
	end
	if #body.faded == 0 then
		for i = first, #moveParts do
			local part = moveParts[i]
			table.insert(body.faded, part)
			for _, joint in part:GetJoints() do
				local other = if joint:IsA("JointInstance") then joint.Part1 else nil
				if other and other ~= part then
					table.insert(body.faded, other)
				end
			end
		end
	end
	if #body.faded == 0 then
		return
	end
	body.fade = step
	for _, part in body.faded do
		part.LocalTransparencyModifier = step * (most or MAX_FADE)
	end
end

local function giveBack(visual: Visual)
	local body, key = visual.body, visual.kind
	setFade(body, 0, 1)
	local ok = pcall(function()
		body.rig:flash(false)
		body.rig:reset()
		body.rig:pose(PARKED, 0, moveParts, moveCFrames)
	end)
	if not ok then
		pcall(body.rig.destroy, body.rig)
		return
	end
	local pool = pools[key]
	if not pool then
		pool = {}
		pools[key] = pool
	end
	table.insert(pool, body)
end

-- Klipy ---------------------------------------------------------------------

local function playClip(visual: Visual, clip: string, lead: number?)
	visual.clip = clip
	visual.clipUntil = clock + (lead or LEAD[clip] or 0.3) + (AFTER[clip] or 0.3)
	visual.body.rig:play(clip, lead)
end

local function flash(visual: Visual, now: number)
	local boss = visual.def.style == "boss"
	if visual.fuseUntil > 0 or (boss and now - visual.lastFlash < BOSS_FLASH_GAP) then
		return
	end
	if visual.flashUntil == 0 then
		visual.body.rig:flash(true)
		visual.lastFlash = now
	end
	visual.flashUntil = now + (if boss then FLASH_SECONDS * 0.7 else FLASH_SECONDS)
end

-- Lista wrogów --------------------------------------------------------------

local function livePlayers(): { Vector3 }
	local positions = {}
	local here = arena
	if not here then
		return positions
	end
	for _, other in Players:GetPlayers() do
		if other:GetAttribute("Phase") == "Playing" and other:GetAttribute("Arena") == here.id then
			local character = other.Character
			if character then
				table.insert(positions, character:GetPivot().Position - origin)
			end
		end
	end
	return positions
end

local function yawToNearest(x: number, z: number, positions: { Vector3 }): number?
	local bestX, bestZ, best = 0, 0, math.huge
	for _, position in positions do
		local dx, dz = position.X - x, position.Z - z
		local squared = dx * dx + dz * dz
		if squared < best then
			bestX, bestZ, best = dx, dz, squared
		end
	end
	if best == math.huge or best < 0.01 then
		return nil
	end
	return math.atan2(-bestX, -bestZ)
end

local function addVisual(entry: Snapshot.Entry, key: string, yaw: number, now: number, fresh: boolean)
	local def = Config.Enemies[key]
	local visual: Visual = {
		id = entry.id,
		kind = key,
		def = def,
		body = takeBody(key),
		health = entry.health,
		fromX = entry.x,
		fromZ = entry.z,
		toX = entry.x,
		toZ = entry.z,
		x = entry.x,
		z = entry.z,
		yaw = yaw,
		goalYaw = yaw,
		lookUntil = 0,
		moving = false,
		speed = 0,
		base = "",
		clip = nil,
		clipUntil = 0,
		flashUntil = 0,
		lastFlash = 0,
		lastHit = 0,
		fuseFrom = 0,
		fuseUntil = 0,
		wait = math.huge,
	}
	visuals[entry.id] = visual
	if def.style == "boss" then
		BossShow.bossSeen(entry.id)
	elseif fresh then
		playClip(visual, "spawn")
	end
end

local function dropVisual(id: number, visual: Visual)
	visuals[id] = nil
	if visual.def.style == "boss" then
		BossShow.bossGone(id)
	end
	giveBack(visual)
end

local function die(id: number, visual: Visual, instantly: boolean)
	local now = os.clock()
	visuals[id] = nil
	forgotten[id] = now + FORGET_SECONDS
	local boss = visual.def.style == "boss"
	if boss then
		BossShow.bossGone(id)
	end
	if instantly then
		giveBack(visual)
		return
	end
	if #dying >= MAX_DYING then
		giveBack((table.remove(dying, 1) :: Dying).visual)
	end
	visual.body.rig:flash(false)
	visual.flashUntil = 0
	visual.body.rig:play("death")
	-- Leci lekko do tyłu, bo pada na plecy.
	local push = if boss then 0 else 7 * math.min(1.6 / visual.def.radius, 1)
	table.insert(dying, {
		visual = visual,
		untilTime = clock + (if boss then BOSS_DEATH_SECONDS else DEATH_SECONDS),
		pushX = math.sin(visual.yaw) * push,
		pushZ = math.cos(visual.yaw) * push,
	})
end

local function resetStream()
	for id, visual in visuals do
		dropVisual(id, visual)
	end
	for _, item in dying do
		giveBack(item.visual)
	end
	table.clear(dying)
	table.clear(queue)
	table.clear(forgotten)
	table.clear(hidden)
	lastSequence = -1
end

local function clearAll()
	resetStream()
	for _, pool in pools do
		for _, body in pool do
			pcall(body.rig.destroy, body.rig)
		end
	end
	table.clear(pools)
	table.clear(moveParts)
	table.clear(moveCFrames)
end

local function receive(data: unknown)
	if type(data) ~= "buffer" or not arena then
		return
	end
	local sequence, entries = Snapshot.read(data)
	if sequence <= lastSequence then
		if sequence + RESTART_GAP > lastSequence then
			return
		end
		resetStream()
	end

	local now = os.clock()
	local time = sequence * Config.StepSeconds
	local offset = time - now
	local first = lastSequence < 0
	if first then
		clockOffset = offset
		fromTime, toTime = time, time
		playTime = time - DELAY
	elseif math.abs(offset - clockOffset) > CLOCK_SNAP then
		clockOffset = offset
	else
		clockOffset += (offset - clockOffset) * 0.1
	end
	lastSequence = sequence
	latestTime = time

	-- Pojawianie i znikanie od razu; tylko ruch jest opóźniony.
	local present: { [number]: boolean } = {}
	local positions: { Vector3 }? = nil
	for _, entry in entries do
		local key = kindNames[entry.kind]
		-- Paczka bez gwarancji kolejności może jeszcze pochodzić z poprzedniej areny.
		if not key or not allowed[key] or (forgotten[entry.id] or 0) > now then
			continue
		end
		present[entry.id] = true
		local visual: Visual? = visuals[entry.id]
		if visual and visual.kind ~= key then
			dropVisual(entry.id, visual)
			visual = nil
		end
		if visual then
			if entry.health < visual.health - 0.001 and now - visual.lastFlash > 0.2 then
				flash(visual, now)
			end
			visual.health = entry.health
		else
			local targets = positions or livePlayers()
			positions = targets
			addVisual(entry, key, yawToNearest(entry.x, entry.z, targets) or 0, now, not first)
		end
	end
	for id, visual in visuals do
		if not present[id] then
			-- Wróg znika z listy tylko wtedy, gdy zginął; `kills` może dojść później.
			die(id, visual, false)
		end
	end
	for id, untilTime in forgotten do
		if untilTime <= now then
			forgotten[id] = nil
		end
	end

	table.insert(queue, { time = time, entries = entries })
	if #queue > MAX_QUEUE then
		table.remove(queue, 1)
	end
end

local function onFx(message: any)
	if type(message) ~= "table" or not arena then
		return
	end
	-- Osobny wątek: błąd w widowisku nie zatrzyma reakcji wrogów.
	task.spawn(BossShow.fx, message)
	local now = os.clock()
	for _, data in message.telegraphs or {} do
		local visual = visuals[data.id]
		if visual and visual.def.style == "explode" then
			visual.fuseFrom, visual.fuseUntil = clock, clock + data.seconds
		end
	end
	for _, id in message.attacks or {} do
		local visual = visuals[id]
		if visual and visual.clip ~= "slam" and visual.clip ~= "charge" then
			playClip(visual, "attack", if visual.def.style == "explode" then 0.9 else nil)
		end
	end
	for _, hit in message.hits or {} do
		local visual = visuals[hit.id]
		if visual then
			flash(visual, now)
			-- Trafienie nie przerywa ciosu ani zapowiedzianego ataku.
			if now - visual.lastHit > HIT_GAP and not visual.clip and visual.def.style ~= "boss" then
				playClip(visual, "hit")
			end
			visual.lastHit = now
		end
	end
	for _, kill in message.kills or {} do
		local visual = visuals[kill.id]
		if visual and visual.kind == kill.kind then
			local burst = false
			for _, explosion in message.explosions or {} do
				if math.abs(explosion.x - kill.x) + math.abs(explosion.z - kill.z) < 0.1 then
					burst = true
				end
			end
			die(kill.id, visual, burst)
		else
			forgotten[kill.id] = now + FORGET_SECONDS
		end
	end
end

-- Ruch ----------------------------------------------------------------------

local function nextSegment(snapshot: Queued)
	fromTime, toTime = toTime, snapshot.time
	for _, visual in visuals do
		visual.fromX, visual.fromZ = visual.toX, visual.toZ
		visual.moving = false
	end
	local duration = math.max(toTime - fromTime, Config.StepSeconds)
	local positions = livePlayers()
	for _, entry in snapshot.entries do
		local visual = visuals[entry.id]
		if not visual or visual.def.id ~= entry.kind then
			continue
		end
		visual.toX, visual.toZ = entry.x, entry.z
		local dx, dz = entry.x - visual.fromX, entry.z - visual.fromZ
		local distance = math.sqrt(dx * dx + dz * dz)
		if distance > TELEPORT then
			visual.fromX, visual.fromZ = entry.x, entry.z
			visual.wait = math.huge
			playClip(visual, "spawn")
			distance = 0
		end
		visual.speed = distance / duration
		-- Wolniejszy ruch to tylko rozpychanie w tłumie, nie chód.
		if visual.speed > visual.def.speed * 0.3 then
			visual.moving = true
			if clock >= visual.lookUntil then
				visual.goalYaw = math.atan2(-dx, -dz)
			end
		elseif clock >= visual.lookUntil then
			visual.goalYaw = yawToNearest(entry.x, entry.z, positions) or visual.goalYaw
		end
	end
end

-- Co ile klatek liczyć pozę: daleko i za plecami kamery ruch nóg i tak ginie.
local function poseEvery(dx: number, dz: number, look: Vector3, radius: number): number
	local distance = math.sqrt(dx * dx + dz * dz)
	if distance > 25 + radius and dx * look.X + dz * look.Z < -5 then
		return 4
	elseif distance > 110 then
		return 3
	elseif distance > 60 then
		return 2
	end
	return 1
end

local cameraCover: ((number, number, number, number) -> number)? = nil

local function render(dt: number)
	if not arena and #moveParts == 0 then
		return
	end
	local now = os.clock()
	frame += 1
	-- Wejście bossa też wstrzymuje grę, ale wtedy boss ma się ruszać.
	if player:GetAttribute("Paused") == true and player:GetAttribute("Cinematic") ~= true then
		dt = 0
	end
	clock += dt
	playTime = math.min(math.max(playTime, now + clockOffset - DELAY), latestTime)
	while #queue > 0 and (playTime > toTime or queue[1].time <= toTime) do
		nextSegment(table.remove(queue, 1) :: Queued)
	end

	local length = toTime - fromTime
	local alpha = if length > 0 then math.clamp((playTime - fromTime) / length, 0, 1) else 1
	local stalled = alpha >= 1 and #queue == 0
	local turn = 1 - math.exp(-TURN_SPEED * dt)
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local look = if camera then camera.CFrame.LookVector else Vector3.zero

	for id, visual in visuals do
		local def, body = visual.def, visual.body
		local rig = body.rig
		if visual.fuseUntil > 0 then
			-- Lont: błyska coraz szybciej, aż do wybuchu.
			if clock >= visual.fuseUntil + 0.3 then
				visual.fuseUntil = 0
				rig:flash(false)
			else
				local t = math.clamp((clock - visual.fuseFrom) / (visual.fuseUntil - visual.fuseFrom), 0, 1)
				rig:flash(math.floor((3 + 7 * t) * t * 2) % 2 == 1)
			end
		elseif visual.flashUntil > 0 and now >= visual.flashUntil then
			visual.flashUntil = 0
			rig:flash(false)
		end
		if visual.clip and clock >= visual.clipUntil then
			visual.clip = nil
			visual.base = ""
		end
		local base = if visual.moving and not stalled then "walk" else "idle"
		if not visual.clip and base ~= visual.base then
			visual.base = base
			rig:play(base)
		elseif body.block and base ~= visual.base then
			-- Klocki idą nogami także w trakcie ciosu.
			visual.base = base
			rig:play(base)
		end

		local difference = (visual.goalYaw - visual.yaw + math.pi) % (2 * math.pi) - math.pi
		visual.yaw += difference * turn
		local x = visual.fromX + (visual.toX - visual.fromX) * alpha
		local z = visual.fromZ + (visual.toZ - visual.fromZ) * alpha
		visual.x, visual.z = x, z

		visual.wait += dt
		local worldX, worldZ = origin.X + x, origin.Z + z
		local dx, dz = worldX - eye.X, worldZ - eye.Z
		if def.radius >= 2.5 and def.style ~= "boss" and visual.health < 0.999 and not hidden[id] then
			BossShow.bar(id, Vector3.new(worldX, origin.Y + def.height + 1.2, worldZ), visual.health, dt)
		end
		if visual.wait < 100 and (frame + id) % poseEvery(dx, dz, look, def.radius) ~= 0 then
			continue
		end
		local step = math.min(visual.wait, 0.25)
		visual.wait = 0
		if body.block then
			rig.pace = math.clamp(visual.speed / def.speed, 0.6, 2.2)
		end
		local first = #moveParts + 1
		local ground = if hidden[id]
			then PARKED
			else CFrame.new(worldX, origin.Y, worldZ) * CFrame.Angles(0, visual.yaw, 0)
		rig:pose(ground, step, moveParts, moveCFrames)

		if dx * dx + dz * dz < 1600 then
			local cover = cameraCover
			setFade(body, if cover then cover(worldX, worldZ, def.radius, def.height) else 0, first, if def.style == "boss" then MAX_BOSS_FADE else nil)
		elseif body.fade > 0 then
			setFade(body, 0, first)
		end
	end

	for i = #dying, 1, -1 do
		local item = dying[i]
		local visual = item.visual
		if clock >= item.untilTime then
			table.remove(dying, i)
			giveBack(visual)
			continue
		end
		visual.x += item.pushX * dt
		visual.z += item.pushZ * dt
		local slow = math.exp(-5 * dt)
		item.pushX *= slow
		item.pushZ *= slow
		visual.body.rig:pose(
			CFrame.new(origin + Vector3.new(visual.x, 0, visual.z)) * CFrame.Angles(0, visual.yaw, 0),
			dt,
			moveParts,
			moveCFrames
		)
	end

	if #moveParts > 0 then
		Workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveCFrames)
	end
end

-- Dla BossShow ---------------------------------------------------------------

local function newHost(): BossShow.Host
	return {
		folder = folder,
		position = function(id)
			local visual = visuals[id]
			return if visual then origin + Vector3.new(visual.x, 0, visual.z) else nil
		end,
		height = function(id)
			local visual = visuals[id]
			return if visual then visual.def.height else 5
		end,
		kind = function(id)
			local visual = visuals[id]
			return if visual then visual.kind else nil
		end,
		rig = function(id)
			local visual = visuals[id]
			return if visual then visual.body.rig else nil
		end,
		play = function(id, clip, lead)
			local visual = visuals[id]
			if visual then
				playClip(visual, clip, lead)
			end
		end,
		look = function(id, x, z, seconds)
			local visual = visuals[id]
			if visual then
				local dx, dz = x - visual.x, z - visual.z
				if dx * dx + dz * dz > 0.25 then
					visual.goalYaw = math.atan2(-dx, -dz)
				end
				visual.lookUntil = clock + seconds
			end
		end,
		hide = function(id, isHidden)
			hidden[id] = if isHidden then true else nil
			local visual = visuals[id]
			if visual then
				visual.wait = math.huge -- od razu w następnej klatce
			end
		end,
	}
end

local function goTo()
	local id = player:GetAttribute("Arena")
	local new = if type(id) == "string" then Config.Arenas[id] else nil
	if new == arena then
		return
	end
	clearAll()
	arena = new
	table.clear(allowed)
	if new then
		origin = Vector3.new(new.origin.X, new.origin.Y, new.origin.Z)
		for _, key in new.enemies do
			allowed[key] = true
		end
		for _, key in new.bosses do
			allowed[key] = true
		end
	end
	BossShow.setArena(if new then origin else nil)
	preload(tostring(player:GetAttribute("Arena")))
end

local EnemyRenderer = {}

function EnemyRenderer.start()
	if started then
		return
	end
	started = true
	local newFolder = Instance.new("Folder")
	newFolder.Name = "EnemyVisuals"
	newFolder.Parent = Workspace
	folder = newFolder

	loadEnemyRig()
	local cameraModule = script.Parent and script.Parent:FindFirstChild("CameraRig")
	if cameraModule then
		pcall(function()
			cameraCover = (require :: any)(cameraModule).cover
		end)
	end
	local ok, problem = pcall(BossShow.start, newHost())
	if not ok then
		warn(`EnemyRenderer: BossShow nie wystartował: {problem}`)
	end

	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local enemies = remotes:WaitForChild("Enemies") :: UnreliableRemoteEvent
	local fx = remotes:WaitForChild("Fx") :: RemoteEvent

	player:GetAttributeChangedSignal("Arena"):Connect(goTo)
	local lastPhase = player:GetAttribute("Phase")
	player:GetAttributeChangedSignal("Phase"):Connect(function()
		local phase = player:GetAttribute("Phase")
		if phase == "Playing" and lastPhase ~= "Dead" and arena then
			-- „Zagraj jeszcze raz” na tej samej arenie: numery wrogów zaczynają się od nowa.
			resetStream()
			BossShow.setArena(origin)
		end
		lastPhase = phase
	end)
	goTo()
	preload("City")
	enemies.OnClientEvent:Connect(receive)
	fx.OnClientEvent:Connect(onFx)
	RunService.PreRender:Connect(function(dt: number)
		render(dt)
		BossShow.update(dt)
	end)
end

return EnemyRenderer
