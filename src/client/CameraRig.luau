--!strict
-- Kamera zza ramienia w czasie rundy, zwykła kamera Robloxa w lobby.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local DISTANCE = 10
local SHOULDER = 1.8 -- w prawo od postaci
local SHOULDER_UP = 0.8
local PIVOT_UP = 2.2 -- nad środkiem HumanoidRootPart
local FOV = 70
local START_PITCH = -0.16
local MIN_PITCH, MAX_PITCH = -1.15, 0.8
-- Na pionowym ekranie telefonu kamera się oddala i staje bardziej za plecami.
local FULL_ASPECT = 0.9
local MAX_ZOOM_OUT = 1.45

local MOUSE_SPEED = math.rad(0.4) -- na piksel
local TOUCH_SPEED = math.rad(190) -- na przeciągnięcie przez krótszy bok ekranu
local PAD_SPEED = Vector2.new(math.rad(210), math.rad(130)) -- na sekundę
local PAD_DEAD_ZONE = 0.14
local PITCH_RATIO = 0.8

local CAMERA_RADIUS = 0.4
local GROUND_CLEARANCE = 0.8
local WHISKERS = { -0.42, -0.2, 0.2, 0.42 } -- radiany; wyczuwają narożnik, zanim zasłoni postać
local WHISKER_FADE = 0.6
local PULL_IN, PUSH_OUT = 16, 5
local PUSH_OUT_DELAY = 0.12
local THIN = 2 -- słupy i latarnie nie ruszają kamerą
local FADE_NEAR, FADE_FAR = 2.2, 4.8 -- postać znika, gdy kamera na nią wjeżdża

local TURN_RATE = 20
local FOLLOW_Y = 14 -- skok nie szarpie obrazem
local SNAP_DISTANCE = 30
local BLEND_SECONDS = 0.55
local CINEMATIC_LIMIT = Config.BossIntroSeconds + 6 -- gdyby intro nie oddało kamery

local KICK_FOV = 9
local KICK_IN, KICK_OUT = 0.08, 0.6

export type Box = { minX: number, maxX: number, minY: number, maxY: number, minZ: number, maxZ: number }

local CameraRig = {}

local player = Players.LocalPlayer
local started = false

local active = false
local yaw, pitch = 0, START_PITCH
local followed: Player? = nil
local lastRoot: BasePart? = nil
local pivot: Vector3? = nil
local distance = DISTANCE
local shoulder = 1
local pushDelay = 0

local blendFrom: CFrame? = nil
local blendFov = FOV
local blendLeft = 0

local cinematicFor = 0
local sinceLobbyCheck = math.huge

local shakeAmount, shakeLeft, shakeSeconds = 0, 0, 1
local kickAge = math.huge

local focused = true
local altHeld = false
local mouseMode = ""
local skipMouse = 0
local lookTouch: InputObject? = nil
local lastTouch = Vector2.zero
local touchDelta = Vector2.zero
local stick = Vector2.zero
local gameSettings: any = nil

local boxes: { Box } = {}
local boxesArena = ""
local boxesCount = -1
local sinceBoxes = 0

local fadedCharacter: Model? = nil

-- Kolizje -----------------------------------------------------------------
-- Liczone z pudełek, bo przeszkody są niewidzialne i mogą mieć wyłączone CanQuery.

local function boxOf(part: BasePart): Box
	local x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22 = part.CFrame:GetComponents()
	local half = part.Size / 2
	local hx = math.abs(r00) * half.X + math.abs(r01) * half.Y + math.abs(r02) * half.Z
	local hy = math.abs(r10) * half.X + math.abs(r11) * half.Y + math.abs(r12) * half.Z
	local hz = math.abs(r20) * half.X + math.abs(r21) * half.Y + math.abs(r22) * half.Z
	return { minX = x - hx, maxX = x + hx, minY = y - hy, maxY = y + hy, minZ = z - hz, maxZ = z + hz }
end

