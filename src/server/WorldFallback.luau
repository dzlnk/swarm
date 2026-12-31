--!strict
-- Zastępcze areny i lobby, gdy w projekcie brakuje plików mapy, oraz pola i portale
-- dla lobby, które ich nie ma. Wszystko jest budowane wokół (0, 0, 0); przesuwa World.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local Fallback = {}

local HALF = Config.ArenaHalfSize
local LOBBY_HALF = 80
local LOT_STEP = 54

local rgb = Color3.fromRGB

local function folder(parent: Instance, name: string): Folder
	local result = Instance.new("Folder")
	result.Name = name
	result.Parent = parent
	return result
end

-- Ozdoba: niczego nie blokuje. Kolizję włącza ten, kto jej potrzebuje.
local function part(
	parent: Instance,
	name: string,
	size: Vector3,
	at: CFrame,
	color: Color3,
	material: Enum.Material?
): Part
	local result = Instance.new("Part")
	result.Name = name
	result.Anchored = true
	result.CanCollide = false
	result.CanTouch = false
	result.CanQuery = false
	result.TopSurface = Enum.SurfaceType.Smooth
	result.BottomSurface = Enum.SurfaceType.Smooth
	result.Size = size
	result.CFrame = at
	result.Color = color
	result.Material = material or Enum.Material.SmoothPlastic
	result.Parent = parent
	return result
end

local function solid(target: Part): Part
	target.CanCollide = true
	target.CanQuery = true
	return target
end

-- Leżący płasko krążek o podanej średnicy.
local function disc(parent: Instance, name: string, width: number, height: number, at: CFrame, color: Color3, material: Enum.Material?): Part
	local result = part(parent, name, Vector3.new(height, width, width), at * CFrame.Angles(0, 0, math.pi / 2), color, material)
	result.Shape = Enum.PartType.Cylinder
	return result
end

local function light(parent: Instance, color: Color3, range: number, brightness: number)
	local result = Instance.new("PointLight")
	result.Color = color
	result.Range = range
	result.Brightness = brightness
	result.Shadows = false
	result.Parent = parent
end

local function text(target: Part, words: string, color: Color3)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 40
	gui.LightInfluence = 0
	gui.Parent = target
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(0.92, 0.8)
	label.Position = UDim2.fromScale(0.04, 0.1)
	label.Font = Enum.Font.FredokaOne
	label.Text = words
	label.TextColor3 = color
	label.TextScaled = true
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 5
	stroke.Color = rgb(25, 25, 40)
	stroke.Parent = label
end

-- Areny ---------------------------------------------------------------------

type Theme = {
	ground: Color3,
	groundMaterial: Enum.Material,
	street: Color3,
	streetMaterial: Enum.Material,
	walls: { Color3 },
	wallMaterial: Enum.Material,
	cap: Color3,
	capMaterial: Enum.Material,
	trim: Color3,
	glow: Color3,
	cliff: Color3,
	cliffMaterial: Enum.Material,
}

