--!strict
-- Widowisko wokół wrogów: wejście bossa, jego aura, zapowiedzi ataków na ziemi,
-- plucie, wybuchy, paski życia i liczby obrażeń. Sam obraz, bez wpływu na grę.
-- Uruchamia i napędza go EnemyRenderer (Host); współrzędne z serwera są względem areny.
-- Co klatkę każdy efekt bierze kolejne gotowe części, a zbędne znikają: nic się nie mnoży.
local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

export type Host = {
	folder: Folder,
	position: (id: number) -> Vector3?, -- w świecie, na ziemi
	height: (id: number) -> number,
	kind: (id: number) -> string?,
	rig: (id: number) -> any,
	play: (id: number, clip: string, lead: number?) -> (),
	look: (id: number, x: number, z: number, seconds: number) -> (), -- względem areny
	hide: (id: number, hidden: boolean) -> (),
}
type Telegraph = {
	id: number,
	type: string,
	x: number,
	z: number,
	x2: number,
	z2: number,
	radius: number,
	left: number,
	total: number,
	boss: boolean,
	color: Color3,
}
type Spit = { x: number, z: number, tx: number, tz: number, radius: number, age: number, total: number, color: Color3 }
type Effect = {
	kind: string,
	at: Vector3, -- względem areny
	radius: number,
	color: Color3,
	age: number,
	life: number,
	moves: { Vector3 }?,
	id: number?,
}
type Ring = { item: CylinderHandleAdornment, inner: number, outer: number, height: number }
type Batch = { template: Part, parts: { Part }, used: number, shown: number }
type Puff = { part: Part, smoke: ParticleEmitter, spark: ParticleEmitter, light: PointLight, glow: number }
type Number = {
	part: Part,
	gui: BillboardGui,
	label: TextLabel,
	scale: UIScale,
	id: number,
	amount: number,
	crit: boolean,
	age: number,
	from: Vector3,
	side: number,
	busy: boolean,
}
type Bar = { part: Part, gui: BillboardGui, fill: Frame, lost: Frame, health: number, trail: number, seen: boolean }
type Intro = {
	id: number,
	kind: string,
	at: Vector3, -- w świecie
	started: number,
	age: number,
	seconds: number,
	custom: boolean,
	skip: (() -> ())?,
	angle: number,
	walls: { BasePart },
	height: number,
	color: Color3,
	revealed: boolean,
}

local BossShow = {}

local player = Players.LocalPlayer
local rgb = Color3.fromRGB
local WHITE = Color3.new(1, 1, 1)
local RED = rgb(255, 42, 38)
local PURPLE = rgb(186, 90, 255)
local PARKED = CFrame.new(0, 9000, 0)
local FLAT = CFrame.Angles(math.pi / 2, 0, 0) -- walec z HandleAdornment ma oś Z
local UPRIGHT = CFrame.Angles(0, 0, math.pi / 2) -- a Part oś X

local FLOOR = 0.55 -- nad ulicami i chodnikami
local MAX_TELEGRAPHS = 48
local MAX_SPITS = 32
local MAX_EFFECTS = 48
local MAX_BARS = 14
local METEOR_SECONDS = 0.55
local NUMBER_SECONDS = 0.75
local NUMBER_DISTANCE = 90
local MERGE_SECONDS = 0.16
local BAR_DISTANCE = 80
local GRAVITY = 55
local REVEAL_AT = 2.6
local ROAR_AT = 3.6

local touch = UserInputService.TouchEnabled and not UserInputService.MouseEnabled
local maxNumbers = if touch then 14 else 24
local richness = if touch then 0.5 else 1

local host: Host? = nil
local origin: Vector3? = nil
local anchor: Part

local telegraphs: { Telegraph } = {}
local spits: { Spit } = {}
local effects: { Effect } = {}
local numbers: { Number } = {}
local bars: { [number]: Bar } = {}
local freeBars: { Bar } = {}
local barCount = 0
local barTotal = 0

local bossId: number? = nil
local auraRig: any = nil
local auraModule: any = nil -- nil: nasza własna aura
local intro: Intro? = nil
local time = 0

-- Inne moduły (mogą dojść później albo nie działać) ---------------------------

local loaded: { [string]: any } = {}

local function optional(name: string): any
	local known = loaded[name]
	if known ~= nil then
		return known or nil
	end
	local module = script.Parent and script.Parent:FindFirstChild(name)
	if not module or not module:IsA("ModuleScript") then
		return nil
	end
	local ok, result = pcall(function()
		return (require :: any)(module)
	end)
	if not ok then
		warn(`BossShow: {name} nie działa: {result}`)
	end
	loaded[name] = if ok and type(result) == "table" then result else false
	return loaded[name] or nil
end

local lastSounds: { [string]: number } = {}

-- `gap`: najkrótsza przerwa między tymi samymi dźwiękami. `at` względem areny.
local function sound(name: string, at: Vector3?, gap: number)
	local now = os.clock()
	if now - (lastSounds[name] or -math.huge) < gap then
		return
	end
	lastSounds[name] = now
	local audio = optional("Audio")
	if audio then
		pcall(audio.play, name, if at and origin then origin + at else at)
	end
end

local function shake(amount: number, seconds: number, at: Vector3, reach: number)
	local camera, center = Workspace.CurrentCamera, origin
	local rig = optional("CameraRig")
	if not rig or not camera or not center then
		return
	end
	local away = (camera.CFrame.Position - center - at).Magnitude
	local part = math.clamp(1.25 - away / reach, 0, 1)
	if part > 0.05 then
		pcall(rig.shake, amount * part, seconds)
	end
end

local function calmMotion(): boolean
	if GuiService.ReducedMotionEnabled then
		return true
	end
	local data = optional("Data")
	local ok, profile = pcall(function()
		return data and data.profile()
	end)
	local settings = if ok and type(profile) == "table" then profile.settings else nil
	return type(settings) == "table" and (settings.shake == false or settings.shake == 0)
end

-- Kształty: kręgi i pasy na ziemi, części w powietrzu --------------------------

local moveParts: { BasePart } = {}
local moveCFrames: { CFrame } = {}
local rings: { Ring } = {}
local ringsUsed, ringsShown = 0, 0
local boxes: { BoxHandleAdornment } = {}
local boxesUsed, boxesShown = 0, 0
local batches: { Batch } = {}
local orbs: Batch
local chunks: Batch
local pillars: Batch

local function ring(at: Vector3, inner: number, outer: number, height: number, color: Color3, transparency: number)
	if transparency >= 0.99 or outer <= 0.05 then
		return
	end
	ringsUsed += 1
	local slot = rings[ringsUsed]
	if not slot then
		local item = Instance.new("CylinderHandleAdornment")
		item.Adornee = anchor
		item.AlwaysOnTop = false
		item.AdornCullingMode = Enum.AdornCullingMode.Never
		item.Parent = anchor
		slot = { item = item, inner = -1, outer = -1, height = -1 }
		rings[ringsUsed] = slot
	end
	local item = slot.item
	inner = math.clamp(inner, 0, outer - 0.03)
	if slot.outer ~= outer then
		slot.outer = outer
		item.Radius = outer
	end
	if slot.inner ~= inner then
		slot.inner = inner
		item.InnerRadius = inner
	end
	if slot.height ~= height then
		slot.height = height
		item.Height = height
	end
	item.Color3 = color
	item.Transparency = transparency
	item.CFrame = CFrame.new(at) * FLAT
	if ringsUsed > ringsShown then
		item.Visible = true
	end
end

local function box(at: CFrame, size: Vector3, color: Color3, transparency: number)
	boxesUsed += 1
	local item = boxes[boxesUsed]
	if not item then
		item = Instance.new("BoxHandleAdornment")
		item.Adornee = anchor
		item.AlwaysOnTop = false
		item.AdornCullingMode = Enum.AdornCullingMode.Never
		item.Parent = anchor
		boxes[boxesUsed] = item
	end
	item.CFrame = at
	item.Size = size
	item.Color3 = color
	item.Transparency = transparency
	if boxesUsed > boxesShown then
		item.Visible = true
	end
