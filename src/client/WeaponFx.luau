--!strict
-- Efekty broni i nagród: pociski, wirujące ostrza, aura, iskry trafień, odłamki,
-- monety, kryształy i słup światła przy awansie. Sam obraz, bez wpływu na grę.
-- Wszystko jest w pulach z limitem, a przy tłumie i na dotyku cząstek jest mniej.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Sim = require(Shared:WaitForChild("Sim"))
local Snapshot = require(Shared:WaitForChild("Snapshot"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

local HEIGHT = 2.6
local PARKED = CFrame.new(0, 5000, 0)
local LAY_FLAT = CFrame.Angles(0, 0, math.pi / 2)
local GRAVITY = Vector3.new(0, -62, 0)
local SEE_DELAY = 0.1 -- o tyle EnemyRenderer pokazuje wrogów wstecz

local MAX_BOLTS = 150
local MAX_SHARDS = 90
local MAX_COINS = 36
local MAX_FLYERS = 40
local MAX_COLUMNS = 4
local MAX_TEXTS = 6
local FLY_SECONDS = 0.34
local COIN_HOP_SECONDS = 0.42
local COIN_FLY_SECONDS = 0.26
local COLUMN_SECONDS = 1
local TEXT_SECONDS = 0.9
local MONEY_WINDOW = 0.18 -- tyle zbieramy pieniądze w jeden napis
local GEM_STEP = 1 / 30
local GEM_DISTANCE = 90
local PARTICLES_PER_SECOND = 420
local DUST_STEP = 0.2

local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local FIRE = "rbxasset://textures/particles/fire_main.dds"

local WHITE = Color3.new(1, 1, 1)
local GOLD = Color3.fromRGB(255, 205, 60)
local VIOLET = Color3.fromRGB(170, 95, 255)
local ICE = Color3.fromRGB(130, 220, 255)
local HEAL = Color3.fromRGB(110, 255, 140)
local DUST: { [string]: Color3 } = {
	City = Color3.fromRGB(176, 168, 156),
	Frost = Color3.fromRGB(240, 248, 255),
	Inferno = Color3.fromRGB(96, 78, 74),
}

type Batch = { template: BasePart, parts: { BasePart }, used: number, shown: number }
type BoltBody = { part: Part, trail: Trail? }
type Bolt = { body: BoltBody, position: Vector3, direction: Vector3, life: number, fresh: boolean }
type Shard = { position: Vector3, velocity: Vector3, spin: number, angle: number, size: number, color: Color3, bounced: boolean }
type Coin = { position: Vector3, velocity: Vector3, age: number, delay: number, from: Vector3? }
type Flyer = { from: Vector3, lift: number, userId: number, age: number, batch: Batch, color: Color3, heal: boolean }
type Ring = { points: { Attachment }, beams: { Beam } }
type Column = { player: Player?, position: Vector3, age: number, part: Part, ring: Ring, size: number }
type Text = { gui: BillboardGui, label: TextLabel, point: Attachment, position: Vector3, age: number }
type Bank = { points: { Attachment }, emitters: { ParticleEmitter }, next: number }
type Blade = { part: Part, edge: Part, trail: Trail, shown: boolean }
type Aura = { disc: Part, fire: Part, flames: ParticleEmitter, ring: Ring }
type Body = { blades: { Blade }, aura: Aura?, ground: number, walked: number, last: Vector3? }

local WeaponFx = {}

local started = false

-- 1234567 -> "1.23M"
function WeaponFx.format(amount: number): string
	if amount < 1000 then
		return tostring(math.floor(amount))
	end
	local names = { "K", "M", "B", "T", "Qa", "Qi" }
	local index = 0
	-- 999.5 zaokrągliłoby się do "1000".
	while amount >= 999.5 and index < #names do
		amount /= 1000
		index += 1
	end
	local text = if amount >= 100
		then string.format("%.0f", amount)
		elseif amount >= 10 then string.format("%.1f", amount)
		else string.format("%.2f", amount)
	if string.find(text, ".", 1, true) then
		text = (string.gsub(string.gsub(text, "0+$", ""), "%.$", ""))
	end
	return text .. names[index]
end

function WeaponFx.start()
	if started then
		return
	end
	started = true

	local me = Players.LocalPlayer
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local fx = remotes:WaitForChild("Fx") :: RemoteEvent
	local enemies = remotes:WaitForChild("Enemies") :: UnreliableRemoteEvent
	local lite = UserInputService.TouchEnabled and not UserInputService.MouseEnabled

	-- Dźwięk i kamera są osobnymi modułami; ich błąd nie może zabrać efektów.
	local audio: any, camera: any = nil, nil
	task.spawn(function()
		local ok, result = pcall(require :: any, (script.Parent :: Instance):WaitForChild("Audio"))
		audio = if ok then result else nil
	end)
	task.spawn(function()
		local ok, result = pcall(require :: any, (script.Parent :: Instance):WaitForChild("CameraRig"))
		camera = if ok then result else nil
	end)
	local function play(name: string, position: Vector3?)
		if audio then
			audio.play(name, position)
		end
	end
	local function shake(amount: number, seconds: number)
		if camera then
			camera.shake(amount, seconds)
		end
	end

	local folder = Instance.new("Folder")
	folder.Name = "WeaponFx"
	folder.Parent = Workspace

	local arenaId = ""
	local origin = Vector3.zero
	local time = 0
	local crowd = 0
	local detail = 1

	-- Części ------------------------------------------------------------------
	-- Wszystkie ruchy z klatki trafiają do jednego BulkMoveTo.
	local moveParts: { BasePart } = {}
	local moveCFrames: { CFrame } = {}
	local function move(part: BasePart, cframe: CFrame)
		table.insert(moveParts, part)
		table.insert(moveCFrames, cframe)
	end

	local neon, smooth = Enum.Material.Neon, Enum.Material.SmoothPlastic
	local function newPart(name: string, size: Vector3, color: Color3, material: Enum.Material): Part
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
		return part
	end

	-- Zestaw jednakowych części rozdawanych od nowa w każdej klatce.
	local batches: { Batch } = {}
	local function newBatch(template: BasePart): Batch
		local batch: Batch = { template = template, parts = {}, used = 0, shown = 0 }
		table.insert(batches, batch)
		return batch
	end
	local function put(batch: Batch, cframe: CFrame): BasePart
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

	local gemBatch = newBatch(newPart("GemFly", Vector3.one, WHITE, neon))
	local shardBatch = newBatch(newPart("Shard", Vector3.one * 0.5, WHITE, smooth))
	local coinTemplate = newPart("Coin", Vector3.new(0.18, 0.95, 0.95), GOLD, neon)
	coinTemplate.Shape = Enum.PartType.Cylinder
	coinTemplate.Material = Enum.Material.Metal
	coinTemplate.Reflectance = 0.15
	local coinBatch = newBatch(coinTemplate)

	-- Jedna nieruchoma część niesie wszystkie punkty efektów (w układzie świata).
	local holder = newPart("Points", Vector3.one, WHITE, smooth)
	holder.Transparency = 1
	holder.CFrame = CFrame.identity
	holder.Parent = folder

	local function setColor(part: BasePart, color: Color3)
		if part.Color ~= color then
			part.Color = color
		end
	end
	local function setSize(part: BasePart, size: Vector3)
		if part.Size ~= size then
			part.Size = size
		end
	end

	-- Cząstki -----------------------------------------------------------------
	local budget = PARTICLES_PER_SECOND
	local function sizes(from: number, middle: number, to: number): NumberSequence
		return NumberSequence.new({
			NumberSequenceKeypoint.new(0, from),
			NumberSequenceKeypoint.new(0.3, middle),
			NumberSequenceKeypoint.new(1, to),
		})
	end
	local function newBank(count: number, setup: (ParticleEmitter) -> ()): Bank
		local bank: Bank = { points = {}, emitters = {}, next = 0 }
		for _ = 1, count do
			local point = Instance.new("Attachment")
			local emitter = Instance.new("ParticleEmitter")
			emitter.Enabled = false
			emitter.LightInfluence = 0
			emitter.LightEmission = 0.9
			emitter.Rotation = NumberRange.new(0, 360)
			emitter.SpreadAngle = Vector2.new(180, 180)
			emitter.Texture = SPARKLE
			setup(emitter)
			emitter.Parent = point
			point.Parent = holder
			table.insert(bank.points, point)
			table.insert(bank.emitters, emitter)
		end
		return bank
	end
	local function emit(bank: Bank, position: Vector3, count: number, color: Color3?)
		-- `count` to ilość przy pełnych szczegółach; ważne efekty zawsze dają choć jedną.
		local amount = math.min(math.max(1, math.round(count * detail)), math.floor(budget))
		if amount <= 0 then
			return
		end
		budget -= amount
		bank.next = bank.next % #bank.points + 1
		local emitter = bank.emitters[bank.next]
		bank.points[bank.next].CFrame = CFrame.new(position)
		if color then
			emitter.Color = ColorSequence.new(color:Lerp(WHITE, 0.6), color)
		end
		emitter:Emit(amount)
	end

	local hitBank = newBank(12, function(e)
		e.Lifetime = NumberRange.new(0.14, 0.3)
		e.Speed = NumberRange.new(12, 26)
		e.Drag = 5
		e.Size = sizes(0.5, 0.42, 0)
		e.Color = ColorSequence.new(WHITE, Color3.fromRGB(255, 200, 90))
	end)
	local critBank = newBank(5, function(e)
		e.Lifetime = NumberRange.new(0.13, 0.17)
		e.Speed = NumberRange.new(0, 0)
		e.Size = sizes(2, 5.5, 0)
		e.ZOffset = 1.5
		e.Color = ColorSequence.new(Color3.fromRGB(255, 250, 210), Color3.fromRGB(255, 170, 40))
	end)
	local puffBank = newBank(12, function(e)
		e.Texture = SMOKE
		e.LightEmission = 0.1
		e.LightInfluence = 0.6
		e.Lifetime = NumberRange.new(0.3, 0.55)
		e.Speed = NumberRange.new(3, 8)
		e.Drag = 4
		e.Size = sizes(0.8, 2, 3)
		e.Transparency = NumberSequence.new(0.45, 1)
		e.RotSpeed = NumberRange.new(-90, 90)
	end)
	local dustBank = newBank(8, function(e)
		e.Texture = SMOKE
		e.LightEmission = 0
		e.LightInfluence = 1
		e.Lifetime = NumberRange.new(0.35, 0.6)
		e.Speed = NumberRange.new(1, 3)
		e.Acceleration = Vector3.new(0, 2, 0)
		e.Size = sizes(0.4, 0.9, 1.5)
		e.Transparency = NumberSequence.new(0.65, 1)
	end)
	local riseBank = newBank(6, function(e)
		e.EmissionDirection = Enum.NormalId.Top
		e.SpreadAngle = Vector2.new(32, 32)
		e.Lifetime = NumberRange.new(0.5, 1.1)
		e.Speed = NumberRange.new(9, 24)
		e.Drag = 1.5
		e.Size = sizes(0.3, 0.75, 0)
	end)

	-- Pierścień z czterech wygiętych Beam ---------------------------------------
	local function newRing(color: Color3): Ring
		local ring: Ring = { points = {}, beams = {} }
		for i = 1, 4 do
			ring.points[i] = Instance.new("Attachment")
			ring.points[i].Parent = holder
		end
		for i = 1, 4 do
			local beam = Instance.new("Beam")
			beam.Attachment0 = ring.points[i]
			beam.Attachment1 = ring.points[i % 4 + 1]
			beam.FaceCamera = true
			beam.Segments = if lite then 8 else 12
			beam.LightEmission = 0.8
			beam.LightInfluence = 0
			beam.Color = ColorSequence.new(color)
			beam.Transparency = NumberSequence.new(0.25)
			beam.Enabled = false
			beam.Parent = holder
			ring.beams[i] = beam
		end
		return ring
	end
	local function hideRing(ring: Ring)
		for _, beam in ring.beams do
			beam.Enabled = false
		end
	end
	local function setRing(ring: Ring, center: Vector3, radius: number, width: number)
		for i, point in ring.points do
			local angle = i * math.pi / 2 + time * 0.8
			local s, c = math.sin(angle), math.cos(angle)
			-- X jest styczną do okręgu: wyznacza wygięcie Beam.
			point.CFrame = CFrame.fromMatrix(
				center + Vector3.new(s * radius, 0, -c * radius),
				Vector3.new(c, 0, s),
				Vector3.yAxis
			)
		end
		local curve = 0.5523 * radius
		for _, beam in ring.beams do
			beam.CurveSize0 = curve
			beam.CurveSize1 = curve
			beam.Width0 = width
			beam.Width1 = width
			beam.Enabled = true
		end
	end
	local function destroyRing(ring: Ring)
		for _, item in ring.beams do
			item:Destroy()
		end
		for _, item in ring.points do
			item:Destroy()
		end
	end

	-- Stan --------------------------------------------------------------------
	local bolts: { [number]: Bolt } = {}
	local freeBolts: { BoltBody } = {}
	local boltCount = 0
	local shards: { Shard } = {}
	local coins: { Coin } = {}
	local flyers: { Flyer } = {}
	local columns: { Column } = {}
	local freeColumns: { Column } = {}
	local texts: { Text } = {}
	local freeTexts: { Text } = {}
	local bodies: { [Player]: Body } = {}
	local gems: { [BasePart]: CFrame } = {}
	local snapshots: { { time: number, data: buffer, places: { [number]: Snapshot.Entry }? } } = {}
	local gemWait = 0
	local moneyAmount, moneyAge = 0, 0
	local moneyAt = Vector3.zero

	local colors: { [string]: Color3 } = {}
	local kindById: { [number]: Config.EnemyType } = {}
	for name, def in Config.Enemies do
		colors[name] = Color3.fromRGB(def.color[1], def.color[2], def.color[3])
		kindById[def.id] = def
	end

	local function rootOf(player: Player?): BasePart?
		local character = player and player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root else nil
	end
	local function level(player: Player, name: string): number
		local value = player:GetAttribute(name)
		return if type(value) == "number" then value else 0
	end
	local function drop(list: { any }, i: number)
		list[i] = list[#list]
		table.remove(list)
	end

	-- Pociski -------------------------------------------------------------------
	local function newBolt(): BoltBody
		local part = newPart("Bolt", Vector3.new(0.4, 0.4, 2), Color3.fromRGB(235, 215, 255), neon)
		local trail: Trail? = nil
		if not lite then
			local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
			a0.Position, a1.Position = Vector3.new(0, 0.35, 0.6), Vector3.new(0, -0.35, 0.6)
			a0.Parent, a1.Parent = part, part
			local new = Instance.new("Trail")
			new.Attachment0 = a0
			new.Attachment1 = a1
			new.FaceCamera = true
			new.Lifetime = 0.13
			new.LightEmission = 0.9
			new.LightInfluence = 0
			new.Color = ColorSequence.new(VIOLET:Lerp(WHITE, 0.4), VIOLET)
			new.Transparency = NumberSequence.new(0.2, 1)
			new.WidthScale = NumberSequence.new(1, 0)
			new.Enabled = false
			new.Parent = part
			trail = new
		end
		part.Parent = folder
		return { part = part, trail = trail }
	end
	local function removeBolt(id: number, spark: boolean)
		local bolt = bolts[id]
		if not bolt then
			return
		end
		bolts[id] = nil
		boltCount -= 1
		if bolt.body.trail then
			bolt.body.trail.Enabled = false
		end
		move(bolt.body.part, PARKED)
		table.insert(freeBolts, bolt.body)
		if spark then
			emit(hitBank, bolt.position, 4, VIOLET)
		end
	end
	local function drawBolts(dt: number)
		for id, bolt in bolts do
			bolt.life -= dt
			if bolt.life <= 0 then
				removeBolt(id, false)
				continue
			end
			local trail = bolt.body.trail
			if not bolt.fresh and trail and not trail.Enabled then
				-- Dopiero w drugiej klatce, żeby smuga nie ciągnęła się od miejsca postoju.
				trail:Clear()
				trail.Enabled = true
			end
			bolt.fresh = false
			bolt.position += bolt.direction * (Sim.BoltSpeed * dt)
			move(bolt.body.part, CFrame.lookAlong(bolt.position, bolt.direction))
		end
	end

	-- Odłamki i monety ----------------------------------------------------------
	local function burst(position: Vector3, scale: number, color: Color3, share: number)
		emit(puffBank, position, 5 * math.min(scale, 2) * share, color)
		for _ = 1, math.clamp(math.round(5 * scale * detail * share), 1, 14) do
			if #shards >= MAX_SHARDS * (if lite then 0.5 else 1) then
				return
			end
			local angle = math.random() * 2 * math.pi
			local speed = (5 + 8 * math.random()) * math.sqrt(scale)
			table.insert(shards, {
				position = position,
				velocity = Vector3.new(math.cos(angle) * speed, 9 + 10 * math.random(), math.sin(angle) * speed),
				spin = 6 + 10 * math.random(),
				angle = angle,
				size = (0.3 + 0.35 * math.random()) * math.clamp(scale, 0.8, 2),
				color = color:Lerp(Color3.new(), 0.3 * math.random()),
				bounced = false,
			})
		end
	end
	local function drawShards(dt: number)
		for i = #shards, 1, -1 do
			local shard = shards[i]
			shard.velocity += GRAVITY * dt
			shard.position += shard.velocity * dt
			shard.angle += shard.spin * dt
			local floor = origin.Y + shard.size / 2
			if shard.position.Y < floor and not shard.bounced and shard.velocity.Y < 0 then
				shard.bounced = true
				shard.velocity = Vector3.new(shard.velocity.X * 0.5, -shard.velocity.Y * 0.35, shard.velocity.Z * 0.5)
				shard.position = Vector3.new(shard.position.X, floor, shard.position.Z)
			end
			-- Odłamek znika, gdy cały schowa się pod ziemią.
			if shard.position.Y < origin.Y - shard.size then
				drop(shards, i)
			else
				local part = put(shardBatch, CFrame.new(shard.position) * CFrame.Angles(shard.angle, shard.angle, 0))
				setSize(part, Vector3.one * shard.size)
				setColor(part, shard.color)
			end
		end
	end

	local function addCoins(position: Vector3, count: number)
		for i = 1, count do
			if #coins >= MAX_COINS * (if lite then 0.5 else 1) then
				return
			end
			local angle = math.random() * 2 * math.pi
			local speed = 3 + 5 * math.random()
			table.insert(coins, {
				position = position,
				velocity = Vector3.new(math.cos(angle) * speed, 15 + 6 * math.random(), math.sin(angle) * speed),
				age = 0,
				delay = COIN_HOP_SECONDS + 0.05 * i,
				from = nil,
			})
		end
	end
	local function drawCoins(dt: number)
		local root = rootOf(me)
		for i = #coins, 1, -1 do
			local coin = coins[i]
			coin.age += dt
			local at = coin.position
			if coin.age < coin.delay or not root then
				if coin.age > coin.delay + 1 then
					drop(coins, i)
					continue
				end
				coin.velocity += GRAVITY * dt
				at += coin.velocity * dt
				if at.Y < origin.Y + 0.6 then
					at = Vector3.new(at.X, origin.Y + 0.6, at.Z)
					coin.velocity = Vector3.new(coin.velocity.X * 0.6, math.abs(coin.velocity.Y) * 0.45, coin.velocity.Z * 0.6)
				end
				coin.position = at
			else
				local from = coin.from or at
				coin.from = from
				local t = (coin.age - coin.delay) / COIN_FLY_SECONDS
				if t >= 1 then
					drop(coins, i)
					play("money")
					continue
				end
				at = from:Lerp(root.Position, t * t) + Vector3.new(0, 2 * math.sin(t * math.pi), 0)
			end
			put(coinBatch, CFrame.new(at) * CFrame.Angles(0, coin.age * 14 + i, 0))
		end
	end

	-- Napisy z zarobkiem ----------------------------------------------------------
	local function newText(): Text
		local point = Instance.new("Attachment")
		point.Parent = holder
		local gui = Instance.new("BillboardGui")
		gui.Name = "MoneyPop"
		gui.Size = UDim2.fromOffset(160, 34)
		gui.Adornee = point
		gui.AlwaysOnTop = true
		gui.LightInfluence = 0
		gui.MaxDistance = 90
		gui.ResetOnSpawn = false
		gui.Enabled = false
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency = 1
		label.Size = UDim2.fromScale(1, 1)
		label.Font = Enum.Font.FredokaOne
		label.TextSize = if lite then 20 else 24
		label.TextColor3 = GOLD
		local stroke = Instance.new("UIStroke")
		stroke.Thickness = 2
		stroke.Color = Color3.fromRGB(70, 40, 0)
		stroke.Parent = label
		label.Parent = gui
		gui.Parent = folder
		return { gui = gui, label = label, point = point, position = Vector3.zero, age = 0 }
	end
	local function showMoney(position: Vector3, amount: number)
		if #texts >= MAX_TEXTS then
			-- Najstarszy ustępuje miejsca, żeby kwoty zawsze były aktualne.
			table.insert(freeTexts, table.remove(texts, 1) :: Text)
		end
		local text = table.remove(freeTexts) or newText()
		text.label.Text = "+$" .. WeaponFx.format(amount)
		text.position = position + Vector3.new(0, 1.2, 0)
		text.age = 0
		text.point.CFrame = CFrame.new(text.position)
		text.gui.Enabled = true
		table.insert(texts, text)
	end
	local function setTextFade(text: Text, amount: number)
		text.label.TextTransparency = amount
		local stroke = text.label:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Transparency = amount
		end
	end
	local function drawTexts(dt: number)
		if moneyAmount > 0 then
			moneyAge += dt
			if moneyAge >= MONEY_WINDOW then
				showMoney(moneyAt, moneyAmount)
				moneyAmount = 0
			end
		end
		for i = #texts, 1, -1 do
			local text = texts[i]
			text.age += dt
			local t = text.age / TEXT_SECONDS
			if t >= 1 then
				text.gui.Enabled = false
				table.remove(texts, i)
				table.insert(freeTexts, text)
			else
				text.point.CFrame = CFrame.new(text.position + Vector3.new(0, 2.6 * (1 - (1 - t) ^ 3), 0))
				setTextFade(text, math.max(0, (t - 0.6) / 0.4))
			end
		end
	end

	-- Słup światła ----------------------------------------------------------------
	local function light(player: Player?, position: Vector3, color: Color3, size: number)
		local column = table.remove(freeColumns)
		if not column then
			if #columns >= MAX_COLUMNS then
				return
			end
			local part = newPart("Column", Vector3.new(40, 1, 1), color, neon)
			part.Shape = Enum.PartType.Cylinder
			part.Parent = folder
			column = { player = nil, position = position, age = 0, part = part, ring = newRing(color), size = size }
		end
		local shown = column :: Column
		shown.player, shown.position, shown.age, shown.size = player, position, 0, size
		setColor(shown.part, color:Lerp(WHITE, 0.25))
		for _, beam in shown.ring.beams do
			beam.Color = ColorSequence.new(color:Lerp(WHITE, 0.3))
		end
		table.insert(columns, shown)
		emit(riseBank, position, 34 * size, color)
	end
	local function hideColumn(i: number)
		local column = columns[i]
		drop(columns, i)
		hideRing(column.ring)
		move(column.part, PARKED)
		table.insert(freeColumns, column)
	end
	local function drawColumns(dt: number)
		for i = #columns, 1, -1 do
			local column = columns[i]
			column.age += dt
			local t = column.age / COLUMN_SECONDS
			if t >= 1 then
				hideColumn(i)
				continue
			end
			local root = rootOf(column.player)
			if root then
				column.position = root.Position - Vector3.new(0, 2.8, 0)
			end
			-- Szybko się rozszerza, potem zwęża do cienkiej linii.
			local open = math.min(t / 0.15, 1)
			local width = 4.2 * column.size * open * (1 - math.max(0, (t - 0.15) / 0.85)) ^ 1.6
			setSize(column.part, Vector3.new(40, math.max(width, 0.05), math.max(width, 0.05)))
			column.part.Transparency = 0.55 + 0.45 * t
			move(column.part, CFrame.new(column.position + Vector3.new(0, 20, 0)) * LAY_FLAT)
			local grow = 1 - (1 - t) ^ 3
			setRing(column.ring, column.position + Vector3.new(0, 0.3, 0), 1.5 + 11 * column.size * grow, 1.3 * (1 - t) ^ 1.5)
		end
	end

	-- Kryształy lecące do gracza ----------------------------------------------------
	-- Kolory i progi XP takie same jak w src/server/GemView.luau.
	local function gemLook(xp: number, heal: boolean): (Color3, number)
		if heal then
			return Color3.fromRGB(255, 90, 120), 1.6
		elseif xp >= 40 then
			return Color3.fromRGB(255, 190, 50), 1.8
		elseif xp >= 10 then
			return Color3.fromRGB(190, 100, 255), 1.4
		elseif xp >= 5 then
			return Color3.fromRGB(80, 230, 120), 1.1
		end
		return Color3.fromRGB(70, 180, 255), 0.85
	end
	local flyerSizes: { [Flyer]: number } = {}
	local function arrive(flyer: Flyer, root: BasePart)
		local own = flyer.userId == me.UserId
		if flyer.heal then
			emit(riseBank, root.Position - Vector3.new(0, 2.5, 0), 22, HEAL)
			emit(critBank, root.Position, 1, HEAL)
			play("gem", if own then nil else root.Position)
		elseif own then
			play("gem")
			if detail > 0.4 then
				emit(hitBank, root.Position, 2, flyer.color)
			end
		end
	end
	local function drawFlyers(dt: number)
		for i = #flyers, 1, -1 do
			local flyer = flyers[i]
			flyer.age += dt
			local root = rootOf(Players:GetPlayerByUserId(flyer.userId))
			local t = flyer.age / FLY_SECONDS
			if not root or t >= 1 then
				drop(flyers, i)
				local size = flyerSizes[flyer]
				flyerSizes[flyer] = nil
				if root and size then
					arrive(flyer, root)
				end
				continue
			end
			local size = (flyerSizes[flyer] or 1) * (1 - 0.6 * t * t)
			local at = flyer.from:Lerp(root.Position, t * t) + Vector3.new(0, flyer.lift * math.sin(t * math.pi), 0)
			local part = put(flyer.batch, CFrame.new(at) * CFrame.Angles(flyer.age * 9, flyer.age * 13, 0))
			setSize(part, Vector3.one * size)
			setColor(part, flyer.color)
		end
	end

	-- Ostrza i aura graczy ------------------------------------------------------------
	local function newBlade(): Blade
		local part = newPart("Blade", Vector3.new(3.2, 0.2, 0.85), Color3.fromRGB(215, 232, 245), Enum.Material.Metal)
		local edge = newPart("BladeEdge", Vector3.new(3.4, 0.14, 0.2), ICE, neon)
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		a0.Position, a1.Position = Vector3.new(1.6, 0, 0), Vector3.new(-1.2, 0, 0)
		a0.Parent, a1.Parent = part, part
		local trail = Instance.new("Trail")
		trail.Attachment0 = a0
		trail.Attachment1 = a1
		trail.Lifetime = if lite then 0.09 else 0.16
		trail.LightEmission = 0.8
		trail.LightInfluence = 0
		trail.Color = ColorSequence.new(ICE)
		trail.Transparency = NumberSequence.new(0.55, 1)
		trail.Enabled = false
		trail.Parent = part
		part.Parent, edge.Parent = folder, folder
		return { part = part, edge = edge, trail = trail, shown = false }
	end
	local function hideBlade(blade: Blade)
		if blade.shown then
			blade.shown = false
			blade.trail.Enabled = false
			move(blade.part, PARKED)
			move(blade.edge, PARKED)
		end
	end
	local function newAura(): Aura
		local disc = newPart("Aura", Vector3.new(0.08, 1, 1), Color3.fromRGB(255, 120, 30), neon)
		disc.Shape = Enum.PartType.Cylinder
		disc.Transparency = 0.86
		disc.Parent = folder
		local flames = Instance.new("ParticleEmitter")
		flames.Texture = FIRE
		flames.Color = ColorSequence.new(Color3.fromRGB(255, 215, 110), Color3.fromRGB(255, 70, 20))
		flames.LightEmission = 0.8
		flames.LightInfluence = 0
		flames.Lifetime = NumberRange.new(0.4, 0.75)
		flames.Speed = NumberRange.new(2.5, 5)
		flames.Rotation = NumberRange.new(0, 360)
		flames.Size = sizes(0.7, 1.1, 0)
		flames.Transparency = NumberSequence.new(0.35, 1)
		flames.EmissionDirection = Enum.NormalId.Top
		flames.Shape = Enum.ParticleEmitterShape.Box
		flames.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
		flames.Enabled = false
		local fire = newPart("AuraFire", Vector3.one, WHITE, smooth)
		fire.Transparency = 1
		flames.Parent = fire
		fire.Parent = folder
		return { disc = disc, fire = fire, flames = flames, ring = newRing(Color3.fromRGB(255, 130, 35)) }
	end
	local function hideAura(aura: Aura)
		if aura.flames.Enabled then
			aura.flames.Enabled = false
			hideRing(aura.ring)
			move(aura.disc, PARKED)
			move(aura.fire, PARKED)
		end
	end
	local function removeBody(player: Player)
		local body = bodies[player]
		if not body then
			return
		end
		bodies[player] = nil
		for _, blade in body.blades do
			blade.part:Destroy()
			blade.edge:Destroy()
		end
		if body.aura then
			body.aura.disc:Destroy()
			body.aura.fire:Destroy()
			destroyRing(body.aura.ring)
		end
	end

	local function bodyOf(player: Player): Body
		local body = bodies[player]
		if not body then
			local new: Body = { blades = {}, aura = nil, ground = origin.Y, walked = 0, last = nil }
			bodies[player] = new
			return new
		end
		return body
	end
	local function drawPlayers(dt: number)
		local turn = time / Sim.BladeTurnSeconds * 2 * math.pi
		for index, player in Players:GetPlayers() do
			local old: Body? = bodies[player]
			local root = if player:GetAttribute("Phase") == "Playing" and player:GetAttribute("Arena") == arenaId
				then rootOf(player)
				else nil
			if not root then
				if old then
					for _, blade in old.blades do
						hideBlade(blade)
					end
					if old.aura then
						hideAura(old.aura)
					end
					old.last = nil
				end
				continue
			end
			local body = bodyOf(player)
			local position = root.Position

			local humanoid = (root.Parent :: Instance):FindFirstChildOfClass("Humanoid")
			local grounded = humanoid ~= nil and humanoid.FloorMaterial ~= Enum.Material.Air
			if humanoid and grounded then
				local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else humanoid.HipHeight
				local feet = position.Y - root.Size.Y / 2 - legs
				body.ground += (feet - body.ground) * (1 - math.exp(-20 * dt))
			end
			-- Kurz spod nóg co kilka kroków.
			local last = body.last
			body.last = position
			if last and grounded and dt > 0 and detail > 0.3 then
				local step = Vector3.new(position.X - last.X, 0, position.Z - last.Z)
				if step.Magnitude > 12 * dt and step.Magnitude < 5 then
					body.walked += dt
					if body.walked >= DUST_STEP then
						body.walked = 0
						local behind = position - step.Unit * 0.8
						emit(dustBank, Vector3.new(behind.X, body.ground + 0.25, behind.Z), 2, DUST[arenaId])
					end
				end
			end

			local stats = Upgrades.stats({ blades = level(player, "Lv_blades"), aura = level(player, "Lv_aura") })
			for i = 1, math.max(stats.bladeCount, #body.blades) do
				local blade = body.blades[i]
				if i > stats.bladeCount then
					hideBlade(blade)
					continue
				end
				if not blade then
					blade = newBlade()
					body.blades[i] = blade
				end
				local angle = turn + i / stats.bladeCount * 2 * math.pi
				local bob = 0.25 * math.sin(time * 4 + i)
				-- Ostrzem w stronę ruchu, lekko pochylone jak śmigło.
				local cframe = CFrame.new(position.X, body.ground + HEIGHT + bob, position.Z)
					* CFrame.Angles(0, angle, 0)
					* CFrame.new(stats.bladeRadius, 0, 0)
					* CFrame.Angles(math.rad(14), 0, 0)
				move(blade.part, cframe)
				move(blade.edge, cframe * CFrame.new(0, 0, -0.45))
				if blade.shown and not blade.trail.Enabled then
					blade.trail:Clear()
					blade.trail.Enabled = true
				end
				blade.shown = true
			end

			local aura = body.aura
			if stats.auraRadius > 0 then
				if not aura then
					aura = newAura()
					body.aura = aura
				end
				local shown = aura :: Aura
				-- Różne wysokości, żeby aury graczy nie migotały na sobie.
				local center = Vector3.new(position.X, body.ground + 0.12 + 0.04 * index, position.Z)
				setSize(shown.disc, Vector3.new(0.08, stats.auraRadius * 2, stats.auraRadius * 2))
				move(shown.disc, CFrame.new(center) * LAY_FLAT)
				-- Kwadrat wpisany w koło: płomienie nie wychodzą poza zasięg.
				setSize(shown.fire, Vector3.new(stats.auraRadius * 1.4, 0.2, stats.auraRadius * 1.4))
				move(shown.fire, CFrame.new(center))
				setRing(shown.ring, center + Vector3.new(0, 0.2, 0), stats.auraRadius, 0.75 + 0.2 * math.sin(time * 7))
				local rate = (10 + 5 * level(player, "Lv_aura")) * detail
				if math.abs(shown.flames.Rate - rate) > 1 then
					shown.flames.Rate = rate
				end
				shown.flames.Enabled = true
			elseif aura then
				hideAura(aura)
			end
		end
	end

	local function drawGems(dt: number)
		gemWait += dt
		if gemWait < GEM_STEP then
			return
		end
		gemWait = 0
		local view = Workspace.CurrentCamera
		local eye = if view then view.CFrame.Position else origin
		local spin = CFrame.Angles(0, time * 2, 0)
		for gem, base in gems do
			if (base.Position - eye).Magnitude < GEM_DISTANCE then
				local lift = 0.25 + 0.25 * math.sin(time * 3 + base.X)
				move(gem, CFrame.new(base.Position + Vector3.new(0, lift, 0)) * spin * base.Rotation)
			end
		end
	end

	-- Gdzie gracz widzi wroga -----------------------------------------------------------
	-- Fx.hits niesie tylko numery, więc miejsca bierzemy z ostatnich paczek pozycji.
	-- Paczkę czytamy dopiero, gdy jest potrzebna.
	local function find(id: number): Snapshot.Entry?
		local now = os.clock()
		for i = #snapshots, 1, -1 do
			local item = snapshots[i]
			if now - item.time < SEE_DELAY and i > 1 then
				continue
			end
			local places = item.places
			if not places then
				places = {}
				local _, entries = Snapshot.read(item.data)
				for _, entry in entries do
					(places :: any)[entry.id] = entry
				end
				item.places = places
			end
			return (places :: any)[id]
		end
		return nil
	end

	enemies.OnClientEvent:Connect(function(data: unknown)
		if type(data) ~= "buffer" or arenaId == "" then
			return
		end
		crowd = (buffer.len(data) - 4) / 8
		table.insert(snapshots, { time = os.clock(), data = data, places = nil })
		if #snapshots > 5 then
			table.remove(snapshots, 1)
		end
	end)

	local function nearest(position: Vector3): (Vector3, number)
		local best, away = position, math.huge
		for _, player in Players:GetPlayers() do
			local root = if player:GetAttribute("Arena") == arenaId then rootOf(player) else nil
			if root and (root.Position - position).Magnitude < away then
				best, away = root.Position, (root.Position - position).Magnitude
			end
		end
		return best, away
	end

	-- Zdarzenia -----------------------------------------------------------------
	local function onHits(hits: { any }, dead: { [number]: any })
		local mine = rootOf(me)
		local hitAt: Vector3?, critAt: Vector3? = nil, nil
		local shown = 0
		local most = if lite then 5 else 10
		for _, hit in hits do
			local kill = dead[hit.id]
			local entry = if kill then nil else find(hit.id)
			local x: number?, z: number?, def: Config.EnemyType? = nil, nil, nil
			if kill then
				x, z, def = kill.x, kill.z, Config.Enemies[kill.kind]
			elseif entry then
				x, z, def = entry.x, entry.z, kindById[entry.kind]
			end
			if not x or not z or not def then
				continue
			end
			local height, radius = (def :: Config.EnemyType).height, (def :: Config.EnemyType).radius
			local at = origin + Vector3.new(x, math.clamp(height * 0.55, 1.8, 4.5), z)
			-- Iskry na brzegu wroga od strony gracza, nie w środku modelu.
			local toward = nearest(at) - at
			toward = Vector3.new(toward.X, 0, toward.Z)
			if toward.Magnitude > 0.1 then
				at += toward.Unit * math.min(radius, toward.Magnitude)
			end
			hitAt = hitAt or at
			if hit.crit then
				critAt = critAt or at
			end
			shown += 1
			if shown <= most then
				if hit.crit then
					emit(critBank, at, 1)
					emit(hitBank, at, 9, Color3.fromRGB(255, 165, 40))
				else
					emit(hitBank, at, 5, Color3.fromRGB(255, 215, 120))
				end
			end
		end
		if hitAt then
			play("hit", hitAt)
		end
		if critAt then
			play("crit", critAt)
			if mine and (critAt - mine.Position).Magnitude < 16 then
				shake(0.1, 0.12)
			end
		end
	end

	local function onMessage(message: any)
		local dead: { [number]: any } = {}
		local kills = message.kills or {}
		for _, kill in kills do
			dead[kill.id] = kill
		end
		if message.hits then
			onHits(message.hits, dead)
		end
		-- Dużo zabitych naraz: z każdego mniej odłamków.
		local share = math.clamp(6 / math.max(#kills, 1), 0.3, 1)
		for i, kill in kills do
			local def = Config.Enemies[kill.kind]
			local position = origin + Vector3.new(kill.x, math.clamp(2.2 * kill.scale, 1.5, 7), kill.z)
			burst(position, kill.scale, colors[kill.kind] or WHITE, share)
			if i <= 2 then
				play("kill", position)
			end
			if def and def.style == "boss" then
				light(nil, origin + Vector3.new(kill.x, 0.1, kill.z), GOLD, 2)
				addCoins(position, 16)
				shake(0.7, 0.7)
			elseif def and def.height >= 8 then
				emit(critBank, position, 1, colors[kill.kind])
				if select(2, nearest(position)) < 30 then
					shake(0.16, 0.2)
				end
			end
		end

		for i, swing in message.swings or {} do
			local player = Players:GetPlayerByUserId(swing.userId)
			local root = rootOf(player)
			if root and i <= 4 then
				play("swing", if player == me then nil else root.Position)
			end
		end

		local shots = message.shots or {}
		for i, shot in shots do
			removeBolt(shot.id, false)
			if boltCount >= MAX_BOLTS then
				break
			end
			local position = origin + Vector3.new(shot.x, HEIGHT, shot.z)
			boltCount += 1
			bolts[shot.id] = {
				body = table.remove(freeBolts) or newBolt(),
				position = position,
				direction = Vector3.new(shot.dx, 0, shot.dz),
				life = Sim.BoltLife,
				fresh = true,
			}
			if i == 1 then
				emit(hitBank, position + Vector3.new(shot.dx, 0, shot.dz) * 1.5, 3, VIOLET)
				play("shoot", position)
			end
		end
		for _, id in message.ended or {} do
			removeBolt(id, true)
		end

		for _, taken in message.taken or {} do
			if #flyers >= MAX_FLYERS then
				break
			end
			local color, size = gemLook(taken.xp, taken.heal)
			local flyer: Flyer = {
				from = origin + Vector3.new(taken.x, 1.4, taken.z),
				lift = 1 + 2 * math.random(),
				userId = taken.userId,
				age = 0,
				batch = gemBatch,
				color = color,
				heal = taken.heal,
			}
			flyerSizes[flyer] = size
			table.insert(flyers, flyer)
		end

		local earned = 0
		for _, money in message.money or {} do
			if money.userId == me.UserId then
				local position = origin + Vector3.new(money.x, 2.5, money.z)
				earned += money.amount
				moneyAt = position
				addCoins(position, if crowd > 50 or lite then 1 else 2)
			end
		end
		if earned > 0 then
			if moneyAmount == 0 then
				moneyAge = 0
			end
			moneyAmount += earned
		end

		for _, userId in message.levelUp or {} do
			local player = Players:GetPlayerByUserId(userId)
			local root = rootOf(player)
			if player and root then
				light(player, root.Position - Vector3.new(0, 2.8, 0), GOLD, 1)
				play("level_up", if player == me then nil else root.Position)
			end
		end
	end

	fx.OnClientEvent:Connect(function(message: any)
		if arenaId ~= "" and type(message) == "table" then
			onMessage(message)
		end
	end)

	-- Początek i koniec -----------------------------------------------------------
	local function clear()
		for id in bolts do
			removeBolt(id, false)
		end
		for i = #columns, 1, -1 do
			hideColumn(i)
		end
		for _, text in texts do
			text.gui.Enabled = false
			table.insert(freeTexts, text)
		end
		table.clear(texts)
		table.clear(shards)
		table.clear(coins)
		table.clear(flyers)
		table.clear(flyerSizes)
		table.clear(snapshots)
		moneyAmount = 0
		crowd = 0
		for player in bodies do
			removeBody(player)
		end
	end
	local function enter()
		local value = me:GetAttribute("Arena")
		local arena = if type(value) == "string" then Config.Arenas[value] else nil
		local id = if arena then arena.id else ""
		if id == arenaId then
			return
		end
		clear()
		arenaId = id
		if arena then
			origin = Vector3.new(arena.origin.x, arena.origin.y, arena.origin.z)
		end
	end
	me:GetAttributeChangedSignal("Arena"):Connect(enter)
	enter()

	-- Powrót do gry po śmierci widać z daleka.
	local connections: { [Player]: RBXScriptConnection } = {}
	local function join(player: Player)
		if connections[player] then
			return
		end
		local before = player:GetAttribute("Phase")
		connections[player] = player:GetAttributeChangedSignal("Phase"):Connect(function()
			local phase = player:GetAttribute("Phase")
			if before == "Dead" and phase == "Playing" and arenaId ~= "" and player:GetAttribute("Arena") == arenaId then
				task.delay(0.15, function()
					local root = rootOf(player)
					if root and arenaId ~= "" then
						light(player, root.Position - Vector3.new(0, 2.8, 0), ICE, 0.8)
					end
				end)
			end
			before = phase
		end)
	end
	Players.PlayerAdded:Connect(join)
	Players.PlayerRemoving:Connect(function(player)
		local connection = connections[player]
		if connection then
			connection:Disconnect()
			connections[player] = nil
		end
		removeBody(player)
	end)
	for _, player in Players:GetPlayers() do
		join(player)
	end

	-- W osobnym wątku, żeby brak folderu nie zatrzymał reszty.
	task.spawn(function()
		local gemFolder = Workspace:WaitForChild("Gems", math.huge) :: Instance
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

	RunService.PreRender:Connect(function(dt: number)
		if arenaId ~= "" then
			detail = (if lite then 0.5 else 1) * (if crowd > 80 then 0.45 elseif crowd > 45 then 0.7 else 1)
			budget = math.min(budget + PARTICLES_PER_SECOND * detail * dt, PARTICLES_PER_SECOND * detail / 2)
			local worldDt = if me:GetAttribute("Paused") == true then 0 else dt
			time += worldDt
			drawBolts(worldDt)
			drawShards(worldDt)
			drawPlayers(worldDt)
			drawGems(worldDt)
			-- Nagrody dolatują także podczas wyboru ulepszenia.
			drawCoins(dt)
			drawFlyers(dt)
			drawTexts(dt)
			drawColumns(dt)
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