-- Jaka część odcinka (0..1) jest wolna, zanim kula kamery dotknie pudełka.
function CameraRig.sweep(list: { Box }, from: Vector3, move: Vector3, radius: number): number
	local best = 1
	local fx, fy, fz = from.X, from.Y, from.Z
	local ix = if math.abs(move.X) > 1e-6 then 1 / move.X else 1e6
	local iy = if math.abs(move.Y) > 1e-6 then 1 / move.Y else 1e6
	local iz = if math.abs(move.Z) > 1e-6 then 1 / move.Z else 1e6
	for _, box in list do
		local x1, x2 = (box.minX - radius - fx) * ix, (box.maxX + radius - fx) * ix
		local y1, y2 = (box.minY - radius - fy) * iy, (box.maxY + radius - fy) * iy
		local z1, z2 = (box.minZ - radius - fz) * iz, (box.maxZ + radius - fz) * iz
		local enter = math.max(math.min(x1, x2), math.min(y1, y2), math.min(z1, z2))
		local leave = math.min(math.max(x1, x2), math.max(y1, y2), math.max(z1, z2))
		if enter >= leave or leave <= 0 or enter >= best then
			continue
		end
		if enter >= 0 then
			best = enter
			continue
		end
		-- Start już przy ścianie: od niej wolno odejść, w nią nie.
		local west, east = fx - (box.minX - radius), box.maxX + radius - fx
		local north, south = fz - (box.minZ - radius), box.maxZ + radius - fz
		local nearest = math.min(west, east, north, south)
		local outward = if nearest == west
			then -move.X
			elseif nearest == east then move.X
			elseif nearest == north then -move.Z
			else move.Z
		if outward < -1e-4 then
			return 0
		end
	end
	return best
end

local function refreshBoxes(arena: string, dt: number)
	sinceBoxes += dt
	if arena == boxesArena and sinceBoxes < 1 then
		return
	end
	sinceBoxes = 0
	local arenas = workspace:FindFirstChild("Arenas")
	local folder = arenas and arenas:FindFirstChild(arena)
	local obstacles = folder and folder:FindFirstChild("Obstacles")
	local parts = if obstacles then obstacles:GetDescendants() else {}
	if arena == boxesArena and #parts == boxesCount then
		return
	end
	boxesArena = arena
	boxesCount = #parts
	boxes = {}
	for _, part in parts do
		if part:IsA("BasePart") then
			local box = boxOf(part)
			-- Niskie rzeczy (auta) mogą podać prawdziwą wysokość, żeby kamera patrzyła nad nimi.
			local height = part:GetAttribute("CameraHeight")
			if type(height) == "number" then
				box.maxY = math.min(box.maxY, box.minY + height)
			end
			if math.max(box.maxX - box.minX, box.maxZ - box.minZ) >= THIN then
				table.insert(boxes, box)
			end
		end
	end
end

-- Podłoga i mur areny jako płaszczyzny.
local function planes(from: Vector3, move: Vector3, origin: Vector3): number
	local free = 1
	local half = Config.ArenaHalfSize - CAMERA_RADIUS
	if move.Y < 0 then
		free = math.min(free, (origin.Y + GROUND_CLEARANCE - from.Y) / move.Y)
	end
	if math.abs(move.X) > 1e-6 then
		free = math.min(free, (origin.X + (if move.X > 0 then half else -half) - from.X) / move.X)
	end
	if math.abs(move.Z) > 1e-6 then
		free = math.min(free, (origin.Z + (if move.Z > 0 then half else -half) - from.Z) / move.Z)
	end
	return math.max(free, 0)
end

-- Postacie ----------------------------------------------------------------

local function rootOf(who: Player?): BasePart?
	local character = who and who.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function humanoidOf(who: Player): Humanoid?
	local character = who.Character
	return if character then character:FindFirstChildOfClass("Humanoid") else nil
end

local function yawOf(root: BasePart): number
	local look = root.CFrame.LookVector
	return math.atan2(-look.X, -look.Z)
end

