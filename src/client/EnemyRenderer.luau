--!strict
-- Rysuje wrogów z paczek `Remotes.Enemies`. Pozycje pokazujemy ok. 100 ms
-- wstecz, żeby ruch był płynny mimo zgubionych i spóźnionych paczek.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Snapshot = require(Shared:WaitForChild("Snapshot"))

local DELAY = 0.1
local CLOCK_SNAP = 0.25
local RESTART_GAP = 40 -- paczka starsza o tyle numerów to nowa runda, nie spóźnienie
local MAX_QUEUE = 20
local FLASH_SECONDS = 0.1
local MAX_HIGHLIGHTS = 8
local TURN_SPEED = 10
local WHITE = Color3.new(1, 1, 1)
-- Nieużywane modele czekają wysoko nad mapą: to tańsze niż zmiana Parent.
local PARKED = CFrame.new(0, 10000, 0)

type Template = {
	model: Model,
	offset: CFrame, -- od punktu na ziemi do środka głównej części
	custom: boolean,
}
type Body = {
	model: Model,
	root: BasePart,
	offset: CFrame,
	custom: boolean,
	flashParts: { BasePart },
	flashColors: { Color3 },
	highlight: Highlight?,
}
type Visual = {
	kind: number,
	body: Body,
	health: number,
	fromX: number,
	fromZ: number,
	toX: number,
	toZ: number,
	yaw: number,
	goalYaw: number,
	moving: boolean,
	walk: number, -- 0 = stoi, 1 = idzie
	phase: number,
	flashUntil: number, -- 0 = nie błyska
}
type Queued = { time: number, entries: { Snapshot.Entry } }

local kindNames: { [number]: string } = {}
for name, def in Config.Enemies do
	kindNames[def.id] = name
end

local folder: Folder
local state: Instance
local templates: { [number]: Template } = {}
local pools: { [number]: { Body } } = {}
local visuals: { [number]: Visual } = {}
local freeHighlights: { Highlight } = {}
local highlightCount = 0

local lastSequence = -1
local queue: { Queued } = {}
local fromTime, toTime, latestTime, playTime = 0, 0, 0, 0
local clockOffset = 0

local moveParts: { BasePart } = {}
local moveCFrames: { CFrame } = {}

-- Modele ------------------------------------------------------------------

local function preparePart(part: BasePart, root: BasePart)
	part.Anchored = part == root
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Massless = part ~= root
	if part ~= root then
		local weld = Instance.new("Weld")
		weld.Part0 = root
		weld.Part1 = part
		weld.C0 = root.CFrame:ToObjectSpace(part.CFrame)
		weld.Parent = part
	end
end

local function buildDefault(name: string): Template
	local def = Config.Enemies[name]
	local scale = def.scale
	local skin = Color3.fromRGB(def.color[1], def.color[2], def.color[3])
	local model = Instance.new("Model")
	model.Name = name

	local function add(partName: string, size: Vector3, position: Vector3, color: Color3): Part
		local part = Instance.new("Part")
		part.Name = partName
		part.Size = size * scale
		part.CFrame = CFrame.new(position * scale)
		part.Color = color
		part.Material = Enum.Material.SmoothPlastic
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		part.Parent = model
		return part
	end

	local torso = add("Torso", Vector3.new(2, 2, 1), Vector3.new(0, 3, 0), skin:Lerp(Color3.new(), 0.45))
	add("Head", Vector3.new(1.2, 1.2, 1.2), Vector3.new(0, 4.6, -0.1), skin)
	add("LeftArm", Vector3.new(0.7, 0.7, 2.2), Vector3.new(-1.35, 3.5, -0.9), skin)
	add("RightArm", Vector3.new(0.7, 0.7, 2.2), Vector3.new(1.35, 3.5, -0.9), skin)
	add("Legs", Vector3.new(1.8, 2, 0.9), Vector3.new(0, 1, 0), Color3.fromRGB(50, 52, 62))
	for _, part in model:GetChildren() do
		preparePart(part :: BasePart, torso)
	end
	model.PrimaryPart = torso
	return { model = model, offset = CFrame.new(0, 3 * scale, 0), custom = false }