end

local function plainPart(name: string): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.CFrame = PARKED
	return part
end

local function newBatch(name: string, shape: Enum.PartType, material: Enum.Material): Batch
	local part = plainPart(name)
	part.Shape = shape
	part.Material = material
	local batch: Batch = { template = part, parts = {}, used = 0, shown = 0 }
	table.insert(batches, batch)
	return batch
end

local function move(part: BasePart, cframe: CFrame)
	table.insert(moveParts, part)
	table.insert(moveCFrames, cframe)
end

local function put(batch: Batch, cframe: CFrame, size: Vector3, color: Color3, transparency: number)
	local owner, center = host, origin
	if not owner or not center or transparency >= 0.99 then
		return
	end
	batch.used += 1
	local part = batch.parts[batch.used]
	if not part then
		part = batch.template:Clone()
		part.Parent = owner.folder
		batch.parts[batch.used] = part
	end
	if part.Size ~= size then
		part.Size = size
	end
	if part.Color ~= color then
		part.Color = color
	end
	if part.Transparency ~= transparency then
		part.Transparency = transparency
	end
	move(part, cframe + center)
end

local function endShapes()
	for i = ringsUsed + 1, ringsShown do
		rings[i].item.Visible = false
	end
	ringsShown, ringsUsed = ringsUsed, 0
	for i = boxesUsed + 1, boxesShown do
		boxes[i].Visible = false
	end
	boxesShown, boxesUsed = boxesUsed, 0
	for _, batch in batches do
		for i = batch.used + 1, batch.shown do
			move(batch.parts[i], PARKED)
		end
		batch.shown, batch.used = batch.used, 0
	end
	if #moveParts > 0 then
		Workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveCFrames)
	end
end

-- Dym, iskry i błysk światła: kilka gotowych zestawów używanych po kolei --------

local puffs: { Puff } = {}
local nextPuff = 0

local function newEmitter(texture: string, parent: Instance): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Enabled = false
	emitter.Texture = texture
	emitter.Rate = 0
	emitter.Parent = parent
	return emitter
end

local function buildPuffs(parent: Instance)
	for i = 1, 8 do
		local part = plainPart("Puff")
		part.Size = Vector3.new(1, 1, 1)
		part.Transparency = 1
		local smoke = newEmitter("rbxasset://textures/particles/smoke_main.dds", part)
		smoke.Lifetime = NumberRange.new(0.6, 1.2)
		smoke.SpreadAngle = Vector2.new(75, 75)
		smoke.Drag = 3
		smoke.Rotation = NumberRange.new(0, 360)
		smoke.RotSpeed = NumberRange.new(-60, 60)
		smoke.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.45),
			NumberSequenceKeypoint.new(1, 1),
		})
		local spark = newEmitter("rbxasset://textures/particles/sparkles_main.dds", part)
		spark.Lifetime = NumberRange.new(0.35, 0.8)
		spark.SpreadAngle = Vector2.new(70, 70)
		spark.Acceleration = Vector3.new(0, -40, 0)
		spark.LightEmission = 1
		spark.LightInfluence = 0
		spark.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.9), NumberSequenceKeypoint.new(1, 0) })
		local light = Instance.new("PointLight")
		light.Enabled = false
		light.Shadows = false
		light.Parent = part
		part.Parent = parent
		puffs[i] = { part = part, smoke = smoke, spark = spark, light = light, glow = 0 }
	end
end

local function puff(at: Vector3, radius: number, color: Color3, smokes: number, sparks: number, glow: number)
	local center = origin
	if not center or #puffs == 0 then
		return
	end
	nextPuff = nextPuff % #puffs + 1
	local item = puffs[nextPuff]
	item.part.CFrame = CFrame.new(center + at)
	smokes = math.ceil(smokes * richness)
	sparks = math.ceil(sparks * richness)
	if smokes > 0 then
		item.smoke.Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, radius * 0.25),
			NumberSequenceKeypoint.new(1, radius * 0.7),
		})
		item.smoke.Speed = NumberRange.new(radius, radius * 2.4)
		item.smoke.Color = ColorSequence.new(color:Lerp(rgb(120, 112, 106), 0.65))
		item.smoke:Emit(smokes)
	end
	if sparks > 0 then
		item.spark.Speed = NumberRange.new(radius * 2, radius * 4)
		item.spark.Color = ColorSequence.new(color:Lerp(WHITE, 0.3))
		item.spark:Emit(sparks)
	end
	if glow > 0 then
		item.glow = glow
		item.light.Color = color
		item.light.Range = math.min(radius * 3, 60)
		item.light.Brightness = glow
		item.light.Enabled = true
	end
end

local function fadeLights(dt: number)
	for _, item in puffs do
		if item.glow > 0 then
			item.glow = math.max(0, item.glow - dt * 14)
			item.light.Brightness = item.glow
			item.light.Enabled = item.glow > 0
		end
	end
end

-- Krótkie efekty --------------------------------------------------------------

local function effect(kind: string, at: Vector3, radius: number, color: Color3, life: number, count: number?, id: number?)
	if #effects >= MAX_EFFECTS then
		table.remove(effects, 1)
	end
	local moves: { Vector3 }? = nil
	if count then
		local list = {}
		for i = 1, math.ceil(count * richness) do
			local angle = math.random() * 2 * math.pi
			local speed = radius * (0.7 + 1.1 * math.random())
			list[i] = Vector3.new(math.cos(angle) * speed, 12 + 16 * math.random(), math.sin(angle) * speed)
		end
		moves = list
	end
	table.insert(effects, {
		kind = kind, at = at, radius = radius, color = color, age = 0, life = life, moves = moves, id = id,
	})
end

local function easeOut(t: number): number
	return 1 - (1 - t) ^ 3
end

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

local function drawEffect(item: Effect)
	local t = item.age / item.life
	local kind, at, radius, color = item.kind, item.at, item.radius, item.color
	if kind == "shock" then
		local grow = easeOut(t)
		local outer = radius * (0.35 + 0.95 * grow)
		local thick = radius * 0.24 * (1 - t) + 0.15
		ring(at + Vector3.new(0, FLOOR + 0.06, 0), outer - thick, outer, 0.1, color:Lerp(WHITE, 0.55), t)
		ring(at + Vector3.new(0, FLOOR + 0.6, 0), outer - 0.2, outer, 1.2 * (1 - t) + 0.1, color, 0.45 + 0.55 * t)
	elseif kind == "scorch" then
		ring(at + Vector3.new(0, FLOOR - 0.06, 0), 0, radius, 0.05, rgb(22, 16, 18), 0.5 + 0.5 * smooth(t))
	elseif kind == "blast" then
		local size = radius * 2 * (0.3 + 0.7 * easeOut(t))
		put(orbs, CFrame.new(at), Vector3.new(size, size, size), color, 0.35 + 0.65 * t)
		size *= 0.62
		put(orbs, CFrame.new(at), Vector3.new(size, size, size), color:Lerp(WHITE, 0.7), 0.05 + 0.95 * t)
	elseif kind == "column" then
		local width = radius * (1 - t) ^ 1.5
		put(pillars, CFrame.new(at + Vector3.new(0, 40, 0)) * UPRIGHT, Vector3.new(80, width, width), color, 0.25 + 0.7 * t)
	elseif kind == "chunks" and item.moves then
		for i, velocity in item.moves do
			local y = at.Y + velocity.Y * item.age - GRAVITY / 2 * item.age * item.age
			if y > -1 then
				local size = (0.45 + 0.13 * (i % 5)) * math.clamp(radius / 9, 0.6, 1.7)
				put(
					chunks,
					CFrame.new(at.X + velocity.X * item.age, y, at.Z + velocity.Z * item.age)
						* CFrame.Angles(item.age * (5 + i % 4), item.age * (3 + i % 3), i),
					Vector3.new(size, size, size),
					color,
					0
				)
			end
		end
	end
