--!strict
-- Pola w lobby: otwieranie okien, darmowa skrzynia, wygląd portali, obracanie i unoszenie ozdób.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local CHECK_SECONDS = 0.1
local ENTER_MARGIN = 0.4
local LEAVE_MARGIN = 1.6 -- większy, żeby okno nie migało na krawędzi
local REACH_UP = 9
local DAILY_SECONDS = 20 * 3600
local LABEL_DISTANCE = 110
local MOVE_DISTANCE = 260
local LOCKED_COLOR = Color3.fromRGB(52, 54, 72)
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"

local PANEL_NAMES = {
	Swords = "SWORDS",
	Armors = "ARMOR",
	Upgrades = "UPGRADES",
	RobuxShop = "SHOP",
	Inventory = "INVENTORY",
	Arenas = "ARENAS",
	Settings = "SETTINGS",
	Daily = "FREE CHEST",
} :: { [string]: string }

type Profile = { unlocked: { [string]: boolean }, best: { [string]: number }, dailyAt: number }
type Pad = {
	part: BasePart,
	panel: string,
	half: Vector3,
	rims: { BasePart },
	title: TextLabel?,
	note: TextLabel?,
}
type Gate = {
	part: BasePart,
	arena: string,
	color: Color3,
	clear: number, -- przezroczystość otwartego portalu, taka jak na mapie
	lock: Instance?, -- kłódka z łańcuchami, stoi przed portalem
	lockParent: Instance?,
	sign: BillboardGui,
	unlocked: boolean?,
	emitter: ParticleEmitter,
	lights: { [Light]: number },
	title: TextLabel,
	note: TextLabel,
}
type Mover = { center: Vector3, base: CFrame, spin: number, bob: number, phase: number, parts: { BasePart }, offsets: { CFrame } }

local LobbyPads = {}

local player = Players.LocalPlayer
local started = false
local pads: { Pad } = {}
local gates: { Gate } = {}
local currentPad: Pad? = nil
local profile: Profile? = nil
local Data: any = nil
local App: any = nil
local Audio: any = nil

-- Spin i Bob --------------------------------------------------------------

local moverSets: { [{ Mover }]: boolean } = {}
local moverConnection: RBXScriptConnection? = nil

local function stepMovers()
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local eye = camera.CFrame.Position
	local now = os.clock()
	local parts: { BasePart } = {}
	local cframes: { CFrame } = {}
	for movers in moverSets do
		for _, mover in movers do
			if (mover.center - eye).Magnitude > MOVE_DISTANCE then
				continue
			end
			local lift = if mover.bob ~= 0 then math.sin(now * 1.8 + mover.phase) * mover.bob else 0
			-- Wokół pionu świata, także gdy sama część leży na boku.
			local moved = CFrame.new(mover.center + Vector3.new(0, lift, 0))
				* CFrame.Angles(0, (now * mover.spin) % (2 * math.pi), 0)
				* mover.base.Rotation
			for i, part in mover.parts do
				table.insert(parts, part)
				table.insert(cframes, moved * mover.offsets[i])
			end
		end
	end
	if #parts > 0 then
		workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

-- Porusza modelami z atrybutami Spin i Bob w `root`; wynik kończy ruch.
function LobbyPads.animate(root: Instance): () -> ()
	local movers: { Mover } = {}
	local taken: { [Instance]: boolean } = {}
	for _, item in root:GetDescendants() do
		if not item:IsA("PVInstance") then
			continue
		end
		local spin, bob = item:GetAttribute("Spin"), item:GetAttribute("Bob")
		if type(spin) ~= "number" and type(bob) ~= "number" then
			continue
		end
		-- Zagnieżdżone poruszają się razem z zewnętrznym.
		if taken[item] then
			continue
		end
		local base = item:GetPivot()
		local mover: Mover = {
			center = base.Position,
			base = base,
			spin = if type(spin) == "number" then math.rad(spin) else 0,
			bob = if type(bob) == "number" then bob else 0,
			phase = (base.Position.X + base.Position.Z) * 0.37,
			parts = {},
			offsets = {},
		}
		local list: { Instance } = item:GetDescendants()
		table.insert(list, item)
		for _, part in list do
			taken[part] = true
			if part:IsA("BasePart") then
				table.insert(mover.parts, part)
				table.insert(mover.offsets, base:Inverse() * part.CFrame)
			end
		end
		if #mover.parts > 0 then
			table.insert(movers, mover)
		end
	end
	if #movers == 0 then
		return function() end
	end
	moverSets[movers] = true
	if not moverConnection then
		moverConnection = RunService.PreRender:Connect(stepMovers)
	end
	return function()
		moverSets[movers] = nil
		if not next(moverSets) and moverConnection then
			moverConnection:Disconnect()
			moverConnection = nil
		end
	end
