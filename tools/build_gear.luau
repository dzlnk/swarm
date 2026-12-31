-- Buduje assets/Gear.rbxmx: miecze i zbroje z src/shared/Items.luau.
-- `lune run tools/build_gear.luau [wyjście]` z głównego folderu projektu.
-- Miecz: środek Handle = chwyt, ostrze w +Y, płaz zwrócony w ±Z, krawędź tnąca w -X.
-- Zbroja: przód -Z, prawa ręka +X; atrybut `On` = część ciała, pozycja względem Body_<część>.
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local Items = require("../src/shared/Items")

local Instance = roblox.Instance
local Vector3, CFrame, Color3, Enum = roblox.Vector3, roblox.CFrame, roblox.Color3, roblox.Enum

type V3 = { number }

local MAX_SWORD, MAX_ARMOR = 16, 24
local GRIP = 1.3
local MAX_LENGTH = 6
-- Zakryta cała góra głowy: GearView chowa włosy i czapki.
local FULL_HELMET: { [string]: boolean } =
	{ riot = true, hazmat = true, titan = true, fur = true, wendigo = true, obsidian = true, dragon = true, reaper = true }

-- R15 o standardowych rozmiarach: rozmiar i środek w pozycji stojącej (stopy na y = 0).
local BODY: { [string]: { V3 } } = {
	Head = { { 1.2, 1.2, 1.2 }, { 0, 4.6, 0 } },
	UpperTorso = { { 2, 1.6, 1 }, { 0, 3.2, 0 } },
	LowerTorso = { { 2, 0.4, 1 }, { 0, 2.2, 0 } },
}
for side, x in { Right = 1, Left = -1 } do
	BODY[side .. "UpperArm"] = { { 1, 1.169, 1 }, { 1.5 * x, 3.369, 0 } }
	BODY[side .. "LowerArm"] = { { 1, 1.052, 1 }, { 1.5 * x, 2.776, 0 } }
	BODY[side .. "Hand"] = { { 1, 0.3, 1 }, { 1.5 * x, 2.15, 0 } }
	BODY[side .. "UpperLeg"] = { { 1, 1.217, 1 }, { 0.5 * x, 1.579, 0 } }
	BODY[side .. "LowerLeg"] = { { 1, 1.193, 1 }, { 0.5 * x, 0.799, 0 } }
	BODY[side .. "Foot"] = { { 1, 0.3, 1 }, { 0.5 * x, 0.15, 0 } }
end

local model: any = nil -- budowany model
local on: string? = nil -- część ciała (zbroje)
local mirror = 1 -- -1 odbija lewą stronę

