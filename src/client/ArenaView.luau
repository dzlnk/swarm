--!strict
-- Wygląd miejsca, w którym jest gracz: kopia areny na kliencie, światło i krótkie zaciemnienie.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LobbyPads = require(script.Parent:WaitForChild("LobbyPads"))

local FRAME_BUDGET = 0.006 -- sekundy pracy na klatkę
local WHOLE = 60 -- większe grupy kopiujemy po kawałku
local MIN_COVER = 0.45
local MAX_COVER = 8
local REVEAL_SECONDS = 0.55
local LOOK_TWEEN = TweenInfo.new(0.9, Enum.EasingStyle.Sine, Enum.EasingDirection.Out)

type Props = { [string]: any }
type Look = { [string]: Props }

-- Używane, gdy Looks brakuje albo nie opisuje danego miejsca.
local DEFAULT_LOOKS: { [string]: Look } = {
	Lobby = {
		Lighting = {
			Ambient = { 128, 124, 150 }, OutdoorAmbient = { 146, 146, 172 }, ColorShift_Top = { 40, 28, 10 },
			Brightness = 2.6, ClockTime = 14.2, ExposureCompensation = 0.1,
			EnvironmentDiffuseScale = 0.6, EnvironmentSpecularScale = 0.4,
		},
		Atmosphere = { Density = 0.18, Offset = 0.1, Color = { 205, 224, 255 }, Decay = { 140, 170, 225 }, Glare = 0.1, Haze = 0.6 },
		ColorCorrection = { Brightness = 0.02, Contrast = 0.08, Saturation = 0.22, TintColor = { 255, 252, 246 } },
		Bloom = { Intensity = 0.45, Size = 22, Threshold = 1.35 },
	},
	City = {
		Lighting = {
			Ambient = { 88, 86, 108 }, OutdoorAmbient = { 116, 112, 134 }, ColorShift_Top = { 46, 24, 6 },
			Brightness = 2.3, ClockTime = 16.8, ExposureCompensation = 0.05,
			EnvironmentDiffuseScale = 0.4, EnvironmentSpecularScale = 0.3,
		},
		Atmosphere = { Density = 0.32, Offset = 0.15, Color = { 220, 180, 150 }, Decay = { 122, 98, 108 }, Glare = 0.25, Haze = 1.7 },
		ColorCorrection = { Brightness = 0, Contrast = 0.1, Saturation = 0.08, TintColor = { 255, 246, 234 } },
		Bloom = { Intensity = 0.5, Size = 24, Threshold = 1.25 },
	},
	Frost = {
		Lighting = {
			Ambient = { 96, 114, 146 }, OutdoorAmbient = { 124, 146, 182 }, ColorShift_Top = { 8, 22, 44 },
			Brightness = 2.1, ClockTime = 8.2, ExposureCompensation = 0,
			EnvironmentDiffuseScale = 0.6, EnvironmentSpecularScale = 0.6,
		},
		Atmosphere = { Density = 0.4, Offset = 0.2, Color = { 196, 220, 244 }, Decay = { 120, 152, 200 }, Glare = 0.1, Haze = 2.4 },
		ColorCorrection = { Brightness = 0, Contrast = 0.1, Saturation = 0.02, TintColor = { 232, 244, 255 } },
		Bloom = { Intensity = 0.55, Size = 26, Threshold = 1.3 },
	},
	Inferno = {
		Lighting = {
			Ambient = { 112, 70, 62 }, OutdoorAmbient = { 132, 82, 70 }, ColorShift_Top = { 70, 20, 0 },
			Brightness = 1.7, ClockTime = 18.1, ExposureCompensation = 0.1,
			EnvironmentDiffuseScale = 0.3, EnvironmentSpecularScale = 0.3,
		},
		Atmosphere = { Density = 0.4, Offset = 0.1, Color = { 200, 92, 62 }, Decay = { 96, 28, 20 }, Glare = 0.4, Haze = 2.6 },
		ColorCorrection = { Brightness = 0.01, Contrast = 0.14, Saturation = 0.14, TintColor = { 255, 234, 220 } },
		Bloom = { Intensity = 0.8, Size = 30, Threshold = 1.1 },
	},
}