end

local function impact(at: Vector3, radius: number, color: Color3, heavy: boolean)
	effect("shock", at, radius, color, if heavy then 0.55 else 0.4)
	effect("scorch", at, radius * 0.92, color, if heavy then 2.4 else 1.2)
	effect("chunks", at + Vector3.new(0, 0.6, 0), radius, rgb(104, 96, 92):Lerp(color, 0.25), 1.1, if heavy then 14 else 5)
	puff(at + Vector3.new(0, 1, 0), radius, color, if heavy then 22 else 7, if heavy then 24 else 8, if heavy then 8 else 4)
end

local function explode(at: Vector3, radius: number, color: Color3)
	local center = at + Vector3.new(0, 2.5, 0)
	effect("blast", center, radius * 0.85, color, 0.32)
	effect("shock", at, radius, color, 0.45)
	effect("scorch", at, radius * 0.7, color, 1.6)
	effect("chunks", center, radius, color:Lerp(rgb(60, 44, 40), 0.6), 1.1, 9)
	puff(center, radius, color, 12, 18, 9)
	sound("explode", at, 0.08)
	shake(0.55, 0.35, at, 45)
end

-- Zapowiedzi ataków -------------------------------------------------------------

local function drawCircle(item: Telegraph, t: number)
	local at = Vector3.new(item.x, FLOOR, item.z)
	local radius = item.radius
	-- Pod koniec brzeg mruga na biało: teraz albo nigdy.
	local rim = if t > 0.75 and math.floor(item.left * 16) % 2 == 0 then WHITE else item.color
	ring(at, 0, radius, 0.05, item.color, 0.74)
	ring(at + Vector3.new(0, 0.04, 0), 0, radius * t, 0.05, item.color, 0.5)
	ring(at + Vector3.new(0, 0.08, 0), radius - 0.45, radius, 0.08, rim, 0.05)
	-- Niski płotek, bo z wysokości oczu sam krąg jest bardzo płaski.
	ring(at + Vector3.new(0, 0.75, 0), radius - 0.1, radius, 1.4, item.color, 0.72)
end

local function drawCharge(item: Telegraph, t: number)
	local from, to = Vector3.new(item.x, FLOOR, item.z), Vector3.new(item.x2, FLOOR, item.z2)
	local length = (to - from).Magnitude
	if length < 0.1 then
		return
	end
	local lane = CFrame.lookAt(from, to)
	local width, half = item.radius, item.radius / 2
	local rim = if t > 0.75 and math.floor(item.left * 16) % 2 == 0 then WHITE else item.color
	box(lane * CFrame.new(0, 0, -length / 2), Vector3.new(width, 0.05, length), item.color, 0.74)
	local filled = math.max(length * t, 0.05)
	box(lane * CFrame.new(0, 0.05, -filled / 2), Vector3.new(width, 0.05, filled), item.color, 0.5)
	for _, side in { -1, 1 } do
		box(lane * CFrame.new(side * half, 0.1, -length / 2), Vector3.new(0.45, 0.1, length), rim, 0.05)
		box(lane * CFrame.new(side * half, 0.75, -length / 2), Vector3.new(0.12, 1.4, length), item.color, 0.72)
	end
	box(lane * CFrame.new(0, 0.1, -length), Vector3.new(width, 0.1, 0.45), rim, 0.05)
	-- Strzałki płyną w stronę, w którą ruszy boss.
	local arm = width * 0.36
	for i = 0, 3 do
		local along = (i / 4 + time * 0.7) % 1
		local fade = 0.15 + 0.85 * math.abs(along * 2 - 1) ^ 3
		for _, side in { -1, 1 } do
			box(
				lane
					* CFrame.new(side * arm * 0.35, 0.12, -along * length)
					* CFrame.Angles(0, side * math.rad(-45), 0),
				Vector3.new(arm, 0.06, 0.7),
				WHITE,
				math.min(fade, 0.95)
			)
		end
	end
end

local function drawMeteor(item: Telegraph)
	if item.left > METEOR_SECONDS then
		return
	end
	local high = item.left / METEOR_SECONDS
	local at = Vector3.new(item.x + 14 * high, 1 + 62 * high, item.z + 6 * high)
	local size = item.radius * 0.5
	put(orbs, CFrame.new(at), Vector3.new(size, size, size), item.color:Lerp(WHITE, 0.35), 0)
	for i = 1, 3 do
		local small = size * (1 - i * 0.22)
		put(orbs, CFrame.new(at + Vector3.new(14, 62, 6) * (0.05 * i)), Vector3.new(small, small, small), item.color, 0.2 * i)
	end
end

local function drawSummon(item: Telegraph, t: number)
	local at = Vector3.new(item.x, FLOOR, item.z)
	local radius = item.radius
	ring(at, 0, radius * 0.9, 0.05, item.color, 0.8 - 0.3 * t)
	ring(at + Vector3.new(0, 0.05, 0), radius * (1 - t) - 0.3, radius * (1 - t) + 0.05, 0.08, WHITE, 0.2)
	ring(at + Vector3.new(0, 0.08, 0), radius * 0.9 - 0.3, radius * 0.9, 0.08, item.color, 0.1)
	for i = 0, 2 do
		local angle = time * 5 + i * 2.1
		local height = (time * 1.4 + i / 3) % 1
		put(
			orbs,
			CFrame.new(item.x + math.cos(angle) * radius * 0.7, 0.5 + height * 5, item.z + math.sin(angle) * radius * 0.7),
			Vector3.new(0.6, 0.6, 0.6),
			item.color,
			height
		)
	end
end

local function land(item: Telegraph)
	local at = Vector3.new(item.x, 0, item.z)
	if item.type == "slam" then
		if item.boss then
			impact(at, item.radius, item.color, true)
			sound("boss_slam", at, 0.1)
			shake(1, 0.6, at, 90)
		end
		-- Zwykły wybuchowy: jego wybuch przychodzi osobno w `explosions`.
	elseif item.type == "rain" then
		impact(at, item.radius, item.color, false)
		sound("explode", at, 0.12)
		shake(0.3, 0.25, at, 40)
	elseif item.type == "summon" then
		effect("column", at, item.radius * 0.8, item.color, 0.5)
		puff(at + Vector3.new(0, 1, 0), item.radius * 0.7, item.color, 6, 8, 4)
	else
		local seconds = (Vector3.new(item.x2, 0, item.z2) - at).Magnitude / 100 + 0.1
		effect("dash", at, item.radius, item.color, seconds, nil, item.id)
		puff(at + Vector3.new(0, 1, 0), item.radius, item.color, 14, 8, 4)
		sound("boss_slam", at, 0.1)
		shake(0.6, 0.5, at, 70)
	end
end

local function updateTelegraphs(dt: number)
	for i = #telegraphs, 1, -1 do
		local item = telegraphs[i]
		item.left -= dt
		if item.left <= 0 then
			table.remove(telegraphs, i)
			land(item)
			continue
		end
		local t = 1 - item.left / item.total
		if item.type == "charge" then
			drawCharge(item, t)
		elseif item.type == "summon" then
			drawSummon(item, t)
		else
			drawCircle(item, t)
			if item.type == "rain" then
				drawMeteor(item)
			end
		end
	end
end

local lastRoar = -math.huge

