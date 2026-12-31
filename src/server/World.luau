--!strict
-- Świat gry: areny i lobby (z assets albo zastępcze), niewidzialne granice, przeszkody
-- dla Sim, portale i miejsca, w których stają gracze.
--
-- Workspace.Arenas.<id>            Ground (niewidoczny, koliduje), Obstacles, Spawns, Bounds
-- ReplicatedStorage.Visuals.<id>   cały wygląd areny (też widoczna kopia podłoża), w pozycjach
--                                  świata; klient wkłada do Workspace tylko swoją arenę
--
-- StreamingEnabled jest wyłączone: na serwerze w Workspace zostają tylko pudełka kolizji
-- (po około 100 na arenę) i lobby, więc nie ma czego doczytywać. Streaming nie obejmuje
-- ReplicatedStorage ani kopii robionych przez klienta, a po teleporcie o 1000 studów
-- podłoga i przeszkody kamery pojawiałyby się z opóźnieniem.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local WorldFallback = require(script.Parent:WaitForChild("WorldFallback"))

export type Rect = { minX: number, maxX: number, minZ: number, maxZ: number }
export type Portal = { arena: string, part: BasePart }

type ArenaState = {
	origin: Vector3,
	obstacles: { Rect }, -- względem origin
	spawns: { BasePart },
	bossX: number,
	bossZ: number,
}

local World = {}

local ARENA_HALF = Config.ArenaHalfSize
local LOBBY_CENTER = Vector3.new(Config.LobbyCenter.x, Config.LobbyCenter.y, Config.LobbyCenter.z)
local LOBBY_MAX_HALF = 120
local WALL_THICKNESS = 4
local WALL_HEIGHT = 160
-- Środek HumanoidRootPart nad podłogą, z małym zapasem.
local STAND_HEIGHT = 3.2
local SPAWN_CLEARANCE = 2.5
local BOSS_CLEARANCE = 7

local isReady = false
local arenas: { [string]: ArenaState } = {}
local portals: { Portal } = {}
local lobbySpawns: { BasePart } = {}

-- Pomocnicze --------------------------------------------------------------