local function color(hex: string)
	local n = tonumber(string.sub(hex, 2), 16) :: number
	return Color3.fromRGB(n // 65536, n // 256 % 256, n % 256)
end

local function finish(part: any, name: string, size: V3, cframe: any, hex: string, material: string, alpha: number?)
	part.Name = name
	part.Size = Vector3.new(size[1], size[2], size[3])
	if on then
		local at = BODY[on][2]
		cframe = CFrame.new(at[1], at[2], at[3]) * cframe
		part:SetAttribute("On", on)
	end
	part.CFrame = cframe
	part.Color = color(hex)
	part.Material = (Enum.Material :: any)[material]
	part.Transparency = alpha or 0
	part.Anchored = false
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.Massless = true
	part.CastShadow = material ~= "Neon" and (alpha or 0) < 0.5 and math.max(size[1], size[2], size[3]) > 0.6
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = model
	return part
end

local function frame(pos: V3, rot: V3?)
	local r = rot or { 0, 0, 0 }
	return CFrame.new(pos[1] * mirror, pos[2], pos[3])
		* CFrame.Angles(math.rad(r[1]), math.rad(r[2]) * mirror, math.rad(r[3]) * mirror)
end

local function box(size: V3, pos: V3, hex: string, material: string, rot: V3?, alpha: number?)
	return finish(Instance.new("Part"), "Box", size, frame(pos, rot), hex, material, alpha)
end

local function ball(d: number, pos: V3, hex: string, material: string, alpha: number?)
	local part = finish(Instance.new("Part"), "Ball", { d, d, d }, frame(pos), hex, material, alpha)
	part.Shape = Enum.PartType.Ball
	return part
end

-- Walec; bez obrotu jego oś biegnie wzdłuż X.
local function cyl(d: number, length: number, pos: V3, hex: string, material: string, rot: V3?, alpha: number?)
	local part = finish(Instance.new("Part"), "Cylinder", { length, d, d }, frame(pos, rot), hex, material, alpha)
	part.Shape = Enum.PartType.Cylinder
	return part
end

-- Trójkąt prostokątny w płaszczyźnie XY: `pos` to kąt prosty, shape = {dx, dy, grubość}.
local function tri(shape: V3, pos: V3, hex: string, material: string, rot: V3?, alpha: number?)
	local dx, dy = shape[1] * mirror, shape[2]
	local sx, sy = math.sign(dx), math.sign(dy)
	local cframe = frame(pos, rot) * CFrame.new(dx / 2, dy / 2, 0, 0, 0, -sx, 0, sy, 0, sx * sy, 0, 0)
	return finish(Instance.new("WedgePart"), "Wedge", { shape[3], math.abs(dy), math.abs(dx) }, cframe, hex, material, alpha)
end

-- Szpic z dwóch klinów: shape = {szerokość, wysokość, grubość}, `pos` to środek podstawy.
local function peak(shape: V3, pos: V3, hex: string, material: string, rot: V3?, alpha: number?)
	tri({ shape[1] / 2, shape[2], shape[3] }, pos, hex, material, rot, alpha)
	tri({ -shape[1] / 2, shape[2], shape[3] }, pos, hex, material, rot, alpha)
end

local function both(name: string, build: () -> ())
	for side, sign in { Right = 1, Left = -1 } do
		on, mirror = side .. name, sign
		build()
	end
	mirror = 1
end
-- Obie strony tej samej części (np. rogi hełmu).
local function twice(build: () -> ())
	for _, sign in { 1, -1 } do
		mirror = sign
		build()
	end
	mirror = 1
end

local Swords: { [string]: () -> () } = {}
local Armors: { [string]: () -> () } = {}

local function grip(hex: string, material: string, width: number?)
	local w = width or 0.3
	local part = box({ w, GRIP, w }, { 0, 0, 0 }, hex, material)
	part.Name = "Handle"
	model.PrimaryPart = part
	return part
end

function Swords.wood()
	grip("#6b4426", "Wood")
	box({ 0.36, 0.14, 0.36 }, { 0, -0.3, 0 }, "#d8c08a", "Fabric", { 0, 0, 8 })
	box({ 0.36, 0.14, 0.36 }, { 0, 0.05, 0 }, "#d8c08a", "Fabric", { 0, 0, -8 })
	box({ 0.42, 0.24, 0.42 }, { 0, -0.74, 0 }, "#55351d", "Wood")
	box({ 1.35, 0.26, 0.4 }, { 0, 0.76, 0 }, "#7d4f2b", "Wood", { 0, 0, 4 })
	box({ 0.58, 2.3, 0.2 }, { 0, 1.95, 0 }, "#c08a4e", "WoodPlanks")
	peak({ 0.58, 0.55, 0.2 }, { 0, 3.1, 0 }, "#c08a4e", "WoodPlanks")
	box({ 0.14, 2.1, 0.26 }, { 0, 1.9, 0 }, "#a06d39", "Wood")
	box({ 0.66, 0.3, 0.28 }, { 0, 2.35, 0 }, "#e6d5ae", "Fabric", { 0, 0, 14 })
	cyl(0.12, 0.46, { 0.42, 0.78, 0 }, "#9aa1ab", "Metal", { 0, 90, 0 })
	cyl(0.12, 0.46, { -0.42, 0.74, 0 }, "#9aa1ab", "Metal", { 0, 90, 0 })
end

function Swords.iron()
	grip("#5a3a26", "Leather")
	box({ 0.35, 0.1, 0.35 }, { 0, -0.2, 0 }, "#3c2618", "Leather")
	box({ 0.35, 0.1, 0.35 }, { 0, 0.2, 0 }, "#3c2618", "Leather")
	ball(0.46, { 0, -0.82, 0 }, "#7b818b", "Metal")
	box({ 1.3, 0.24, 0.36 }, { 0, 0.77, 0 }, "#6b717b", "Metal")
	box({ 0.2, 0.36, 0.42 }, { 0.65, 0.77, 0 }, "#858c97", "Metal")
	box({ 0.2, 0.36, 0.42 }, { -0.65, 0.77, 0 }, "#858c97", "Metal")
	box({ 0.6, 2.5, 0.12 }, { 0, 2.1, 0 }, "#b9c0ca", "Metal")
	peak({ 0.6, 0.65, 0.12 }, { 0, 3.35, 0 }, "#b9c0ca", "Metal")
	box({ 0.16, 2.2, 0.16 }, { 0, 1.95, 0 }, "#7d848f", "Metal", { 0, 45, 0 })
end

function Swords.steel()
	grip("#26344f", "Leather")
	box({ 0.36, 0.1, 0.36 }, { 0, 0, 0 }, "#c9d2de", "Metal")
	ball(0.4, { 0, -0.86, 0 }, "#3f8cff", "SmoothPlastic")
	box({ 0.44, 0.16, 0.44 }, { 0, -0.66, 0 }, "#aab4c2", "Metal")
	box({ 0.62, 0.4, 0.42 }, { 0, 0.82, 0 }, "#8f9aaa", "Metal")
	twice(function()
		box({ 0.62, 0.2, 0.3 }, { 0.55, 0.86, 0 }, "#aab4c2", "Metal", { 0, 0, 14 })
		tri({ -0.26, 0.42, 0.3 }, { 0.92, 0.94, 0 }, "#c9d2de", "Metal", { 0, 0, 8 })
	end)
	box({ 0.76, 2.6, 0.1 }, { 0, 2.3, 0 }, "#e3eaf3", "Metal")
	peak({ 0.76, 0.95, 0.1 }, { 0, 3.6, 0 }, "#e3eaf3", "Metal")
	box({ 0.24, 2.7, 0.24 }, { 0, 2.35, 0 }, "#94a4bb", "Metal", { 0, 45, 0 })
	box({ 0.24, 0.24, 0.46 }, { 0, 0.82, 0 }, "#3f8cff", "SmoothPlastic", { 0, 0, 45 })
end

function Swords.butcher()
	grip("#4a2c1c", "Wood", 0.34)
	box({ 0.4, 0.16, 0.4 }, { 0, -0.35, 0 }, "#b8a27a", "Fabric", { 0, 0, 9 })
	box({ 0.4, 0.16, 0.4 }, { 0, 0.25, 0 }, "#b8a27a", "Fabric", { 0, 0, -9 })
	cyl(0.56, 0.2, { 0, -0.86, 0 }, "#7e8792", "Metal", { 0, 90, 0 })
	box({ 0.54, 0.34, 0.44 }, { 0, 0.8, 0 }, "#363b44", "Metal")
	-- Tasak: ciemny płaz, jasna krawędź w -X, zęby na grzbiecie.
	box({ 1.2, 2.7, 0.18 }, { -0.22, 2.25, 0 }, "#59616d", "DiamondPlate")
	box({ 0.34, 2.9, 0.1 }, { -0.98, 2.2, 0 }, "#dfe5ec", "Metal")
	tri({ -1.36, 0.55, 0.18 }, { 0.38, 3.59, 0 }, "#59616d", "DiamondPlate")
	cyl(0.4, 0.24, { 0.02, 3.18, 0 }, "#16181c", "SmoothPlastic", { 0, 90, 0 })
	for i = 0, 2 do
		tri({ 0.3, 0.42, 0.16 }, { 0.38, 1.35 + i * 0.75, 0 }, "#363b44", "Metal")
	end
	box({ 0.5, 0.62, 0.2 }, { -0.78, 2.75, 0 }, "#b3202c", "SmoothPlastic")
	box({ 0.24, 0.5, 0.2 }, { -0.66, 2.25, 0 }, "#b3202c", "SmoothPlastic")
	box({ 0.18, 0.4, 0.2 }, { -0.98, 2.3, 0 }, "#8c1420", "SmoothPlastic")
end

function Swords.toxic()
	grip("#1f2a22", "Rubber")
	box({ 0.37, 0.12, 0.37 }, { 0, -0.15, 0 }, "#7dff3a", "Neon")
	peak({ 0.4, 0.45, 0.3 }, { 0, -0.65, 0 }, "#3a4a3c", "Metal", { 180, 0, 0 })
	-- Fiolka z trucizną w jelcu.
	cyl(0.46, 0.9, { 0, 0.88, 0 }, "#7dff3a", "Neon")
	box({ 0.24, 0.58, 0.58 }, { 0.52, 0.88, 0 }, "#2c3a2f", "Metal")
	box({ 0.24, 0.58, 0.58 }, { -0.52, 0.88, 0 }, "#2c3a2f", "Metal")
	box({ 0.72, 2.3, 0.14 }, { 0, 2.3, 0 }, "#35513a", "Metal")
	tri({ -0.72, 1.15, 0.14 }, { 0.36, 3.45, 0 }, "#35513a", "Metal")
	box({ 0.16, 2.6, 0.2 }, { 0.06, 2.4, 0 }, "#7dff3a", "Neon")
	box({ 0.1, 2.25, 0.08 }, { -0.4, 2.28, 0 }, "#b9ff7a", "Neon")
	for i = 0, 2 do
		tri({ 0.28, 0.5, 0.14 }, { 0.36, 1.4 + i * 0.72, 0 }, "#24382a", "Metal")
	end
	ball(0.26, { -0.42, 1.12, 0 }, "#7dff3a", "Neon")
	ball(0.2, { -0.3, 3.36, 0 }, "#7dff3a", "Neon")
end

function Swords.plague()
	grip("#2a2130", "Leather", 0.32)
	box({ 0.24, 0.9, 0.24 }, { 0, -1, 0 }, "#4d3b2a", "Wood")
	peak({ 0.34, 0.4, 0.24 }, { 0, -1.4, 0 }, "#d9d2b4", "SmoothPlastic", { 180, 0, 0 })
	box({ 0.24, 3.2, 0.24 }, { 0, 2.2, 0 }, "#4d3b2a", "Wood")
	box({ 0.34, 0.2, 0.34 }, { 0, 1.6, 0 }, "#9dff3c", "Neon")
	-- Czaszka na złączu.
	box({ 0.66, 0.62, 0.6 }, { 0, 3.85, 0 }, "#e4dcc0", "SmoothPlastic")
	box({ 0.42, 0.26, 0.5 }, { -0.04, 3.45, 0 }, "#cfc6a6", "SmoothPlastic")
	box({ 0.46, 0.16, 0.64 }, { 0, 3.86, 0 }, "#9dff3c", "Neon")
	-- Zakrzywione ostrze.
	box({ 1.3, 0.72, 0.14 }, { -0.82, 4.11, 0 }, "#46604f", "Metal", { 0, 0, 8 })
	box({ 1.3, 0.62, 0.13 }, { -1.76, 3.66, 0 }, "#46604f", "Metal", { 0, 0, 30 })
	tri({ -1.35, 0.62, 0.12 }, { -1.88, 3.29, 0 }, "#46604f", "Metal", { 0, 0, 54 })
	box({ 1.1, 0.12, 0.17 }, { -0.7, 3.75, 0 }, "#9dff3c", "Neon", { 0, 0, 8 })
	box({ 1, 0.12, 0.16 }, { -1.46, 3.58, 0 }, "#9dff3c", "Neon", { 0, 0, 30 })
	box({ 1.25, 0.1, 0.15 }, { -2.2, 2.85, 0 }, "#9dff3c", "Neon", { 0, 0, 54 })
	tri({ 0.75, 0.62, 0.14 }, { 0.3, 3.75, 0 }, "#46604f", "Metal", { 0, 0, 10 })
end

function Swords.frost()
	grip("#2b4a78", "Leather")
	box({ 0.36, 0.12, 0.36 }, { 0, 0, 0 }, "#e8f6ff", "SmoothPlastic")
	box({ 0.4, 0.4, 0.4 }, { 0, -0.84, 0 }, "#6fd8ff", "Neon", { 45, 0, 45 })
	box({ 0.6, 0.36, 0.44 }, { 0, 0.82, 0 }, "#e8f6ff", "SmoothPlastic")
	twice(function()
		tri({ 0.75, 0.36, 0.3 }, { 0.26, 0.72, 0 }, "#9fdcff", "Ice", { 0, 0, 12 })
	end)
	box({ 0.6, 2.2, 0.16 }, { 0, 2.1, 0 }, "#8fd6ff", "Ice")
	peak({ 0.6, 1.2, 0.16 }, { 0, 3.2, 0 }, "#c9efff", "Ice")
	box({ 0.16, 2.9, 0.16 }, { 0, 2.4, 0 }, "#4fd0ff", "Neon", { 0, 45, 0 })
	tri({ 0.5, 1.05, 0.2 }, { 0.14, 1.3, 0 }, "#c9efff", "Ice", { 0, 0, -24 })
	tri({ 0.44, 0.95, 0.2 }, { 0.14, 2.25, 0 }, "#e8f9ff", "Ice", { 0, 0, -24 })
	tri({ -0.48, 1, 0.2 }, { -0.14, 1.75, 0 }, "#e8f9ff", "Ice", { 0, 0, 24 })
	tri({ -0.4, 0.85, 0.2 }, { -0.14, 2.65, 0 }, "#c9efff", "Ice", { 0, 0, 24 })
end

function Swords.glacier()
	grip("#1c2f5e", "Leather", 0.32)
	box({ 0.5, 0.5, 0.5 }, { 0, -0.88, 0 }, "#36b6ff", "Neon", { 45, 0, 45 })
	box({ 0.9, 0.42, 0.56 }, { 0, 0.88, 0 }, "#24407c", "Metal")
	twice(function()
		peak({ 0.42, 1.15, 0.34 }, { 0.36, 0.86, 0 }, "#79cfff", "Ice", { 0, 0, -62 })
	end)
	-- Wielki kryształ: szeroka bryła, jaśniejszy grzbiet, świecący rdzeń.
	box({ 1.1, 2.2, 0.2 }, { 0, 2.2, 0 }, "#4fa9ea", "Ice")
	tri({ 0.55, 1.5, 0.2 }, { 0, 3.3, 0 }, "#79cfff", "Ice")
	tri({ -0.55, 1.05, 0.2 }, { 0, 3.3, 0 }, "#4fa9ea", "Ice")
	box({ 0.36, 2.7, 0.36 }, { 0, 2.35, 0 }, "#d6f5ff", "Ice", { 0, 45, 0 })
	box({ 0.1, 2.3, 0.6 }, { 0, 2.2, 0 }, "#36b6ff", "Neon")
	tri({ 0.44, 1.3, 0.26 }, { 0.26, 1.6, 0 }, "#b5e8ff", "Ice", { 0, 0, -24 })
	tri({ -0.44, 1.3, 0.26 }, { -0.26, 2.1, 0 }, "#b5e8ff", "Ice", { 0, 0, 24 })
	box({ 0.34, 0.34, 0.64 }, { 0, 0.88, 0 }, "#36b6ff", "Neon", { 0, 0, 45 })
	tri({ -0.36, 0.95, 0.24 }, { -0.3, 1.15, 0 }, "#d6f5ff", "Ice", { 0, 0, 28 })
end

function Swords.yeti()
	grip("#3a5a80", "Leather", 0.32)
	box({ 0.38, 0.12, 0.38 }, { 0, 0.1, 0 }, "#e9dcb8", "SmoothPlastic")
	peak({ 0.36, 0.55, 0.3 }, { 0, -0.65, 0 }, "#efe4c6", "SmoothPlastic", { 180, 0, 0 })
	-- Futrzany jelec z pazurami.
	box({ 0.95, 0.5, 0.72 }, { 0, 0.95, 0 }, "#f3f8ff", "Fabric", { 0, 0, 6 })
	box({ 0.8, 0.44, 0.84 }, { 0.05, 1.12, 0 }, "#cfe2f5", "Fabric", { 0, 0, -10 })
	tri({ 0.7, 0.3, 0.26 }, { 0.42, 0.86, 0 }, "#2f3f5a", "SmoothPlastic", { 0, 0, 24 })
	tri({ -0.7, 0.3, 0.26 }, { -0.42, 0.86, 0 }, "#2f3f5a", "SmoothPlastic", { 0, 0, -24 })
	-- Kieł wygięty w stronę cięcia.
	box({ 0.86, 1.1, 0.42 }, { 0.06, 1.75, 0 }, "#e9dcb8", "SmoothPlastic", { 0, 0, -8 })
	box({ 0.72, 1.05, 0.36 }, { 0.12, 2.65, 0 }, "#efe4c6", "SmoothPlastic", { 0, 0, 4 })
	box({ 0.56, 0.95, 0.3 }, { 0.02, 3.45, 0 }, "#f7efd8", "SmoothPlastic", { 0, 0, 18 })
	tri({ -0.52, 1.15, 0.24 }, { 0.08, 3.98, 0 }, "#fffaf0", "SmoothPlastic", { 0, 0, 32 })
	box({ 0.9, 0.16, 0.48 }, { 0.08, 2.2, 0 }, "#4fd0ff", "Neon", { 0, 0, -4 })
	box({ 0.72, 0.12, 0.4 }, { 0.08, 3.08, 0 }, "#4fd0ff", "Neon", { 0, 0, 10 })
	box({ 0.12, 0.7, 0.48 }, { 0.06, 1.72, 0 }, "#4fd0ff", "Neon", { 0, 0, -8 })
end

function Swords.aurora()
	grip("#e9ecff", "SmoothPlastic", 0.28)
	box({ 0.35, 0.14, 0.35 }, { 0, 0, 0 }, "#b48cff", "Neon")
	box({ 0.36, 0.36, 0.36 }, { 0, -0.86, 0 }, "#ff7ad9", "Neon", { 45, 0, 45 })
	-- Skrzydła jelca.
	twice(function()
		tri({ 1.15, 0.5, 0.2 }, { 0.12, 0.72, 0 }, "#f4f6ff", "SmoothPlastic", { 0, 0, 24 })
		tri({ 0.8, 0.34, 0.26 }, { 0.12, 0.98, 0 }, "#b9c4f0", "SmoothPlastic", { 0, 0, 40 })
	end)
	box({ 0.4, 0.4, 0.44 }, { 0, 0.92, 0 }, "#58ffd0", "Neon", { 0, 0, 45 })
	-- Zorza: cztery świecące pasma w srebrnej oprawie.
	box({ 0.56, 0.85, 0.16 }, { 0, 1.62, 0 }, "#10f07c", "Neon")
	box({ 0.56, 0.85, 0.16 }, { 0, 2.47, 0 }, "#1c9dff", "Neon")
	box({ 0.56, 0.85, 0.16 }, { 0, 3.32, 0 }, "#7a35ff", "Neon")
	peak({ 0.56, 1.15, 0.16 }, { 0, 3.745, 0 }, "#ff35b0", "Neon")
	box({ 0.16, 2.9, 0.16 }, { 0, 2.55, 0 }, "#f4f6ff", "SmoothPlastic", { 0, 45, 0 })
	twice(function()
		box({ 0.1, 2.5, 0.22 }, { 0.33, 2.45, 0 }, "#f4f6ff", "SmoothPlastic")
	end)
end

function Swords.lava()
	grip("#2a1a18", "Leather", 0.32)
	box({ 0.39, 0.12, 0.39 }, { 0, 0, 0 }, "#ff6a1a", "Neon")
	box({ 0.5, 0.42, 0.46 }, { 0, -0.84, 0 }, "#2d2628", "Basalt", { 0, 0, 45 })
	box({ 1.5, 0.4, 0.5 }, { 0, 0.88, 0 }, "#2d2628", "Basalt", { 0, 0, 4 })
	box({ 1.1, 0.12, 0.56 }, { 0, 0.88, 0 }, "#ff6a1a", "Neon", { 0, 0, 4 })
	-- Bazaltowe bryły rozdzielone lawą.
	box({ 0.62, 2.9, 0.16 }, { 0, 2.5, 0 }, "#ff6a1a", "Neon")
	box({ 0.95, 0.72, 0.26 }, { 0.04, 1.5, 0 }, "#352c2e", "Basalt", { 0, 0, 7 })
	box({ 0.88, 0.72, 0.26 }, { -0.06, 2.36, 0 }, "#2a2224", "Basalt", { 0, 0, -9 })
	box({ 0.8, 0.66, 0.26 }, { 0.05, 3.2, 0 }, "#352c2e", "Basalt", { 0, 0, 8 })
	peak({ 0.72, 1.15, 0.24 }, { 0, 3.72, 0 }, "#2a2224", "Basalt")
	box({ 0.1, 0.95, 0.3 }, { 0.1, 2.35, 0 }, "#ffb02e", "Neon", { 0, 0, 28 })
	box({ 0.09, 0.7, 0.3 }, { -0.08, 3.22, 0 }, "#ffb02e", "Neon", { 0, 0, -30 })
	box({ 0.09, 0.7, 0.3 }, { -0.06, 1.52, 0 }, "#ffb02e", "Neon", { 0, 0, -26 })
	box({ 0.08, 0.7, 0.28 }, { 0, 4.05, 0 }, "#ffb02e", "Neon", { 0, 0, 8 })
end

function Swords.demon()
	grip("#1a1015", "Leather", 0.32)
	peak({ 0.4, 0.6, 0.3 }, { 0, -0.65, 0 }, "#c8202f", "Metal", { 180, 0, 0 })
	-- Oko w jelcu i skrzydła nietoperza.
	box({ 0.64, 0.64, 0.46 }, { 0, 0.98, 0 }, "#2a141b", "Metal", { 0, 0, 45 })
	ball(0.56, { 0, 0.98, 0 }, "#ffd02e", "Neon")
	box({ 0.1, 0.42, 0.62 }, { 0, 0.98, 0 }, "#120609", "SmoothPlastic")
	twice(function()
		tri({ 1.25, 0.62, 0.16 }, { 0.3, 0.78, 0 }, "#8d1524", "Metal", { 0, 0, 22 })
		tri({ 0.3, 0.85, 0.2 }, { 0.42, 1.2, 0 }, "#2a141b", "Metal", { 0, 0, -20 })
	end)
	box({ 0.7, 2.5, 0.16 }, { 0, 2.6, 0 }, "#241219", "Metal")
	peak({ 0.7, 1.2, 0.16 }, { 0, 3.85, 0 }, "#241219", "Metal")
	box({ 0.18, 3.1, 0.18 }, { 0, 2.95, 0 }, "#ff2438", "Neon", { 0, 45, 0 })
	tri({ 0.42, -0.75, 0.16 }, { 0.32, 3.6, 0 }, "#c8202f", "Metal")
	tri({ -0.42, -0.75, 0.16 }, { -0.32, 3.1, 0 }, "#c8202f", "Metal")
end

function Swords.hellfire()
	grip("#3a1410", "Leather", 0.32)
	box({ 0.4, 0.14, 0.4 }, { 0, 0, 0 }, "#ffc23d", "Metal")
	box({ 0.44, 0.44, 0.44 }, { 0, -0.88, 0 }, "#ff5a14", "Neon", { 45, 0, 45 })
	box({ 0.86, 0.42, 0.54 }, { 0, 0.88, 0 }, "#e0992a", "Metal")
	twice(function()
		tri({ 0.8, 0.55, 0.3 }, { 0.4, 0.68, 0 }, "#ffc23d", "Metal", { 0, 0, 20 })
	end)
	-- Płomień: czerwony obrys, pomarańczowy środek, żółty rdzeń.
	peak({ 1.05, 3.9, 0.12 }, { 0, 1.1, 0 }, "#ff3a12", "Neon")
	peak({ 0.62, 3.1, 0.2 }, { 0, 1.1, 0 }, "#ff9a1f", "Neon")
	tri({ 0.5, 1.15, 0.12 }, { 0.16, 1.25, 0 }, "#ff3a12", "Neon", { 0, 0, -20 })
	tri({ -0.5, 1.2, 0.12 }, { -0.12, 1.7, 0 }, "#ff3a12", "Neon", { 0, 0, 20 })
	tri({ 0.4, 1.05, 0.12 }, { 0.05, 2.4, 0 }, "#ff3a12", "Neon", { 0, 0, -18 })
	tri({ -0.34, 0.95, 0.12 }, { -0.02, 3, 0 }, "#ff3a12", "Neon", { 0, 0, 16 })
	box({ 0.16, 2.3, 0.16 }, { 0, 2.2, 0 }, "#2a1210", "Metal", { 0, 45, 0 })
end

function Swords.apocalypse()
	grip("#1b1420", "Leather", 0.34)
	box({ 0.5, 0.5, 0.5 }, { 0, -0.92, 0 }, "#ff2a55", "Neon", { 45, 0, 45 })
	-- Jelec: korona z rogami wokół rdzenia.
	twice(function()
		tri({ 1.3, 0.5, 0.36 }, { 0.2, 0.7, 0 }, "#f2b632", "Metal", { 0, 0, 14 })
		tri({ -0.42, 1.15, 0.26 }, { 1.12, 1, 0 }, "#f2b632", "Metal", { 0, 0, -10 })
	end)
	ball(0.74, { 0, 1, 0 }, "#ff2a55", "Neon")
	-- Rozszczepione ostrze z energią w środku.
	box({ 0.34, 3.6, 0.1 }, { 0, 2.95, 0 }, "#ff2a55", "Neon")
	twice(function()
		box({ 0.42, 2.6, 0.24 }, { 0.34, 2.6, 0 }, "#1d1826", "Metal")
		tri({ 0.42, 1.35, 0.24 }, { 0.13, 3.9, 0 }, "#1d1826", "Metal")
		tri({ 0.4, -2.7, 0.28 }, { 0.5, 3.95, 0 }, "#f2b632", "Metal")
	end)
	peak({ 0.3, 0.75, 0.12 }, { 0, 4.72, 0 }, "#ffd9e0", "Neon")
end

function Armors.cloth()
	local main, dark, light = "#7e5a62", "#5d4149", "#a98189"
	on = "UpperTorso"
	box({ 2.08, 1.64, 1.08 }, { 0, 0, 0 }, main, "Fabric")
	box({ 1.2, 0.5, 0.16 }, { 0, -0.5, -0.56 }, dark, "Fabric")
	box({ 0.07, 0.55, 0.06 }, { 0.2, 0.42, -0.57 }, "#f1e9dc", "Fabric", { 0, 0, 5 })
	box({ 0.07, 0.42, 0.06 }, { -0.2, 0.48, -0.57 }, "#f1e9dc", "Fabric", { 0, 0, -5 })
	box({ 0.44, 0.4, 0.05 }, { 0.62, 0.2, -0.56 }, "#5f7f9e", "Fabric", { 0, 0, 10 })
	box({ 0.5, 0.06, 0.05 }, { 0.62, 0.2, -0.58 }, "#f1e9dc", "Fabric", { 0, 0, 55 })
	-- Kaptur opuszczony na plecy.
	box({ 1.3, 0.34, 0.36 }, { 0, 0.72, 0.62 }, light, "Fabric", { 18, 0, 0 })
	tri({ 0.34, -0.7, 1.1 }, { 0, 0.6, 0.52 }, main, "Fabric", { 0, -90, 0 })
	on = "LowerTorso"
	box({ 2.12, 0.26, 1.12 }, { 0, 0.06, 0 }, dark, "Fabric")
	tri({ 0.5, -0.32, 1.1 }, { -1.05, -0.06, 0 }, main, "Fabric")
	both("UpperArm", function()
		box({ 1.08, 1.1, 1.08 }, { 0.02, 0.05, 0 }, main, "Fabric")
	end)
	on = "RightLowerArm"
	box({ 1.1, 0.72, 1.1 }, { 0.02, 0.06, 0 }, main, "Fabric")
	box({ 1.14, 0.18, 1.14 }, { 0.02, -0.34, 0 }, dark, "Fabric")
	-- Lewy rękaw urwany.
	on = "LeftUpperArm"
	tri({ 0.55, -0.4, 1.06 }, { -0.55, -0.48, 0 }, main, "Fabric")
	tri({ -0.5, -0.28, 1.06 }, { 0.5, -0.48, 0 }, main, "Fabric")
	box({ 0.5, 0.36, 0.06 }, { -0.1, 0.05, 0.55 }, "#c9a24b", "Fabric", { 0, 0, -8 })
end

function Armors.leather()
	local main, dark, light = "#7a4a2a", "#4a2b18", "#a06a3e"
	on = "UpperTorso"
	box({ 2.1, 1.64, 1.1 }, { 0, 0, 0 }, main, "Leather")
	box({ 0.56, 1.64, 0.1 }, { 0, 0, -0.53 }, "#e9e4da", "Fabric")
	twice(function()
		tri({ 0.5, -0.85, 0.12 }, { 0.26, 0.82, -0.6 }, light, "Leather")
		box({ 0.08, 1.6, 0.1 }, { 0.3, 0, -0.56 }, "#c3c9d1", "Metal")
	end)
	box({ 0.5, 0.1, 0.08 }, { -0.68, -0.28, -0.57 }, dark, "Leather", { 0, 0, -12 })
	box({ 1.5, 0.3, 0.3 }, { 0, 0.78, 0.45 }, light, "Leather")
	box({ 2.12, 0.12, 0.08 }, { 0, 0.32, 0.56 }, dark, "Leather")
	on = "LowerTorso"
	box({ 2.12, 0.3, 1.12 }, { 0, 0.04, 0 }, dark, "Leather")
	box({ 0.44, 0.34, 0.1 }, { 0, 0.04, -0.58 }, "#d2b25a", "Metal")
	both("UpperArm", function()
		box({ 1.08, 1.12, 1.08 }, { 0.02, 0.04, 0 }, main, "Leather")
		box({ 1.16, 0.26, 1.16 }, { 0.04, 0.5, 0 }, light, "Leather", { 0, 0, -5 })
		ball(0.2, { 0.52, 0.64, -0.3 }, "#c3c9d1", "Metal")
	end)
	both("LowerArm", function()
		box({ 1.08, 0.8, 1.08 }, { 0.02, 0.04, 0 }, main, "Leather")
		box({ 1.14, 0.22, 1.14 }, { 0.02, -0.38, 0 }, dark, "Leather")
	end)
end

function Armors.riot()
	local main, dark, trim = "#2f3f5c", "#1b2331", "#8b97a8"
	on = "UpperTorso"
	box({ 2.12, 1.66, 1.12 }, { 0, 0, 0 }, dark, "Fabric")
	box({ 1.7, 1.05, 0.22 }, { 0, 0.16, -0.6 }, main, "SmoothPlastic")
	box({ 1.7, 1.15, 0.2 }, { 0, 0.12, 0.6 }, main, "SmoothPlastic")
	box({ 1.3, 0.24, 0.08 }, { 0, 0.42, -0.72 }, "#e8edf3", "SmoothPlastic")
	box({ 1.3, 0.24, 0.08 }, { 0, 0.4, 0.7 }, "#e8edf3", "SmoothPlastic")
	box({ 0.3, 0.44, 0.24 }, { 0.62, -0.1, -0.76 }, dark, "SmoothPlastic")
	on = "LowerTorso"
	box({ 2.14, 0.32, 1.16 }, { 0, 0.04, 0 }, "#11161f", "Fabric")
	box({ 0.42, 0.4, 0.24 }, { 0.62, 0, -0.64 }, main, "Fabric")
	box({ 0.42, 0.4, 0.24 }, { -0.62, 0, -0.64 }, main, "Fabric")
	both("UpperArm", function()
		box({ 1.2, 0.62, 1.22 }, { 0.08, 0.36, 0 }, main, "SmoothPlastic", { 0, 0, -6 })
		box({ 1.24, 0.12, 1.26 }, { 0.08, 0.06, 0 }, trim, "Metal", { 0, 0, -6 })
	end)
	both("LowerArm", function()
		box({ 1.12, 0.66, 1.12 }, { 0.03, -0.1, 0 }, main, "SmoothPlastic")
	end)
	both("LowerLeg", function()
		box({ 0.8, 0.86, 0.16 }, { 0, -0.12, -0.56 }, main, "SmoothPlastic")
		box({ 0.86, 0.34, 0.26 }, { 0, 0.44, -0.56 }, trim, "Metal")
	end)
	on = "Head"
	box({ 1.36, 0.42, 1.36 }, { 0, 0.55, 0.02 }, main, "SmoothPlastic")
	box({ 1.36, 0.8, 0.3 }, { 0, 0.1, 0.56 }, main, "SmoothPlastic")
	-- Przyłbica podniesiona nad twarz.
	box({ 1.24, 0.56, 0.08 }, { 0, 0.82, -0.78 }, "#a9dcff", "SmoothPlastic", { 38, 0, 0 }, 0.45)
	box({ 1.42, 0.14, 0.2 }, { 0, 0.5, -0.66 }, trim, "Metal")
end

function Armors.mutant()
	local flesh, dark, bone, glow = "#6f8f4a", "#4b3a5c", "#e6dcbc", "#a8ff3d"
	on = "UpperTorso"
	box({ 2.12, 1.66, 1.12 }, { 0, 0, 0 }, flesh, "Slate")
	box({ 1, 0.8, 0.2 }, { 0.46, 0.34, -0.56 }, "#87a85c", "Slate", { 0, 0, -6 })
	box({ 0.9, 0.74, 0.2 }, { -0.5, 0.36, -0.56 }, "#87a85c", "Slate", { 0, 0, 8 })
	for i = 0, 1 do
		box({ 1.3, 0.12, 0.14 }, { 0, -0.24 - i * 0.28, -0.6 }, bone, "SmoothPlastic", { 0, 0, if i == 0 then 5 else -4 })
	end
	ball(0.42, { 0.3, 0.2, 0.52 }, glow, "Neon")
	tri({ 0.5, 0.55, 0.24 }, { 0, 0.3, 0.5 }, bone, "SmoothPlastic", { 0, -90, 0 })
	tri({ 0.42, 0.5, 0.24 }, { 0, -0.4, 0.5 }, bone, "SmoothPlastic", { 0, -90, 0 })
	on = "LowerTorso"
	box({ 2.1, 0.42, 1.12 }, { 0, 0, 0 }, dark, "Slate")
	-- Przerośnięty prawy bark.
	on = "RightUpperArm"
	box({ 1.42, 0.95, 1.36 }, { 0.16, 0.34, 0 }, flesh, "Slate", { 0, 0, -10 })
	peak({ 0.4, 0.8, 0.34 }, { 0.3, 0.76, -0.25 }, bone, "SmoothPlastic", { -8, 0, -18 })
	tri({ 0.6, 0.34, 0.3 }, { 0.74, 0.3, 0.2 }, bone, "SmoothPlastic", { 0, 0, 20 })
	ball(0.46, { 0.62, 0.3, -0.52 }, glow, "Neon")
	ball(0.3, { 0.2, 0.42, -0.66 }, glow, "Neon")
	on = "LeftUpperArm"
	box({ 1.18, 0.72, 1.14 }, { -0.04, 0.36, 0 }, dark, "Slate", { 0, 0, 6 })
	ball(0.3, { -0.5, 0.36, -0.42 }, glow, "Neon")
	both("LowerArm", function()
		box({ 1.14, 0.72, 1.14 }, { 0.03, 0, 0 }, flesh, "Slate")
		tri({ 0.5, 0.42, 0.24 }, { 0.56, -0.2, 0 }, bone, "SmoothPlastic")
	end)
	on = "Head"
	box({ 1.32, 0.22, 1.32 }, { 0, 0.5, 0 }, dark, "Slate", { 0, 0, 4 })
	twice(function()
		tri({ 0.26, 0.55, 0.22 }, { 0.42, 0.56, -0.42 }, bone, "SmoothPlastic", { 0, 0, -14 })
	end)
end

function Armors.hazmat()
	local main, dark, glow = "#f2c21a", "#23262b", "#8dff3a"
	on = "UpperTorso"
	box({ 2.12, 1.66, 1.12 }, { 0, 0, 0 }, main, "SmoothPlastic")
	twice(function()
		box({ 0.24, 1.68, 1.2 }, { 0.66, 0, 0 }, dark, "Rubber")
	end)
	-- Trójkąt ostrzegawczy.
	peak({ 0.7, 0.6, 0.06 }, { 0, -0.1, -0.6 }, dark, "SmoothPlastic")
	ball(0.2, { 0, 0.08, -0.58 }, glow, "Neon")
	-- Płaska butla i przewód.
	box({ 0.86, 1.2, 0.3 }, { 0, 0, 0.7 }, "#3d434c", "Metal")
	box({ 0.4, 0.8, 0.1 }, { 0, 0, 0.86 }, glow, "Neon")
	on = "LowerTorso"
	box({ 2.14, 0.24, 1.16 }, { 0, 0.06, 0 }, dark, "Rubber")
	both("UpperArm", function()
		box({ 1.1, 1.12, 1.1 }, { 0.02, 0.04, 0 }, main, "SmoothPlastic")
	end)
	both("LowerArm", function()
		box({ 1.14, 0.74, 1.14 }, { 0.02, -0.12, 0 }, dark, "Rubber")
		box({ 1.2, 0.12, 1.2 }, { 0.02, 0.2, 0 }, glow, "Neon")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.86, 1.12 }, { 0.07, -0.1, 0 }, dark, "Rubber")
	end)
	on = "Head"
	box({ 1.4, 0.26, 1.4 }, { 0, 0.62, 0 }, main, "SmoothPlastic")
	box({ 1.4, 1.2, 0.24 }, { 0, 0, 0.64 }, main, "SmoothPlastic")
	twice(function()
		box({ 0.14, 1.2, 1.2 }, { 0.66, 0, 0.06 }, main, "SmoothPlastic")
	end)
	-- Maska przeciwgazowa zsunięta pod brodę.
	box({ 0.62, 0.32, 0.3 }, { 0, -0.52, -0.68 }, dark, "Rubber")
	cyl(0.34, 1, { 0, -0.54, -0.7 }, "#59616c", "Metal")