local function addTelegraph(owner: Host, data: any)
	if #telegraphs >= MAX_TELEGRAPHS or type(data.seconds) ~= "number" then
		return
	end
	local kind = owner.kind(data.id)
	local def = if kind then Config.Enemies[kind] else nil
	local boss = if def then def.style == "boss" else data.id == bossId
	local own = if def then rgb(def.color[1], def.color[2], def.color[3]) else RED
	local seconds = math.max(data.seconds, 0.05)
	table.insert(telegraphs, {
		id = data.id,
		type = data.type,
		x = data.x,
		z = data.z,
		x2 = data.x2 or data.x,
		z2 = data.z2 or data.z,
		radius = data.radius,
		left = seconds,
		total = seconds,
		boss = boss,
		-- Czerwone zawsze znaczy: uciekaj. Przywołanie nie rani, więc jest fioletowe.
		color = if data.type == "summon" then PURPLE elseif boss then RED else own:Lerp(RED, 0.7),
	})
	if not boss then
		return
	end
	local at = Vector3.new(data.x, 0, data.z)
	if data.type == "slam" then
		owner.look(data.id, data.x, data.z, seconds + 0.4)
		owner.play(data.id, "slam", seconds)
	elseif data.type == "charge" then
		owner.look(data.id, data.x2, data.z2, seconds + 0.7)
		owner.play(data.id, "charge", seconds)
		sound("boss_charge", at, 0.3)
	end
end

-- Deszcz i przywołanie to wiele kręgów naraz, ale jeden ruch bossa.
local function castClips(owner: Host, list: { any })
	local cast: { [number]: string } = {}
	for _, data in list do
		if data.type == "rain" or data.type == "summon" then
			cast[data.id] = data.type
		end
	end
	for id, clip in cast do
		owner.play(id, clip, if clip == "rain" then 0.8 else 1.1)
		local now = os.clock()
		if now - lastRoar > 7 then
			lastRoar = now
			local at, center = owner.position(id), origin
			if at and center then
				sound("boss_roar", at - center, 1)
			end
		end
	end
end

-- Plucie --------------------------------------------------------------------

local function updateSpits(dt: number)
	for i = #spits, 1, -1 do
		local item = spits[i]
		item.age += dt
		local t = item.age / item.total
		local target = Vector3.new(item.tx, FLOOR, item.tz)
		if t >= 1 then
			table.remove(spits, i)
			local at = Vector3.new(item.tx, 0, item.tz)
			effect("shock", at, item.radius, item.color, 0.35)
			effect("chunks", at + Vector3.new(0, 0.5, 0), item.radius, item.color, 0.8, 4)
			puff(at + Vector3.new(0, 0.8, 0), item.radius, item.color, 5, 6, 3)
			continue
		end
		ring(target, 0, item.radius * t, 0.05, item.color, 0.55)
		ring(target + Vector3.new(0, 0.05, 0), item.radius - 0.3, item.radius, 0.08, RED, 0.12)
		ring(target + Vector3.new(0, 0.45, 0), item.radius - 0.08, item.radius, 0.8, RED, 0.75)
		local dx, dz = item.tx - item.x, item.tz - item.z
		local arc = 4 + math.sqrt(dx * dx + dz * dz) * 0.22
		for tail = 0, 2 do
			local s = math.max(t - tail * 0.045, 0)
			local size = 0.9 - tail * 0.22
			local spot = Vector3.new(item.x + dx * s, 4 * (1 - s) + 0.4 + arc * 4 * s * (1 - s), item.z + dz * s)
			-- Tuż przed kamerą pocisk maleje, żeby nie zasłonił walki.
			local camera = workspace.CurrentCamera
			if camera and origin then
				size *= math.clamp((origin + spot - camera.CFrame.Position).Magnitude / 16, 0.3, 1)
			end
			put(
				orbs,
				CFrame.new(spot),
				Vector3.new(size, size, size),
				item.color,
				tail * 0.25
			)
		end
	end
end

-- Liczby obrażeń i paski życia ---------------------------------------------------

local SUFFIXES = { "K", "M", "B", "T", "Qa", "Qi" }

local function short(value: number): string
	local index = 0
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	if index == 0 then
		return tostring(math.ceil(value))
	end
	local digits = if value < 10 then 2 elseif value < 100 then 1 else 0
	-- W dół, żeby 999.96 nie pokazało się jako 1000.
	local cut = 10 ^ digits
	return string.format(`%.{digits}f`, math.floor(value * cut) / cut) .. SUFFIXES[index]
end

local function newNumber(owner: Host): Number
	local part = plainPart("Damage")
	part.Size = Vector3.new(0.2, 0.2, 0.2)
	part.Transparency = 1
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(180, 56)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.Enabled = false
	gui.Adornee = part
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.FredokaOne
	label.TextStrokeColor3 = Color3.new()
	label.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Parent = label
	gui.Parent = part
	part.Parent = owner.folder
	return {
		part = part, gui = gui, label = label, scale = scale, id = 0, amount = 0, crit = false, age = 0,
		from = Vector3.zero, side = 0, busy = false,
	}
end

local function dress(item: Number)
	item.label.Text = if item.crit then short(item.amount) .. "!" else short(item.amount)
	item.label.TextColor3 = if item.crit then rgb(255, 206, 48) else WHITE
	item.label.TextSize = if item.crit then 36 else 23
end

local function showDamage(owner: Host, hit: any)
	local at = owner.position(hit.id)
	local camera = Workspace.CurrentCamera
	if not at or not camera or type(hit.damage) ~= "number" then
		return
	end
	if (camera.CFrame.Position - at).Magnitude > NUMBER_DISTANCE then
		return
	end
	local slot: Number? = nil
	local oldest: Number? = nil
	for _, item in numbers do
		if item.busy and item.id == hit.id and item.age < MERGE_SECONDS then
			item.amount += hit.damage
			item.crit = item.crit or hit.crit == true
			dress(item)
			return
		elseif not item.busy then
			slot = slot or item
		elseif not oldest or item.age > oldest.age then
			oldest = item
		end
	end
	if not slot then
		if #numbers < maxNumbers then
			slot = newNumber(owner)
			table.insert(numbers, slot :: Number)
		elseif hit.crit or (oldest and oldest.age > NUMBER_SECONDS * 0.6) then
			slot = oldest
		end
	end
	if not slot then
		return
	end
	local item: Number = slot
	item.busy = true
	item.id = hit.id
	item.amount = hit.damage
	item.crit = hit.crit == true
	item.age = 0
	item.side = math.random() * 2 - 1
	-- Przy bossie liczby wyskakują na wysokości wzroku, nie nad jego głową.
	local up = math.min(owner.height(hit.id) * 0.85, 8)
	item.from = at + Vector3.new(item.side * 0.8, up, math.random() - 0.5)
	dress(item)
	item.gui.Enabled = true
end

local function updateNumbers(dt: number)
	for _, item in numbers do
		if not item.busy then
			continue
		end
		item.age += dt
		local t = item.age / NUMBER_SECONDS
		if t >= 1 then
			item.busy = false
			item.gui.Enabled = false
			move(item.part, PARKED)
			continue
		end
		local pop = if item.crit then 1 + 0.9 * math.max(0, 1 - t * 6) else 1 + 0.35 * math.max(0, 1 - t * 8)
		item.scale.Scale = pop * (if t > 0.7 then 1 - (t - 0.7) else 1)
		local fade = math.clamp((t - 0.6) / 0.4, 0, 1)
		item.label.TextTransparency = fade
		item.label.TextStrokeTransparency = 0.15 + 0.85 * fade
		local rise = 2.6 * easeOut(t)
		move(item.part, CFrame.new(item.from + Vector3.new(item.side * 1.4 * t, rise, 0)))
	end
end