local TIPS = {
	"A boss arrives every 25 waves",
	"Aim with the camera: your sword hits where you look",
	"Money is yours even if you die",
	"Bosses can drop gear you cannot buy",
	"Red marks on the ground mean move, now",
	"Clear wave 100 to open the next arena",
}

local ArenaView = {}

local player = Players.LocalPlayer
local started = false
local place = ""
local turn = 0 -- rośnie przy każdej zmianie miejsca; starsza praca się wtedy przerywa
local current: Folder? = nil
local stopAnimation: (() -> ())? = nil
local hiddenLobby: Instance? = nil

-- Światło -----------------------------------------------------------------

local looks: { [string]: Look } = DEFAULT_LOOKS
local baseline: { [Instance]: Props } = {}
local ownSky: Sky? = nil
local replacedSky: Sky? = nil
local tweens: { Tween } = {}

local function loadLooks()
	local module = Shared:FindFirstChild("Looks")
	if not module then
		return
	end
	local ok, data = pcall(function()
		return (require :: any)(module)
	end)
	if not ok or type(data) ~= "table" then
		warn(`ArenaView: Looks nie działa, zostają wbudowane: {tostring(data :: any)}`)
		return
	end
	looks = setmetatable({}, {
		__index = function(_, name: string)
			local own = data[name]
			return if type(own) == "table" then own else DEFAULT_LOOKS[name]
		end,
	}) :: any
end

local function effect(className: string, name: string): Instance
	local found: Instance? = Lighting:FindFirstChild(name)
	if not found or not found:IsA(className) then
		found = Lighting:FindFirstChildOfClass(className :: any)
	end
	if found then
		return found
	end
	local new = Instance.new(className :: any) :: Instance
	new.Name = name
	new.Parent = Lighting
	return new
end

local function convert(value: any, like: any): any
	if typeof(like) == "Color3" and type(value) == "table" then
		return Color3.fromRGB(value[1] or value.r or 0, value[2] or value.g or 0, value[3] or value.b or 0)
	end
	return value
end

local function setProps(target: Instance, props: Props, smooth: boolean)
	local saved = baseline[target]
	if not saved then
		saved = {}
		baseline[target] = saved
	end
	local goals: Props = {}
	-- Czego ten wygląd nie podaje, wraca do wartości sprzed pierwszej zmiany.
	for name, value in saved do
		if props[name] == nil then
			goals[name] = value
		end
	end
	for name, value in props do
		local ok, now = pcall(function()
			return (target :: any)[name]
		end)
		if ok then
			if saved[name] == nil then
				saved[name] = now
			end
			goals[name] = convert(value, now)
		end
	end
	local moving: Props = {}
	for name, value in goals do
		local canTween = smooth and name ~= "ClockTime" and (type(value) == "number" or typeof(value) == "Color3")
		if canTween then
			moving[name] = value
		else
			local ok, problem = pcall(function()
				(target :: any)[name] = value
			end)
			if not ok then
				warn(`ArenaView: {target.Name}.{name}: {problem}`)
			end
		end
	end
	if next(moving) then
		local ok, tween = pcall(function()
			return TweenService:Create(target, LOOK_TWEEN, moving)
		end)
		if ok then
			table.insert(tweens, tween)
			tween:Play()
		end
	end
end

local function applySky(props: Props?)
	if not props or not next(props) then
		if ownSky then
			ownSky:Destroy()
			ownSky = nil
		end
		if replacedSky then
			replacedSky.Parent = Lighting
			replacedSky = nil
		end
		return
	end
	local sky = ownSky
	if not sky then
		local old = Lighting:FindFirstChildOfClass("Sky")
		if old then
			replacedSky = old
			old.Parent = nil
		end
		sky = Instance.new("Sky")
		ownSky = sky
	end
	assert(sky)
	setProps(sky, props, false)
	sky.Parent = Lighting
end

local function applyLook(name: string, smooth: boolean)
	local look = looks[name] or DEFAULT_LOOKS.City
	for _, tween in tweens do
		tween:Cancel()
	end
	table.clear(tweens)
	setProps(Lighting, look.Lighting or {}, smooth)
	setProps(effect("Atmosphere", "Atmosphere"), look.Atmosphere or {}, smooth)
	setProps(effect("ColorCorrectionEffect", "Grade"), look.ColorCorrection or {}, smooth)
	setProps(effect("BloomEffect", "Bloom"), look.Bloom or {}, smooth)
	if not look.Sky and ownSky then
		baseline[ownSky] = nil
	end
	applySky(look.Sky)