local function isAliveIn(other: Player, arena: string): boolean
	return other:GetAttribute("Phase") == "Playing" and other:GetAttribute("Arena") == arena and rootOf(other) ~= nil
end

local function chooseFollowed(phase: string, arena: string)
	if phase ~= "Dead" then
		-- W wynikach zostajemy przy tym, kogo było widać.
		if phase == "Playing" or not rootOf(followed) then
			followed = player
		end
		return
	end
	local current = followed
	if current and current ~= player and current.Parent and isAliveIn(current, arena) then
		return
	end
	followed = player
	local nearest = math.huge
	local seen = pivot
	for _, other in Players:GetPlayers() do
		if other ~= player and isAliveIn(other, arena) then
			local root = rootOf(other) :: BasePart
			local away = if seen then (root.CFrame.Position - seen).Magnitude else 0
			if away < nearest then
				nearest = away
				followed = other
			end
		end
	end
end

local function setFade(character: Model?, amount: number)
	if fadedCharacter and (fadedCharacter ~= character or amount <= 0) then
		for _, item in fadedCharacter:GetDescendants() do
			if item:IsA("BasePart") or item:IsA("Decal") then
				item.LocalTransparencyModifier = 0
			end
		end
		fadedCharacter = nil
	end
	if character and amount > 0 then
		fadedCharacter = character
		for _, item in character:GetDescendants() do
			if item:IsA("BasePart") or item:IsA("Decal") then
				item.LocalTransparencyModifier = amount
			end
		end
	end
end

-- Wejście -----------------------------------------------------------------

local function setMouse(mode: string)
	if mode ~= mouseMode then
		mouseMode = mode
		-- Po zablokowaniu kursor przeskakuje na środek; tego ruchu nie liczymy.
		skipMouse = 2
	end
	local behavior = if mode == "locked"
		then Enum.MouseBehavior.LockCenter
		elseif mode == "drag" then Enum.MouseBehavior.LockCurrentPosition
		else Enum.MouseBehavior.Default
	if UserInputService.MouseBehavior ~= behavior then
		UserInputService.MouseBehavior = behavior
	end
	local icon = mode ~= "locked"
	if UserInputService.MouseIconEnabled ~= icon then
		UserInputService.MouseIconEnabled = icon
	end
end

local function dropTouch()
	lookTouch = nil
	touchDelta = Vector2.zero
end

local function isOnThumbstick(position: Vector2): boolean
	local gui = player:FindFirstChildOfClass("PlayerGui")
	local touchGui = gui and gui:FindFirstChild("TouchGui")
	local frame = touchGui and touchGui:FindFirstChild("TouchControlFrame")
	if not frame or (touchGui :: ScreenGui).Enabled == false then
		return false
	end
	for _, name in { "DynamicThumbstickFrame", "ThumbstickFrame" } do
		local area = frame:FindFirstChild(name)
		if area and area:IsA("GuiObject") and area.Visible then
			local low, size = area.AbsolutePosition, area.AbsoluteSize
			if
				position.X >= low.X
				and position.Y >= low.Y
				and position.X <= low.X + size.X
				and position.Y <= low.Y + size.Y
			then
				return true
			end
		end
	end
	return false
end

local function curve(value: number): number
	local size = math.abs(value)
	if size <= PAD_DEAD_ZONE then
		return 0
	end
	local t = math.min((size - PAD_DEAD_ZONE) / (1 - PAD_DEAD_ZONE), 1)
	-- Mały ruch celuje dokładnie, pełny szybko obraca.
	return math.sign(value) * (0.35 * t + 0.65 * t * t * t)
end