local function newBar(owner: Host): Bar
	local part = plainPart("HealthBar")
	part.Size = Vector3.new(0.2, 0.2, 0.2)
	part.Transparency = 1
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.new(4.2, 14, 0.45, 5)
	gui.LightInfluence = 0
	gui.MaxDistance = BAR_DISTANCE + 10
	gui.Adornee = part
	local back = Instance.new("Frame")
	back.Size = UDim2.fromScale(1, 1)
	back.BackgroundColor3 = rgb(24, 20, 30)
	back.BorderSizePixel = 0
	back.Parent = gui
	local inside = Instance.new("Frame")
	inside.BackgroundTransparency = 1
	inside.Position = UDim2.fromOffset(2, 2)
	inside.Size = UDim2.new(1, -4, 1, -4)
	inside.Parent = back
	local function strip(color: Color3, order: number): Frame
		local frame = Instance.new("Frame")
		frame.Size = UDim2.fromScale(1, 1)
		frame.BackgroundColor3 = color
		frame.BorderSizePixel = 0
		frame.ZIndex = order
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.4, 0)
		corner.Parent = frame
		frame.Parent = inside
		return frame
	end
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.45, 0)
	corner.Parent = back
	local lost = strip(rgb(255, 240, 220), 2)
	local fill = strip(rgb(255, 74, 58), 3)
	gui.Parent = part
	part.Parent = owner.folder
	return { part = part, gui = gui, fill = fill, lost = lost, health = 1, trail = 1, seen = false }
end

-- Woła EnemyRenderer w każdej klatce dla rannych olbrzymów; kto nie zawołany, traci pasek.
function BossShow.bar(id: number, at: Vector3, health: number, dt: number)
	local owner, camera = host, Workspace.CurrentCamera
	if not owner or not camera or (camera.CFrame.Position - at).Magnitude > BAR_DISTANCE then
		return
	end
	local bar = bars[id]
	if not bar then
		if barCount >= MAX_BARS then
			return
		end
		local free = table.remove(freeBars)
		if not free then
			free = newBar(owner)
			barTotal += 1
		end
		bar = free :: Bar
		bar.health, bar.trail = -1, 1
		bar.gui.Enabled = true
		bars[id] = bar
		barCount += 1
	end
	bar.seen = true
	if bar.health ~= health then
		bar.health = health
		bar.fill.Size = UDim2.fromScale(health, 1)
	end
	if bar.trail > health then
		bar.trail = math.max(health, bar.trail - dt * math.max(0.35, (bar.trail - health) * 3))
		bar.lost.Size = UDim2.fromScale(bar.trail, 1)
	elseif bar.trail < health then
		bar.trail = health
		bar.lost.Size = UDim2.fromScale(health, 1)
	end
	move(bar.part, CFrame.new(at))
end

local function dropBar(id: number, bar: Bar)
	bars[id] = nil
	barCount -= 1
	bar.gui.Enabled = false
	table.insert(freeBars, bar)
end

local function sweepBars()
	for id, bar in bars do
		if bar.seen then
			bar.seen = false
		else
			dropBar(id, bar)
		end
	end
end

-- Aura bossa -----------------------------------------------------------------

local auraPart: Part
local auraEmbers: ParticleEmitter
local auraLight: PointLight

local function detachAura()
	if auraRig then
		if auraModule then
			pcall(auraModule.detach, auraRig)
		end
		auraRig, auraModule = nil, nil
	end
	auraEmbers.Enabled = false
	auraLight.Enabled = false
end

local function updateAura(owner: Host)
	local id = bossId
	local rig = if id and not intro then owner.rig(id) else nil
	if rig ~= auraRig then
		detachAura()
		if rig and id then
			auraRig = rig
			local module = optional("BossAura")
			if module and not rig.pace and pcall(module.attach, rig) then
				auraModule = module
			else
				local kind = owner.kind(id) or "Butcher"
				local def = Config.Enemies[kind]
				local color = rgb(def.color[1], def.color[2], def.color[3]):Lerp(RED, 0.25)
				auraEmbers.Color = ColorSequence.new(color:Lerp(WHITE, 0.25), color)
				auraLight.Color = color
				auraPart.Size = Vector3.new(def.radius * 2, 1, def.radius * 2)
				auraEmbers.Enabled = true
				auraLight.Enabled = true
			end
		end
	end
	local at = if rig and id then owner.position(id) else nil
	if at and id and origin and not auraModule then
		local kind = owner.kind(id)
		local radius = if kind then Config.Enemies[kind].radius else 4
		local color = auraLight.Color
		local spot = at - origin
		local beat = 0.5 + 0.5 * math.sin(time * 3)
		ring(spot + Vector3.new(0, FLOOR - 0.04, 0), 0, radius * 1.35, 0.05, color, 0.78 + 0.08 * beat)
		ring(spot + Vector3.new(0, FLOOR, 0), radius * (1.35 + 0.1 * beat) - 0.3, radius * (1.35 + 0.1 * beat), 0.06, color, 0.35 + 0.2 * beat)
		auraLight.Brightness = 0.6 + 0.4 * beat
		move(auraPart, CFrame.new(at + Vector3.new(0, 1, 0)))
	end
end

function BossShow.bossSeen(id: number)
	if not host then
		return
	end
	bossId = id
end

function BossShow.bossGone(id: number)
	if bossId == id then
		bossId = nil
		detachAura()
	end
end

-- Wejście bossa ----------------------------------------------------------------

local screen: ScreenGui? = nil
local barTop: Frame
local barBottom: Frame
local flash: Frame
local title: TextLabel
local titleScale: UIScale
local subtitle: TextLabel
local titleLine: Frame
local grade: ColorCorrectionEffect? = nil

local function buildScreen(): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = "BossIntroGui"
	gui.DisplayOrder = 400
	gui.ResetOnSpawn = false
	gui.ScreenInsets = Enum.ScreenInsets.None
	gui.Enabled = false
	local function frame(name: string, color: Color3, order: number): Frame
		local item = Instance.new("Frame")
		item.Name = name
		item.BackgroundColor3 = color
		item.BorderSizePixel = 0
		item.ZIndex = order
		item.Parent = gui
		return item
	end
	flash = frame("Flash", WHITE, 1)
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundTransparency = 1
	barTop = frame("Top", Color3.new(), 2)
	barBottom = frame("Bottom", Color3.new(), 2)
	barBottom.AnchorPoint = Vector2.new(0, 1)
	barBottom.Position = UDim2.fromScale(0, 1)
	local function text(name: string, y: number, height: number, stroke: number): TextLabel
		local label = Instance.new("TextLabel")
		label.Name = name
		label.BackgroundTransparency = 1
		label.AnchorPoint = Vector2.new(0.5, 0.5)
		label.Position = UDim2.fromScale(0.5, y)
		label.Size = UDim2.fromScale(0.9, height)
		label.Font = Enum.Font.FredokaOne
		label.TextScaled = true
		label.TextColor3 = WHITE
		label.TextTransparency = 1
		label.ZIndex = 3
		local outline = Instance.new("UIStroke")
		outline.Thickness = stroke
		outline.Color = rgb(16, 8, 14)
		outline.Transparency = 1
		outline.Parent = label
		label.Parent = gui
		return label
	end
	title = text("Title", 0.71, 0.15, 5)
	titleScale = Instance.new("UIScale")
	titleScale.Parent = title
	subtitle = text("Wave", 0.825, 0.05, 3)
	titleLine = frame("Line", WHITE, 3)
	titleLine.AnchorPoint = Vector2.new(0.5, 0.5)
	titleLine.Position = UDim2.fromScale(0.5, 0.79)
	titleLine.Size = UDim2.new(0, 0, 0, 4)
	gui.Parent = player:WaitForChild("PlayerGui")
	return gui
end

local function setTextFade(label: TextLabel, value: number)
	label.TextTransparency = value
	local outline = label:FindFirstChildOfClass("UIStroke")
	if outline then
		outline.Transparency = value
	end
end