end

-- Ręce wyciągnięte do przodu, jak u zombie. Działa dla postaci R6 i R15.
local function raiseArms(model: Model, root: BasePart)
	for _, names in {
		{ "Left Arm", "LeftUpperArm", "LeftLowerArm", "LeftHand" },
		{ "Right Arm", "RightUpperArm", "RightLowerArm", "RightHand" },
	} do
		local shoulder: CFrame? = nil
		for _, name in names do
			local part = model:FindFirstChild(name)
			if part and part:IsA("BasePart") then
				local pivot = shoulder
					or CFrame.new(part.CFrame * Vector3.new(0, part.Size.Y * 0.4, 0)) * root.CFrame.Rotation
				shoulder = pivot
				part.CFrame = pivot * CFrame.Angles(math.rad(80), 0, 0) * pivot:ToObjectSpace(part.CFrame)
			end
		end
	end
end

-- Zwykłe ubrania (Shirt, Pants) widać tylko na modelu z Humanoidem, więc wtedy go
-- zostawiamy, ale bez chodzenia, fizyki i paska zdrowia.
local function quietHumanoid(humanoid: Humanoid)
	humanoid.EvaluateStateMachine = false
	humanoid.RequiresNeck = false
	humanoid.BreakJointsOnDeath = false
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid:ClearAllChildren()
end

local function prepareCustom(source: Model): Template?
	local model = source:Clone()
	local root = model.PrimaryPart
	if not root then
		warn(`[EnemyRenderer] Model {source.Name} nie ma PrimaryPart, używam zwykłego zombie`)
		model:Destroy()
		return nil
	end
	local dressed = model:FindFirstChildWhichIsA("Clothing", true) ~= nil
		or model:FindFirstChildWhichIsA("ShirtGraphic", true) ~= nil
	raiseArms(model, root)
	local parts: { BasePart } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			table.insert(parts, item)
		elseif item:IsA("Humanoid") and dressed then
			quietHumanoid(item)
		elseif
			item:IsA("LuaSourceContainer")
			or item:IsA("Humanoid")
			or item:IsA("JointInstance")
			or item:IsA("WeldConstraint")
			or item:IsA("Constraint")
		then
			item:Destroy()
		end
	end
	-- Najniższy punkt liczymy w układzie PrimaryPart, bo to ona stoi pionowo.
	local lowest = math.huge
	for _, part in parts do
		local relative = root.CFrame:ToObjectSpace(part.CFrame)
		local size = part.Size
		local half = (
			math.abs(relative.RightVector.Y) * size.X
			+ math.abs(relative.UpVector.Y) * size.Y
			+ math.abs(relative.LookVector.Y) * size.Z
		) / 2
		lowest = math.min(lowest, relative.Position.Y - half)
		preparePart(part, root)
	end
	return { model = model, offset = CFrame.new(0, -lowest, 0), custom = true }
end

local function getTemplate(kind: number): Template
	local existing = templates[kind]
	if existing then
		return existing
	end
	local name = kindNames[kind]
	local models = ReplicatedStorage:FindFirstChild("EnemyModels")
	local source = models and models:FindFirstChild(name)
	local template = if source and source:IsA("Model") then prepareCustom(source) else nil
	local result = template or buildDefault(name)
	result.model:PivotTo(PARKED)
	templates[kind] = result
	return result
end

