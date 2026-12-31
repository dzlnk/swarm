--!strict
-- Kamera z góry w czasie rundy, zwykła kamera Robloxa w lobby.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local OFFSET = Vector3.new(0, 50, 30)
local FOCUS_Y = 3 -- stała wysokość, żeby skok nie bujał kamerą
local FOLLOW_RATE = 10
local SNAP_DISTANCE = 80
-- Poniżej tych proporcji ekranu (szer./wys.) kamera się oddala.
local FULL_ASPECT = 0.85
local MAX_ZOOM_OUT = 1.8

local CHECK_SECONDS = 0.1
local FADE_AMOUNT = 0.75
local FADE_RATE = 5 -- pełne przejście trwa 1/5 s
local MAX_BUILDING_SIZE = 70
-- Pudełko między postacią a kamerą: od wysokości 4 (nad ulicą) do 32 (nad dachami).
local BLOCK_BOTTOM = 4
local BLOCK_TOP = 32

local SHAKE_SECONDS = 0.25
local SHAKE_STUDS = 0.6

type Fadeable = BasePart | Decal
type Fade = {
	items: { [Fadeable]: number }, -- wartość LocalTransparencyModifier sprzed zmiany
	amount: number,
	wanted: boolean,
}

local CameraRig = {}

local player = Players.LocalPlayer
local fades: { [Instance]: Fade } = {}
local fadeKeys: { [BasePart]: Instance } = {}
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Include

local state: Instance? = nil
local active = false
local focus: Vector3? = nil
local followed: Player? = nil
local sinceCheck = 0
local shake = 0

local function rootOf(who: Player?): BasePart?
	local character = who and who.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function chooseFollowed(phase: string)
	if phase ~= "Playing" then
		-- Po rundzie nikt nie ma Alive, więc zostajemy przy ostatniej osobie.
		if not rootOf(followed) then
			followed = player
		end
		return
	end
	if player:GetAttribute("Alive") == true then
		followed = player
		return
	end
	local current = followed
	if current and current ~= player and current:GetAttribute("Alive") == true and rootOf(current) then
		return
	end
	followed = player
	local nearest = math.huge
	for _, other in Players:GetPlayers() do
		local root = rootOf(other)
		if other ~= player and root and other:GetAttribute("Alive") == true then
			local distance = if focus then (root.Position - focus).Magnitude else 0
			if distance < nearest then
				nearest = distance
				followed = other
			end
		end
	end
end

-- Cały budynek znika razem: szukamy najwyższego Modelu w Map, który nie jest
-- za duży. Dzięki temu jedna część nigdy nie należy do dwóch grup.
local function fadeKeyOf(part: BasePart, map: Instance): Instance
	local known = fadeKeys[part]
	if known then
		return known
	end
	local key: Instance = part
	local ancestor = part.Parent
	while ancestor and ancestor ~= map do
		if ancestor:IsA("Model") then
			local size = ancestor:GetExtentsSize()
			if math.max(size.X, size.Z) <= MAX_BUILDING_SIZE then
				key = ancestor
			end
		end
		ancestor = ancestor.Parent
	end
	fadeKeys[part] = key
	return key
end

local function newFade(key: Instance): Fade
	local items: { [Fadeable]: number } = {}
	local function add(instance: Instance)
		if instance:IsA("BasePart") then
			if instance.Transparency < 1 then
				items[instance] = instance.LocalTransparencyModifier
			end
		elseif instance:IsA("Decal") then
			items[instance] = instance.LocalTransparencyModifier
		end
	end
	add(key)
	for _, instance in if key:IsA("Model") then key:GetDescendants() else key:GetChildren() do
		-- Część w części (bez Modelu) ma własną grupę.
		if key:IsA("Model") or instance:IsA("Decal") then
			add(instance)
		end
	end
	return { items = items, amount = 0, wanted = true }
end

local function findBlockers(position: Vector3?)
	for _, fade in fades do
		fade.wanted = false
	end
	local map = workspace:FindFirstChild("Map")
	if not map or not position then
		return
	end
	overlap.FilterDescendantsInstances = { map }
	local direction = OFFSET.Unit
	local bottom = Vector3.new(position.X, BLOCK_BOTTOM, position.Z)
	local length = (BLOCK_TOP - BLOCK_BOTTOM) / direction.Y
	local box = CFrame.lookAlong(bottom + direction * (length / 2), direction)
	for _, part in workspace:GetPartBoundsInBox(box, Vector3.new(7, 3, length), overlap) do
		if part.Transparency < 1 then
			local key = fadeKeyOf(part, map)
			local fade = fades[key]
			if fade then
				fade.wanted = true
			else
				fades[key] = newFade(key)
			end
		end
	end
end

local function applyFade(fade: Fade)
	for item, original in fade.items do
		-- Przy amount = 0 wraca dokładnie zapisana wartość.
		item.LocalTransparencyModifier = if fade.amount == 0
			then original
			else math.max(original, fade.amount * FADE_AMOUNT)
	end
