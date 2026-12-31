--!strict
--!native
--!optimize 2
-- Omijanie budynków: siatka 4 × 4 study i pole odległości od żywych graczy.
-- Bez obiektów Robloxa, tak jak Sim.
--
-- Wróg o promieniu r jest dla ścian kwadratem o boku 2r, więc wystarczy powiększyć
-- przeszkody o r i traktować go jak punkt. Każda klasa rozmiaru ma swoją siatkę.
-- Duży wróg, który nie ma dojścia do gracza, przechodzi do mniejszej klasy
-- (przeciska się), dzięki czemu wąski zaułek nie jest bezpieczną kryjówką.
local Config = require("./Config")

export type Obstacle = { minX: number, maxX: number, minZ: number, maxZ: number }
export type Target = { x: number, z: number, alive: boolean }

type Field = {
	time: number,
	cost: { number }, -- odległość węzła od gracza, math.huge = brak drogi
	parent: { number }, -- następny węzeł w stronę gracza, 0 = koniec
}
type Class = {
	radius: number,
	-- W każdej kratce najwyżej jeden węzeł; false = kratka zajęta.
	free: { boolean },
	x: { number },
	z: { number },
	-- Krawędzie węzła i to pozycje first[i] .. first[i + 1] - 1.
	first: { number },
	edgeTo: { number },
	edgeCost: { number },
	field: Field?,
}

local Navigation = {}
Navigation.__index = Navigation

local CELL = 4
local HALF = Config.ArenaHalfSize
local LIMIT = HALF - 2 -- dalej Sim i tak nie wpuszcza wrogów
local N = math.ceil(2 * HALF / CELL)
local RADII = { 1, 1.6, 2.7, 5 }
local EPS = 0.01
local COST_SCALE = 4
local REFRESH = 0.25
-- Gracz stojący na niskiej przeszkodzie (np. aucie) może z niej strzelać.
local MAX_EXIT = 8