local function connectInput()
	pcall(function()
		gameSettings = (UserSettings() :: any):GetService("UserGameSettings")
	end)
	UserInputService.WindowFocusReleased:Connect(function()
		focused = false
		altHeld = false
		stick = Vector2.zero
		dropTouch()
	end)
	UserInputService.WindowFocused:Connect(function()
		focused = true
		altHeld = false
		skipMouse = 2
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		local kind = input.UserInputType
		if kind == Enum.UserInputType.Touch then
			local position = Vector2.new(input.Position.X, input.Position.Y)
			if active and not processed and not lookTouch and not isOnThumbstick(position) then
				lookTouch = input
				lastTouch = position
			end
		elseif kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.MouseButton2 then
			focused = true
		elseif input.KeyCode == Enum.KeyCode.LeftAlt then
			altHeld = true
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if input == lookTouch then
			local position = Vector2.new(input.Position.X, input.Position.Y)
			touchDelta += position - lastTouch
			lastTouch = position
		elseif input.KeyCode == Enum.KeyCode.Thumbstick2 then
			stick = Vector2.new(input.Position.X, input.Position.Y)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input == lookTouch then
			lookTouch = nil
		elseif input.KeyCode == Enum.KeyCode.LeftAlt then
			altHeld = false
		elseif input.KeyCode == Enum.KeyCode.Thumbstick2 then
			stick = Vector2.zero
		end
	end)
	UserInputService.GamepadDisconnected:Connect(function()
		stick = Vector2.zero
	end)
end

local function look(dt: number, phase: string, viewport: Vector2)
	local held = player:GetAttribute("UiOpen") == true or GuiService.MenuIsOpen
	if held or not focused then
		setMouse("free")
		dropTouch()
		return
	end
	if not UserInputService.MouseEnabled then
		setMouse("free")
	elseif phase == "Playing" then
		setMouse(if altHeld then "free" else "locked")
	else
		-- Po śmierci i w wynikach kursor jest wolny, prawy przycisk obraca widok.
		local dragging = UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2)
		setMouse(if dragging then "drag" else "free")
	end

	local turn = Vector2.zero
	if mouseMode ~= "free" then
		local delta = UserInputService:GetMouseDelta()
		if skipMouse > 0 then
			skipMouse -= 1
		else
			turn += delta * MOUSE_SPEED
		end
	end
	local short = math.max(math.min(viewport.X, viewport.Y), 1)
	turn += touchDelta * (TOUCH_SPEED / short)
	touchDelta = Vector2.zero

	local invert = 1
	local padSpeed = 1
	if gameSettings then
		pcall(function()
			invert = gameSettings:GetCameraYInvertValue()
			padSpeed = math.clamp(gameSettings.GamepadCameraSensitivity, 0.5, 3)
		end)
	end
	local pad = Vector2.new(curve(stick.X), -curve(stick.Y)) * padSpeed * dt
	yaw = (yaw - turn.X - pad.X * PAD_SPEED.X) % (2 * math.pi)
	pitch = math.clamp(
		pitch - (turn.Y * PITCH_RATIO + pad.Y * PAD_SPEED.Y) * invert,
		MIN_PITCH,
		MAX_PITCH
	)
end

-- Efekty ------------------------------------------------------------------

local function shakeAllowed(): boolean
	if GuiService.ReducedMotionEnabled then
		return false
	end
	local module = script.Parent and script.Parent:FindFirstChild("Data")
	if not module then
		return true
	end
	local ok, profile = pcall(function()
		return (require :: any)(module).profile()
	end)
	local settings = if ok and type(profile) == "table" then profile.settings else nil
	return not (type(settings) == "table" and (settings.shake == false or settings.shake == 0))
end

local function shakeNow(): number
	return if shakeLeft > 0 then shakeAmount * (shakeLeft / shakeSeconds) ^ 2 else 0
end

-- amount: 0.2 lekko, 0.5 mocno, 1 uderzenie bossa. Słabszy wstrząs nie przerywa mocniejszego.
function CameraRig.shake(amount: number, seconds: number)
	if not active or amount <= 0 or seconds <= 0 or amount < shakeNow() or not shakeAllowed() then
		return
	end
	shakeAmount = math.min(amount, 1.5)
	shakeSeconds = seconds
	shakeLeft = seconds
end