end

function Armors.titan()
	local main, dark, gold, glow = "#8793a6", "#343c4b", "#e5a52f", "#ffb22e"
	on = "UpperTorso"
	box({ 2.16, 1.68, 1.18 }, { 0, 0, 0 }, dark, "Metal")
	twice(function()
		box({ 0.94, 0.86, 0.3 }, { 0.5, 0.34, -0.62 }, main, "Metal", { 0, -8, 5 })
	end)
	box({ 1.2, 0.5, 0.2 }, { 0, -0.48, -0.6 }, main, "Metal")
	cyl(0.62, 0.3, { 0, 0.18, -0.74 }, gold, "Metal", { 0, 90, 0 })
	cyl(0.42, 0.34, { 0, 0.18, -0.76 }, glow, "Neon", { 0, 90, 0 })
	box({ 1.5, 1.2, 0.2 }, { 0, 0.1, 0.64 }, main, "Metal")
	box({ 0.2, 1, 0.1 }, { 0, 0.1, 0.76 }, glow, "Neon")
	on = "LowerTorso"
	box({ 2.2, 0.34, 1.22 }, { 0, 0.04, 0 }, gold, "Metal")
	both("UpperArm", function()
		box({ 1.5, 0.7, 1.5 }, { 0.2, 0.5, 0 }, main, "Metal", { 0, 0, -12 })
		box({ 1.56, 0.16, 1.56 }, { 0.17, 0.16, 0 }, gold, "Metal", { 0, 0, -12 })
	end)
	both("LowerArm", function()
		box({ 1.24, 0.72, 1.24 }, { 0.05, -0.08, 0 }, main, "Metal")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.9, 1.2 }, { 0.07, -0.12, 0 }, main, "Metal")
		box({ 0.7, 0.34, 0.2 }, { 0.02, 0.42, -0.58 }, gold, "Metal", { 0, 0, 0 })
	end)
	on = "Head"
	box({ 1.4, 0.4, 1.4 }, { 0, 0.58, 0 }, main, "Metal")
	box({ 0.24, 0.5, 1.5 }, { 0, 0.86, 0.04 }, gold, "Metal")
	box({ 1.4, 0.9, 0.26 }, { 0, 0.02, 0.6 }, main, "Metal")
	twice(function()
		box({ 0.18, 0.85, 0.7 }, { 0.68, 0.02, 0.2 }, dark, "Metal")
	end)
