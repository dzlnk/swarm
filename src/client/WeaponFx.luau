--!strict
-- Rysuje pociski, ostrza, aury, rozbryzgi i zebrane kryształy. Sam obraz, bez
-- wpływu na grę. Co klatkę każdy efekt bierze kolejne części ze swojego zestawu,
-- a niepotrzebne odjeżdżają daleko: nic nie jest tworzone ani niszczone w trakcie.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Sim = require(Shared:WaitForChild("Sim"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

type Shot = { id: number, x: number, z: number, dx: number, dz: number }
type Kill = { x: number, z: number, scale: number }
type Taken = { x: number, z: number, xp: number, heal: boolean, userId: number }
type Message = { shots: { Shot }?, ended: { number }?, kills: { Kill }?, taken: { Taken }? }

type Bolt = { position: Vector3, direction: Vector3, life: number }
type Shard = { position: Vector3, velocity: Vector3, spin: number, angle: number }
type Flyer = { from: Vector3, userId: number, age: number, batch: Batch }
type Batch = { template: Part, parts: { Part }, used: number, shown: number }

local HEIGHT = 2.5
local PARKED = CFrame.new(0, 5000, 0)
local LAY_FLAT = CFrame.Angles(0, 0, math.pi / 2)

local MAX_BOLTS = 150
local MAX_SHARDS = 90
local MAX_FLYERS = 40
local FLY_SECONDS = 0.25
local SHARD_GRAVITY = Vector3.new(0, -60, 0)
local GEM_STEP = 1 / 30

local WeaponFx = {}

local started = false

function WeaponFx.start()
	if started then
		return
	end
	started = true

	local state = ReplicatedStorage:WaitForChild("State")
	local fx = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Fx") :: RemoteEvent

	local folder = Instance.new("Folder")
	folder.Name = "WeaponFx"
	folder.Parent = Workspace

	-- Wszystkie ruchy z klatki trafiają do jednego BulkMoveTo.
	local moveParts: { BasePart } = {}
	local moveCFrames: { CFrame } = {}

	local function move(part: BasePart, cframe: CFrame)
		table.insert(moveParts, part)
		table.insert(moveCFrames, cframe)
	end

	local batches: { Batch } = {}

	local function newBatch(name: string, size: Vector3, color: Color3, material: Enum.Material): Batch
		local part = Instance.new("Part")
		part.Name = name
		part.Size = size
		part.Color = color
		part.Material = material
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.CFrame = PARKED
		local batch: Batch = { template = part, parts = {}, used = 0, shown = 0 }
		table.insert(batches, batch)
		return batch
	end

	local function put(batch: Batch, cframe: CFrame): Part
		batch.used += 1
		local part = batch.parts[batch.used]
		if not part then
			part = batch.template:Clone()
			part.Parent = folder
			batch.parts[batch.used] = part
		end
		move(part, cframe)
		return part
	end

	local neon, smooth = Enum.Material.Neon, Enum.Material.SmoothPlastic
	local gemSize = Vector3.new(0.9, 0.9, 0.9)
	local boltBatch = newBatch("Bolt", Vector3.new(0.45, 0.45, 2.4), Color3.fromRGB(255, 221, 110), neon)
	local bladeBatch = newBatch("Blade", Vector3.new(3.4, 0.25, 0.9), Color3.fromRGB(205, 225, 240), smooth)
	local shardBatch = newBatch("Shard", Vector3.new(0.6, 0.6, 0.6), Color3.fromRGB(150, 58, 52), smooth)
	local auraBatch = newBatch("Aura", Vector3.new(0.1, 1, 1), Color3.fromRGB(140, 220, 70), smooth)
	auraBatch.template.Shape = Enum.PartType.Cylinder
	auraBatch.template.Transparency = 0.75
	-- Kolory i progi XP takie same jak w src/server/GemView.luau.
	local healBatch = newBatch("Heal", gemSize, Color3.fromRGB(255, 90, 120), neon)
	local smallBatch = newBatch("XpSmall", gemSize, Color3.fromRGB(70, 180, 255), neon)
	local tankBatch = newBatch("XpTank", gemSize, Color3.fromRGB(80, 230, 120), neon)
	local mediumBatch = newBatch("XpMedium", gemSize, Color3.fromRGB(190, 100, 255), neon)
	local largeBatch = newBatch("XpLarge", gemSize, Color3.fromRGB(255, 190, 50), neon)

	local bolts: { [number]: Bolt } = {}
	local boltCount = 0
	local shards: { Shard } = {}
	local flyers: { Flyer } = {}
	local gems: { [BasePart]: CFrame } = {}
	local time = 0
	local gemWait = 0

	local function removeBolt(id: number)
		if bolts[id] then
			bolts[id] = nil
			boltCount -= 1
		end
	end

	local function isPlaying(): boolean
		return state:GetAttribute("Phase") == "Playing"
	end

	state:GetAttributeChangedSignal("Phase"):Connect(function()
		if not isPlaying() then
			table.clear(bolts)
			boltCount = 0
			table.clear(shards)
			table.clear(flyers)
		end
	end)

	local function burst(kill: Kill)
		for _ = 1, math.clamp(math.round(3 * kill.scale), 3, 9) do
			if #shards >= MAX_SHARDS then
				return
			end
			local angle = math.random() * 2 * math.pi
			local speed = (5 + 5 * math.random()) * math.sqrt(kill.scale)
			table.insert(shards, {
				position = Vector3.new(kill.x, 1.5 * kill.scale, kill.z),
				velocity = Vector3.new(math.cos(angle) * speed, 8 + 6 * math.random(), math.sin(angle) * speed),
				spin = 6 + 8 * math.random(),
				angle = angle,
			})
		end
	end

	fx.OnClientEvent:Connect(function(message: Message)
		if not isPlaying() then
			return
		end
		for _, shot in message.shots or {} do
			removeBolt(shot.id)
			if boltCount < MAX_BOLTS then
				boltCount += 1
				bolts[shot.id] = {
					position = Vector3.new(shot.x, HEIGHT, shot.z),
					direction = Vector3.new(shot.dx, 0, shot.dz),
					life = Sim.BoltLife,
				}
			end
		end
		for _, id in message.ended or {} do
			removeBolt(id)
		end
		for _, kill in message.kills or {} do
			burst(kill)
		end
		for _, taken in message.taken or {} do
			if #flyers >= MAX_FLYERS then
				break
			end
			table.insert(flyers, {
				from = Vector3.new(taken.x, 1.2, taken.z),
				userId = taken.userId,
				age = 0,
				batch = if taken.heal
					then healBatch
					elseif taken.xp >= 40 then largeBatch
					elseif taken.xp >= 10 then mediumBatch
					elseif taken.xp >= 5 then tankBatch
					else smallBatch,
			})
		end
	end)

	-- W osobnym wątku, żeby brak folderu nie zatrzymał pozostałych modułów.
	task.spawn(function()
		local gemFolder = Workspace:WaitForChild("Gems", math.huge)
		local function add(gem: Instance)
			if gem:IsA("BasePart") then
				gems[gem] = gem.CFrame
			end
		end
		gemFolder.ChildAdded:Connect(add)
		gemFolder.ChildRemoved:Connect(function(gem)
			gems[gem :: BasePart] = nil
		end)
		for _, gem in gemFolder:GetChildren() do
			add(gem)
		end
	end)

	local function rootOf(player: Player): BasePart?
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root else nil
	end

	local function drawBolts(dt: number)
		for id, bolt in bolts do
			bolt.life -= dt
			if bolt.life <= 0 then
				removeBolt(id)
			else
				bolt.position += bolt.direction * (Sim.BoltSpeed * dt)
				put(boltBatch, CFrame.lookAlong(bolt.position, bolt.direction))
			end
		end
	end

	local function drawShards(dt: number)
		for i = #shards, 1, -1 do
			local shard = shards[i]
			shard.velocity += SHARD_GRAVITY * dt
			shard.position += shard.velocity * dt
			shard.angle += shard.spin * dt
			-- Odłamek znika, gdy cały schowa się pod ziemią.
			if shard.position.Y < -0.6 then
				shards[i] = shards[#shards]
				table.remove(shards)
			else
				put(shardBatch, CFrame.new(shard.position) * CFrame.Angles(shard.angle, shard.angle, 0))
			end
		end
	end

	local function drawFlyers(dt: number)
		for i = #flyers, 1, -1 do
			local flyer = flyers[i]
			flyer.age += dt
			local player = Players:GetPlayerByUserId(flyer.userId)
			local root = player and rootOf(player)
			if not root or flyer.age >= FLY_SECONDS then
				flyers[i] = flyers[#flyers]
				table.remove(flyers)
			else
				local progress = (flyer.age / FLY_SECONDS) ^ 2
				put(flyer.batch, CFrame.new(flyer.from:Lerp(root.Position, progress)) * CFrame.Angles(0, flyer.age * 12, 0))
			end
		end
	end

	local function drawPlayers()
		local turn = time / Sim.BladeTurnSeconds * 2 * math.pi
		for index, player in Players:GetPlayers() do
			local blades = (player:GetAttribute("Lv_blades") or 0) :: number
			local aura = (player:GetAttribute("Lv_aura") or 0) :: number
			local root = if blades > 0 or aura > 0 then rootOf(player) else nil
			if not root or not player:GetAttribute("Alive") then
				continue
			end
			local stats = Upgrades.stats({ blades = blades, aura = aura })
			local x, z = root.Position.X, root.Position.Z
			for i = 1, stats.bladeCount do
				local angle = turn + i / stats.bladeCount * 2 * math.pi
				put(
					bladeBatch,
					CFrame.new(x, HEIGHT, z) * CFrame.Angles(0, angle, 0) * CFrame.new(stats.bladeRadius, 0, 0)
				)
			end
			if stats.auraRadius > 0 then
				-- Nad najwyższą podłogą mapy (0.5); różne wysokości, żeby aury nie migotały.
				local part = put(auraBatch, CFrame.new(x, 0.52 + 0.04 * index, z) * LAY_FLAT)
				local size = Vector3.new(0.1, stats.auraRadius * 2, stats.auraRadius * 2)
				if part.Size ~= size then
					part.Size = size
				end
			end
		end
	end

	local function drawGems(dt: number)
		gemWait += dt
		if gemWait < GEM_STEP then
			return
		end
		gemWait = 0
		local spin = CFrame.Angles(0, time * 2, 0)
		for gem, base in gems do
			local lift = 0.25 + 0.25 * math.sin(time * 3 + base.X)
			move(gem, (base + Vector3.new(0, lift, 0)) * spin)
		end
	end

	RunService.PreRender:Connect(function(dt: number)
		if isPlaying() then
			local worldDt = if state:GetAttribute("Paused") then 0 else dt
			time += worldDt
			drawBolts(worldDt)
			drawShards(worldDt)
			drawPlayers()
			drawGems(worldDt)
			-- Kryształ, który dał poziom, dolatuje także podczas wyboru ulepszenia.
			drawFlyers(dt)
		end
		for _, batch in batches do
			for i = batch.used + 1, batch.shown do
				move(batch.parts[i], PARKED)
			end
			batch.shown = batch.used
			batch.used = 0
		end
		if #moveParts > 0 then
			Workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
			table.clear(moveParts)
			table.clear(moveCFrames)
		end
	end)
end

return WeaponFx