-- Jaka część drogi kamery (0..1) jest wolna od budynków.
local function freePart(walls: { BasePart }, from: Vector3, to: Vector3): number
	local best = 1
	for _, wall in walls do
		local a = wall.CFrame:PointToObjectSpace(from)
		local d = wall.CFrame:PointToObjectSpace(to) - a
		local half = wall.Size / 2 + Vector3.new(1.2, 1.2, 1.2)
		local enter, leave = -math.huge, math.huge
		for _, axis in { { a.X, d.X, half.X }, { a.Y, d.Y, half.Y }, { a.Z, d.Z, half.Z } } do
			local start, delta, size = axis[1], axis[2], axis[3]
			if math.abs(delta) < 1e-5 then
				if math.abs(start) > size then
					enter = math.huge
				end
			else
				local t1, t2 = (-size - start) / delta, (size - start) / delta
				enter = math.max(enter, math.min(t1, t2))
				leave = math.min(leave, math.max(t1, t2))
			end
		end
		if enter < leave and enter > 0 and enter < best then
			best = enter
		end
	end
	return best
end

-- Klatki kluczowe: czas, kąt od strony gracza (stopnie), odległość i wysokość kamery
-- oraz wysokość celu (w wysokościach bossa), kąt widzenia.
local SHOTS = {
	{ 0, 0, 2.3, 0.42, 2.6, 70 },
	{ 1.3, 6, 2.1, 0.36, 1.5, 66 },
	{ 2.5, 10, 1.75, 0.3, 0.5, 60 },
	{ 3.4, -34, 1.35, 0.16, 0.6, 58 },
	{ 4.6, 8, 1.15, 0.18, 0.72, 52 },
	{ 6, 22, 1.25, 0.34, 0.66, 52 },
	{ 7, 0, 2, 0.5, 0.45, 68 },
}

local function shot(age: number): (number, number, number, number, number)
	for i = 2, #SHOTS do
		local a, b = SHOTS[i - 1], SHOTS[i]
		if age <= b[1] or i == #SHOTS then
			local t = smooth((age - a[1]) / (b[1] - a[1]))
			local function mix(k: number): number
				return a[k] + (b[k] - a[k]) * t
			end
			return mix(2), mix(3), mix(4), mix(5), mix(6)
		end
	end
	return 0, 2, 0.4, 0.5, 70
end

local function cameraAt(show: Intro, age: number, base: number): (Vector3, Vector3, number)
	local turn, away, up, aim, fov = shot(age)
	local angle = base + math.rad(turn)
	local unit = math.max(show.height, 13)
	local target = show.at + Vector3.new(0, show.height * aim, 0)
	local eye = show.at
		+ Vector3.new(math.sin(angle) * unit * away, math.max(unit * up, 2), math.cos(angle) * unit * away)
	return eye, target, fov
end

local function chooseAngle(show: Intro)
	local character = player.Character
	local from = if character then character:GetPivot().Position - show.at else Vector3.zero
	local straight = math.atan2(from.X, from.Z)
	local best = -math.huge
	for _, extra in { 0, 25, -25, 50, -50, 80, -80, 120, -120, 180 } do
		local base = straight + math.rad(extra)
		local score = -math.abs(extra) * 0.006
		for _, age in { 0, 2.5, 3.4, 4.6, 6 } do
			local eye = cameraAt(show, age, base)
			score += freePart(show.walls, show.at + Vector3.new(0, 5, 0), eye)
		end
		if score > best then
			best = score
			show.angle = base
		end
	end
end

local introShake, flashLeft, darkSpike = 0, 0, 0

local function introCamera()
	local show, camera = intro, Workspace.CurrentCamera
	if not show or show.custom or not camera then
		return
	end
	if camera.CameraType ~= Enum.CameraType.Scriptable then
		camera.CameraType = Enum.CameraType.Scriptable
	end
	local eye, target, fov = cameraAt(show, show.age, show.angle)
	local chest = show.at + Vector3.new(0, math.min(show.height * 0.5, 8), 0)
	local free = freePart(show.walls, chest, eye)
	if free < 1 then
		eye = chest:Lerp(eye, math.max(free, 0.15))
	end
	local cframe = CFrame.lookAt(eye, target)
	if introShake > 0.005 then
		local t = os.clock() * 19
		cframe *= CFrame.new(math.noise(t, 1) * introShake, math.noise(t, 2) * introShake, 0)
			* CFrame.Angles(math.noise(t, 3) * introShake * 0.05, 0, math.noise(t, 4) * introShake * 0.07)
	end
	camera.CFrame = cframe
	camera.Focus = CFrame.new(target)
	camera.FieldOfView = fov
end

local CAMERA_STEP = "SwarmBossIntro"

local function finishIntro(aborted: boolean)
	local show = intro
	if not show then
		return
	end
	intro = nil
	if show.custom then
		if aborted and show.skip then
			pcall(show.skip)
		end
	else
		RunService:UnbindFromRenderStep(CAMERA_STEP)
		if screen then
			screen.Enabled = false
		end
		if grade then
			grade.Enabled = false
		end
		local camera = Workspace.CurrentCamera
		if camera then
			camera.FieldOfView = 70
		end
	end
	if host then
		host.hide(show.id, false)
	end
	player:SetAttribute("Cinematic", false)
end

local function startFallback(show: Intro)
	show.custom = false
	local arenas = Workspace:FindFirstChild("Arenas")
	local arena = arenas and arenas:FindFirstChild(tostring(player:GetAttribute("Arena")))
	local obstacles = arena and arena:FindFirstChild("Obstacles")
	if obstacles then
		for _, item in obstacles:GetDescendants() do
			if item:IsA("BasePart") then
				table.insert(show.walls, item)
			end
		end
	end
	chooseAngle(show)
	local gui = screen or buildScreen()
	screen = gui
	local def = Config.Enemies[show.kind]
	title.Text = string.upper(def.name)
	title.TextColor3 = show.color:Lerp(WHITE, 0.45)
	titleLine.BackgroundColor3 = show.color:Lerp(WHITE, 0.2)
	local wave = player:GetAttribute("Wave")
	subtitle.Text = if type(wave) == "number" then `WAVE {wave} BOSS` else "BOSS"
	setTextFade(title, 1)
	setTextFade(subtitle, 1)
	titleLine.Size = UDim2.new(0, 0, 0, 4)
	flash.BackgroundTransparency = 1
	barTop.Size = UDim2.fromScale(1, 0)
	barBottom.Size = UDim2.fromScale(1, 0)
	gui.Enabled = true
	local tint = grade
	if not tint then
		tint = Instance.new("ColorCorrectionEffect")
		tint.Name = "BossGrade"
		tint.Parent = Lighting
		grade = tint
	end
	assert(tint)
	tint.Brightness, tint.Contrast, tint.Saturation = 0, 0, 0
	tint.TintColor = WHITE
	tint.Enabled = true
	introShake, flashLeft, darkSpike = 0, 0, 0
	-- Zaraz po CameraRig, żeby nasze ustawienie było ostatnie.
	RunService:BindToRenderStep(CAMERA_STEP, Enum.RenderPriority.Camera.Value + 2, introCamera)
	if show.age < 1.5 then
		sound("boss_intro", show.at - (origin or Vector3.zero), 1)
	end
	if show.age >= REVEAL_AT and host then
		show.revealed = true
		host.hide(show.id, false)
	end
end