end

function Armors.fur()
	local fur, light, hide, bone = "#6e5440", "#d9cbb4", "#8a5a34", "#efe6cd"
	on = "UpperTorso"
	box({ 2.1, 1.64, 1.1 }, { 0, 0, 0 }, hide, "Leather")
	box({ 0.26, 2, 0.12 }, { 0, -0.02, -0.58 }, "#3f2818", "Leather", { 0, 0, 42 })
	box({ 0.26, 2, 0.12 }, { 0, -0.02, -0.57 }, "#3f2818", "Leather", { 0, 0, -42 })
	box({ 0.4, 0.4, 0.2 }, { 0, 0, -0.64 }, bone, "SmoothPlastic", { 0, 0, 45 })
	box({ 2.2, 0.42, 0.4 }, { 0, 0.72, 0.52 }, light, "Fabric", { 14, 0, 0 })
	-- Krótka skóra na plecach.
	box({ 1.8, 1.4, 0.16 }, { 0, -0.05, 0.68 }, fur, "Fabric", { -5, 0, 0 })
	peak({ 1.8, 0.7, 0.14 }, { 0, -0.7, 0.74 }, fur, "Fabric", { 175, 0, 0 })
	on = "LowerTorso"
	box({ 2.16, 0.4, 1.16 }, { 0, 0, 0 }, fur, "Fabric")
	both("UpperArm", function()
		box({ 1.36, 0.56, 1.34 }, { 0.1, 0.46, 0 }, fur, "Fabric", { 0, 0, -14 })
		box({ 1.24, 0.3, 1.24 }, { 0.06, 0.08, 0 }, light, "Fabric", { 0, 0, -8 })
	end)
	both("LowerArm", function()
		box({ 1.16, 0.6, 1.16 }, { 0.02, -0.02, 0 }, light, "Fabric")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.7, 1.16 }, { 0.07, 0.02, 0 }, fur, "Fabric")
	end)
	-- Kaptur z wilczej głowy.
	on = "Head"
	box({ 1.38, 0.36, 1.4 }, { 0, 0.6, 0.02 }, fur, "Fabric")
	box({ 1.38, 1, 0.26 }, { 0, -0.02, 0.62 }, fur, "Fabric")
	box({ 0.62, 0.26, 0.5 }, { 0, 0.62, -0.84 }, light, "Fabric", { 8, 0, 0 })
	box({ 0.24, 0.16, 0.12 }, { 0, 0.7, -1.1 }, "#1e1815", "SmoothPlastic")
	twice(function()
		tri({ -0.4, 0.5, 0.2 }, { 0.62, 0.72, 0.1 }, fur, "Fabric")
	end)