local THEMES: { [string]: Theme } = {
	City = {
		ground = rgb(86, 98, 78),
		groundMaterial = Enum.Material.Grass,
		street = rgb(62, 64, 70),
		streetMaterial = Enum.Material.Asphalt,
		walls = { rgb(140, 92, 78), rgb(112, 116, 126), rgb(150, 134, 108), rgb(94, 108, 120) },
		wallMaterial = Enum.Material.Brick,
		cap = rgb(58, 60, 66),
		capMaterial = Enum.Material.Slate,
		trim = rgb(196, 190, 176),
		glow = rgb(255, 206, 120),
		cliff = rgb(88, 92, 100),
		cliffMaterial = Enum.Material.Concrete,
	},
	Frost = {
		ground = rgb(226, 236, 246),
		groundMaterial = Enum.Material.Snow,
		street = rgb(158, 196, 222),
		streetMaterial = Enum.Material.Ice,
		walls = { rgb(74, 98, 128), rgb(168, 72, 62), rgb(92, 116, 128), rgb(206, 142, 62) },
		wallMaterial = Enum.Material.Metal,
		cap = rgb(244, 249, 255),
		capMaterial = Enum.Material.Snow,
		trim = rgb(48, 60, 78),
		glow = rgb(120, 226, 255),
		cliff = rgb(150, 190, 222),
		cliffMaterial = Enum.Material.Glacier,
	},
	Inferno = {
		ground = rgb(52, 42, 44),
		groundMaterial = Enum.Material.Basalt,
		street = rgb(78, 62, 60),
		streetMaterial = Enum.Material.Slate,
		walls = { rgb(66, 48, 50), rgb(84, 56, 52), rgb(48, 42, 50) },
		wallMaterial = Enum.Material.Cobblestone,
		cap = rgb(34, 28, 32),
		capMaterial = Enum.Material.Basalt,
		trim = rgb(110, 58, 44),
		glow = rgb(255, 104, 24),
		cliff = rgb(44, 34, 38),
		cliffMaterial = Enum.Material.Basalt,
	},
}