local function newBlocker(parent: Instance, name: string, size: Vector3, position: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Transparency = 1
	part.Size = size
	part.CFrame = CFrame.new(position)
	part.Parent = parent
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
		if container:IsA("BasePart") then
			table.insert(parts, container)
		end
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

-- Znaczniki miejsc w stałej kolejności, niezależnej od kolejności w pliku.
local function sortedParts(container: Instance?): { BasePart }
	local parts = partsIn(container)
	table.sort(parts, function(a, b)
		local p, q = a.CFrame.Position, b.CFrame.Position
		if a.Name ~= b.Name then
			return a.Name < b.Name
		elseif p.X ~= q.X then
			return p.X < q.X
		end
		return p.Z < q.Z
	end)
	return parts
end

-- Tylko obrót w poziomie, żeby postać nie stanęła przechylona.
local function flatRotation(part: BasePart): CFrame
	local look = part.CFrame.LookVector
	if math.abs(look.Y) > 0.9 then
		return CFrame.identity
	end
	return CFrame.lookAlong(Vector3.zero, Vector3.new(look.X, 0, look.Z))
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

-- Zawsze, bo dziura w podłożu mapy oznaczałaby spadanie bez końca. Odrobinę niżej,
-- żeby prawdziwa podłoga miała pierwszeństwo.
local function addSafetyFloor(parent: Instance, area: Rect, level: number)
	local size = Vector3.new(area.maxX - area.minX, 8, area.maxZ - area.minZ)
	local position = Vector3.new((area.minX + area.maxX) / 2, level - 4.05, (area.minZ + area.maxZ) / 2)
	newBlocker(parent, "SafetyFloor", size, position)
end

-- Arena -------------------------------------------------------------------

-- Areny mają być zbudowane wokół swojego origin. Plik zbudowany wokół zera też działa.
local function moveToOrigin(arena: Instance, origin: Vector3)
	local markers = partsIn(arena:FindFirstChild("Spawns"))
	if #markers == 0 then
		markers = partsIn(arena:FindFirstChild("Ground"))
	end
	if #markers == 0 then
		return
	end
	local sum = Vector3.zero
	for _, part in markers do
		sum += part.CFrame.Position
	end
	local center = sum / #markers
	if (center - origin).Magnitude <= center.Magnitude then
		return
	end
	for _, item in arena:GetDescendants() do
		if item:IsA("BasePart") then
			item.CFrame += origin
		elseif item:IsA("Model") and not item.PrimaryPart then
			item.WorldPivot += origin
		end
	end
end

local function readObstacles(folder: Instance, origin: Vector3): { Rect }
	local list: { Rect } = {}
	for _, part in partsIn(folder) do
		local rect, straight = footprint(part)
		if not straight or not part:IsA("Part") or part.Shape ~= Enum.PartType.Block then
			warn(`World: {part:GetFullName()} nie jest prostopadłościanem obróconym co 90°, używam prostokąta wokół niego`)
		end
		rect = {
			minX = math.max(rect.minX - origin.X, -ARENA_HALF),
			maxX = math.min(rect.maxX - origin.X, ARENA_HALF),
			minZ = math.max(rect.minZ - origin.Z, -ARENA_HALF),
			maxZ = math.min(rect.maxZ - origin.Z, ARENA_HALF),
		}
		if rect.minX < rect.maxX and rect.minZ < rect.maxZ then
			table.insert(list, rect)
		end
	end
	return list
end

-- x, z względem środka areny.
local function isClear(obstacles: { Rect }, x: number, z: number, clearance: number): boolean
	local limit = ARENA_HALF - clearance
	if math.abs(x) > limit or math.abs(z) > limit then
		return false
	end
	for _, rect in obstacles do
		if
			x > rect.minX - clearance
			and x < rect.maxX + clearance
			and z > rect.minZ - clearance
			and z < rect.maxZ + clearance
		then
			return false
		end
	end
	return true
end

-- Najbliższe wolne miejsce, szukane po coraz większych okręgach.
local function findClear(obstacles: { Rect }, x: number, z: number, clearance: number): (number, number)
	if isClear(obstacles, x, z, clearance) then
		return x, z
	end
	for distance = 2, ARENA_HALF * 2, 2 do
		for i = 0, 15 do
			local angle = i / 16 * 2 * math.pi
			local tryX, tryZ = x + math.cos(angle) * distance, z + math.sin(angle) * distance
			if isClear(obstacles, tryX, tryZ, clearance) then
				return tryX, tryZ
			end
		end
	end
	return x, z
end

local KEPT = { Ground = true, Obstacles = true, Spawns = true, BossSpawn = true, ZombieSpawns = true }

local function setupArena(info: Config.Arena, arenasFolder: Instance, visualsFolder: Instance)
	local id = info.id
	local origin = Vector3.new(info.origin.x, info.origin.y, info.origin.z)
	local source = ServerStorage:FindFirstChild("Arenas")
	local asset: Instance? = source and source:FindFirstChild(id)
	if not asset or not asset:FindFirstChild("Ground") or not asset:FindFirstChild("Obstacles") then
		if asset then
			warn(`World: arena {id} nie ma Ground albo Obstacles, buduję zastępczą`)
		end
		asset = WorldFallback.arena(id)
	end
	assert(asset)
	moveToOrigin(asset, origin)

	local visual = newFolder(visualsFolder, id)
	for _, child in asset:GetChildren() do
		if child.Name == "Visual" then
			for _, item in child:GetChildren() do
				item.Parent = visual
			end
		elseif not KEPT[child.Name] then
			child.Parent = visual
		end
	end
	local arena = newFolder(arenasFolder, id)
	local ground = asset:FindFirstChild("Ground") :: Instance
	local obstacleFolder = asset:FindFirstChild("Obstacles") :: Instance

	-- Widoczne podłoże jest częścią wyglądu; w Workspace zostaje przezroczyste, żeby
	-- z lobby nie było widać pustych aren.
	local groundVisual = ground:Clone()
	groundVisual.Name = "GroundVisual"
	groundVisual.Parent = visual
	for _, part in partsIn(visual) do
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
	end
	for _, item in ground:GetDescendants() do
		if item:IsA("Decal") or item:IsA("SurfaceGui") or item:IsA("Light") or item:IsA("ParticleEmitter") then
			item:Destroy()
		end
	end
	for _, container in { ground, obstacleFolder } do
		for _, part in partsIn(container) do
			part.Anchored = true
			part.Transparency = 1
			part.CastShadow = false
			part.CanCollide = true
			part.CanTouch = false
			part.CanQuery = true -- kamera klienta sprawdza je promieniem
		end
		container.Parent = arena
	end

	local spawnFolder = asset:FindFirstChild("Spawns") or newFolder(arena, "Spawns")
	for _, part in partsIn(spawnFolder) do
		part.Anchored = true
		part.Transparency = 1
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
	end
	spawnFolder.Parent = arena

	local bounds = newFolder(arena, "Bounds")
	local area: Rect = {
		minX = origin.X - ARENA_HALF,
		maxX = origin.X + ARENA_HALF,
		minZ = origin.Z - ARENA_HALF,
		maxZ = origin.Z + ARENA_HALF,
	}
	addWalls(bounds, area)
	addSafetyFloor(bounds, area, origin.Y)

	local obstacles = readObstacles(obstacleFolder, origin)
	local bossPart = partsIn(asset:FindFirstChild("BossSpawn"))[1]
	local bossAt = if bossPart then bossPart.CFrame.Position - origin else Vector3.new(0, 0, -40)
	local bossX, bossZ = findClear(obstacles, bossAt.X, bossAt.Z, BOSS_CLEARANCE)
	arenas[id] = {
		origin = origin,
		obstacles = obstacles,
		spawns = sortedParts(spawnFolder),
		bossX = bossX,
		bossZ = bossZ,
	}
	asset:Destroy()
end

-- Lobby -------------------------------------------------------------------

local function lobbyArea(parts: { BasePart }): Rect
	-- Zawsze co najmniej okolica środka; dalekie tło (bez kolizji) nie rozsuwa ścian.
	local x, z = LOBBY_CENTER.X, LOBBY_CENTER.Z
	local area = { minX = x - 16, maxX = x + 16, minZ = z - 16, maxZ = z + 16 }
	for _, part in parts do
		if part.CanCollide then
			local rect = footprint(part)
			area.minX = math.min(area.minX, rect.minX)
			area.maxX = math.max(area.maxX, rect.maxX)
			area.minZ = math.min(area.minZ, rect.minZ)
			area.maxZ = math.max(area.maxZ, rect.maxZ)
		end
	end
	return {
		minX = math.max(area.minX, x - LOBBY_MAX_HALF),
		maxX = math.min(area.maxX, x + LOBBY_MAX_HALF),
		minZ = math.max(area.minZ, z - LOBBY_MAX_HALF),
		maxZ = math.min(area.maxZ, z + LOBBY_MAX_HALF),
	}
end

-- Szuka w lobby wolnych miejsc, do których da się dojść ze środka. Drugi wynik: czy
-- wszystko się zmieściło.
local GRID = 2
local function planItems(
	lobby: Instance,
	parts: { BasePart },
	area: Rect,
	level: number,
	items: { WorldFallback.Item }
): ({ CFrame }, boolean)
	local columns = math.floor((area.maxX - area.minX) / GRID)
	local rows = math.floor((area.maxZ - area.minZ) / GRID)
	local blocked: { boolean } = table.create(columns * rows, false)
	local reserved: { boolean } = table.create(columns * rows, false)

	local function mark(grid: { boolean }, rect: Rect)
		for column = math.max((rect.minX - area.minX) // GRID, 0), math.min(math.ceil((rect.maxX - area.minX) / GRID), columns) - 1 do
			for row = math.max((rect.minZ - area.minZ) // GRID, 0), math.min(math.ceil((rect.maxZ - area.minZ) / GRID), rows) - 1 do
				grid[row * columns + column + 1] = true
			end
		end
	end
	local function around(x: number, z: number, halfX: number, halfZ: number): Rect
		return { minX = x - halfX, maxX = x + halfX, minZ = z - halfZ, maxZ = z + halfZ }
	end

	local markers = lobby:FindFirstChild("Spawns")
	for _, part in parts do
		if (markers and part:IsDescendantOf(markers)) or (part.Transparency >= 1 and not part.CanCollide) then
			continue
		end
		local top = topOf(part)
		local bottom = 2 * part.CFrame.Position.Y - top
		if top > level + 0.6 and bottom < level + 10 then
			mark(blocked, footprint(part))
		end
	end
	mark(reserved, around(LOBBY_CENTER.X, LOBBY_CENTER.Z, 6, 6))
	for _, part in lobbySpawns do
		mark(reserved, around(part.CFrame.Position.X, part.CFrame.Position.Z, 5, 5))
	end

	local function reachable(): { boolean }
		local start = if lobbySpawns[1] then lobbySpawns[1].CFrame.Position else LOBBY_CENTER
		local first = math.clamp((start.Z - area.minZ) // GRID, 0, rows - 1) * columns
			+ math.clamp((start.X - area.minX) // GRID, 0, columns - 1)
		local seen: { boolean } = table.create(columns * rows, false)
		local queue = { first }
		seen[first + 1] = true
		local head = 1
		while head <= #queue do
			local cell = queue[head]
			head += 1
			local column, row = cell % columns, cell // columns
			for _, step in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
				local c, r = column + step[1], row + step[2]
				local index = r * columns + c + 1
				if c >= 0 and c < columns and r >= 0 and r < rows and not blocked[index] and not seen[index] then
					seen[index] = true
					table.insert(queue, index - 1)
				end
			end
		end
		return seen
	end

	local halfX, halfZ = (area.maxX - area.minX) / 2, (area.maxZ - area.minZ) / 2
	local centerX, centerZ = area.minX + halfX, area.minZ + halfZ
	local places: { CFrame } = {}
	local allFit = true
	for _, item in items do
		local free = reachable()
		local turned = math.abs(math.sin(item.yaw)) > 0.5
		local sizeX = if turned then item.halfDepth else item.halfWidth
		local sizeZ = if turned then item.halfWidth else item.halfDepth
		local wantX, wantZ = centerX + item.x * halfX, centerZ + item.z * halfZ
		-- Ile kratek w każdą stronę; +1 stud zostaje na przejście.
		local reachC, reachR = math.ceil((sizeX + 1) / GRID - 0.5), math.ceil((sizeZ + 1) / GRID - 0.5)
		local bestX, bestZ, best = wantX, wantZ, math.huge
		for column = reachC, columns - 1 - reachC do
			for row = reachR, rows - 1 - reachR do
				local x, z = area.minX + (column + 0.5) * GRID, area.minZ + (row + 0.5) * GRID
				local distance = (x - wantX) ^ 2 + (z - wantZ) ^ 2
				if distance >= best then
					continue
				end
				local fits = true
				for c = column - reachC, column + reachC do
					for r = row - reachR, row + reachR do
						local index = r * columns + c + 1
						if not free[index] or reserved[index] then
							fits = false
							break
						end
					end
					if not fits then
						break
					end
				end
				if fits then
					bestX, bestZ, best = x, z, distance
				end
			end
		end
		allFit = allFit and best < math.huge
		table.insert(places, CFrame.new(bestX, level, bestZ) * CFrame.Angles(0, item.yaw, 0))
		mark(blocked, around(bestX, bestZ, sizeX, sizeZ))
	end
	return places, allFit
end

local function hasAttribute(parts: { BasePart }, name: string, value: string?): boolean
	for _, part in parts do
		local found = part:GetAttribute(name)
		if found ~= nil and part.Name ~= "PortalGate" and (value == nil or found == value) then
			return true
		end
	end
	return false
end

local function arenasInOrder(): { Config.Arena }
	local list: { Config.Arena } = {}
	for _, info in Config.Arenas do
		table.insert(list, info)
	end
	table.sort(list, function(a, b)
		return a.order < b.order
	end)
	return list
end

-- Dokłada portale, pola i tablice, których w lobby brakuje. Zwraca false, gdy lobby nie ma
-- żadnego portalu ani miejsca na niego (stare lobby z v1): wtedy trzeba wziąć inne.
local function prepareLobby(lobby: Instance): (boolean, Rect, number)
	local parts = partsIn(lobby)
	for _, part in parts do
		part.Anchored = true
	end
	lobbySpawns = sortedParts(lobby:FindFirstChild("Spawns"))
	-- Znacznik stoi na podłodze, więc jego spód wyznacza jej wysokość.
	local level = LOBBY_CENTER.Y
	for i, part in lobbySpawns do
		local bottom = 2 * part.CFrame.Position.Y - topOf(part)
		level = if i == 1 then bottom else math.min(level, bottom)
	end

	local area = lobbyArea(parts)
	local missing: { WorldFallback.Item } = {}
	for _, info in arenasInOrder() do
		if not hasAttribute(parts, "Arena", info.id) then
			table.insert(missing, WorldFallback.portal(info.id))
		end
	end
	if not hasAttribute(parts, "Panel") then
		for _, item in WorldFallback.panels() do
			table.insert(missing, item)
		end
	end
	if not hasAttribute(parts, "Board") then
		for _, item in WorldFallback.boards() do
			table.insert(missing, item)
		end
	end
	if #missing > 0 then
		local places, allFit = planItems(lobby, parts, area, level, missing)
		if not allFit then
			if not hasAttribute(parts, "Arena") then
				return false, area, level
			end
			warn("World: w lobby brakuje miejsca na dokładane pola, mogą nachodzić na ozdoby")
		end
		for i, item in missing do
			item.build(lobby, places[i])
		end
	end
	return true, area, level
end

local function fallbackLobby(): Instance
	local lobby = WorldFallback.lobby()
	for _, item in lobby:GetDescendants() do
		if item:IsA("BasePart") then
			item.CFrame += LOBBY_CENTER
		end
	end
	return lobby
end

local function setupLobby()
	local lobby: Instance = Workspace:FindFirstChild("Lobby") or fallbackLobby()
	local ok, area, level = prepareLobby(lobby)
	if not ok then
		lobby:Destroy()
		lobby = fallbackLobby()
		ok, area, level = prepareLobby(lobby)
	end
	lobby.Parent = Workspace

	for _, part in partsIn(lobby) do
		local id = part:GetAttribute("Arena")
		if type(id) == "string" and Config.Arenas[id] and part.Name ~= "PortalGate" then
			table.insert(portals, { arena = id, part = part })
		end
	end
	table.sort(portals, function(a, b)
		return Config.Arenas[a.arena].order < Config.Arenas[b.arena].order
	end)

	local bounds = newFolder(Workspace, "LobbyBounds")
	addWalls(bounds, area)
	addSafetyFloor(bounds, area, level)
end

-- Publiczne ---------------------------------------------------------------

function World.setup()
	if isReady then
		return
	end
	isReady = true

	local arenasFolder = newFolder(Workspace, "Arenas")
	local visualsFolder = newFolder(ReplicatedStorage, "Visuals")
	for _, info in arenasInOrder() do
		setupArena(info, arenasFolder, visualsFolder)
	end
	setupLobby()
	if not Workspace:FindFirstChild("Gems") then
		newFolder(Workspace, "Gems")
	end
end

local function stateOf(arenaId: string): ArenaState
	World.setup()
	return arenas[arenaId] or error(`World: nie ma areny {arenaId}`, 3)
end

-- Względem środka areny. Lista jest wspólna, nie zmieniaj jej.
function World.getObstacles(arenaId: string): { Rect }
	return stateOf(arenaId).obstacles
end

-- Miejsce nr `slot`; gdy numerów jest więcej niż znaczników, kolejni stają obok.
local function pickSpawn(parts: { BasePart }, center: Vector3, slot: number): (Vector3, CFrame)
	local count = if #parts > 0 then #parts else 4
	local index = (math.max(math.floor(slot), 1) - 1) % count + 1
	local lap = (math.max(math.floor(slot), 1) - 1) // count
	local part = parts[index]
	local position: Vector3
	if part then
		position = Vector3.new(part.CFrame.Position.X, topOf(part), part.CFrame.Position.Z)
	else
		local angle = (index - 0.5) / count * 2 * math.pi
		position = center + Vector3.new(math.cos(angle), 0, math.sin(angle)) * 10
	end
	if lap > 0 then
		local angle = lap * math.pi / 2
		position += Vector3.new(math.cos(angle), 0, math.sin(angle)) * 4
	end
	return position + Vector3.new(0, STAND_HEIGHT, 0), if part then flatRotation(part) else CFrame.identity
end

-- Pozycja HumanoidRootPart w świecie, zawsze z dala od przeszkód.
function World.getSpawn(arenaId: string, slot: number): CFrame
	local state = stateOf(arenaId)
	local position, rotation = pickSpawn(state.spawns, state.origin, slot)
	local x, z = findClear(state.obstacles, position.X - state.origin.X, position.Z - state.origin.Z, SPAWN_CLEARANCE)
	return CFrame.new(state.origin.X + x, position.Y, state.origin.Z + z) * rotation
end

-- x, z względem środka areny, z miejscem na największego bossa.
function World.getBossSpawn(arenaId: string): (number, number)
	local state = stateOf(arenaId)
	return state.bossX, state.bossZ
end

function World.getLobbySpawn(slot: number): CFrame
	World.setup()
	local position, rotation = pickSpawn(lobbySpawns, LOBBY_CENTER, slot)
	return CFrame.new(position) * rotation
end

-- Pola portali w lobby, od pierwszej areny.
function World.portals(): { Portal }
	World.setup()
	return portals
end

return World