local function takeBody(kind: number): Body
	local pool = pools[kind]
	local pooled = pool and table.remove(pool)
	if pooled then
		return pooled
	end
	local template = getTemplate(kind)
	local model = template.model:Clone()
	local flashParts: { BasePart } = {}
	local flashColors: { Color3 } = {}
	if not template.custom then
		for _, part in model:GetChildren() do
			if part:IsA("BasePart") and part.Name ~= "Legs" then
				table.insert(flashParts, part)
				table.insert(flashColors, part.Color)
			end
		end
	end
	model.Parent = folder
	return {
		model = model,
		root = model.PrimaryPart :: BasePart,
		offset = template.offset,
		custom = template.custom,
		flashParts = flashParts,
		flashColors = flashColors,
		highlight = nil,
	}
end

-- Błysk po trafieniu --------------------------------------------------------

local function startFlash(visual: Visual, now: number)
	local body = visual.body
	if visual.flashUntil == 0 then
		if body.custom then
			-- Color nie rozjaśnia modeli z teksturą, więc tu używamy Highlight.
			local highlight = table.remove(freeHighlights)
			if not highlight then
				if highlightCount >= MAX_HIGHLIGHTS then
					return
				end
				highlightCount += 1
				local new = Instance.new("Highlight")
				new.FillColor = WHITE
				new.FillTransparency = 0.25
				new.OutlineTransparency = 1
				new.DepthMode = Enum.HighlightDepthMode.Occluded
				new.Parent = folder
				highlight = new
			end
			local shown = highlight :: Highlight
			shown.Adornee = body.model
			shown.Enabled = true
			body.highlight = shown
		else
			for _, part in body.flashParts do
				part.Color = WHITE
			end
		end
	end
	visual.flashUntil = now + FLASH_SECONDS
end

local function stopFlash(visual: Visual)
	if visual.flashUntil == 0 then
		return
	end
	visual.flashUntil = 0
	local body = visual.body
	for i, part in body.flashParts do
		part.Color = body.flashColors[i]
	end
	local highlight = body.highlight
	if highlight then
		highlight.Enabled = false
		highlight.Adornee = nil
		body.highlight = nil
		table.insert(freeHighlights, highlight)
	end
end

-- Lista wrogów --------------------------------------------------------------

local function removeVisual(id: number, visual: Visual)
	stopFlash(visual)
	visuals[id] = nil
	visual.body.root.CFrame = PARKED
	local pool = pools[visual.kind]
	if not pool then
		pool = {}
		pools[visual.kind] = pool
	end
	table.insert(pool, visual.body)
end

local function resetStream()
	for id, visual in visuals do
		removeVisual(id, visual)
	end
	table.clear(queue)
	lastSequence = -1
end

local function clearAll()
	resetStream()
	for _, template in templates do
		template.model:Destroy()
	end
	table.clear(templates)
	table.clear(pools)
	table.clear(freeHighlights)
	highlightCount = 0
	folder:ClearAllChildren()
end

local function livePlayerPositions(): { Vector3 }
	local positions = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character and player:GetAttribute("Alive") == true then
			table.insert(positions, character:GetPivot().Position)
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

