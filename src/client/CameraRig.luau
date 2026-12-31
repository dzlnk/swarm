--!strict
-- Kamera z góry w czasie rundy, zwykła kamera Robloxa w lobby.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local OFFSET = Vector3.new(0, 37, 22)
local FOCUS_Y = 3 -- stała wysokość, żeby skok nie bujał kamerą
local FOLLOW_RATE = 10
local SNAP_DISTANCE = 80
-- Poniżej tych proporcji ekranu (szer./wys.) kamera się oddala.
local FULL_ASPECT = 0.85
local MAX_ZOOM_OUT = 1.8

local CHECK_SECONDS = 0.1
local FADE_AMOUNT = 0.8
local FADE_RATE = 5 -- pełne przejście trwa 1/5 s
local LOW_TOP = 5 -- niższe rzeczy (auta, skrzynki, jezdnia) nie zasłaniają postaci
local COVER_TOP = 7 -- dopiero taka wysokość zasłania całą postać
local GROUP_MARGIN = 4.5 -- markizy i szyldy wystają poza przeszkodę
local JOIN_GAP = 1
local MAX_GROUP_SIZE = 46
local WALL_PIECE = 20
-- Budynek znika też wtedy, gdy zasłania tylko najbliższe otoczenie gracza.
local SIDE_MARGIN = 3
local BEHIND_MARGIN = 4
local KEEP_MARGIN = 1.5 -- zapas przeciw migotaniu na granicy

local SHAKE_SECONDS = 0.25
local SHAKE_STUDS = 0.6

type Box = { minX: number, maxX: number, minY: number, maxY: number, minZ: number, maxZ: number }
export type Group = {
	parts: { BasePart },
	guis: { SurfaceGui }, -- napisy nie reagują na przezroczystość części
	covers: { Box },
	area: Box, -- wspólny obrys covers
	amount: number,
	wanted: boolean,
}

local CameraRig = {}

local player = Players.LocalPlayer
local groups: { Group } = {}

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

local function boxOf(part: BasePart): Box
	local x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22 = part.CFrame:GetComponents()
	local half = part.Size / 2
	local hx = math.abs(r00) * half.X + math.abs(r01) * half.Y + math.abs(r02) * half.Z
	local hy = math.abs(r10) * half.X + math.abs(r11) * half.Y + math.abs(r12) * half.Z
	local hz = math.abs(r20) * half.X + math.abs(r21) * half.Y + math.abs(r22) * half.Z
	return { minX = x - hx, maxX = x + hx, minY = y - hy, maxY = y + hy, minZ = z - hz, maxZ = z + hz }
end

local function union(a: Box, b: Box): Box
	return {
		minX = math.min(a.minX, b.minX),
		maxX = math.max(a.maxX, b.maxX),
		minY = math.min(a.minY, b.minY),
		maxY = math.max(a.maxY, b.maxY),
		minZ = math.min(a.minZ, b.minZ),
		maxZ = math.max(a.maxZ, b.maxZ),
	}
end