end

local function stepFades(dt: number)
	for key, fade in fades do
		local goal = if fade.wanted then 1 else 0
		if fade.amount ~= goal then
			local change = math.clamp(goal - fade.amount, -dt * FADE_RATE, dt * FADE_RATE)
			fade.amount = math.clamp(fade.amount + change, 0, 1)
			applyFade(fade)
		end
		if fade.amount == 0 and not fade.wanted then
			fades[key] = nil
		end
	end
end

local function clearFades()
	for _, fade in fades do
		fade.amount = 0
		applyFade(fade)
	end
	table.clear(fades)
	table.clear(fadeKeys)
end

local function takeCamera(camera: Camera)
	-- PlayerModule reaguje na CameraType: przy Scriptable wyłącza swoją kamerę.
	camera.CameraType = Enum.CameraType.Scriptable
	-- Wyłączona kamera mogła zostawić zablokowaną mysz i przezroczystą postać.
	UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	local character = player.Character
	if character then
		for _, instance in character:GetDescendants() do
			if instance:IsA("BasePart") or instance:IsA("Decal") then
				instance.LocalTransparencyModifier = 0
			end
		end
	end
end

local function useLobbyCamera(camera: Camera)
	if camera.CameraType ~= Enum.CameraType.Custom then
		camera.CameraType = Enum.CameraType.Custom
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid and camera.CameraSubject ~= humanoid then
		camera.CameraSubject = humanoid
	end
end

local function leaveRound(camera: Camera)
	active = false
	focus = nil
	followed = nil
	shake = 0
	clearFades()
	-- Zwykła kamera przejmuje kierunek patrzenia, więc nie zostawiamy widoku z góry.
	local root = rootOf(player)
	if root then
		camera.CFrame = CFrame.lookAt(root.Position + Vector3.new(0, 6, 14), root.Position)
	end
	useLobbyCamera(camera)
end

local function update(dt: number)
	local camera = workspace.CurrentCamera
	if not camera or not state then
		return
	end
	sinceCheck += dt
	local check = sinceCheck >= CHECK_SECONDS
	if check then
		sinceCheck = 0
	end

	local phase = state:GetAttribute("Phase")
	if phase ~= "Playing" and phase ~= "Won" and phase ~= "Lost" then
		if active then
			leaveRound(camera)
		elseif check then
			useLobbyCamera(camera)
		end
		return
	end

	active = true
	if camera.CameraType ~= Enum.CameraType.Scriptable then
		takeCamera(camera)
	end

	chooseFollowed(phase)
	local root = rootOf(followed)
	local target = if root then Vector3.new(root.Position.X, FOCUS_Y, root.Position.Z) else nil
	local position = focus
	if target then
		if position and (target - position).Magnitude < SNAP_DISTANCE then
			position = position:Lerp(target, 1 - math.exp(-FOLLOW_RATE * dt))
		else
			position = target
		end
		focus = position
	end

	if check then
		findBlockers(target)
	end
	stepFades(dt)

	if not position then
		return
	end
	local viewport = camera.ViewportSize
	local aspect = viewport.X / math.max(viewport.Y, 1)
	local zoom = math.clamp(FULL_ASPECT / math.max(aspect, 0.01), 1, MAX_ZOOM_OUT)
	local cframe = CFrame.lookAt(position + OFFSET * zoom, position)
	if shake > 0 then
		-- Tylko przesunięcie: obrót zmieniałby kierunek chodzenia.
		local size = SHAKE_STUDS * zoom * shake * shake
		local now = os.clock()
		cframe *= CFrame.new(math.sin(now * 71) * size, math.sin(now * 89) * size, 0)
		shake = math.max(0, shake - dt / SHAKE_SECONDS)
	end
	camera.CFrame = cframe
	camera.Focus = CFrame.new(position)
end

function CameraRig.start()
	if state then
		return
	end
	state = ReplicatedStorage:WaitForChild("State")
	-- Widok z oczu w lobby zostawiłby postać obracaną przez kamerę także w rundzie.
	player.CameraMinZoomDistance = 6

	local lastHp = player:GetAttribute("Hp")
	player:GetAttributeChangedSignal("Hp"):Connect(function()
		local hp = player:GetAttribute("Hp")
		if active and type(hp) == "number" and type(lastHp) == "number" and hp < lastHp then
			if not GuiService.ReducedMotionEnabled then
				shake = math.max(shake, math.clamp((lastHp - hp) / 20, 0.4, 1))
			end
		end
		lastHp = hp
	end)

	-- Zaraz po kamerze z PlayerModule, żeby nasze ustawienie było ostatnie.
	RunService:BindToRenderStep("SwarmCameraRig", Enum.RenderPriority.Camera.Value + 1, update)
end

return CameraRig