end

function Armors.crystal()
	local main, dark, light, glow = "#8a5cf0", "#33245f", "#d9c2ff", "#ff7af0"
	on = "UpperTorso"
	box({ 2.12, 1.66, 1.12 }, { 0, 0, 0 }, dark, "Metal")
	twice(function()
		tri({ 0.98, -1.2, 0.26 }, { 0.04, 0.78, -0.6 }, main, "Glacier", { 0, -6, 0 })
	end)
	box({ 0.5, 0.5, 0.36 }, { 0, 0.26, -0.68 }, glow, "Neon", { 0, 0, 45 })
	-- Rząd kryształów na plecach.
	peak({ 0.7, 1.1, 0.22 }, { 0, -0.1, 0.64 }, main, "Glacier", { 8, 0, 0 })
	on = "LowerTorso"
	box({ 2.14, 0.3, 1.16 }, { 0, 0.05, 0 }, light, "Glacier")
	both("UpperArm", function()
		box({ 1.24, 0.56, 1.24 }, { 0.08, 0.43, 0 }, main, "Glacier", { 0, 0, -12 })
		tri({ -0.5, 1.15, 0.5 }, { 0.62, 0.42, 0 }, light, "Glacier", { 0, 0, -20 })
		tri({ -0.4, 0.8, 0.4 }, { 0.74, 0.12, -0.32 }, glow, "Neon", { 0, 0, -44 })
	end)
	both("LowerArm", function()
		box({ 1.12, 0.7, 1.12 }, { 0.03, -0.06, 0 }, main, "Glacier")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.8, 1.14 }, { 0.07, -0.1, 0 }, main, "Glacier")
	end)
	on = "Head"
	box({ 1.32, 0.2, 1.32 }, { 0, 0.46, 0 }, dark, "Metal")
	peak({ 0.4, 0.75, 0.18 }, { 0, 0.5, -0.64 }, glow, "Neon", { 8, 0, 0 })
	twice(function()
		tri({ -0.34, 0.6, 0.2 }, { 0.6, 0.5, -0.5 }, light, "Glacier", { 0, 0, -10 })
	end)