end

-- Zaciemnienie ------------------------------------------------------------

local cover: Frame? = nil
local coverTitle: TextLabel? = nil
local coverTip: TextLabel? = nil
local coverLine: Frame? = nil
local coverTweens: { Tween } = {}

local function newText(parent: Instance, name: string, font: Enum.Font, height: number, y: number): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, y)
	label.Size = UDim2.fromScale(0.86, height)
	label.Font = font
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.Parent = parent
	return label
end

local function buildCover()
	local gui = Instance.new("ScreenGui")
	gui.Name = "ArenaFade"
	gui.DisplayOrder = 500
	gui.ResetOnSpawn = false
	gui.ScreenInsets = Enum.ScreenInsets.None
	local frame = Instance.new("Frame")
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundColor3 = Color3.fromRGB(10, 10, 16)
	frame.BorderSizePixel = 0
	frame.Visible = false
	frame.Parent = gui
	coverTitle = newText(frame, "Title", Enum.Font.FredokaOne, 0.1, 0.46)
	local line = Instance.new("Frame")
	line.AnchorPoint = Vector2.new(0.5, 0.5)
	line.Position = UDim2.fromScale(0.5, 0.535)
	line.Size = UDim2.new(0, 0, 0, 4)
	line.BorderSizePixel = 0
	line.Parent = frame
	coverLine = line
	coverTip = newText(frame, "Tip", Enum.Font.GothamMedium, 0.036, 0.585)
	cover = frame
	gui.Parent = player:WaitForChild("PlayerGui")
end

local COVER_COLORS = {
	Lobby = Color3.fromRGB(255, 206, 70),
	City = Color3.fromRGB(130, 220, 110),
	Frost = Color3.fromRGB(120, 210, 255),
	Inferno = Color3.fromRGB(255, 110, 60),
} :: { [string]: Color3 }

local function tweenCover(target: Instance, seconds: number, goals: Props)
	local tween = TweenService:Create(target, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goals)
	table.insert(coverTweens, tween)
	tween:Play()
end

local function stopCoverTweens()
	for _, tween in coverTweens do
		tween:Cancel()
	end
	table.clear(coverTweens)
end