local function shakeOffset(dt: number): CFrame?
	local size = shakeNow()
	shakeLeft = math.max(0, shakeLeft - dt)
	if size <= 0.001 then
		return nil
	end
	local t = os.clock() * 17
	return CFrame.new(math.noise(t, 1) * size * 1.1, math.noise(t, 2) * size * 1.1, 0)
		-- Bez odchylenia w poziomie, bo zmieniałoby kierunek chodzenia.
		* CFrame.Angles(math.noise(t, 3) * size * 0.07, 0, math.noise(t, 4) * size * 0.09)
end

local function kick(dt: number): number
	if kickAge > KICK_IN + KICK_OUT then
		return 0
	end
	kickAge += dt
	if kickAge < KICK_IN then
		return KICK_FOV * kickAge / KICK_IN
	end
	return KICK_FOV * math.max(0, 1 - (kickAge - KICK_IN) / KICK_OUT) ^ 2
end

-- Jak bardzo (0..1) wróg w tym miejscu świata zasłania gracza. EnemyRenderer może go wtedy przygasić.
function CameraRig.cover(x: number, z: number, radius: number, height: number): number
	local camera = workspace.CurrentCamera
	local at = pivot
	if not active or not camera or not at or player:GetAttribute("Cinematic") == true then
		return 0
	end
	local eye = camera.CFrame.Position
	local dx, dz = at.X - eye.X, at.Z - eye.Z
	local length = math.sqrt(dx * dx + dz * dz)
	if length < 0.5 then
		return 0
	end
	local along = ((x - eye.X) * dx + (z - eye.Z) * dz) / length
	if along < -radius or along > length - 0.5 then
		return 0
	end
	local t = math.clamp(along / length, 0, 1)
	if height < eye.Y + (at.Y - eye.Y) * t - 1.5 then
		return 0
	end
	local side = math.abs((x - eye.X) * dz - (z - eye.Z) * dx) / length
	return math.clamp(radius + 1.2 - side, 0, 1)
end

-- Kamera ------------------------------------------------------------------

local function startBlend(camera: Camera, seconds: number)
	blendFrom = camera.CFrame
	blendFov = camera.FieldOfView
	blendLeft = seconds
end

-- Zwykła kamera Robloxa przejmuje ten kierunek patrzenia: lekko z góry, zza pleców.
local function lookFromBehind(camera: Camera, root: BasePart)
	local position = root.CFrame.Position + Vector3.new(0, 1.5, 0)
	camera.CFrame = CFrame.lookAt(position + CFrame.Angles(0, yawOf(root), 0) * Vector3.new(0, 5, 14), position)
end

local lobbyRoot: BasePart? = nil

local function useLobbyCamera(camera: Camera)
	local root = rootOf(player)
	if root and root ~= lobbyRoot then
		lobbyRoot = root
		lookFromBehind(camera, root)
	end
	if camera.CameraType ~= Enum.CameraType.Custom then
		camera.CameraType = Enum.CameraType.Custom
	end
	local humanoid = humanoidOf(player)
	if humanoid then
		if camera.CameraSubject ~= humanoid then
			camera.CameraSubject = humanoid
		end
		if not humanoid.AutoRotate then
			humanoid.AutoRotate = true
		end
	end
end

local function leaveRun(camera: Camera)
	active = false
	pivot = nil
	followed = nil
	lastRoot = nil
	blendFrom = nil
	shakeLeft = 0
	kickAge = math.huge
	dropTouch()
	setMouse("free")
	setFade(nil, 0)
	camera.FieldOfView = FOV
	lobbyRoot = nil
	useLobbyCamera(camera)
end