end

function Armors.wendigo()
	local hide, dark, bone, glow = "#4a3a34", "#2b2224", "#eae0c8", "#56e6ff"
	on = "UpperTorso"
	box({ 2.12, 1.66, 1.12 }, { 0, 0, 0 }, dark, "Fabric")
	-- Żebra i świecące serce.
	for i = 0, 2 do
		box({ 1.7 - i * 0.24, 0.16, 0.16 }, { 0, 0.44 - i * 0.36, -0.62 }, bone, "SmoothPlastic")
	end
	box({ 0.18, 1.2, 0.2 }, { 0, 0.08, -0.62 }, bone, "SmoothPlastic")
	box({ 0.9, 0.7, 0.1 }, { 0, 0.1, -0.56 }, glow, "Neon")
	box({ 1.9, 1.5, 0.16 }, { 0, 0.02, 0.68 }, hide, "Fabric", { -6, 0, 0 })
	twice(function()
		tri({ -0.95, -0.85, 0.14 }, { 0.95, -0.7, 0.76 }, hide, "Fabric", { -8, 0, 0 })
	end)
	both("UpperArm", function()
		box({ 1.36, 0.58, 1.34 }, { 0.1, 0.46, 0 }, hide, "Fabric", { 0, 0, -14 })
		tri({ -0.36, 0.8, 0.32 }, { 0.6, 0.5, 0 }, bone, "SmoothPlastic", { 0, 0, -30 })
	end)
	both("LowerArm", function()
		box({ 1.14, 0.7, 1.14 }, { 0.03, -0.04, 0 }, hide, "Fabric")
	end)
	-- Czaszka jelenia nad czołem, poroże w górę.
	on = "Head"
	box({ 1.36, 0.42, 1.36 }, { 0, 0.62, 0.02 }, bone, "SmoothPlastic")
	box({ 1.34, 1, 0.2 }, { 0, -0.05, 0.6 }, hide, "Fabric")
	box({ 0.66, 0.3, 0.56 }, { 0, 0.58, -0.86 }, bone, "SmoothPlastic", { 12, 0, 0 })
	twice(function()
		box({ 0.26, 0.18, 0.1 }, { 0.42, 0.62, -0.68 }, glow, "Neon", { 0, 0, 16 })
		box({ 0.2, 0.95, 0.2 }, { 0.72, 1.16, 0.1 }, "#c9b48e", "Wood", { 0, 0, -36 })
		tri({ -0.24, 0.85, 0.2 }, { 1.08, 1.42, 0.1 }, "#c9b48e", "Wood", { 0, 0, 10 })
	end)