-- Od razu pełne: postać jest przenoszona w tej samej chwili.
local function showCover(name: string)
	local frame, title, tip, line = cover, coverTitle, coverTip, coverLine
	if not frame or not title or not tip or not line then
		return
	end
	stopCoverTweens()
	local color = COVER_COLORS[name] or Color3.new(1, 1, 1)
	local arena = Config.Arenas[name]
	title.Text = string.upper(if arena then arena.name else "Lobby")
	title.TextColor3 = color
	title.TextTransparency = 0
	tip.Text = if arena then TIPS[math.random(#TIPS)] else "Spend your money, come back stronger"
	tip.TextTransparency = 0.25
	line.BackgroundColor3 = color
	line.BackgroundTransparency = 0
	line.Size = UDim2.new(0, 0, 0, 4)
	frame.BackgroundTransparency = 0
	frame.Visible = true
	tweenCover(line, 0.7, { Size = UDim2.new(0.3, 0, 0, 4) })
end

local function hideCover(mine: number)
	local frame, title, tip, line = cover, coverTitle, coverTip, coverLine
	if not frame or not title or not tip or not line then
		return
	end
	stopCoverTweens()
	tweenCover(frame, REVEAL_SECONDS, { BackgroundTransparency = 1 })
	tweenCover(title, REVEAL_SECONDS * 0.7, { TextTransparency = 1 })
	tweenCover(tip, REVEAL_SECONDS * 0.7, { TextTransparency = 1 })
	tweenCover(line, REVEAL_SECONDS * 0.7, { BackgroundTransparency = 1 })
	task.delay(REVEAL_SECONDS, function()
		if turn == mine then
			frame.Visible = false
		end
	end)
end

-- Kopia areny -------------------------------------------------------------

type Pacer = () -> boolean -- false: ta praca jest już nieaktualna

local function newPacer(mine: number?): Pacer
	local began = os.clock()
	return function()
		if os.clock() - began > FRAME_BUDGET then
			task.wait()
			began = os.clock()
		end
		return mine == nil or turn == mine
	end
end

local function isMoving(item: Instance): boolean
	return item:GetAttribute("Spin") ~= nil or item:GetAttribute("Bob") ~= nil
end

local function copyInto(source: Instance, target: Instance, pace: Pacer): boolean
	for _, child in source:GetChildren() do
		if not pace() then
			return false
		end
		local isGroup = child:IsA("Folder") or (child:IsA("Model") and not isMoving(child))
		if isGroup and #child:GetDescendants() > WHOLE then
			local shell = Instance.new("Folder")
			shell.Name = child.Name
			shell.Parent = target
			if not copyInto(child, shell, pace) then
				return false
			end
		else
			local copy = child:Clone()
			if copy then
				copy.Parent = target
			end
		end
	end
	return true
end

local function removeSlowly(folder: Folder)
	task.spawn(function()
		local pace = newPacer(nil)
		local function clear(container: Instance)
			for _, child in container:GetChildren() do
				if child:IsA("Folder") then
					clear(child)
				end
				child:Destroy()
				pace()
			end
		end
		clear(folder)
		folder:Destroy()
	end)
end

local function build(name: string, mine: number)
	local visuals = ReplicatedStorage:FindFirstChild("Visuals") or ReplicatedStorage:WaitForChild("Visuals", 5)
	local source = visuals and (visuals:FindFirstChild(name) or visuals:WaitForChild(name, 5))
	if turn ~= mine then
		return
	end
	if not source then
		warn(`ArenaView: brak ReplicatedStorage.Visuals.{name}`)
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "ArenaVisual"
	folder:SetAttribute("Arena", name)
	folder.Parent = workspace
	if not copyInto(source, folder, newPacer(mine)) then
		removeSlowly(folder)
		return
	end
	current = folder
	stopAnimation = LobbyPads.animate(folder)
end

local function clearCurrent()
	if stopAnimation then
		stopAnimation()
		stopAnimation = nil
	end
	if current then
		removeSlowly(current)
		current = nil
	end
end

-- Lobby widać z ulic City ponad niską zabudową, więc na czas rundy znika (tylko u nas).
local function showLobby(isShown: boolean)
	if isShown then
		if hiddenLobby then
			hiddenLobby.Parent = workspace
			hiddenLobby = nil
		end
	elseif not hiddenLobby then
		local lobby = workspace:FindFirstChild("Lobby")
		if lobby then
			hiddenLobby = lobby
			lobby.Parent = ReplicatedStorage
		end
	end
end

-- Zmiana miejsca ----------------------------------------------------------

local function hasArrived(name: string): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return false
	end
	local arena = Config.Arenas[name]
	local center: Vector3 = if arena then arena.origin else Config.LobbyCenter :: any
	local away = root.CFrame.Position - center
	return math.max(math.abs(away.X), math.abs(away.Z)) <= Config.ArenaHalfSize + 10
end

local function goTo(name: string, covered: boolean)
	if name == place then
		return
	end
	place = name
	turn += 1
	local mine = turn
	if covered then
		showCover(name)
	end
	local began = os.clock()
	clearCurrent()
	showLobby(Config.Arenas[name] == nil)
	local ok, problem = pcall(applyLook, name, not covered)
	if not ok then
		warn(`ArenaView: {problem}`)
	end
	task.spawn(function()
		if Config.Arenas[name] then
			local built, why = pcall(build, name, mine)
			if not built then
				warn(`ArenaView: {why}`)
			end
		end
		if not covered then
			return
		end
		while turn == mine do
			local waited = os.clock() - began
			if (waited >= MIN_COVER and hasArrived(name)) or waited >= MAX_COVER then
				break
			end
			task.wait()
		end
		-- Dwie klatki na ustawienie kamery w nowym miejscu.
		task.wait()
		task.wait()
		if turn == mine then
			hideCover(mine)
		end
	end)
end

local function wantedPlace(): string
	local arena = player:GetAttribute("Arena")
	return if type(arena) == "string" and Config.Arenas[arena] then arena else "Lobby"
end

function ArenaView.start()
	if started then
		return
	end
	started = true
	loadLooks()
	buildCover()
	player:GetAttributeChangedSignal("Arena"):Connect(function()
		goTo(wantedPlace(), true)
	end)
	local first = wantedPlace()
	goTo(first, first ~= "Lobby")
end

return ArenaView