local function receive(data: unknown)
	if type(data) ~= "buffer" or state:GetAttribute("Phase") == "Lobby" then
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
	if lastSequence < 0 then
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

	-- Pojawianie, znikanie i błysk od razu; tylko ruch jest opóźniony.
	local present: { [number]: boolean } = {}
	local positions: { Vector3 }? = nil
	for _, entry in entries do
		if not kindNames[entry.kind] then
			continue
		end
		present[entry.id] = true
		local visual = visuals[entry.id]
		if visual and visual.kind ~= entry.kind then
			removeVisual(entry.id, visual)
			visual = nil :: any
		end
		if visual then
			if entry.health < visual.health then
				startFlash(visual, now)
			end
			visual.health = entry.health
		else
			local targets = positions or livePlayerPositions()
			positions = targets
			local yaw = yawToNearest(entry.x, entry.z, targets) or 0
			visuals[entry.id] = {
				kind = entry.kind,
				body = takeBody(entry.kind),
				health = entry.health,
				fromX = entry.x,
				fromZ = entry.z,
				toX = entry.x,
				toZ = entry.z,
				yaw = yaw,
				goalYaw = yaw,
				moving = false,
				walk = 0,
				phase = math.random() * 2 * math.pi,
				flashUntil = 0,
			}
		end
	end
	for id, visual in visuals do
		if not present[id] then
			removeVisual(id, visual)
		end
	end

	table.insert(queue, { time = time, entries = entries })
	if #queue > MAX_QUEUE then
		table.remove(queue, 1)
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
	local positions = livePlayerPositions()
	for _, entry in snapshot.entries do
		local visual = visuals[entry.id]
		if not visual or visual.kind ~= entry.kind then
			continue
		end
		visual.toX, visual.toZ = entry.x, entry.z
		local dx, dz = entry.x - visual.fromX, entry.z - visual.fromZ
		-- Wolniejszy ruch to tylko rozpychanie w tłumie, nie chód.
		local slowest = Config.Enemies[kindNames[visual.kind]].speed * 0.3 * duration
		if dx * dx + dz * dz > slowest * slowest then
			visual.moving = true
			visual.goalYaw = math.atan2(-dx, -dz)
		else
			visual.goalYaw = yawToNearest(entry.x, entry.z, positions) or visual.goalYaw
		end
	end
end

local function render(dt: number)
	if next(visuals) == nil and #queue == 0 then
		return
	end
	local now = os.clock()
	playTime = math.min(math.max(playTime, now + clockOffset - DELAY), latestTime)
	while #queue > 0 and (playTime > toTime or queue[1].time <= toTime) do
		nextSegment(table.remove(queue, 1) :: Queued)
	end

	local length = toTime - fromTime
	local alpha = if length > 0 then math.clamp((playTime - fromTime) / length, 0, 1) else 1
	local stalled = alpha >= 1 and #queue == 0
	local turn = 1 - math.exp(-TURN_SPEED * dt)

	table.clear(moveParts)
	table.clear(moveCFrames)
	for _, visual in visuals do
		if visual.flashUntil > 0 and now >= visual.flashUntil then
			stopFlash(visual)
		end
		local def = Config.Enemies[kindNames[visual.kind]]
		local walkGoal = if visual.moving and not stalled then 1 else 0
		visual.walk += (walkGoal - visual.walk) * turn
		visual.phase = (visual.phase + dt * def.speed / def.scale) % (2 * math.pi)
		local difference = (visual.goalYaw - visual.yaw + math.pi) % (2 * math.pi) - math.pi
		visual.yaw += difference * turn

		local walk = visual.walk
		local x = visual.fromX + (visual.toX - visual.fromX) * alpha
		local z = visual.fromZ + (visual.toZ - visual.fromZ) * alpha
		local bob = math.abs(math.cos(visual.phase)) * 0.25 * def.scale * walk
		table.insert(moveParts, visual.body.root)
		table.insert(
			moveCFrames,
			CFrame.new(x, bob, z)
				* CFrame.fromOrientation(-0.08 * walk, visual.yaw, math.sin(visual.phase) * 0.1 * walk)
				* visual.body.offset
		)
	end
	if #moveParts > 0 then
		Workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

local EnemyRenderer = {}

function EnemyRenderer.start()
	local newFolder = Instance.new("Folder")
	newFolder.Name = "EnemyVisuals"
	newFolder.Parent = Workspace
	folder = newFolder

	state = ReplicatedStorage:WaitForChild("State")
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local enemies = remotes:WaitForChild("Enemies") :: UnreliableRemoteEvent

	state:GetAttributeChangedSignal("Phase"):Connect(function()
		local phase = state:GetAttribute("Phase")
		if phase == "Lobby" then
			clearAll()
		elseif phase == "Playing" then
			resetStream()
		end
	end)
	enemies.OnClientEvent:Connect(receive)
	RunService.PreRender:Connect(render)
end

return EnemyRenderer
