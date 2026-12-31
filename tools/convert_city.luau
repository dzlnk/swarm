-- Zamienia miasto z v1 (assets/Map.rbxmx) na arenę według docs/KONTRAKT.md.
-- `lune run tools/convert_city.luau [wejście] [wyjście]` z głównego folderu projektu.
-- Zbędne, gdy wątek mapy odda własne City.rbxmx.
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Instance = roblox.Instance
local Vector3, CFrame = roblox.Vector3, roblox.CFrame

local input = process.args[1] or "assets/Map.rbxmx"
local output = process.args[2] or "assets/arenas/City.rbxmx"
local HALF = 150
local BOSS_CLEARANCE = 9
local MARKERS = { Obstacles = true, Spawns = true, ZombieSpawns = true }

local map = roblox.deserializeModel(fs.readFile(input))[1]
assert(map and map:FindFirstChild("Obstacles") and map:FindFirstChild("Spawns"), `{input} nie wygląda na mapę v1`)

local arena = Instance.new("Folder")
arena.Name = "City"
local function folder(name: string)
	local result = Instance.new("Folder")
	result.Name = name
	result.Parent = arena
	return result
end
local ground, visual = folder("Ground"), folder("Visual")

for _, child in map:GetChildren() do
	if MARKERS[child.Name] then
		child.Parent = arena
		continue
	end
	child.Parent = visual
	for _, part in child:GetDescendants() do
		if not part:IsA("BasePart") then
			continue
		end
		part.Anchored = true
		if part.CanCollide then
			part.Parent = ground
		else
			part.CanTouch = false
			part.CanQuery = false
		end
	end
end
assert(#ground:GetChildren() > 0, "brak kolidującego podłoża")

for _, part in arena.Obstacles:GetChildren() do
	part.Transparency = 1
	part.CanCollide = true
	part.CanTouch = false
	part.CastShadow = false
end
for _, name in { "Spawns", "ZombieSpawns" } do
	local markers = arena:FindFirstChild(name)
	for _, part in if markers then markers:GetChildren() else {} do
		part.Transparency = 1
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
	end
end

-- Boss staje na osi miasta, jak najbliżej 40 studów od środka, z dala od przeszkód.
local function clearance(x: number, z: number): number
	local best = HALF - math.max(math.abs(x), math.abs(z))
	for _, part in arena.Obstacles:GetChildren() do
		local c, half = part.CFrame, part.Size / 2
		local halfX = math.abs(c.RightVector.X) * half.X + math.abs(c.LookVector.X) * half.Z
		local halfZ = math.abs(c.RightVector.Z) * half.X + math.abs(c.LookVector.Z) * half.Z
		best = math.min(best, math.max(math.abs(x - c.X) - halfX, math.abs(z - c.Z) - halfZ))
	end
	return best
end
local bossX, bossZ, bossScore = 0, 0, math.huge
for x = -60, 60, 2 do
	for z = -60, 60, 2 do
		local distance = math.sqrt(x * x + z * z)
		-- Woli północ (przed graczami, którzy patrzą w -Z) i środek ulicy.
		local score = math.abs(distance - 40) + math.abs(x) * 0.5 + (if z > 0 then 10 else 0)
		if score < bossScore and clearance(x, z) >= BOSS_CLEARANCE then
			bossX, bossZ, bossScore = x, z, score
		end
	end
end
assert(bossScore < math.huge, "nie ma wolnego miejsca dla bossa")
local boss = Instance.new("Part")
boss.Name = "BossSpawn"
boss.Size = Vector3.new(4, 1, 4)
boss.CFrame = CFrame.new(bossX, 0.5, bossZ) * CFrame.Angles(0, math.pi, 0)
boss.Anchored = true
boss.Transparency = 1
boss.CanCollide = false
boss.CanTouch = false
boss.CanQuery = false
boss.CastShadow = false
boss.Parent = arena

local parts = 0
for _, item in arena:GetDescendants() do
	parts += if item:IsA("BasePart") then 1 else 0
end
assert(parts <= 4000, `{parts} części, limit to 4000`)
fs.writeFile(output, roblox.serializeModel({ arena }, true))
print(`{output}: {parts} części, przeszkód {#arena.Obstacles:GetChildren()}, boss ({bossX}, {bossZ})`)
