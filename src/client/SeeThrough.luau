--!strict
-- Przygasza elementy mapy, które stoją między kamerą a postacią albo tuż przed obiektywem.
-- Mapa to tysiące ozdobnych Part-ów bez CanQuery, więc szukamy ich we własnej siatce.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local CELL = 8
local GROUND = 1.6 -- niższe rzeczy to podłoga i krawężniki
local HUGE = 60 -- większe elementy to tło, a nie przedmioty
local AROUND_LINE = 0.9
local AROUND_EYE = 5
local HIDDEN = 0.85
local SPEED = 9
local EYES_UP = 1.5
local CINEMATIC_REACH = 12

type Item = { part: BasePart, cframe: CFrame, half: Vector3, fade: number, seen: number, active: boolean }

local SeeThrough = {}

local player = Players.LocalPlayer
local source: Instance? = nil
local added: RBXScriptConnection? = nil
local cells: { [number]: { Item } } = {}
local active: { Item } = {}
local frame = 0
local started = false

local function key(cx: number, cz: number): number
	return cx * 4096 + cz
end

local function add(part: Instance)
	if not part:IsA("BasePart") or part.Transparency >= 0.95 then
		return
	end
	local cframe, half = part.CFrame, part.Size / 2
	local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cframe:GetComponents()
	local hx = math.abs(r00) * half.X + math.abs(r01) * half.Y + math.abs(r02) * half.Z
	local hy = math.abs(r10) * half.X + math.abs(r11) * half.Y + math.abs(r12) * half.Z
	local hz = math.abs(r20) * half.X + math.abs(r21) * half.Y + math.abs(r22) * half.Z
	local at = cframe.Position
	if at.Y + hy < GROUND or hx > HUGE / 2 or hz > HUGE / 2 then
		return
	end
	local item: Item = { part = part, cframe = cframe, half = half, fade = 0, seen = 0, active = false }
	local margin = AROUND_EYE
	for cx = math.floor((at.X - hx - margin) / CELL), math.floor((at.X + hx + margin) / CELL) do
		for cz = math.floor((at.Z - hz - margin) / CELL), math.floor((at.Z + hz + margin) / CELL) do
			local id = key(cx, cz)
			local list = cells[id]
			if not list then
				list = {}
				cells[id] = list
			end
			table.insert(list, item)
		end
	end
end

local function watch(folder: Instance?)
	if folder == source then
		return
	end
	source = folder
	if added then
		added:Disconnect()
		added = nil
	end
	for _, item in active do
		item.part.LocalTransparencyModifier = 0
	end
	cells = {}
	active = {}
	if folder then
		-- Arena dochodzi po kawałku, przez wiele klatek.
		added = folder.DescendantAdded:Connect(add)
		for _, part in folder:GetDescendants() do
			add(part)
		end
	end
end

-- Czy odcinek przecina pudełko powiększone o `grow` (wszystko w układzie pudełka).
function SeeThrough.crosses(from: Vector3, move: Vector3, half: Vector3, grow: number): boolean
	local enter, leave = 0, 1
	for _, axis in { { from.X, move.X, half.X }, { from.Y, move.Y, half.Y }, { from.Z, move.Z, half.Z } } do
		local start, step, size = axis[1], axis[2], axis[3] + grow
		if math.abs(step) < 1e-6 then
			if math.abs(start) > size then
				return false
			end
		else
			local a, b = (-size - start) / step, (size - start) / step
			enter = math.max(enter, math.min(a, b))
			leave = math.min(leave, math.max(a, b))
			if enter > leave then
				return false
			end
		end
	end
	return true
end

local function near(from: Vector3, half: Vector3): boolean
	local x = math.max(math.abs(from.X) - half.X, 0)
	local y = math.max(math.abs(from.Y) - half.Y, 0)
	local z = math.max(math.abs(from.Z) - half.Z, 0)
	return x * x + y * y + z * z < AROUND_EYE * AROUND_EYE
end

local function mark(list: { Item }?, eye: Vector3, move: Vector3)
	for _, item in list or {} do
		if item.seen == frame then
			continue
		end
		local from = item.cframe:PointToObjectSpace(eye)
		if
			near(from, item.half)
			or SeeThrough.crosses(from, item.cframe:VectorToObjectSpace(move), item.half, AROUND_LINE)
		then
			item.seen = frame
			if not item.active then
				item.active = true
				table.insert(active, item)
			end
		end
	end
end

local function update(dt: number)
	local phase = player:GetAttribute("Phase")
	local lobby = workspace:FindFirstChild("Lobby")
	watch(if phase == "Lobby" or phase == nil
		then (if lobby then lobby:FindFirstChild("Visual") else nil)
		else workspace:FindFirstChild("ArenaVisual"))
	frame += 1

	local camera = workspace.CurrentCamera
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local cinematic = player:GetAttribute("Cinematic") == true
	if source and camera and (cinematic or (root and root:IsA("BasePart"))) then
		local eye = camera.CFrame.Position
		-- W scenie z bossem liczy się to, co stoi tuż przed obiektywem.
		local move = if cinematic
			then camera.CFrame.LookVector * CINEMATIC_REACH
			else (root :: BasePart).CFrame.Position + Vector3.new(0, EYES_UP, 0) - eye
		local length = move.Magnitude
		if length > 1 and length < 70 then
			-- Ściana tuż za postacią ma zostać widoczna.
			move *= math.max(length - 1.5, 0.5) / length
			local steps = math.ceil(length / (CELL / 2))
			local last = math.huge
			for i = 0, steps do
				local at = eye + move * (i / steps)
				local id = key(math.floor(at.X / CELL), math.floor(at.Z / CELL))
				if id ~= last then
					last = id
					mark(cells[id], eye, move)
				end
			end
		end
	end

	local change = 1 - math.exp(-SPEED * dt)
	for i = #active, 1, -1 do
		local item = active[i]
		local goal = if item.seen == frame then HIDDEN else 0
		item.fade += (goal - item.fade) * change
		if goal == 0 and item.fade < 0.02 then
			item.fade = 0
			item.active = false
			active[i] = active[#active]
			active[#active] = nil
		end
		item.part.LocalTransparencyModifier = item.fade
	end
end

function SeeThrough.start()
	if started then
		return
	end
	started = true
	-- Po CameraRig, gdy kamera stoi już na swoim miejscu w tej klatce.
	RunService:BindToRenderStep("SwarmSeeThrough", Enum.RenderPriority.Camera.Value + 2, update)
end

return SeeThrough