end

-- Wygląd ------------------------------------------------------------------

local function newLabel(parent: Instance, name: string, font: Enum.Font, y: number, height: number): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.Position = UDim2.fromScale(0, y)
	label.Size = UDim2.fromScale(1, height)
	label.Font = font
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.Parent = parent
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2.5
	stroke.Color = Color3.fromRGB(24, 22, 40)
	stroke.Parent = label
	return label
end

local function newSign(part: BasePart, width: number, height: number, up: number, toCamera: number): (TextLabel, TextLabel)
	local gui = Instance.new("BillboardGui")
	gui.Name = "PadLabel"
	gui.Adornee = part
	gui.Size = UDim2.fromScale(width, height)
	gui.StudsOffsetWorldSpace = Vector3.new(0, up, 0)
	gui.StudsOffset = Vector3.new(0, 0, toCamera)
	gui.MaxDistance = LABEL_DISTANCE
	gui.LightInfluence = 0
	gui.Parent = part
	return newLabel(gui, "Title", Enum.Font.FredokaOne, 0, 0.46), newLabel(gui, "Note", Enum.Font.GothamBold, 0.5, 0.5)
end

local function newSparkles(part: BasePart, color: Color3, rate: number): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "PadSparkles"
	emitter.Texture = SPARKLE
	emitter.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), 0.35))
	emitter.LightEmission = 0.8
	emitter.Lifetime = NumberRange.new(1.2, 2.2)
	emitter.Speed = NumberRange.new(1, 2.5)
	emitter.Acceleration = Vector3.new(0, 1.5, 0)
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.3, 0.45),
		NumberSequenceKeypoint.new(1, 0),
	})
	emitter.Rate = rate
	emitter.Parent = part
	return emitter
end

-- Świecąca obwódka z mapy, a gdy jej nie ma: trochę większa kopia pola tuż pod jego wierzchem.
local function rimsOf(part: BasePart): { BasePart }
	local rims: { BasePart } = {}
	for _, item in (part.Parent :: Instance):GetChildren() do
		if item:IsA("BasePart") and item.Name == "PadGlow" then
			local away = item.CFrame.Position - part.CFrame.Position
			if math.max(math.abs(away.X), math.abs(away.Z)) < 7 then
				table.insert(rims, item)
			end
		end
	end
	if #rims > 0 or part.Transparency >= 0.95 then
		return rims
	end
	local rim = part:Clone()
	if not rim then
		return rims
	end
	rim:ClearAllChildren()
	for name in rim:GetAttributes() do
		rim:SetAttribute(name, nil)
	end
	rim.Name = "PadGlow"
	local size = part.Size
	local thin = math.min(size.X, size.Y, size.Z)
	local function grow(value: number): number
		return if value == thin then value else value + 0.9
	end
	rim.Size = Vector3.new(grow(size.X), grow(size.Y), grow(size.Z))
	rim.CFrame = part.CFrame - Vector3.new(0, 0.08, 0)
	rim.Material = Enum.Material.Neon
	rim.Color = part.Color:Lerp(Color3.new(1, 1, 1), 0.3)
	rim.Anchored = true
	rim.CanCollide = false
	rim.CanTouch = false
	rim.CanQuery = false
	rim.CastShadow = false
	rim.Parent = part.Parent
	table.insert(rims, rim)
	return rims
end

local function halfOf(part: BasePart): Vector3
	local cframe, half = part.CFrame, part.Size / 2
	local r, u, z = cframe.RightVector, cframe.UpVector, cframe.LookVector
	return Vector3.new(
		math.abs(r.X) * half.X + math.abs(u.X) * half.Y + math.abs(z.X) * half.Z,
		math.abs(r.Y) * half.X + math.abs(u.Y) * half.Y + math.abs(z.Y) * half.Z,
		math.abs(r.Z) * half.X + math.abs(u.Z) * half.Y + math.abs(z.Z) * half.Z
	)
end

