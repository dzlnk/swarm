--!strict
-- Świat gry: miasto i lobby (z assets albo zastępcze), niewidzialne granice,
-- przeszkody dla Sim i miejsca, w których stają gracze.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

export type Rect = { minX: number, maxX: number, minZ: number, maxZ: number }

local World = {}

local ARENA_HALF = Config.ArenaHalfSize
local ARENA_CENTER = Vector3.zero
local LOBBY_CENTER = Vector3.new(0, 0, 600)
local LOBBY_HALF = 32
local LOBBY_MAX_HALF = 120
local WALL_THICKNESS = 4
local WALL_HEIGHT = 120
-- Środek HumanoidRootPart nad podłogą, z małym zapasem.
local STAND_HEIGHT = 3.2
local SPAWN_CLEARANCE = 2.5

local isReady = false
local obstacles: { Rect }? = nil

-- Pomocnicze --------------------------------------------------------------

local function newPart(parent: Instance, name: string, size: Vector3, position: Vector3, color: Color3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanTouch = false
	part.Size = size
	part.CFrame = CFrame.new(position)
	part.Color = color
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

local function newBlocker(parent: Instance, name: string, size: Vector3, position: Vector3): Part
	local part = newPart(parent, name, size, position, Color3.new(1, 1, 1))
	part.Transparency = 1
	part.CastShadow = false
	part.CanQuery = false
	return part
end

local function newFolder(parent: Instance, name: string): Folder
	local folder = Instance.new("Folder")
	folder.Name = name
	folder.Parent = parent
	return folder
end

local function partsIn(container: Instance?): { BasePart }
	local parts: { BasePart } = {}
	if container then
		for _, item in container:GetDescendants() do
			if item:IsA("BasePart") then
				table.insert(parts, item)
			end
		end
	end
	return parts
end

-- Prostokąt zajęty przez Part na płaszczyźnie XZ. Drugi wynik: czy obrót jest co 90°.
local function footprint(part: BasePart): (Rect, boolean)
	local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = part.CFrame:GetComponents()
	local straight = true
	for _, value in { r00, r01, r02, r10, r11, r12, r20, r21, r22 } do
		local size = math.abs(value)
		if math.abs(size - math.round(size)) > 0.01 then
			straight = false
		end
	end
	local function weight(value: number): number
		return if straight then math.round(math.abs(value)) else math.abs(value)
	end
	local half = part.Size / 2
	local halfX = weight(r00) * half.X + weight(r01) * half.Y + weight(r02) * half.Z
	local halfZ = weight(r20) * half.X + weight(r21) * half.Y + weight(r22) * half.Z
	local center = part.CFrame.Position
	return {
		minX = center.X - halfX,
		maxX = center.X + halfX,
		minZ = center.Z - halfZ,
		maxZ = center.Z + halfZ,
	},
		straight
end

local function topOf(part: BasePart): number
	local cframe = part.CFrame
	local half = part.Size / 2
	return cframe.Position.Y
		+ math.abs(cframe.RightVector.Y) * half.X
		+ math.abs(cframe.UpVector.Y) * half.Y
		+ math.abs(cframe.ZVector.Y) * half.Z
end

-- Zastępcze miasto --------------------------------------------------------

local function buildMap(): Model
	local map = Instance.new("Model")
	map.Name = "Map"
	local city = newFolder(map, "City")
	local obstacleFolder = newFolder(map, "Obstacles")
	local spawnFolder = newFolder(map, "Spawns")

	local side = ARENA_HALF * 2
	local ground = newPart(city, "Ground", Vector3.new(side, 4, side), Vector3.new(0, -2, 0), Color3.fromRGB(62, 64, 68))
	ground.Material = Enum.Material.Asphalt

	-- Siatka 5 × 5 co 54 studów; działka ma najwyżej 36, więc ulice mają co najmniej 18.
	-- Środkowa działka jest pusta i tworzy plac.
	local random = Random.new(7)
	for column = -2, 2 do
		for row = -2, 2 do
			local width = random:NextInteger(24, 36)
			local depth = random:NextInteger(24, 36)
			local height = random:NextInteger(10, 25)
			local shade = random:NextInteger(88, 128)
			if column ~= 0 or row ~= 0 then
				local size = Vector3.new(width, height, depth)
				local position = Vector3.new(column * 54, height / 2, row * 54)
				local building = newPart(city, "Building", size, position, Color3.fromRGB(shade, shade, shade + 6))
				building.Material = Enum.Material.Concrete
				building.CanCollide = false
				newBlocker(obstacleFolder, "Obstacle", size, position)
			end
		end
	end

	for i, offset in { Vector3.new(-8, 0, -8), Vector3.new(8, 0, 8), Vector3.new(8, 0, -8), Vector3.new(-8, 0, 8) } do
		local spawnPart =
			newBlocker(spawnFolder, "Spawn" .. i, Vector3.new(4, 1, 4), offset - Vector3.new(0, 0.5, 0))
		spawnPart.CanCollide = false
	end

	map.Parent = Workspace
	return map
end

-- Zastępcze lobby ---------------------------------------------------------

local function buildLobby(): Model
	local lobby = Instance.new("Model")
	lobby.Name = "Lobby"
	local bricks = newFolder(lobby, "Bricks")
	local spawnFolder = newFolder(lobby, "Spawns")

	-- Roblox może nie rysować SurfaceType.Studs, dlatego wypustki to osobne walce.
	local function addStud(position: Vector3, color: Color3)
		local stud = newPart(bricks, "Stud", Vector3.new(0.4, 3, 3), position, color)
		stud.Shape = Enum.PartType.Cylinder
		stud.CFrame = CFrame.new(position) * CFrame.Angles(0, 0, math.pi / 2)
		stud.Material = Enum.Material.Plastic
		stud.CanCollide = false
		stud.CanQuery = false
		stud.CastShadow = false
	end

	local greens = { Color3.fromRGB(75, 151, 75), Color3.fromRGB(88, 168, 84) }
	for column = 0, 3 do
		for row = 0, 3 do
			local center = LOBBY_CENTER + Vector3.new(column * 16 - 24, 0, row * 16 - 24)
			local color = greens[(column + row) % 2 + 1]
			local tile = newPart(bricks, "Floor", Vector3.new(16, 2, 16), center - Vector3.new(0, 1, 0), color)
			tile.Material = Enum.Material.Plastic
			tile.TopSurface = Enum.SurfaceType.Studs
			for _, dx in { -4, 4 } do
				for _, dz in { -4, 4 } do
					addStud(center + Vector3.new(dx, 0, dz), color)
				end
			end
		end
	end

	local wallColors =
		{ Color3.fromRGB(196, 40, 28), Color3.fromRGB(13, 105, 172), Color3.fromRGB(245, 205, 48), Color3.fromRGB(218, 133, 65) }
	local reach = LOBBY_HALF - 1
	for i, direction in { Vector3.xAxis, Vector3.zAxis, -Vector3.xAxis, -Vector3.zAxis } do
		local color = wallColors[i]
		local along = Vector3.new(math.abs(direction.Z), 0, math.abs(direction.X))
		-- Ściany wzdłuż Z są krótsze, żeby narożniki się nie nakładały.
		local length = if along.X > 0 then LOBBY_HALF * 2 else LOBBY_HALF * 2 - 4
		local size = along * length + Vector3.new(math.abs(direction.X), 0, math.abs(direction.Z)) * 2
		local center = LOBBY_CENTER + direction * reach
		local wall = newPart(bricks, "Wall", size + Vector3.new(0, 4, 0), center + Vector3.new(0, 2, 0), color)
		wall.Material = Enum.Material.Plastic
		wall.TopSurface = Enum.SurfaceType.Studs
		for step = -3, 3 do
			local stud = newPart(bricks, "WallStud", Vector3.new(1.4, 0.4, 1.4), center + along * step * 8 + Vector3.new(0, 4.2, 0), color)
			stud.Material = Enum.Material.Plastic
			stud.CanCollide = false
			stud.CanQuery = false
			stud.CastShadow = false
		end
	end

	for i, offset in { Vector3.new(-8, 0, -8), Vector3.new(8, 0, -8), Vector3.new(-8, 0, 8), Vector3.new(8, 0, 8) } do
		local pad = newPart(
			spawnFolder,
			"Spawn" .. i,
			Vector3.new(6, 0.5, 6),
			LOBBY_CENTER + offset + Vector3.new(0, 0.05, 0),
			Color3.fromRGB(242, 243, 243)
		)
		pad.Material = Enum.Material.Plastic
		pad.CanCollide = false
	end

	lobby.Parent = Workspace
	return lobby
end

-- Granice i podłoga awaryjna ----------------------------------------------

local function addWalls(parent: Instance, area: Rect)
	local centerX, centerZ = (area.minX + area.maxX) / 2, (area.minZ + area.maxZ) / 2
	local sizeX = area.maxX - area.minX + WALL_THICKNESS * 2
	local sizeZ = area.maxZ - area.minZ + WALL_THICKNESS * 2
	local y = WALL_HEIGHT / 2 - 10
	local half = WALL_THICKNESS / 2
	local alongX = Vector3.new(sizeX, WALL_HEIGHT, WALL_THICKNESS)
	local alongZ = Vector3.new(WALL_THICKNESS, WALL_HEIGHT, sizeZ)
	newBlocker(parent, "Wall", alongX, Vector3.new(centerX, y, area.minZ - half))
	newBlocker(parent, "Wall", alongX, Vector3.new(centerX, y, area.maxZ + half))
	newBlocker(parent, "Wall", alongZ, Vector3.new(area.minX - half, y, centerZ))
	newBlocker(parent, "Wall", alongZ, Vector3.new(area.maxX + half, y, centerZ))
end

local function hasFloor(container: Instance, area: Rect): boolean
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { container }
	params.RespectCanCollide = true
	local steps = 20
	for i = 0, steps do
		for j = 0, steps do
			local x = area.minX + 1 + (area.maxX - area.minX - 2) * i / steps
			local z = area.minZ + 1 + (area.maxZ - area.minZ - 2) * j / steps
			if not Workspace:Raycast(Vector3.new(x, 1.5, z), Vector3.new(0, -2, 0), params) then
				return false
			end
		end
	end
	return true
end

local function addSafetyFloor(parent: Instance, container: Instance, area: Rect)
	if hasFloor(container, area) then
		return
	end
	local size = Vector3.new(area.maxX - area.minX, 4, area.maxZ - area.minZ)
	-- Odrobinę niżej, żeby prawdziwa podłoga miała pierwszeństwo.
	local position = Vector3.new((area.minX + area.maxX) / 2, -2.05, (area.minZ + area.maxZ) / 2)
	newBlocker(parent, "SafetyFloor", size, position)
end

local function lobbyArea(lobby: Instance): Rect
	-- Zawsze co najmniej okolica środka; ogromne tło nie może rozsunąć ścian.
	local area = { minX = -16, maxX = 16, minZ = -16, maxZ = 16 }
	for _, part in partsIn(lobby) do
		local rect = footprint(part)
		area.minX = math.min(area.minX, rect.minX - LOBBY_CENTER.X)
		area.maxX = math.max(area.maxX, rect.maxX - LOBBY_CENTER.X)
		area.minZ = math.min(area.minZ, rect.minZ - LOBBY_CENTER.Z)
		area.maxZ = math.max(area.maxZ, rect.maxZ - LOBBY_CENTER.Z)
	end
	return {
		minX = LOBBY_CENTER.X + math.max(area.minX, -LOBBY_MAX_HALF),
		maxX = LOBBY_CENTER.X + math.min(area.maxX, LOBBY_MAX_HALF),
		minZ = LOBBY_CENTER.Z + math.max(area.minZ, -LOBBY_MAX_HALF),
		maxZ = LOBBY_CENTER.Z + math.min(area.maxZ, LOBBY_MAX_HALF),
	}
end

-- Publiczne ---------------------------------------------------------------

function World.setup()
	if isReady then
		return
	end
	isReady = true

	local map: Instance = Workspace:FindFirstChild("Map") or buildMap()
	local lobby: Instance = Workspace:FindFirstChild("Lobby") or buildLobby()
	for _, container in { map, lobby } do
		for _, part in partsIn(container) do
			part.Anchored = true
		end
	end
	for _, part in partsIn(map:FindFirstChild("Obstacles")) do
		part.Transparency = 1
		part.CastShadow = false
		part.CanCollide = true
		part.CanTouch = false
		part.CanQuery = false
	end

	if not Workspace:FindFirstChild("Gems") then
		newFolder(Workspace, "Gems")
	end

	local bounds = newFolder(Workspace, "Bounds")
	local arena: Rect = { minX = -ARENA_HALF, maxX = ARENA_HALF, minZ = -ARENA_HALF, maxZ = ARENA_HALF }
	addWalls(bounds, arena)
	addSafetyFloor(bounds, map, arena)
	local area = lobbyArea(lobby)
	addWalls(bounds, area)
	addSafetyFloor(bounds, lobby, area)
end

function World.getObstacles(): { Rect }
	if obstacles then
		return obstacles
	end
	World.setup()

	local list: { Rect } = {}
	local map = Workspace:FindFirstChild("Map")
	local folder = map and map:FindFirstChild("Obstacles")
	if not folder then
		warn("World: brak Map.Obstacles, zombie będą przechodzić przez budynki")
	end
	for _, part in partsIn(folder) do
		local rect, straight = footprint(part)
		if not straight or not part:IsA("Part") or part.Shape ~= Enum.PartType.Block then
			warn(`World: {part:GetFullName()} nie jest prostopadłościanem obróconym co 90°, używam prostokąta wokół niego`)
		end
		rect.minX = math.max(rect.minX, -ARENA_HALF)
		rect.maxX = math.min(rect.maxX, ARENA_HALF)
		rect.minZ = math.max(rect.minZ, -ARENA_HALF)
		rect.maxZ = math.min(rect.maxZ, ARENA_HALF)
		if rect.minX < rect.maxX and rect.minZ < rect.maxZ then
			table.insert(list, rect)
		end
	end
	obstacles = list
	return list
end

local function spawnsOf(containerName: string): { BasePart }
	local container = Workspace:FindFirstChild(containerName)
	local parts = partsIn(container and container:FindFirstChild("Spawns"))
	table.sort(parts, function(a, b)
		if a.Name ~= b.Name then
			return a.Name < b.Name
		elseif a.CFrame.Position.X ~= b.CFrame.Position.X then
			return a.CFrame.Position.X < b.CFrame.Position.X
		end
		return a.CFrame.Position.Z < b.CFrame.Position.Z
	end)
	return parts
end

local function isClear(x: number, z: number): boolean
	local limit = ARENA_HALF - SPAWN_CLEARANCE
	if math.abs(x) > limit or math.abs(z) > limit then
		return false
	end
	for _, rect in World.getObstacles() do
		if
			x > rect.minX - SPAWN_CLEARANCE
			and x < rect.maxX + SPAWN_CLEARANCE
			and z > rect.minZ - SPAWN_CLEARANCE
			and z < rect.maxZ + SPAWN_CLEARANCE
		then
			return false
		end
	end
	return true
end

-- Miejsce nr `index`. Gdy numerów jest więcej niż miejsc, kolejni stają obok.
local function pickSpawn(containerName: string, center: Vector3, index: number): (Vector3, CFrame)
	local parts = spawnsOf(containerName)
	local count = if #parts > 0 then #parts else 4
	local slot = (index - 1) % count + 1
	local lap = (index - 1) // count
	local position: Vector3
	local rotation = CFrame.identity
	local part = parts[slot]
	if part then
		position = Vector3.new(part.CFrame.Position.X, topOf(part), part.CFrame.Position.Z)
		-- Tylko obrót w poziomie, żeby postać nie stanęła przechylona.
		local look = part.CFrame.LookVector
		if math.abs(look.Y) < 0.9 then
			rotation = CFrame.lookAlong(Vector3.zero, Vector3.new(look.X, 0, look.Z))
		end
	else
		local angle = (slot - 0.5) / count * 2 * math.pi
		position = center + Vector3.new(math.cos(angle), 0, math.sin(angle)) * 10
	end
	if lap ~= 0 then
		local angle = lap * math.pi / 2
		position += Vector3.new(math.cos(angle), 0, math.sin(angle)) * 4
	end
	return position + Vector3.new(0, STAND_HEIGHT, 0), rotation
end

function World.getArenaSpawn(index: number): CFrame
	World.setup()
	local position, rotation = pickSpawn("Map", ARENA_CENTER, index)
	if not isClear(position.X, position.Z) then
		-- Szukamy najbliższego wolnego miejsca po coraz większych okręgach.
		local found = false
		for distance = 4, ARENA_HALF, 4 do
			for i = 0, 11 do
				local angle = i / 12 * 2 * math.pi
				local x = position.X + math.cos(angle) * distance
				local z = position.Z + math.sin(angle) * distance
				if isClear(x, z) then
					position = Vector3.new(x, position.Y, z)
					found = true
					break
				end
			end
			if found then
				break
			end
		end
	end
	return CFrame.new(position) * rotation
end

function World.getLobbySpawn(index: number): CFrame
	World.setup()
	local position, rotation = pickSpawn("Lobby", LOBBY_CENTER, index)
	return CFrame.new(position) * rotation
end

return World