-- Obrysy budynków z przeszkód: stykające się pudełka to jeden budynek,
-- a długi mur wokół miasta dzielimy na odcinki.
local function footprintsOf(obstacles: Instance?): { { Box } }
	local result: { { Box } } = {}
	local areas: { Box } = {}
	for _, part in if obstacles then obstacles:GetDescendants() else {} do
		if not part:IsA("BasePart") then
			continue
		end
		local box = boxOf(part)
		local sizeX, sizeZ = box.maxX - box.minX, box.maxZ - box.minZ
		if math.max(sizeX, sizeZ) > MAX_GROUP_SIZE then
			local nx, nz = math.ceil(sizeX / WALL_PIECE), math.ceil(sizeZ / WALL_PIECE)
			for i = 0, nx - 1 do
				for j = 0, nz - 1 do
					local piece = table.clone(box)
					piece.minX = box.minX + sizeX * i / nx
					piece.maxX = box.minX + sizeX * (i + 1) / nx
					piece.minZ = box.minZ + sizeZ * j / nz
					piece.maxZ = box.minZ + sizeZ * (j + 1) / nz
					table.insert(result, { piece })
					-- Odcinki muru nie łączą się z niczym.
					table.insert(areas, { minX = 0, maxX = math.huge, minY = 0, maxY = 0, minZ = 0, maxZ = 0 })
				end
			end
			continue
		end
		local boxes, area = { box }, box
		local i = 1
		while i <= #result do
			local joined = union(area, areas[i])
			local touches = false
			if math.max(joined.maxX - joined.minX, joined.maxZ - joined.minZ) <= MAX_GROUP_SIZE then
				for _, a in boxes do
					for _, b in result[i] do
						if
							a.minX - b.maxX <= JOIN_GAP
							and b.minX - a.maxX <= JOIN_GAP
							and a.minZ - b.maxZ <= JOIN_GAP
							and b.minZ - a.maxZ <= JOIN_GAP
						then
							touches = true
						end
					end
				end
			end
			if touches then
				table.move(result[i], 1, #result[i], #boxes + 1, boxes)
				area = joined
				table.remove(result, i)
				table.remove(areas, i)
				i = 1 -- większy budynek może teraz stykać się z wcześniejszymi
			else
				i += 1
			end
		end
		table.insert(result, boxes)
		table.insert(areas, area)
	end
	return result
end

-- Liczone raz: miasto się nie zmienia. `pause` rozkłada pracę na klatki.
function CameraRig.buildGroups(map: Instance, pause: (() -> ())?): { Group }
	local obstacles = map:FindFirstChild("Obstacles")
	local footprints = footprintsOf(obstacles)
	local byFootprint: { [number]: Group } = {}
	local result: { Group } = {}
	local checked = 0
	for _, part in map:GetDescendants() do
		if not part:IsA("BasePart") or part.Transparency >= 1 then
			continue
		end
		if obstacles and part:IsDescendantOf(obstacles) then
			continue
		end
		checked += 1
		if pause and checked % 150 == 0 then
			pause()
		end
		local box = boxOf(part)
		local isLow = box.maxY < LOW_TOP
		-- Okna parteru są niskie, ale wiszą na ścianie i muszą zniknąć razem z nią.
		if isLow and box.minY < 1.2 then
			continue
		end
		local x, z = (box.minX + box.maxX) / 2, (box.minZ + box.maxZ) / 2
		local best, index = if isLow then 1 else GROUP_MARGIN, nil
		for i, boxes in footprints do
			for _, foot in boxes do
				local dx = math.max(foot.minX - x, x - foot.maxX, 0)
				local dz = math.max(foot.minZ - z, z - foot.maxZ, 0)
				local distance = math.max(dx, dz)
				if distance < best or (distance == best and not index) then
					best, index = distance, i
				end
			end
		end
		-- Słupy, kable i belki są za cienkie, żeby coś zasłonić.
		local sizes = { box.maxX - box.minX, box.maxY - box.minY, box.maxZ - box.minZ }
		table.sort(sizes)
		local isCover = box.maxY >= COVER_TOP and sizes[2] >= 1.5
		if not index and (not isCover or sizes[2] < 4) then
			continue
		end
		local group = if index then byFootprint[index] else nil
		if not group then
			local new: Group = { parts = {}, guis = {}, covers = {}, area = box, amount = 0, wanted = false }
			group = new
			table.insert(result, new)
			if index then
				byFootprint[index] = new
			end
		end
		assert(group)
		table.insert(group.parts, part)
		for _, child in part:GetChildren() do
			if child:IsA("SurfaceGui") then
				table.insert(group.guis, child)
			end
		end
		if isCover then
			group.area = if #group.covers == 0 then box else union(group.area, box)
			table.insert(group.covers, box)
		end
	end
	for i = #result, 1, -1 do
		if #result[i].covers == 0 then
			table.remove(result, i)
		end
	end
	return result
end

-- Kamera patrzy zawsze pod tym samym kątem, więc promień od postaci do kamery
-- na wysokości y jest o (y - FOCUS_Y) * SLOPE dalej na południe (+Z).
local SLOPE = OFFSET.Z / OFFSET.Y
local function hides(box: Box, x: number, z: number, extra: number): boolean
	local side, behind = SIDE_MARGIN + extra, BEHIND_MARGIN + extra
	return x > box.minX - side
		and x < box.maxX + side
		and z + (math.max(box.minY, FOCUS_Y) - FOCUS_Y) * SLOPE < box.maxZ
		and z + (box.maxY - FOCUS_Y) * SLOPE > box.minZ - behind
end

function CameraRig.isHiding(group: Group, x: number, z: number): boolean
	local extra = if group.wanted then KEEP_MARGIN else 0
	if hides(group.area, x, z, extra) then
		for _, box in group.covers do
			if hides(box, x, z, extra) then
				return true
			end
		end
	end
	return false
end

local function findBlockers(position: Vector3?)
	for _, group in groups do
		group.wanted = position ~= nil and CameraRig.isHiding(group, position.X, position.Z)
	end
end

local function applyFade(group: Group)
	for _, part in group.parts do
		part.LocalTransparencyModifier = group.amount * FADE_AMOUNT
	end
	for _, gui in group.guis do
		gui.Enabled = group.amount < 0.5
	end
end

local function stepFades(dt: number)
	for _, group in groups do
		local goal = if group.wanted then 1 else 0
		if group.amount ~= goal then
			local change = math.clamp(goal - group.amount, -dt * FADE_RATE, dt * FADE_RATE)
			group.amount = math.clamp(group.amount + change, 0, 1)
			applyFade(group)
		end
	end
end

local function clearFades()
	for _, group in groups do
		group.wanted = false
		if group.amount > 0 then
			group.amount = 0
			applyFade(group)
		end
	end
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
	local last = focus
	active = false
	focus = nil
	followed = nil
	shake = 0
	clearFades()
	-- Zwykła kamera przejmuje kierunek patrzenia, więc nie zostawiamy widoku z góry.
	local root = rootOf(player)
	local position = if root then root.Position else last
	if position then
		camera.CFrame = CFrame.lookAt(position + Vector3.new(0, 6, 14), position)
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

	task.spawn(function()
		-- Bez pełnego wczytania grupy powstałyby z kawałka miasta.
		if not game:IsLoaded() then
			game.Loaded:Wait()
		end
		groups = CameraRig.buildGroups(workspace:WaitForChild("Map"), function()
			task.wait()
		end)
	end)

	-- Zaraz po kamerze z PlayerModule, żeby nasze ustawienie było ostatnie.
	RunService:BindToRenderStep("SwarmCameraRig", Enum.RenderPriority.Camera.Value + 1, update)
end

return CameraRig