local function building(parent: Instance, theme: Theme, random: Random, center: Vector3, width: number, depth: number)
	local height = random:NextInteger(5, 8) * 3
	local wall = theme.walls[random:NextInteger(1, #theme.walls)]
	local at = CFrame.new(center)
	part(parent, "Body", Vector3.new(width, height, depth), at + Vector3.new(0, height / 2, 0), wall, theme.wallMaterial)
	part(parent, "Plinth", Vector3.new(width + 0.8, 1.6, depth + 0.8), at + Vector3.new(0, 0.8, 0), theme.trim, Enum.Material.Concrete)
	part(parent, "Ledge", Vector3.new(width + 0.6, 0.5, depth + 0.6), at + Vector3.new(0, 8, 0), theme.trim, Enum.Material.Concrete)
	part(parent, "Cap", Vector3.new(width + 1.6, 1.4, depth + 1.6), at + Vector3.new(0, height + 0.5, 0), theme.cap, theme.capMaterial)
	-- Każda ściana: drzwi pośrodku, okna po bokach i rząd okien wyżej.
	for side = 0, 3 do
		local turn = at * CFrame.Angles(0, side * math.pi / 2, 0)
		local length = if side % 2 == 0 then width else depth
		local reach = (if side % 2 == 0 then depth else width) / 2
		part(parent, "DoorFrame", Vector3.new(5, 7.2, 0.5), turn * CFrame.new(0, 3.6, -reach - 0.1), theme.trim, Enum.Material.Wood)
		part(parent, "Door", Vector3.new(4, 6.4, 0.6), turn * CFrame.new(0, 3.2, -reach - 0.15), theme.cap, Enum.Material.WoodPlanks)
		for _, x in { -length * 0.31, length * 0.31 } do
			local lit = random:NextNumber() < 0.4
			local color = if lit then theme.glow else rgb(38, 46, 58)
			part(parent, "WindowFrame", Vector3.new(5, 3.8, 0.4), turn * CFrame.new(x, 4.6, -reach - 0.05), theme.trim, Enum.Material.Wood)
			part(parent, "Window", Vector3.new(4.2, 3, 0.5), turn * CFrame.new(x, 4.6, -reach - 0.1), color, if lit then Enum.Material.Neon else Enum.Material.Glass)
			part(parent, "Bar", Vector3.new(0.3, 3, 0.6), turn * CFrame.new(x, 4.6, -reach - 0.12), theme.trim, Enum.Material.Wood)
			if height > 15 then
				part(parent, "Window", Vector3.new(3.4, 3, 0.4), turn * CFrame.new(x, 12.4, -reach - 0.05), color, if lit then Enum.Material.Neon else Enum.Material.Glass)
			end
		end
	end
end

-- Grupa skał, kryształów albo ruin z jedną przeszkodą wokół. Zwraca szerokość.
local function cluster(parent: Instance, id: string, theme: Theme, random: Random, center: Vector3): number
	local width = random:NextInteger(7, 10) * 2
	for i = 1, 7 do
		local angle = i / 7 * 2 * math.pi
		local far = if i == 7 then 0 else width * 0.27
		local tall = random:NextNumber(6, 12) + (if i == 7 then 8 else 0)
		local thick = random:NextNumber(3.5, 5.5)
		local at = CFrame.new(center + Vector3.new(math.cos(angle) * far, tall * 0.4, math.sin(angle) * far))
			* CFrame.Angles(random:NextNumber(-0.22, 0.22), random:NextNumber(0, 3), random:NextNumber(-0.22, 0.22))
		if id == "Frost" then
			local crystal = part(parent, "Crystal", Vector3.new(thick, tall, thick), at, if i % 2 == 0 then theme.glow else theme.cliff, Enum.Material.Glass)
			crystal.Transparency = 0.15
		elseif id == "Inferno" then
			part(parent, "Spire", Vector3.new(thick, tall, thick), at, theme.cliff, theme.cliffMaterial)
			part(parent, "Vein", Vector3.new(thick + 0.15, 0.5, thick + 0.15), at * CFrame.new(0, tall * random:NextNumber(-0.1, 0.3), 0), theme.glow, Enum.Material.Neon)
		else
			part(parent, "Rubble", Vector3.new(thick, tall * 0.6, thick * 1.4), at - Vector3.new(0, tall * 0.15, 0), theme.walls[i % #theme.walls + 1], theme.wallMaterial)
		end
	end
	local base = disc(parent, "Base", width + 3, 0.5, CFrame.new(center + Vector3.new(0, 0.1, 0)), theme.cap, theme.capMaterial)
	if id ~= "City" then
		light(base, theme.glow, 22, 1.2)
	end
	return width
end

local function streetDetails(parent: Instance, id: string, theme: Theme, random: Random)
	-- Latarnie na rogach ulic: cienkie, więc bez przeszkody.
	for _, x in { -81, -27, 27, 81 } do
		for _, z in { -81, -27, 27, 81 } do
			local at = CFrame.new(x + 5 * math.sign(x), 0, z + 5 * math.sign(z))
			part(parent, "LampFoot", Vector3.new(1.4, 1, 1.4), at * CFrame.new(0, 0.5, 0), theme.trim, Enum.Material.Metal)
			part(parent, "LampPost", Vector3.new(0.5, 11, 0.5), at * CFrame.new(0, 5.5, 0), rgb(46, 48, 56), Enum.Material.Metal)
			part(parent, "LampHat", Vector3.new(2.4, 0.4, 2.4), at * CFrame.new(0, 12, 0), rgb(46, 48, 56), Enum.Material.Metal)
			local lamp = part(parent, "Lamp", Vector3.new(1.4, 1.4, 1.4), at * CFrame.new(0, 11.3, 0), theme.glow, Enum.Material.Neon)
			if math.abs(x) == 27 then
				light(lamp, theme.glow, 30, 1.4)
			end
		end
	end
	for _ = 1, 90 do
		local x, z = random:NextNumber(-HALF + 6, HALF - 6), random:NextNumber(-HALF + 6, HALF - 6)
		local turn = CFrame.new(x, 0, z) * CFrame.Angles(0, random:NextNumber(0, 6), 0)
		if id == "Frost" then
			disc(parent, "Drift", random:NextNumber(4, 11), 0.25, turn * CFrame.new(0, 0.06, 0), theme.cap, theme.capMaterial)
		elseif id == "Inferno" then
			-- Pęknięcie z dwóch odcinków pod kątem.
			local length = random:NextNumber(4, 10)
			part(parent, "Crack", Vector3.new(0.5, 0.12, length), turn * CFrame.new(0, 0.05, 0), theme.glow, Enum.Material.Neon)
			part(parent, "Crack", Vector3.new(0.35, 0.12, length * 0.6), turn * CFrame.new(0, 0.04, length / 2) * CFrame.Angles(0, 0.8, 0), theme.glow, Enum.Material.Neon)
		else
			part(parent, "Patch", Vector3.new(random:NextNumber(3, 8), 0.12, random:NextNumber(3, 8)), turn * CFrame.new(0, 0.05, 0), rgb(74, 74, 76), Enum.Material.Concrete)
		end
	end
end

function Fallback.arena(id: string): Folder
	local theme = THEMES[id] or THEMES.City
	local random = Random.new(#id * 31 + 7)
	local arena = Instance.new("Folder")
	arena.Name = id
	local ground = folder(arena, "Ground")
	local obstacles = folder(arena, "Obstacles")
	local spawns = folder(arena, "Spawns")
	local visual = folder(arena, "Visual")

	solid(part(ground, "Ground", Vector3.new(HALF * 2, 4, HALF * 2), CFrame.new(0, -2, 0), theme.ground, theme.groundMaterial))
	for _, line in { -81, -27, 27, 81 } do
		part(visual, "Street", Vector3.new(16, 0.1, HALF * 2), CFrame.new(line, 0, 0), theme.street, theme.streetMaterial)
		part(visual, "Street", Vector3.new(HALF * 2, 0.1, 16), CFrame.new(0, -0.01, line), theme.street, theme.streetMaterial)
	end
	disc(visual, "Plaza", 58, 0.14, CFrame.identity, theme.street, theme.streetMaterial)
	disc(visual, "PlazaRing", 20, 0.18, CFrame.identity, theme.trim, Enum.Material.Concrete)
	disc(visual, "PlazaCore", 17, 0.22, CFrame.identity, theme.street, theme.streetMaterial)

	local function block(center: Vector3, width: number, depth: number)
		local box = solid(part(obstacles, "Obstacle", Vector3.new(width, 34, depth), CFrame.new(center + Vector3.new(0, 17, 0)), theme.trim))
		box.Transparency = 1
		box.CastShadow = false
	end

	-- 5 × 5 działek co 54 study, najwyżej po 36, więc przejścia mają co najmniej 18.
	-- Środkowa jest pusta: to plac.
	for column = -2, 2 do
		for row = -2, 2 do
			if column == 0 and row == 0 then
				continue
			end
			local center = Vector3.new(column * LOT_STEP, 0, row * LOT_STEP)
			if (column * 2 + row) % 3 == 0 then
				local width = cluster(visual, id, theme, random, center)
				block(center, width, width)
			else
				local width, depth = random:NextInteger(12, 17) * 2, random:NextInteger(12, 17) * 2
				building(visual, theme, random, center, width, depth)
				block(center, width, depth)
			end
		end
	end
	streetDetails(visual, id, theme, random)

	-- Skarpa dookoła, żeby nie było widać pustki.
	for side = 0, 3 do
		local turn = CFrame.Angles(0, side * math.pi / 2, 0)
		for i = -8, 8 do
			local height, thick = random:NextInteger(26, 46), random:NextInteger(12, 18)
			local at = turn * CFrame.new(i * 20, height / 2 - 2, -HALF - thick / 2)
			part(visual, "Cliff", Vector3.new(21, height, thick), at, theme.cliff:Lerp(theme.cap, random:NextNumber(0, 0.25)), theme.cliffMaterial)
			part(visual, "CliffCap", Vector3.new(21.6, 1.6, thick + 1), at * CFrame.new(0, height / 2, 0), theme.cap, theme.capMaterial)
		end
	end

	local function marker(parent: Instance, name: string, x: number, z: number)
		part(parent, name, Vector3.new(4, 1, 4), CFrame.new(x, 0.5, z), theme.trim).Transparency = 1
	end
	for i, at in { { -8, -8 }, { 8, -8 }, { -8, 8 }, { 8, 8 } } do
		marker(spawns, "Spawn" .. i, at[1], at[2])
	end
	marker(arena, "BossSpawn", 27, -27)
	return arena
end

-- Lobby ---------------------------------------------------------------------

function Fallback.lobby(): Folder
	local random = Random.new(11)
	local lobby = Instance.new("Folder")
	lobby.Name = "Lobby"
	local shell = folder(lobby, "Shell")
	local spawns = folder(lobby, "Spawns")
	local plastic = Enum.Material.Plastic

	local function tile(name: string, size: Vector3, at: CFrame, color: Color3): Part
		local result = part(shell, name, size, at, color, plastic)
		-- Gdy wariantu nie ma w MaterialService, zostaje zwykły plastik.
		result.MaterialVariant = "Studs"
		return result
	end

	local greens = { rgb(92, 190, 82), rgb(80, 174, 74) }
	for column = 0, 7 do
		for row = 0, 7 do
			solid(tile("Floor", Vector3.new(20, 4, 20), CFrame.new(column * 20 - 70, -2, row * 20 - 70), greens[(column + row) % 2 + 1]))
		end
	end
	tile("Path", Vector3.new(24, 0.2, 140), CFrame.identity, rgb(236, 204, 130))
	tile("Path", Vector3.new(120, 0.19, 24), CFrame.identity, rgb(236, 204, 130))
	disc(shell, "Plaza", 50, 0.24, CFrame.identity, rgb(248, 224, 160), plastic)
	disc(shell, "PlazaRing", 26, 0.28, CFrame.identity, rgb(74, 160, 240), plastic)
	disc(shell, "PlazaCore", 23, 0.32, CFrame.identity, rgb(248, 248, 255), plastic)

	-- Mur z dużych klocków w kolorach tęczy.
	local colors = { rgb(240, 74, 74), rgb(255, 158, 52), rgb(255, 214, 64), rgb(84, 200, 96), rgb(66, 156, 246), rgb(158, 98, 236) }
	for side = 0, 3 do
		local turn = CFrame.Angles(0, side * math.pi / 2, 0)
		for i = 0, 9 do
			local color = colors[(i + side) % #colors + 1]
			local at = turn * CFrame.new(i * 16 - 72, 0, -LOBBY_HALF + 2)
			solid(tile("Wall", Vector3.new(16, 8, 4), at * CFrame.new(0, 4, 0), color))
			tile("Merlon", Vector3.new(8, 3, 4), at * CFrame.new(0, 9.5, 0), color:Lerp(rgb(255, 255, 255), 0.25))
		end
		local corner = turn * CFrame.new(-LOBBY_HALF + 4, 0, -LOBBY_HALF + 4)
		solid(tile("Tower", Vector3.new(10, 18, 10), corner * CFrame.new(0, 9, 0), rgb(236, 240, 250)))
		tile("TowerRoof", Vector3.new(12, 3, 12), corner * CFrame.new(0, 19.5, 0), colors[side + 1])
		tile("TowerTip", Vector3.new(7, 3, 7), corner * CFrame.new(0, 22.5, 0), colors[side + 1])
	end

	-- Drzewa, latarnie i chmury.
	for _, spot in { { -62, -34 }, { 62, -34 }, { -62, 50 }, { 62, 50 }, { -46, 62 }, { 46, 62 }, { -26, 34 }, { 26, 34 } } do
		local at = CFrame.new(spot[1], 0, spot[2])
		local size = random:NextNumber(0.85, 1.15)
		solid(part(shell, "Trunk", Vector3.new(2.4, 8 * size, 2.4), at * CFrame.new(0, 4 * size, 0), rgb(134, 88, 54), plastic))
		tile("Leaves", Vector3.new(10, 4, 10) * size, at * CFrame.new(0, 9 * size, 0), rgb(60, 164, 70))
		tile("Leaves", Vector3.new(7.5, 3.5, 7.5) * size, at * CFrame.new(0, 12.5 * size, 0), rgb(82, 190, 84))
		tile("Leaves", Vector3.new(4, 3, 4) * size, at * CFrame.new(0, 15.5 * size, 0), rgb(116, 212, 102))
	end
	for _, spot in { { -17, -30 }, { 17, -30 }, { -34, 17 }, { 34, 17 } } do
		local at = CFrame.new(spot[1], 0, spot[2])
		solid(part(shell, "LampPost", Vector3.new(1, 10, 1), at * CFrame.new(0, 5, 0), rgb(56, 60, 84), plastic))
		local lamp = part(shell, "Lamp", Vector3.new(2.4, 2.4, 2.4), at * CFrame.new(0, 11, 0), rgb(255, 234, 160), Enum.Material.Neon)
		light(lamp, rgb(255, 226, 160), 26, 1)
	end
	for i = 0, 7 do
		local at = CFrame.Angles(0, i * math.pi / 4 + 0.3, 0) * CFrame.new(0, random:NextNumber(34, 50), -110)
		for _, puff in { { 0, 0, 20 }, { -11, -2, 14 }, { 11, -2, 14 } } do
			local cloud = part(shell, "Cloud", Vector3.new(puff[3], puff[3] * 0.45, 10), at * CFrame.new(puff[1], puff[2], 0), rgb(255, 255, 255), plastic)
			cloud.CastShadow = false
		end
	end

	-- Obracający się kryształ nad placem.
	local gem = Instance.new("Model")
	gem.Name = "Crystal"
	gem:SetAttribute("Spin", 40)
	gem:SetAttribute("Bob", 1)
	local core = part(gem, "Core", Vector3.new(4, 4, 4), CFrame.new(0, 15, 0) * CFrame.Angles(0.79, 0, 0.62), rgb(108, 236, 140), Enum.Material.Neon)
	local shellPart = part(gem, "Glass", Vector3.new(5.4, 5.4, 5.4), core.CFrame, rgb(170, 255, 190), Enum.Material.Glass)
	shellPart.Transparency = 0.5
	light(core, rgb(108, 236, 140), 24, 1.5)
	gem.PrimaryPart = core
	gem.Parent = lobby

	for i, at in { { -6, -6 }, { 6, -6 }, { -6, 6 }, { 6, 6 } } do
		part(spawns, "Spawn" .. i, Vector3.new(4, 1, 4), CFrame.new(at[1], 0.5, at[2]), rgb(255, 255, 255)).Transparency = 1
	end
	return lobby
end

-- Wyposażenie lobby -----------------------------------------------------------
-- `at` leży na podłodze pośrodku przedmiotu, przód (-Z) patrzy na graczy.

export type Item = {
	x: number, -- gdzie w lobby; 1 = połowa jego szerokości
	z: number,
	yaw: number,
	halfWidth: number,
	halfDepth: number,
	build: (parent: Instance, at: CFrame) -> (),
}

local ARENA_COLORS: { [string]: Color3 } =
	{ City = rgb(96, 204, 92), Frost = rgb(96, 206, 255), Inferno = rgb(255, 104, 48) }

function Fallback.portal(arenaId: string): Item
	local arena = Config.Arenas[arenaId]
	local color = ARENA_COLORS[arenaId] or rgb(170, 110, 240)
	local dark = color:Lerp(rgb(30, 30, 50), 0.55)
	return {
		x = (arena.order - 2) * 0.42,
		z = -0.76,
		yaw = math.pi,
		halfWidth = 7.5,
		halfDepth = 5,
		build = function(parent, at)
			local model = Instance.new("Model")
			model.Name = "Portal" .. arenaId
			local pad = solid(part(model, "PortalPad", Vector3.new(11, 0.4, 6.5), at * CFrame.new(0, 0.25, -1.5), color, Enum.Material.Neon))
			pad:SetAttribute("Arena", arenaId)
			part(model, "PadRim", Vector3.new(12.4, 0.36, 7.9), at * CFrame.new(0, 0.18, -1.5), dark, Enum.Material.Plastic)
			for _, x in { -6.25, 6.25 } do
				solid(part(model, "Pillar", Vector3.new(2.5, 14, 2.5), at * CFrame.new(x, 7, 3.5), dark, Enum.Material.Plastic))
				part(model, "PillarGlow", Vector3.new(0.6, 12, 0.3), at * CFrame.new(x, 7, 2.2), color, Enum.Material.Neon)
			end
			local gate = part(model, "PortalGate", Vector3.new(10, 12, 0.6), at * CFrame.new(0, 6, 3.5), color, Enum.Material.Neon)
			gate.Transparency = 0.35
			gate:SetAttribute("Arena", arenaId)
			light(gate, color, 20, 1.5)
			local sign = part(model, "Sign", Vector3.new(15, 3.6, 2.8), at * CFrame.new(0, 14, 3.5), dark, Enum.Material.Plastic)
			text(sign, string.upper(arena.name), rgb(255, 255, 255))
			model.Parent = parent
		end,
	}
end

local function panel(name: string, words: string, color: Color3, x: number, z: number): Item
	return {
		x = x,
		z = z,
		yaw = if x < 0 then -math.pi / 2 else math.pi / 2,
		halfWidth = 4,
		halfDepth = 4.5,
		build = function(parent, at)
			local model = Instance.new("Model")
			model.Name = "Pad" .. name
			local dark = color:Lerp(rgb(30, 30, 50), 0.5)
			local pad = solid(part(model, "Pad", Vector3.new(6.4, 0.4, 6.4), at * CFrame.new(0, 0.25, -0.9), color, Enum.Material.Neon))
			pad:SetAttribute("Panel", name)
			part(model, "PadRim", Vector3.new(7.6, 0.36, 7.6), at * CFrame.new(0, 0.18, -0.9), rgb(250, 250, 255), Enum.Material.Plastic)
			for _, side in { -3.2, 3.2 } do
				solid(part(model, "Post", Vector3.new(0.9, 9, 0.9), at * CFrame.new(side, 4.5, 3.6), dark, Enum.Material.Plastic))
			end
			text(part(model, "Sign", Vector3.new(8, 2.8, 1), at * CFrame.new(0, 8.4, 3.5), color, Enum.Material.Plastic), words, rgb(255, 255, 255))
			model.Parent = parent
		end,
	}
end

function Fallback.panels(): { Item }
	return {
		panel("Swords", "SWORDS", rgb(240, 78, 78), -0.72, -0.28),
		panel("Armors", "ARMOR", rgb(70, 150, 246), -0.72, 0.06),
		panel("Inventory", "INVENTORY", rgb(255, 158, 52), -0.72, 0.4),
		panel("Upgrades", "UPGRADES", rgb(90, 204, 100), 0.72, -0.28),
		panel("RobuxShop", "SHOP", rgb(164, 100, 240), 0.72, 0.06),
		panel("Daily", "FREE CHEST", rgb(255, 206, 56), 0.72, 0.4),
	}
end

function Fallback.boards(): { Item }
	local items: { Item } = {}
	for i, board in { "Waves", "Kills" } do
		table.insert(items, {
			x = (i - 1.5) * 0.5,
			z = 0.84,
			yaw = 0,
			halfWidth = 7,
			halfDepth = 1,
			build = function(parent, at)
				local model = Instance.new("Model")
				model.Name = "Board" .. board
				solid(part(model, "Frame", Vector3.new(14, 13, 1), at * CFrame.new(0, 6.5, 0.4), rgb(255, 206, 56), Enum.Material.Plastic))
				local screen = part(model, "Screen", Vector3.new(12.6, 11, 0.4), at * CFrame.new(0, 6.9, -0.2), rgb(36, 40, 66))
				screen:SetAttribute("Board", board)
				model.Parent = parent
			end,
		})
	end
	return items
end

return Fallback