local function follow(camera: Camera, dt: number): boolean
	local root = rootOf(followed)
	if not root then
		lastRoot = nil
		return false -- postać dopiero się pojawi
	end
	local position = root.CFrame.Position
	local goal = Vector3.new(position.X, position.Y + PIVOT_UP, position.Z)
	local old = pivot
	if root ~= lastRoot or not old or (goal - old).Magnitude > SNAP_DISTANCE then
		local far = not old or (goal - old).Magnitude > SNAP_DISTANCE
		if far then
			-- Nowe miejsce: patrzymy tam, gdzie stoi zwrócona postać.
			yaw = yawOf(root)
			pitch = START_PITCH
			distance = DISTANCE
			shoulder = 1
			pushDelay = 0
			blendFrom = nil
		else
			startBlend(camera, BLEND_SECONDS)
		end
		lastRoot = root
		pivot = goal
		return true
	end
	-- W poziomie bez wygładzania: każde opóźnienie widać jako drganie postaci.
	local y = old.Y + (goal.Y - old.Y) * (1 - math.exp(-FOLLOW_Y * dt))
	pivot = Vector3.new(goal.X, math.clamp(y, goal.Y - 2.5, goal.Y + 2.5), goal.Z)
	return true
end

local function place(dt: number, arena: string, viewport: Vector2): CFrame
	local at = pivot :: Vector3
	local origin = Config.Arenas[arena].origin :: Vector3
	local aspect = viewport.X / math.max(viewport.Y, 1)
	local zoom = math.clamp(FULL_ASPECT / math.max(aspect, 0.01), 1, MAX_ZOOM_OUT)
	local full = DISTANCE * zoom
	local rotation = CFrame.fromOrientation(pitch, yaw, 0)

	local side = rotation * Vector3.new(SHOULDER / zoom, SHOULDER_UP, 0)
	local sideFree = CameraRig.sweep(boxes, at, side, CAMERA_RADIUS) * 0.97
	shoulder = math.min(shoulder + (sideFree - shoulder) * (1 - math.exp(-PUSH_OUT * dt)), sideFree)
	local start = at + side * shoulder

	local back = rotation * Vector3.new(0, 0, full)
	local hard = CameraRig.sweep(boxes, start, back, CAMERA_RADIUS) * full
	local want = hard
	for _, angle in WHISKERS do
		local whisker = CFrame.fromOrientation(pitch, yaw + angle, 0) * Vector3.new(0, 0, full)
		local free = CameraRig.sweep(boxes, start, whisker, CAMERA_RADIUS) * full
		want = math.min(want, free + (full - free) * math.abs(angle) / WHISKER_FADE)
	end
	if want < distance then
		distance += (want - distance) * (1 - math.exp(-PULL_IN * dt))
		pushDelay = PUSH_OUT_DELAY
	elseif pushDelay > 0 then
		pushDelay -= dt
	else
		distance += (want - distance) * (1 - math.exp(-PUSH_OUT * dt))
	end
	distance = math.min(distance, hard)
	-- Podłoga i mur zmieniają się płynnie razem z kątem, więc działają od razu.
	local shown = math.min(distance, planes(start, back, origin) * full)
	return CFrame.new(start) * rotation * CFrame.new(0, 0, shown)
end