local function hasOwnText(part: BasePart): boolean
	local model = part:FindFirstAncestorOfClass("Model")
	if not model or model.Name == "Lobby" or model.Parent == workspace then
		return part:FindFirstChildWhichIsA("TextLabel", true) ~= nil
	end
	return model:FindFirstChildWhichIsA("TextLabel", true) ~= nil
end

local function addPad(part: BasePart, panel: string)
	local pad: Pad = { part = part, panel = panel, half = halfOf(part), rims = rimsOf(part) }
	-- Najpierw sprawdzamy napisy mapy, żeby nie powtórzyć szyldu.
	local signed = hasOwnText(part)
	if panel ~= "Portal" and (panel == "Daily" or not signed) and part:GetAttribute("NoLabel") ~= true then
		local title, note = newSign(part, 7, 2.6, 4, 0)
		title.Text = PANEL_NAMES[panel] or string.upper(panel)
		title.TextColor3 = part.Color:Lerp(Color3.new(1, 1, 1), 0.6)
		title.Visible = not signed
		note.Text = ""
		pad.title, pad.note = title, note
	end
	newSparkles(part, part.Color, 3)
	table.insert(pads, pad)
end

local function addGate(part: BasePart, arena: string)
	local lights: { [Light]: number } = {}
	for _, item in part:GetDescendants() do
		if item:IsA("Light") then
			lights[item] = item.Brightness
		end
	end
	if not next(lights) then
		local light = Instance.new("PointLight")
		light.Color = part.Color
		light.Range = 18
		light.Brightness = 1.2
		light.Parent = part
		lights[light] = light.Brightness
	end
	local thin = math.min(part.Size.X, part.Size.Z)
	local title, note = newSign(part, 9, 4.2, 0, thin / 2 + 1)
	local model = part:FindFirstAncestorOfClass("Model")
	local lock = model and model:FindFirstChild("Lock")
	table.insert(gates, {
		part = part,
		arena = arena,
		color = part.Color,
		clear = part.Transparency,
		lock = lock,
		lockParent = if lock then lock.Parent else nil,
		sign = title.Parent :: BillboardGui,
		emitter = newSparkles(part, part.Color, 14),
		lights = lights,
		title = title,
		note = note,
	})
end

local function previousOf(arena: string): Config.Arena?
	for _, other in Config.Arenas do
		if other.next == arena then
			return other
		end
	end
	return nil
end

local function refreshGates()
	for _, gate in gates do
		local arena = Config.Arenas[gate.arena]
		local before = previousOf(gate.arena)
		local known = profile
		-- Zanim przyjdzie zapis gracza, otwarta jest tylko pierwsza arena.
		local unlocked = if known then known.unlocked[gate.arena] == true else before == nil
		local best = if known then known.best[gate.arena] or 0 else 0
		if unlocked then
			gate.title.Text = if best > 0 then `Best wave {best}` else "Walk in to play"
			gate.note.Text = if best >= Config.UnlockWave
				then "COMPLETED"
				elseif arena.next then `Clear wave {Config.UnlockWave} to open {Config.Arenas[arena.next].name}`
				else "The final arena"
		else
			gate.title.Text = "🔒 LOCKED"
			local reached = if known and before then known.best[before.id] or 0 else 0
			gate.note.Text = if before
				then `Reach wave {Config.UnlockWave} in {before.name} ({math.min(reached, Config.UnlockWave)}/{Config.UnlockWave})`
				else ""
		end
		if gate.unlocked == unlocked then
			continue
		end
		local isOpening = gate.unlocked == false and unlocked
		gate.unlocked = unlocked
		TweenService:Create(gate.part, TweenInfo.new(if isOpening then 1.2 else 0.3), {
			Color = if unlocked then gate.color else gate.color:Lerp(LOCKED_COLOR, 0.8),
			Transparency = if unlocked then gate.clear else math.min(gate.clear, 0.15),
		}):Play()
		local lock = gate.lock
		if lock then
			lock.Parent = if unlocked then nil else gate.lockParent
			-- Napis przed kłódką i pod nią, inaczej łańcuchy by go zasłoniły.
			gate.sign.StudsOffsetWorldSpace = Vector3.new(0, if unlocked then 0 else -4.2, 0)
			gate.sign.StudsOffset = Vector3.new(0, 0, if unlocked then 1.3 else 7)
		end
		gate.emitter.Enabled = unlocked
		if isOpening then
			gate.emitter:Emit(60)
		end
		for light, brightness in gate.lights do
			light.Brightness = if unlocked then brightness else brightness * 0.25
		end
	end