local function cellOf(v: number): number
	return math.clamp((v + HALF) // CELL, 0, N - 1)
end

local function indexOf(x: number, z: number): number
	return cellOf(z) * N + cellOf(x) + 1
end

-- Siatka nie zmienia się między rundami, a jej budowa trwa: ta sama tabela
-- przeszkód daje tę samą siatkę, tylko ze świeżymi polami odległości.
local built: { [{ Obstacle }]: any } = setmetatable({}, { __mode = "k" }) :: any

function Navigation.new(obstacles: { Obstacle }): Navigation
	local known: Navigation? = built[obstacles]
	if known then
		local classes: { [number]: Class } = {}
		for class, grid in known.classes do
			local fresh = table.clone(grid)
			fresh.field = nil
			classes[class] = fresh
		end
		return setmetatable({ near = known.near, classes = classes, lastRefresh = -1 }, Navigation) :: any
	end
	local near: { { Obstacle } } = table.create(N * N)
	for i = 1, N * N do
		near[i] = {}
	end
	local grow = RADII[#RADII] + 0.5
	for _, o in obstacles do
		if o.maxX + grow >= -HALF and o.minX - grow <= HALF and o.maxZ + grow >= -HALF and o.minZ - grow <= HALF then
			for iz = cellOf(o.minZ - grow), cellOf(o.maxZ + grow) do
				for ix = cellOf(o.minX - grow), cellOf(o.maxX + grow) do
					table.insert(near[iz * N + ix + 1], o)
				end
			end
		end
	end
	local self = setmetatable({
		near = near,
		classes = {} :: { [number]: Class },
		lastRefresh = -1,
	}, Navigation)
	-- Od razu, żeby nie było przycięcia w środku rundy.
	for class = 1, #RADII do
		self.classes[class] = Navigation.buildClass(self :: any, class)
	end
	built[obstacles] = self
	return self :: any
end

export type Navigation = typeof(setmetatable(
	{} :: { near: { { Obstacle } }, classes: { [number]: Class }, lastRefresh: number },
	Navigation
))

function Navigation.classFor(radius: number): number
	for class, r in RADII do
		if radius <= r then
			return class
		end
	end
	return #RADII
end

-- Geometria ---------------------------------------------------------------

function Navigation.isClear(self: Navigation, class: number, x: number, z: number): boolean
	if math.abs(x) > LIMIT or math.abs(z) > LIMIT then
		return false
	end
	local r = RADII[class] - EPS
	for _, o in self.near[indexOf(x, z)] do
		if x > o.minX - r and x < o.maxX + r and z > o.minZ - r and z < o.maxZ + r then
			return false
		end
	end
	return true
end

-- Wywołuje kolejne kratki na odcinku i zapisuje je w `path`; zwraca ich liczbę.
local path: { number } = {}
local function walkCells(x1: number, z1: number, x2: number, z2: number): number
	local ix, iz = (x1 + HALF) // CELL, (z1 + HALF) // CELL
	local ex, ez = (x2 + HALF) // CELL, (z2 + HALF) // CELL
	local dx, dz = x2 - x1, z2 - z1
	local sx, sz = if dx > 0 then 1 else -1, if dz > 0 then 1 else -1
	local stepX, stepZ = math.abs(CELL / dx), math.abs(CELL / dz)
	local nextX = if dx == 0 then math.huge else ((ix + (if dx > 0 then 1 else 0)) * CELL - HALF - x1) / dx
	local nextZ = if dz == 0 then math.huge else ((iz + (if dz > 0 then 1 else 0)) * CELL - HALF - z1) / dz
	local count = 0
	for _ = 0, math.abs(ex - ix) + math.abs(ez - iz) do
		if ix >= 0 and ix < N and iz >= 0 and iz < N then
			count += 1
			path[count] = iz * N + ix + 1
		end
		if nextX < nextZ then
			nextX += stepX
			ix += sx
		else
			nextZ += stepZ
			iz += sz
		end
	end
	return count
end

-- Część odcinka (0..1) wewnątrz prostokąta; wejście >= wyjście oznacza brak.
local function clip(
	x: number,
	z: number,
	dx: number,
	dz: number,
	minX: number,
	maxX: number,
	minZ: number,
	maxZ: number
): (number, number)
	local enter, exit = 0, 1
	if dx == 0 then
		if x <= minX or x >= maxX then
			return 1, 0
		end
	else
		local a, b = (minX - x) / dx, (maxX - x) / dx
		enter, exit = math.max(enter, math.min(a, b)), math.min(exit, math.max(a, b))
	end
	if dz == 0 then
		if z <= minZ or z >= maxZ then
			return 1, 0
		end
	else
		local a, b = (minZ - z) / dz, (maxZ - z) / dz
		enter, exit = math.max(enter, math.min(a, b)), math.min(exit, math.max(a, b))
	end
	return enter, exit
end

-- Czy wróg danej klasy przejdzie po prostej.
function Navigation.isLineClear(self: Navigation, class: number, x1: number, z1: number, x2: number, z2: number): boolean
	local r = RADII[class] - EPS
	local dx, dz = x2 - x1, z2 - z1
	for i = 1, walkCells(x1, z1, x2, z2) do
		for _, o in self.near[path[i]] do
			local enter, exit = clip(x1, z1, dx, dz, o.minX - r, o.maxX + r, o.minZ - r, o.maxZ + r)
			if enter < exit then
				return false
			end
		end
	end
	return true
end

-- Jak daleko doleci pocisk, zanim trafi w budynek (najwyżej `range`).
function Navigation.rayLength(self: Navigation, x: number, z: number, dx: number, dz: number, range: number): number
	local best = 1
	for i = 1, walkCells(x, z, x + dx * range, z + dz * range) do
		for _, o in self.near[path[i]] do
			local enter, exit = clip(x, z, dx * range, dz * range, o.minX, o.maxX, o.minZ, o.maxZ)
			if enter < exit and enter < best then
				local inside = x > o.minX and x < o.maxX and z > o.minZ and z < o.maxZ
				if not inside or exit * range > MAX_EXIT then
					best = enter
				end
			end
		end
	end
	return if best == 1 then range else best * range
end

-- Najbliższe wolne miejsce tuż przy przeszkodach albo nil, gdy go nie ma.
function Navigation.pushOut(self: Navigation, class: number, x: number, z: number): (number?, number)
	x, z = math.clamp(x, -LIMIT, LIMIT), math.clamp(z, -LIMIT, LIMIT)
	if self:isClear(class, x, z) then
		return x, z
	end
	local r = RADII[class]
	local xs, zs = { x }, { z }
	for _, o in self.near[indexOf(x, z)] do
		table.insert(xs, o.minX - r)
		table.insert(xs, o.maxX + r)
		table.insert(zs, o.minZ - r)
		table.insert(zs, o.maxZ + r)
	end
	local bestX: number?, bestZ, best = nil, 0, math.huge
	for _, cx in xs do
		for _, cz in zs do
			local squared = (cx - x) ^ 2 + (cz - z) ^ 2
			if squared < best and self:isClear(class, cx, cz) then
				bestX, bestZ, best = cx, cz, squared
			end
		end
	end
	return bestX, bestZ
end

-- Siatka ------------------------------------------------------------------

-- Współrzędne warte sprawdzenia w kratce: środek, krawędzie przeszkód i środki
-- przejść między nimi. Dzięki nim siatka widzi też uliczki węższe niż kratka.
local function candidates(low: number, edges: { number }): { number }
	local from, to = math.max(low, -LIMIT), math.min(low + CELL, LIMIT)
	local result = { math.clamp(low + CELL / 2, from, to) }
	table.sort(edges)
	for i, edge in edges do
		if edge >= from and edge <= to then
			table.insert(result, edge)
		end
		local following = edges[i + 1]
		if following and following - edge < 2 * CELL then
			local middle = (edge + following) / 2
			if middle >= from and middle <= to then
				table.insert(result, middle)
			end
		end
	end
	return result
end

function Navigation.buildClass(self: Navigation, class: number): Class
	local r = RADII[class]
	local free, nx, nz = table.create(N * N, false), table.create(N * N, 0), table.create(N * N, 0)
	for iz = 0, N - 1 do
		for ix = 0, N - 1 do
			local i = iz * N + ix + 1
			local lowX, lowZ = ix * CELL - HALF, iz * CELL - HALF
			local xs, zs = {}, {}
			for _, o in self.near[i] do
				table.insert(xs, o.minX - r)
				table.insert(xs, o.maxX + r)
				table.insert(zs, o.minZ - r)
				table.insert(zs, o.maxZ + r)
			end
			local best = -math.huge
			local candidatesZ = candidates(lowZ, zs)
			for _, x in candidates(lowX, xs) do
				for _, z in candidatesZ do
					if self:isClear(class, x, z) then
						-- Lepiej dalej od ścian, a potem bliżej środka kratki.
						local room = 1.5
						for _, o in self.near[i] do
							local gapX = math.max(o.minX - r - x, x - o.maxX - r)
							local gapZ = math.max(o.minZ - r - z, z - o.maxZ - r)
							room = math.min(room, math.max(gapX, gapZ))
						end
						local off = math.abs(x - lowX - CELL / 2) + math.abs(z - lowZ - CELL / 2)
						local score = room - 0.1 * off
						if score > best then
							best = score
							free[i], nx[i], nz[i] = true, x, z
						end
					end
				end
			end
		end
	end

	local first, edgeTo, edgeCost = table.create(N * N + 1, 1), {}, {}
	for iz = 0, N - 1 do
		for ix = 0, N - 1 do
			local i = iz * N + ix + 1
			first[i] = #edgeTo + 1
			if free[i] then
				for jz = math.max(iz - 1, 0), math.min(iz + 1, N - 1) do
					for jx = math.max(ix - 1, 0), math.min(ix + 1, N - 1) do
						local j = jz * N + jx + 1
						if j ~= i and free[j] and self:isLineClear(class, nx[i], nz[i], nx[j], nz[j]) then
							local length = math.sqrt((nx[i] - nx[j]) ^ 2 + (nz[i] - nz[j]) ^ 2)
							table.insert(edgeTo, j)
							table.insert(edgeCost, math.max(1, math.round(length * COST_SCALE)))
						end
					end
				end
			end
		end
	end
	first[N * N + 1] = #edgeTo + 1
	return { radius = r, free = free, x = nx, z = nz, first = first, edgeTo = edgeTo, edgeCost = edgeCost, field = nil }
end

-- Woła visit(i, odległość) dla węzłów widocznych z punktu, w kratkach obok.
local function visibleNodes(self: Navigation, class: number, x: number, z: number, visit: (number, number) -> ())
	local grid = self.classes[class]
	local cx, cz = cellOf(x), cellOf(z)
	for ring = 1, 2 do
		local found = false
		for iz = math.max(cz - ring, 0), math.min(cz + ring, N - 1) do
			for ix = math.max(cx - ring, 0), math.min(cx + ring, N - 1) do
				local i = iz * N + ix + 1
				if grid.free[i] and self:isLineClear(class, x, z, grid.x[i], grid.z[i]) then
					found = true
					visit(i, math.sqrt((grid.x[i] - x) ^ 2 + (grid.z[i] - z) ^ 2))
				end
			end
		end
		if found then
			return
		end
	end
end

-- Punkt, do którego idzie wróg tej klasy, żeby dosięgnąć gracza (gracz może stać
-- bliżej ściany, niż wróg się zmieści). nil = ta klasa się nie dopcha.
function Navigation.goal(self: Navigation, class: number, target: Target): (number?, number)
	local x, z = self:pushOut(class, target.x, target.z)
	if x then
		if class == 1 then
			return x, z
		end
		local reach = RADII[class] + Config.Player.radius
		if (x - target.x) ^ 2 + (z - target.z) ^ 2 <= reach * reach then
			return x, z
		end
	elseif class == 1 then
		local grid = self.classes[1]
		local bestX: number?, bestZ, best = nil, 0, math.huge
		for i, free in grid.free do
			local squared = (grid.x[i] - target.x) ^ 2 + (grid.z[i] - target.z) ^ 2
			if free and squared < best then
				bestX, bestZ, best = grid.x[i], grid.z[i], squared
			end
		end
		return bestX, bestZ
	end
	return nil, 0
end

-- Pole odległości ---------------------------------------------------------

-- Kolejka kubełkowa Diala: koszty są całkowite, więc kopiec jest zbędny.
local head: { [number]: number } = {}
local entryNode: { number } = {}
local entryNext: { number } = {}

local function computeField(self: Navigation, class: number, targets: { [number]: Target }, time: number): Field
	local grid = self.classes[class]
	local old = grid.field
	local cost = if old then old.cost else table.create(N * N, math.huge)
	local parent = if old then old.parent else table.create(N * N, 0)
	for i = 1, N * N do
		cost[i] = math.huge
	end
	table.clear(head)
	local entries, pending = 0, 0

	local function push(node: number, value: number, from: number)
		if value < cost[node] then
			cost[node] = value
			parent[node] = from
			entries += 1
			pending += 1
			entryNode[entries] = node
			entryNext[entries] = head[value] or 0
			head[value] = entries
		end
	end

	for _, target in targets do
		if target.alive then
			local gx, gz = self:goal(class, target)
			if gx then
				visibleNodes(self, class, gx, gz, function(i, distance)
					push(i, math.round(distance * COST_SCALE), 0)
				end)
			end
		end
	end

	local first, edgeTo, edgeCost = grid.first, grid.edgeTo, grid.edgeCost
	local value = 0
	while pending > 0 do
		local entry = head[value] or 0
		while entry ~= 0 do
			pending -= 1
			local node = entryNode[entry]
			if cost[node] == value then
				for e = first[node], first[node + 1] - 1 do
					local other, total = edgeTo[e], value + edgeCost[e]
					if total < cost[other] then
						cost[other] = total
						parent[other] = node
						entries += 1
						pending += 1
						entryNode[entries] = other
						entryNext[entries] = head[total] or 0
						head[total] = entries
					end
				end
			end
			entry = entryNext[entry]
		end
		value += 1
	end

	local field = { time = time, cost = cost, parent = parent }
	grid.field = field
	return field
end

-- Odświeża najwyżej jedno pole na krok, żeby koszt się rozkładał.
local function fieldFor(self: Navigation, class: number, targets: { [number]: Target }, time: number): Field
	local field = self.classes[class].field
	if field then
		local age = time - field.time
		if age < REFRESH - 1e-6 or (self.lastRefresh == time and age < 2 * REFRESH) then
			return field
		end
	end
	self.lastRefresh = time
	return computeField(self, class, targets, time)
end

-- Następny punkt na drodze do gracza i długość drogi albo nil, gdy drogi nie ma.
function Navigation.route(
	self: Navigation,
	class: number,
	x: number,
	z: number,
	targets: { [number]: Target },
	time: number
): (number?, number, number)
	local field = fieldFor(self, class, targets, time)
	local grid = self.classes[class]
	local node, best = 0, math.huge
	visibleNodes(self, class, x, z, function(i, distance)
		local total = field.cost[i] / COST_SCALE + distance
		if total < best then
			node, best = i, total
		end
	end)
	if node == 0 then
		return nil, 0, 0
	end
	-- Ścinamy drogę do najdalszego węzła, do którego można dojść prosto.
	for _ = 1, 10 do
		local following = field.parent[node]
		if following == 0 or not self:isLineClear(class, x, z, grid.x[following], grid.z[following]) then
			break
		end
		node = following
	end
	return grid.x[node], grid.z[node], best
end

-- Losowy węzeł z drogą do gracza, oddalony od graczy o min..max; gdy takiego nie
-- ma, najdalszy dostępny (tylko dla najmniejszej klasy).
function Navigation.randomNode(
	self: Navigation,
	class: number,
	targets: { [number]: Target },
	time: number,
	min: number,
	max: number,
	random: () -> number
): (number?, number)
	local far: { number } = {}
	local farthest, farthestDistance = 0, -1
	for c = class, 1, -1 do
		local field = fieldFor(self, c, targets, time)
		local grid = self.classes[c]
		for i, cost in field.cost do
			if cost < math.huge then
				local distance = math.huge
				for _, target in targets do
					if target.alive then
						local dx, dz = target.x - grid.x[i], target.z - grid.z[i]
						distance = math.min(distance, math.sqrt(dx * dx + dz * dz))
					end
				end
				if distance >= min and distance <= max then
					table.insert(far, i)
				end
				if c == 1 and distance > farthestDistance then
					farthest, farthestDistance = i, distance
				end
			end
		end
		if #far > 0 then
			local i = far[math.floor(random() * #far) + 1]
			return grid.x[i], grid.z[i]
		end
	end
	if farthest == 0 then
		return nil, 0
	end
	return self.classes[1].x[farthest], self.classes[1].z[farthest]
end

return Navigation