local function startIntro(data: any)
	local owner, center = host, origin
	if not owner or not center or type(data) ~= "table" or not Config.Enemies[data.kind] then
		return
	end
	finishIntro(true)
	BossShow.clearAttacks()
	bossId = data.id
	local left = if type(data.seconds) == "number" then data.seconds else Config.BossIntroSeconds
	local elapsed = math.max(Config.BossIntroSeconds - left, 0)
	if left < 1.2 then
		return -- za późno na pokaz
	end
	local def = Config.Enemies[data.kind]
	local show: Intro = {
		id = data.id,
		kind = data.kind,
		at = center + Vector3.new(data.x, 0, data.z),
		started = os.clock() - elapsed,
		age = elapsed,
		seconds = Config.BossIntroSeconds,
		custom = false,
		skip = nil,
		angle = 0,
		walls = {},
		height = def.height,
		color = rgb(def.color[1], def.color[2], def.color[3]),
		revealed = false,
	}
	intro = show
	owner.hide(show.id, true)
	player:SetAttribute("Cinematic", true)
	-- BossIntro rysuje własny model bossa, więc bez niego w katalogu gra intro zapasowe.
	local catalog = ReplicatedStorage:FindFirstChild("Shared") and ReplicatedStorage.Shared:FindFirstChild("EnemyCatalog")
	local known = catalog ~= nil and (require(catalog) :: any)[show.kind] ~= nil
	-- Na model nie czekamy: czas wejścia liczy serwer, a puste intro jest gorsze od zapasowego.
	local rigs = if known then optional("EnemyRig") else nil
	local ready = rigs ~= nil and (type(rigs.ready) ~= "function" or rigs.ready(show.kind))
	local module = if ready then optional("BossIntro") else nil
	if module and type(module.play) == "function" then
		show.custom = true
		local character = player.Character
		local toward = if character then character:GetPivot().Position else show.at + Vector3.new(0, 0, -1)
		toward = Vector3.new(toward.X, show.at.Y, toward.Z)
		local ground = if (toward - show.at).Magnitude > 0.1
			then CFrame.lookAt(show.at, toward)
			else CFrame.new(show.at)
		task.spawn(function()
			local ok, skip = pcall(module.play, show.kind, ground, {
				onCue = function(name: string, position: Vector3?)
					local audio = optional("Audio")
					if audio then
						pcall(audio.play, name, position)
					end
				end,
				elapsed = elapsed,
			})
			if ok then
				show.skip = if type(skip) == "function" then skip else nil
				if intro ~= show and show.skip then
					pcall(show.skip)
				end
			elseif intro == show then
				warn(`BossShow: BossIntro nie działa: {skip}`)
				player:SetAttribute("Cinematic", true)
				startFallback(show)
			end
		end)
	else
		startFallback(show)
	end
end

local function updateIntro(dt: number)
	local show, owner, center = intro, host, origin
	if not show or not owner then
		return
	end
	local before = show.age
	local age = os.clock() - show.started
	show.age = age
	local phase = player:GetAttribute("Phase")
	if not center or (phase ~= "Playing" and phase ~= "Dead") then
		finishIntro(true)
		return
	elseif age >= show.seconds - 0.05 then
		finishIntro(false)
		return
	elseif show.custom then
		return
	end
	local function crossed(moment: number): boolean
		return before < moment and age >= moment
	end
	local at = show.at - center
	local color = show.color:Lerp(RED, 0.2)
	local bright = color:Lerp(WHITE, 0.45)
	local calm = calmMotion()
	local size = Config.Enemies[show.kind].radius

	-- Słup energii: najpierw cienka nitka, potem ryk światła, po objawieniu gaśnie.
	local power = smooth((age - 0.5) / 1.9)
	if age < REVEAL_AT + 0.5 then
		local fade = math.clamp((age - REVEAL_AT) / 0.5, 0, 1)
		local width = (0.4 + size * 1.9 * power ^ 2) * (1 + 0.12 * math.sin(time * 31)) * (1 - fade)
		if age > 0.45 and width > 0.05 then
			local pole = CFrame.new(at + Vector3.new(0, 110, 0)) * UPRIGHT
			put(pillars, pole, Vector3.new(220, width, width), bright, 0.12 + 0.5 * fade)
			put(pillars, pole, Vector3.new(220, width * 1.9, width * 1.9), color, 0.62 + 0.3 * fade)
		end
	end
	if age < REVEAL_AT then
		-- Krąg przywołania i kamienie unoszące się wokół słupa.
		local open = easeOut(math.clamp(age / 1.2, 0, 1))
		local wide = (size + 9) * open
		local floor = at + Vector3.new(0, FLOOR, 0)
		ring(floor, 0, wide, 0.05, rgb(20, 10, 18), 0.4)
		ring(floor + Vector3.new(0, 0.06, 0), wide - 0.6, wide, 0.1, bright, 0.05)
		ring(floor + Vector3.new(0, 0.06, 0), wide * 0.62 - 0.3, wide * 0.62, 0.1, color, 0.15)
		for i = 0, 5 do
			local spoke = CFrame.new(floor + Vector3.new(0, 0.1, 0)) * CFrame.Angles(0, time * 0.9 + i * math.pi / 3, 0)
			box(spoke * CFrame.new(0, 0, -wide * 0.8), Vector3.new(0.35, 0.08, wide * 0.36), bright, 0.15)
		end
		for i = 1, 14 do
			local climb = (age * (0.35 + 0.02 * i) + i * 0.37) % 1
			local angle = age * 2.4 + i * 2.4
			local range = wide * (0.95 - 0.45 * climb)
			local cube = (0.5 + (i % 4) * 0.35) * power
			if cube > 0.05 then
				put(
					chunks,
					CFrame.new(at + Vector3.new(math.cos(angle) * range, climb * show.height * 1.2, math.sin(angle) * range))
						* CFrame.Angles(angle, climb * 7, i),
					Vector3.new(cube, cube, cube),
					rgb(84, 76, 80):Lerp(color, 0.35),
					0
				)
			end
		end
		for _, moment in { 0.9, 1.4, 1.8, 2.1, 2.35 } do
			if crossed(moment) then
				effect("shock", at, wide * 1.6, color, 0.7)
				puff(at + Vector3.new(0, 2, 0), wide, color, 6, 12, 8)
				darkSpike = if calm then 0.05 else 0.22
			end
		end
		introShake = math.max(introShake, 0.15 + 0.55 * power)
	end
	if not show.revealed and age >= REVEAL_AT then
		show.revealed = true
		owner.hide(show.id, false)
		owner.play(show.id, "intro", 1.1)
		impact(at, size + 11, color, true)
		effect("shock", at, (size + 11) * 2.4, bright, 0.9)
		effect("blast", at + Vector3.new(0, show.height * 0.4, 0), show.height * 0.6, bright, 0.4)
		sound("boss_slam", at, 0.1)
		flashLeft = 0.45
		introShake = 1.5
	end
	if crossed(ROAR_AT) then
		-- Numer fali mógł dojść dopiero po starcie pokazu.
		local wave = player:GetAttribute("Wave")
		if type(wave) == "number" then
			subtitle.Text = `WAVE {wave} BOSS`
		end
		sound("boss_roar", at, 0.5)
		introShake = 1.2
	end
	if age > ROAR_AT and age < ROAR_AT + 1.1 then
		introShake = math.max(introShake, 0.6)
		if math.floor(before * 5) ~= math.floor(age * 5) then
			effect("shock", at, show.height * 1.3, bright, 0.6)
		end
	end
	introShake = if calm then 0 else introShake * math.exp(-3.2 * dt)

	-- Obraz: ciemne niebo z błyskami, pasy jak w kinie, imię.
	local out = smooth((show.seconds - age) / 0.6)
	local dark = smooth(age / 0.9) * out * (if age < REVEAL_AT then 1 else 0.55)
	darkSpike = math.max(0, darkSpike - dt * 0.9)
	flashLeft = math.max(0, flashLeft - dt)
	local tint = grade
	if tint then
		tint.Brightness = -0.2 * dark + darkSpike
		tint.Contrast = 0.22 * dark
		tint.Saturation = -0.12 * dark
		tint.TintColor = WHITE:Lerp(show.color:Lerp(WHITE, 0.6), dark)
	end
	local cover = UDim2.fromScale(1, 0.1 * smooth(age / 0.6) * out)
	barTop.Size = cover
	barBottom.Size = cover
	flash.BackgroundTransparency = 1 - (if calm then 0.25 else 0.85) * (flashLeft / 0.45)

	local named = age - ROAR_AT - 0.1
	if named > 0 then
		local pop = math.clamp(named / 0.22, 0, 1)
		local away = 1 - smooth((show.seconds - 0.35 - age) / 0.4)
		titleScale.Scale = 1 + 1.1 * (1 - pop) ^ 2 + 0.05 * math.sin(math.min(named / 0.5, 1) * math.pi) + named * 0.012
		setTextFade(title, math.max(1 - pop, away))
		setTextFade(subtitle, math.max(1 - math.clamp((named - 0.25) / 0.25, 0, 1), away))
		titleLine.Size = UDim2.new(0.42 * easeOut(math.clamp((named - 0.1) / 0.5, 0, 1)) * (1 - away), 0, 0, 4)
	end