end

function Armors.ice()
	local main, white, ice, glow = "#2f63c9", "#f2f8ff", "#a6e3ff", "#45d4ff"
	on = "UpperTorso"
	box({ 2.14, 1.66, 1.14 }, { 0, 0, 0 }, main, "Metal")
	twice(function()
		tri({ 0.95, -1.05, 0.22 }, { 0.06, 0.6, -0.6 }, ice, "Ice", { 0, -5, 0 })
	end)
	box({ 0.44, 0.44, 0.34 }, { 0, 0.3, -0.7 }, glow, "Neon", { 0, 0, 45 })
	box({ 2.3, 0.36, 1.5 }, { 0, 0.72, 0.02 }, white, "Fabric")
	-- Królewski płaszcz z białym obszyciem.
	box({ 2, 2.5, 0.1 }, { 0, -0.66, 0.84 }, main, "Fabric", { -9, 0, 0 })
	box({ 0.8, 0.8, 0.08 }, { 0, -0.35, 0.82 }, ice, "Ice", { -9, 0, 45 })
	box({ 2.1, 0.3, 0.16 }, { 0, -1.86, 1.03 }, white, "Fabric", { -9, 0, 0 })
	on = "LowerTorso"
	box({ 2.16, 0.32, 1.18 }, { 0, 0.04, 0 }, white, "Metal")
	both("UpperArm", function()
		box({ 1.3, 0.56, 1.3 }, { 0.1, 0.44, 0 }, ice, "Ice", { 0, 0, -12 })
		tri({ -0.5, 1.2, 0.5 }, { 0.72, 0.46, 0 }, white, "Ice", { 0, 0, -24 })
	end)
	both("LowerArm", function()
		box({ 1.14, 0.7, 1.14 }, { 0.03, -0.06, 0 }, ice, "Ice")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.84, 1.16 }, { 0.07, -0.1, 0 }, ice, "Ice")
	end)
	-- Korona z sopli.
	on = "Head"
	box({ 1.36, 0.26, 1.36 }, { 0, 0.48, 0 }, main, "Metal")
	peak({ 0.46, 1.1, 0.2 }, { 0, 0.55, -0.62 }, glow, "Neon", { 6, 0, 0 })
	twice(function()
		tri({ -0.36, 0.9, 0.2 }, { 0.64, 0.55, -0.6 }, ice, "Ice", { 6, 0, -6 })
		tri({ -0.5, 0.75, 0.2 }, { 0.66, 0.55, 0.3 }, ice, "Ice", { 0, 0, -8 })
	end)
end

function Armors.obsidian()
	local main, dark, glow, hot = "#2b2733", "#17141c", "#ff5a1f", "#ffb02e"
	on = "UpperTorso"
	box({ 2.14, 1.66, 1.14 }, { 0, 0, 0 }, dark, "Basalt")
	box({ 1.7, 1.1, 0.12 }, { 0, 0.16, -0.58 }, glow, "Neon")
	box({ 0.86, 0.66, 0.24 }, { 0.48, 0.42, -0.6 }, main, "Basalt", { 0, 0, -8 })
	box({ 0.8, 0.7, 0.24 }, { -0.48, 0.38, -0.6 }, main, "Basalt", { 0, 0, 10 })
	box({ 1.3, 0.5, 0.24 }, { 0.04, -0.32, -0.6 }, main, "Basalt", { 0, 0, 4 })
	box({ 0.14, 1.2, 0.1 }, { 0.1, 0.05, 0.58 }, glow, "Neon", { 0, 0, 22 })
	box({ 0.12, 0.8, 0.1 }, { -0.3, 0.2, 0.58 }, hot, "Neon", { 0, 0, -34 })
	on = "LowerTorso"
	box({ 2.16, 0.34, 1.18 }, { 0, 0.04, 0 }, main, "Basalt")
	both("UpperArm", function()
		box({ 1.3, 0.6, 1.32 }, { 0.1, 0.4, 0 }, main, "Basalt", { 0, 0, -14 })
		box({ 1.22, 0.1, 1.26 }, { 0.07, 0.06, 0 }, glow, "Neon", { 0, 0, -14 })
		tri({ -0.7, 0.8, 0.7 }, { 0.8, 0.5, 0 }, dark, "Basalt", { 0, 0, -18 })
	end)
	both("LowerArm", function()
		box({ 1.14, 0.7, 1.14 }, { 0.03, -0.06, 0 }, main, "Basalt")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.84, 1.16 }, { 0.07, -0.1, 0 }, main, "Basalt")
	end)
	on = "Head"
	box({ 1.36, 0.36, 1.36 }, { 0, 0.58, 0 }, main, "Basalt")
	box({ 1.32, 0.95, 0.2 }, { 0, -0.06, 0.6 }, dark, "Basalt")
	box({ 1.38, 0.08, 1.38 }, { 0, 0.4, 0 }, glow, "Neon")
	twice(function()
		tri({ -0.42, 0.8, 0.36 }, { 0.68, 0.7, -0.2 }, dark, "Basalt", { 0, 0, -12 })
	end)
end