end

local function dailyLeft(): number
	local known = profile
	return if known then math.max(0, (known.dailyAt or 0) + DAILY_SECONDS - workspace:GetServerTimeNow()) else 0
end

local function refreshDaily()
	for _, pad in pads do
		local note = pad.note
		if pad.panel ~= "Daily" or not note then
			continue
		end
		local left = math.ceil(dailyLeft() / 60)
		note.Text = if not profile
			then ""
			elseif left <= 0 then "Ready! Step here"
			elseif left >= 60 then `Next in {left // 60}h {left % 60}m`
			else `Next in {left}m`
		note.TextColor3 = if left <= 0 then Color3.fromRGB(130, 255, 120) else Color3.fromRGB(225, 225, 235)
	end
end

local function pulse()
	local wave = 0.5 + 0.5 * math.sin(os.clock() * 2.4)
	for _, pad in pads do
		for _, rim in pad.rims do
			rim.Transparency = if pad == currentPad then 0 else 0.1 + 0.45 * wave
		end
	end
end

-- Wchodzenie --------------------------------------------------------------

local function isOver(pad: Pad, position: Vector3, margin: number): boolean
	local away = position - pad.part.CFrame.Position
	return math.abs(away.X) <= pad.half.X + margin
		and math.abs(away.Z) <= pad.half.Z + margin
		and away.Y >= -1
		and away.Y <= pad.half.Y + REACH_UP
end

local function enter(pad: Pad)
	if pad.panel == "Portal" then
		return -- wejście do areny sprawdza serwer
	elseif pad.panel == "Daily" then
		if Data and profile and dailyLeft() <= 0 then
			task.spawn(function()
				if Data.action("daily") and Audio then
					Audio.play("ui_buy") -- komunikat wysyła serwer
				end
			end)
		end
	elseif App then
		App.open(pad.panel)
	end
end

local function leave(pad: Pad)
	if pad.panel ~= "Portal" and pad.panel ~= "Daily" and App and player:GetAttribute("UiOpen") == true then
		App.close()
	end
end

local function check()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local phase = player:GetAttribute("Phase")
	local position = if root and root:IsA("BasePart") and phase == "Lobby" then root.CFrame.Position else nil
	local old = currentPad
	if old then
		if position and isOver(old, position, LEAVE_MARGIN) then
			return
		end
		currentPad = nil
		leave(old)
	end
	if position then
		for _, pad in pads do
			if isOver(pad, position, ENTER_MARGIN) then
				currentPad = pad
				enter(pad)
				return
			end
		end
	end
end

function LobbyPads.start()
	if started then
		return
	end
	started = true
	if not game:IsLoaded() then
		game.Loaded:Wait()
	end
	-- Leniwie, bo ArenaView używa tego modułu, a GUI może zawieść.
	local function load(module: Instance): any
		local ok, result = pcall(function()
			return (require :: any)(module)
		end)
		if not ok then
			warn(`LobbyPads: {module.Name}: {result}`)
		end
		return if ok then result else nil
	end
	local client = script.Parent :: Instance
	local lobby = workspace:WaitForChild("Lobby")

	for _, part in lobby:GetDescendants() do
		if not part:IsA("BasePart") then
			continue
		end
		local panel, arena = part:GetAttribute("Panel"), part:GetAttribute("Arena")
		if type(arena) == "string" and Config.Arenas[arena] then
			if part.Name == "PortalGate" then
				addGate(part, arena)
			else
				addPad(part, "Portal")
			end
		elseif type(panel) == "string" then
			addPad(part, panel)
		end
	end
	LobbyPads.animate(lobby)
	refreshGates()

	local sinceCheck, sinceText = 0, 0
	RunService.Heartbeat:Connect(function(dt)
		if player:GetAttribute("Phase") == "Lobby" then
			pulse()
		end
		sinceCheck += dt
		sinceText += dt
		if sinceCheck < CHECK_SECONDS then
			return
		end
		sinceCheck = 0
		check()
		if sinceText >= 5 then
			sinceText = 0
			refreshDaily()
		end
	end)

	task.spawn(function()
		App = load(client:WaitForChild("gui"):WaitForChild("App"))
	end)
	Audio = load(client:WaitForChild("Audio"))
	Data = load(client:WaitForChild("Data"))
	if Data then
		Data.onProfile(function(new: Profile)
			profile = new
			refreshGates()
			refreshDaily()
		end)
	end
end

return LobbyPads