local function update(dt: number)
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local phase = player:GetAttribute("Phase")
	local arena = player:GetAttribute("Arena")

	if player:GetAttribute("Cinematic") == true and cinematicFor < CINEMATIC_LIMIT then
		cinematicFor += dt
		if active then
			setMouse("free")
			dropTouch()
			setFade(nil, 0)
			shakeLeft = 0
			startBlend(camera, BLEND_SECONDS)
		end
		return
	elseif player:GetAttribute("Cinematic") ~= true then
		cinematicFor = 0
	end

	local running = type(arena) == "string"
		and Config.Arenas[arena] ~= nil
		and (phase == "Playing" or phase == "Dead" or phase == "Results")
	if not running then
		sinceLobbyCheck += dt
		if active then
			leaveRun(camera)
		elseif sinceLobbyCheck >= 0.2 then
			sinceLobbyCheck = 0
			useLobbyCamera(camera)
		end
		return
	end
	local arenaId = arena :: string
	local phaseName = phase :: string

	active = true
	-- PlayerModule przy Scriptable wyłącza swoją kamerę; nowa postać przywraca Custom.
	if camera.CameraType ~= Enum.CameraType.Scriptable then
		camera.CameraType = Enum.CameraType.Scriptable
	end
	refreshBoxes(arenaId, dt)
	chooseFollowed(phaseName, arenaId)
	local viewport = camera.ViewportSize
	if follow(camera, dt) then
		look(dt, phaseName, viewport)
	else
		setMouse("free")
	end
	if not pivot then
		return
	end
	if phaseName == "Results" and mouseMode ~= "drag" then
		yaw += dt * 0.12
	end

	local cframe = place(dt, arenaId, viewport)
	local fov = FOV + kick(dt)
	local from = blendFrom
	if from then
		blendLeft -= dt
		if blendLeft <= 0 then
			blendFrom = nil
		else
			local t = 1 - blendLeft / BLEND_SECONDS
			t = t * t * (3 - 2 * t)
			cframe = from:Lerp(cframe, t)
			fov = blendFov + (fov - blendFov) * t
		end
	end

	local target = followed
	local character = if target then target.Character else nil
	local near = (cframe.Position - pivot).Magnitude
	setFade(character, math.clamp((FADE_FAR - near) / (FADE_FAR - FADE_NEAR), 0, 1))

	local offset = shakeOffset(dt)
	if offset then
		cframe *= offset
	end
	camera.CFrame = cframe
	camera.Focus = CFrame.new(pivot)
	if camera.FieldOfView ~= fov then
		camera.FieldOfView = fov
	end
end

-- Tuż przed fizyką, nie w klatce obrazu: wtedy obrót nie szarpie postacią.
local function face(dt: number)
	if not active or player:GetAttribute("Phase") ~= "Playing" then
		return
	end
	local humanoid = humanoidOf(player)
	local root = rootOf(player)
	if not humanoid or not root or humanoid.Health <= 0 then
		return
	end
	if humanoid.AutoRotate then
		humanoid.AutoRotate = false
	end
	if followed ~= player or root ~= lastRoot or root.Anchored or humanoid.Sit or humanoid.PlatformStand then
		return
	end
	local current = yawOf(root)
	local difference = (yaw - current + math.pi) % (2 * math.pi) - math.pi
	if math.abs(difference) < 0.002 then
		return
	end
	local turned = current + difference * (1 - math.exp(-TURN_RATE * dt))
	root.CFrame = CFrame.new(root.CFrame.Position) * CFrame.Angles(0, turned, 0)
end

function CameraRig.start()
	if started then
		return
	end
	started = true
	-- Widok z oczu w lobby zostawiłby przezroczystą postać i zablokowaną mysz.
	player.CameraMinZoomDistance = 6
	player.CameraMaxZoomDistance = 45
	connectInput()

	local lastHp = player:GetAttribute("Hp")
	player:GetAttributeChangedSignal("Hp"):Connect(function()
		local hp = player:GetAttribute("Hp")
		if type(hp) == "number" and type(lastHp) == "number" and hp < lastHp then
			local full = player:GetAttribute("MaxHp")
			local part = (lastHp - hp) / math.max(if type(full) == "number" then full else 100, 1)
			CameraRig.shake(math.clamp(0.12 + part, 0.16, 0.45), 0.28)
		end
		lastHp = hp
	end)
	local lastLevel = player:GetAttribute("Level")
	player:GetAttributeChangedSignal("Level"):Connect(function()
		local level = player:GetAttribute("Level")
		if active and type(level) == "number" and type(lastLevel) == "number" and level > lastLevel then
			if not GuiService.ReducedMotionEnabled then
				kickAge = 0
			end
		end
		lastLevel = level
	end)

	RunService.PreSimulation:Connect(face)
	-- Zaraz po kamerze z PlayerModule, żeby nasze ustawienie było ostatnie.
	RunService:BindToRenderStep("SwarmCameraRig", Enum.RenderPriority.Camera.Value + 1, update)
end

return CameraRig