function Armors.dragon()
	local main, dark, gold, glow = "#c22a24", "#5e1418", "#f0b03a", "#ffe04a"
	on = "UpperTorso"
	box({ 2.14, 1.66, 1.14 }, { 0, 0, 0 }, main, "Slate")
	for i = 0, 2 do
		box({ 1.3 - i * 0.16, 0.4, 0.2 }, { 0, 0.42 - i * 0.42, -0.6 }, gold, "Metal", { -10, 0, 0 })
	end
	-- Złożone skrzydła, płasko na plecach.
	twice(function()
		tri({ -1.25, -2.3, 0.08 }, { 1.42, 1.02, 0.74 }, "#8e1c20", "Fabric", { -5, 0, 6 })
		box({ 0.18, 1.5, 0.18 }, { 0.78, 0.86, 0.72 }, gold, "Metal", { 0, 0, -72 })
	end)
	on = "LowerTorso"
	box({ 2.16, 0.34, 1.18 }, { 0, 0.04, 0 }, gold, "Metal")
	both("UpperArm", function()
		box({ 1.36, 0.6, 1.36 }, { 0.12, 0.42, 0 }, main, "Slate", { 0, 0, -14 })
		tri({ -0.44, 0.9, 0.4 }, { 0.72, 0.56, 0 }, gold, "Metal", { 0, 0, -34 })
	end)
	both("LowerArm", function()
		box({ 1.16, 0.72, 1.16 }, { 0.03, -0.06, 0 }, main, "Slate")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.84, 1.16 }, { 0.07, -0.1, 0 }, main, "Slate")
	end)
	-- Smoczy łeb: pysk nad czołem, rogi do tyłu.
	on = "Head"
	box({ 1.38, 0.46, 1.4 }, { 0, 0.62, 0.02 }, main, "Slate")
	box({ 1.34, 1, 0.2 }, { 0, -0.05, 0.6 }, dark, "Slate")
	tri({ 0.8, 0.44, 0.9 }, { 0, 0.44, -0.66 }, main, "Slate", { 0, 90, 0 })
	twice(function()
		box({ 0.3, 0.16, 0.12 }, { 0.44, 0.74, -0.7 }, glow, "Neon", { 0, 0, 20 })
		tri({ 1.1, 0.34, 0.26 }, { 0.5, 0.76, 0.3 }, gold, "Metal", { 0, -72, 24 })
	end)
end

function Armors.reaper()
	local main, dark, bone, glow = "#241f2e", "#14111b", "#e6dfca", "#3dffc4"
	on = "UpperTorso"
	box({ 2.14, 1.66, 1.14 }, { 0, 0, 0 }, main, "Fabric")
	twice(function()
		tri({ 0.95, -1.5, 0.12 }, { 0.1, 0.8, -0.6 }, dark, "Fabric")
	end)
	box({ 0.18, 1.3, 0.1 }, { 0, -0.1, -0.56 }, glow, "Neon")
	-- Czaszka spinająca płaszcz.
	box({ 0.5, 0.46, 0.26 }, { 0, 0.52, -0.7 }, bone, "SmoothPlastic")
	box({ 0.36, 0.12, 0.3 }, { 0, 0.54, -0.71 }, glow, "Neon")
	-- Postrzępiony płaszcz.
	box({ 2.1, 2.1, 0.1 }, { 0, -0.46, 0.8 }, main, "Fabric", { -8, 0, 0 })
	twice(function()
		tri({ -0.62, -0.95, 0.1 }, { 1.05, -1.5, 0.94 }, main, "Fabric", { -8, 0, 0 })
	end)
	twice(function()
		tri({ 0.42, -1.1, 0.1 }, { 0.14, 0.05, 0.78 }, glow, "Neon", { -8, 0, 12 })
	end)
	peak({ 0.9, 0.7, 0.1 }, { 0, -1.5, 0.94 }, main, "Fabric", { 172, 0, 0 })
	both("UpperArm", function()
		box({ 1.3, 0.56, 1.3 }, { 0.1, 0.46, 0 }, bone, "SmoothPlastic", { 0, 0, -14 })
		tri({ -0.4, 0.85, 0.36 }, { 0.7, 0.52, 0 }, bone, "SmoothPlastic", { 0, 0, -34 })
	end)
	both("LowerArm", function()
		box({ 1.2, 0.8, 1.2 }, { 0.03, -0.08, 0 }, main, "Fabric")
	end)
	-- Kaptur naciągnięty, twarz widoczna.
	on = "Head"
	peak({ 1.5, 0.6, 1.5 }, { 0, 0.5, 0.02 }, main, "Fabric")
	box({ 1.44, 1.3, 0.24 }, { 0, -0.04, 0.66 }, main, "Fabric")
	twice(function()
		box({ 0.16, 1.2, 1.36 }, { 0.68, -0.02, -0.02 }, main, "Fabric")
	end)
end

function Armors.overlord()
	local main, gold, glow, cape = "#1f1a28", "#f2b632", "#ff2a55", "#8c1030"
	on = "UpperTorso"
	box({ 2.16, 1.68, 1.18 }, { 0, 0, 0 }, main, "Metal")
	twice(function()
		tri({ 1, -1.1, 0.26 }, { 0.05, 0.74, -0.62 }, gold, "Metal", { 0, -5, 0 })
	end)
	ball(0.6, { 0, 0.24, -0.66 }, glow, "Neon")
	box({ 2, 2.6, 0.1 }, { 0, -0.7, 0.86 }, cape, "Fabric", { -9, 0, 0 })
	box({ 0.85, 0.85, 0.08 }, { 0, -0.35, 0.84 }, gold, "Metal", { -9, 0, 45 })
	box({ 2.1, 0.2, 0.16 }, { 0, -1.98, 1.07 }, gold, "Metal", { -9, 0, 0 })
	on = "LowerTorso"
	box({ 2.2, 0.36, 1.22 }, { 0, 0.04, 0 }, gold, "Metal")
	both("UpperArm", function()
		box({ 1.5, 0.6, 1.46 }, { 0.2, 0.46, 0 }, main, "Metal", { 0, 0, -14 })
		box({ 1.56, 0.14, 1.52 }, { 0.17, 0.12, 0 }, gold, "Metal", { 0, 0, -14 })
		tri({ -0.5, 1.2, 0.46 }, { 0.9, 0.6, 0 }, glow, "Neon", { 0, 0, -26 })
	end)
	both("LowerArm", function()
		box({ 1.2, 0.76, 1.2 }, { 0.04, -0.08, 0 }, main, "Metal")
	end)
	both("LowerLeg", function()
		box({ 1.02, 0.9, 1.2 }, { 0.07, -0.12, 0 }, main, "Metal")
	end)
	-- Rogata korona.
	on = "Head"
	box({ 1.4, 0.34, 1.4 }, { 0, 0.52, 0 }, gold, "Metal")
	box({ 0.5, 0.5, 0.2 }, { 0, 0.66, -0.68 }, glow, "Neon", { 0, 0, 45 })
	twice(function()
		box({ 0.56, 0.34, 0.36 }, { 0.84, 0.62, 0 }, main, "Metal", { 0, 0, 24 })
		tri({ -0.36, 1.15, 0.32 }, { 1.2, 0.68, 0 }, main, "Metal", { 0, 0, 8 })
	end)
end

-- Za długi miecz maleje równomiernie wokół chwytu.
local function fitSword()
	local low, high = 0, 0
	for _, part in model:GetChildren() do
		local c, s = part.CFrame, part.Size
		local half = (math.abs(c.RightVector.Y) * s.X + math.abs(c.UpVector.Y) * s.Y + math.abs(c.LookVector.Y) * s.Z) / 2
		low, high = math.min(low, c.Y - half), math.max(high, c.Y + half)
	end
	local scale = math.min(1, MAX_LENGTH / (high - low))
	for _, part in model:GetChildren() do
		local c = part.CFrame
		part.Size *= scale
		part.CFrame = CFrame.new(c.Position * scale) * (CFrame.new(-c.Position) * c)
	end
end

local gear = Instance.new("Folder")
gear.Name = "Gear"
local function build(folderName: string, list: { any }, builders: { [string]: () -> () }, limit: number)
	local folder = Instance.new("Folder")
	folder.Name = folderName
	folder.Parent = gear
	for _, item in list do
		local builder = assert(builders[item.id], `brak modelu {item.id}`)
		model, on, mirror = Instance.new("Model"), nil, 1
		model.Name = item.id
		builder()
		local count = #model:GetChildren()
		assert(count <= limit, `{item.id}: {count} części, limit {limit}`)
		if item.kind == "sword" then
			fitSword()
		else
			on = nil
			if FULL_HELMET[item.id] then
				model:SetAttribute("HideHair", true)
			end
			for name, info in BODY do
				local at = info[2]
				local part = finish(Instance.new("Part"), "Body_" .. name, info[1], CFrame.new(at[1], at[2], at[3]), "#a3a2a5", "SmoothPlastic", 1)
				if name == "UpperTorso" then
					model.PrimaryPart = part
				end
			end
		end
		model.Parent = folder
		print(item.id, count)
	end
end
build("Swords", Items.Swords, Swords, MAX_SWORD)
build("Armors", Items.Armors, Armors, MAX_ARMOR)
fs.writeFile(process.args[1] or "assets/Gear.rbxmx", roblox.serializeModel({ gear }, true))