end

-- Zdarzenia ----------------------------------------------------------------------

function BossShow.clearAttacks()
	table.clear(telegraphs)
	table.clear(spits)
end

local function killBossShow(kill: any)
	local at = Vector3.new(kill.x, 0, kill.z)
	local def = Config.Enemies[kill.kind]
	-- Barwa z wejścia bossa; jasny kolor ciała Yeti dawał biały błysk.
	local fx = optional("BossFx")
	local color = if fx then fx.theme(kill.kind).main else rgb(def.color[1], def.color[2], def.color[3])
	BossShow.clearAttacks()
	sound("boss_death", at, 0.5)
	shake(1.2, 0.9, at, 140)
	impact(at, def.radius + 8, color, true)
	effect("burning", at, def.height, color, 1.9)
end

local function updateEffects(dt: number, owner: Host)
	-- W pętli mogą dojść nowe efekty (śmierć bossa), więc idziemy od końca.
	local center = origin or Vector3.zero
	for i = #effects, 1, -1 do
		local item = effects[i]
		if not item then
			continue
		end
		local before = item.age
		item.age += dt
		if item.kind == "burning" then
			-- Boss pęka seriami błysków i znika w słupie światła.
			if item.age < item.life and math.floor(before * 7) ~= math.floor(item.age * 7) then
				local spot = item.at
					+ Vector3.new(
						(math.random() - 0.5) * item.radius * 0.7,
						(0.15 + 0.6 * math.random()) * item.radius * (1 - 0.6 * item.age / item.life),
						(math.random() - 0.5) * item.radius * 0.7
					)
				effect("blast", spot, item.radius * 0.2, item.color, 0.3)
				puff(spot, item.radius * 0.3, item.color, 4, 10, 6)
				sound("explode", item.at, 0.2)
			elseif item.age >= item.life then
				effect("column", item.at, item.radius * 0.6, item.color, 0.8)
				effect("shock", item.at, item.radius * 2.2, item.color, 0.9)
				effect("chunks", item.at + Vector3.new(0, 2, 0), item.radius, item.color, 1.3, 18)
				puff(item.at + Vector3.new(0, 3, 0), item.radius, item.color, 24, 40, 10)
				shake(0.9, 0.6, item.at, 120)
			end
		elseif item.kind == "dash" and item.id then
			local at = owner.position(item.id)
			if at and math.floor(before * 14) ~= math.floor(item.age * 14) then
				puff(at - center + Vector3.new(0, 1, 0), item.radius * 0.8, item.color, 6, 4, 0)
			end
		end
		if item.age >= item.life then
			local index = table.find(effects, item)
			if index then
				table.remove(effects, index)
			end
		else
			drawEffect(item)
		end
	end
end

function BossShow.fx(message: any)
	local owner = host
	if not owner or not origin or type(message) ~= "table" then
		return
	end
	-- Najpierw liczby: zabici mają jeszcze swoje miejsce.
	for _, hit in message.hits or {} do
		showDamage(owner, hit)
	end
	if message.telegraphs then
		for _, data in message.telegraphs do
			addTelegraph(owner, data)
		end
		castClips(owner, message.telegraphs)
	end
	for _, data in message.spits or {} do
		if #spits < MAX_SPITS then
			local icy = player:GetAttribute("Arena") == "Frost"
			table.insert(spits, {
				x = data.x,
				z = data.z,
				tx = data.tx,
				tz = data.tz,
				radius = data.radius or 4,
				age = 0,
				total = math.max(data.seconds, 0.1),
				color = if icy then rgb(120, 225, 255) else rgb(160, 255, 60),
			})
			sound("spit", Vector3.new(data.x, 4, data.z), 0.1)
		end
	end
	for _, data in message.explosions or {} do
		explode(Vector3.new(data.x, 0, data.z), data.radius, rgb(255, 140, 30))
	end
	for _, kill in message.kills or {} do
		for i = #telegraphs, 1, -1 do
			if telegraphs[i].id == kill.id then
				table.remove(telegraphs, i)
			end
		end
		local def = Config.Enemies[kill.kind]
		if def and def.style == "boss" then
			killBossShow(kill)
		end
	end
	if message.waveCleared then
		BossShow.clearAttacks()
	end
end

-- nil: gracz jest poza areną, wszystko znika.
function BossShow.setArena(center: Vector3?)
	if not host then
		return
	end
	finishIntro(true)
	origin = center
	bossId = nil
	detachAura()
	BossShow.clearAttacks()
	table.clear(effects)
	for _, item in numbers do
		item.busy = false
		item.gui.Enabled = false
	end
	for id, bar in bars do
		dropBar(id, bar)
	end
	if center then
		anchor.CFrame = CFrame.new(center)
	end
end

-- Co klatkę, po przesunięciu wrogów.
function BossShow.update(dt: number)
	local owner = host
	if not owner then
		return
	end
	time += dt
	if origin then
		updateIntro(dt)
	end
	if origin then
		-- Serwer zatrzymuje czas na wybór ulepszenia, więc zapowiedzi też czekają.
		local worldDt = if player:GetAttribute("Paused") == true then 0 else dt
		updateTelegraphs(worldDt)
		updateSpits(worldDt)
		updateEffects(dt, owner)
		updateAura(owner)
		updateNumbers(dt)
	end
	sweepBars()
	fadeLights(dt)
	endShapes()
end

function BossShow.start(newHost: Host?)
	if host or not newHost then
		return -- Main może wołać start() bez gospodarza; naprawdę uruchamia EnemyRenderer
	end
	anchor = plainPart("FxAnchor")
	anchor.Size = Vector3.new(1, 1, 1)
	anchor.Transparency = 1
	anchor.Parent = newHost.folder
	orbs = newBatch("Orb", Enum.PartType.Ball, Enum.Material.Neon)
	chunks = newBatch("Chunk", Enum.PartType.Block, Enum.Material.SmoothPlastic)
	pillars = newBatch("Pillar", Enum.PartType.Cylinder, Enum.Material.Neon)
	buildPuffs(newHost.folder)

	auraPart = plainPart("BossAura")
	auraPart.Transparency = 1
	auraEmbers = newEmitter("rbxasset://textures/particles/sparkles_main.dds", auraPart)
	auraEmbers.Rate = 26 * richness
	auraEmbers.Lifetime = NumberRange.new(0.9, 1.7)
	auraEmbers.Speed = NumberRange.new(5, 10)
	auraEmbers.SpreadAngle = Vector2.new(14, 14)
	auraEmbers.LightEmission = 1
	auraEmbers.LightInfluence = 0
	auraEmbers.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.1), NumberSequenceKeypoint.new(1, 0) })
	auraLight = Instance.new("PointLight")
	auraLight.Range = 18
	auraLight.Shadows = false
	auraLight.Enabled = false
	auraLight.Parent = auraPart
	auraPart.Parent = newHost.folder

	host = newHost
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local remote = remotes:WaitForChild("BossIntro") :: RemoteEvent
	remote.OnClientEvent:Connect(startIntro)
end

return BossShow
