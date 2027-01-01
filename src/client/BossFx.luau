--!strict
-- Shared building blocks and colour themes for boss intros and auras. Client only.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Ids = (require :: any)(script.Parent:WaitForChild("VfxIds")) :: { [string]: number }

local FALLBACK = {
	flame = "rbxasset://textures/particles/fire_main.dds",
	smoke = "rbxasset://textures/particles/smoke_main.dds",
	beam = "",
}

export type Theme = {
	main: Color3, second: Color3, hot: Color3, dark: Color3, rock: Color3,
	title: string, epithet: string,
	fuel: string, -- flame, smoke, shard: what the aura is made of
	extra: string, -- bolt, skull, shard, star: the accent on top
	side: number, -- camera side of the low angle shots
	weapon: { string }, -- segments that leave trails
	glow: number, -- strength of bloom, flash, beams and light; pale bosses need less or they burn out
	fuelRate: number, -- how dense the flames or smoke are
	fill: number, -- soft front light; dark bosses need more
	lamp: number, -- strength of the light inside the boss; it washes out pale armour
	stare: number?, -- time in the intro clip whose pose shows the face; used for the close-up when the head is bowed or covered
}

local c = Color3.fromRGB
local function theme(title, epithet, main, second, hot, dark, rock, fuel, extra, side, weapon): Theme
	return { title = title, epithet = epithet, main = main, second = second, hot = hot, dark = dark, rock = rock, fuel = fuel, extra = extra, side = side, weapon = weapon, glow = 1, fuelRate = 1, fill = 1, lamp = 1 }
end

local BossFx = {}

BossFx.Themes = {
	Butcher = theme("THE BUTCHER", "EVERYTHING IS MEAT", c(255, 58, 40), c(150, 255, 60), c(255, 205, 170), c(60, 8, 10), c(112, 98, 90), "smoke", "star", 1, { "Cleaver", "Hook" }),
	Mutant = theme("THE MUTANT", "SUBJECT ZERO IS LOOSE", c(110, 255, 50), c(30, 190, 90), c(225, 255, 170), c(12, 45, 12), c(104, 100, 90), "flame", "bolt", -1, { "HandR", "ForeR" }),
	Plague = theme("PLAGUE DOCTOR", "THE CURE IS DEATH", c(170, 80, 255), c(140, 255, 60), c(235, 205, 255), c(34, 10, 52), c(96, 88, 100), "smoke", "skull", 1, { "Lantern", "Staff" }),
	Titan = theme("CITY TITAN", "THE CITY ITSELF HAS RISEN", c(120, 255, 70), c(255, 160, 40), c(240, 255, 200), c(24, 34, 20), c(120, 118, 112), "flame", "bolt", -1, { "Ball", "HandR" }),
	Yeti = theme("YETI", "KING OF THE AVALANCHE", c(80, 220, 255), c(235, 248, 255), c(255, 255, 255), c(16, 40, 84), c(205, 228, 245), "smoke", "shard", -1, { "HandR", "HandL" }),
	Wendigo = theme("WENDIGO", "THE HUNGER NEVER ENDS", c(60, 240, 230), c(110, 120, 255), c(215, 255, 250), c(8, 26, 40), c(170, 195, 210), "smoke", "skull", 1, { "ClawR", "ClawL" }),
	IceWitch = theme("ICE WITCH", "MISTRESS OF ETERNAL WINTER", c(90, 200, 255), c(170, 110, 255), c(235, 250, 255), c(14, 24, 74), c(190, 225, 250), "shard", "star", -1, { "Crystal" }),
	IceKing = theme("ICE KING", "KNEEL OR FREEZE", c(60, 150, 255), c(90, 240, 255), c(235, 250, 255), c(8, 18, 66), c(180, 215, 245), "flame", "shard", 1, { "Sword", "SwordGlow" }),
	Hellhound = theme("HELLHOUND", "THREE HEADS, NO MERCY", c(255, 96, 24), c(255, 200, 50), c(255, 240, 180), c(62, 12, 6), c(66, 54, 54), "flame", "star", -1, { "HeadM" }),
	Reaper = theme("THE REAPER", "YOUR TIME IS UP", c(165, 60, 255), c(255, 90, 40), c(240, 200, 255), c(22, 6, 40), c(62, 54, 70), "smoke", "skull", 1, { "Edge", "Scythe" }),
	LavaGolem = theme("LAVA GOLEM", "THE MOUNTAIN IS AWAKE", c(255, 110, 20), c(255, 215, 60), c(255, 245, 190), c(56, 14, 4), c(58, 50, 50), "flame", "star", -1, { "ForeR", "ForeL" }),
	Overlord = theme("THE OVERLORD", "BOW BEFORE THE END", c(255, 36, 24), c(255, 180, 40), c(255, 235, 190), c(52, 2, 8), c(54, 44, 48), "flame", "bolt", 1, { "Sword", "SwordFire" }),
} :: { [string]: Theme }

for key, tune in {
	Butcher = { glow = 0.55, fuelRate = 0.5, fill = 0.75, lamp = 0.3 },
	Mutant = { glow = 0.65, fuelRate = 0.45 },
	Plague = { stare = 6, fill = 1.3 },
	Titan = { stare = 6, glow = 0.5, fuelRate = 0.25, fill = 0.6, lamp = 0.25 },
	Yeti = { stare = 6, glow = 0.3, fuelRate = 0.5, fill = 0.3 },
	Wendigo = { glow = 0.65, fuelRate = 0.7, fill = 0.9 },
	IceWitch = { glow = 0.5, fuelRate = 0.6, fill = 0.6 },
	IceKing = { glow = 0.6, fuelRate = 0.6, fill = 0.7 },
	Hellhound = { glow = 0.7, fuelRate = 0.35, fill = 1.4 },
	LavaGolem = { stare = 6, glow = 0.7, fuelRate = 0.6 },
	Overlord = { stare = 6, glow = 0.4, fuelRate = 0.3, fill = 0.9, lamp = 0.6 },
	Reaper = { fill = 1.6 },
} do
	for name, value in tune do
		(BossFx.Themes[key] :: any)[name] = value
	end
end

function BossFx.theme(key: string): Theme
	return BossFx.Themes[key] or BossFx.Themes.Butcher
end

function BossFx.texture(name: string): string
	local id = Ids[name]
	return if id then `rbxassetid://{id}` else FALLBACK[name] or "rbxasset://textures/particles/sparkles_main.dds"
end

function BossFx.has(name: string): boolean
	return Ids[name] ~= nil
end

-- 1 on a good computer, less on phones and low graphics settings.
function BossFx.quality(): number
	local ok, level = pcall(function()
		return (UserSettings() :: any):GetService("UserGameSettings").SavedQualityLevel.Value
	end)
	local quality = if ok and level > 0 then math.clamp(level / 8, 0.35, 1) else 0.8
	local player = Players.LocalPlayer
	local camera = Workspace.CurrentCamera
	if player and camera and camera.ViewportSize.Y < 500 then
		quality *= 0.6
	end
	return quality
end

function BossFx.part(parent: Instance, size: Vector3, at: CFrame, color: Color3?, material: Enum.Material?): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = false, false, false, false
	part.Size, part.CFrame = size, at
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	if color then
		part.Color, part.Material = color, material or Enum.Material.Neon
	else
		part.Transparency = 1
	end
	part.Parent = parent
	return part
end

export type Disc = { part: Part, image: ImageLabel }

-- A glowing picture lying on the ground.
function BossFx.disc(parent: Instance, texture: string, at: CFrame, diameter: number, color: Color3, brightness: number?): Disc
	local part = BossFx.part(parent, Vector3.new(diameter, 0.05, diameter), at)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Top
	gui.CanvasSize = Vector2.new(512, 512)
	gui.LightInfluence = 0
	gui.Brightness = brightness or 2
	gui.MaxDistance = 400
	local image = Instance.new("ImageLabel")
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = BossFx.texture(texture)
	image.ImageColor3 = color
	image.Parent = gui
	gui.Parent = part
	return { part = part, image = image }
end

function BossFx.attachment(parent: BasePart, position: Vector3?): Attachment
	local attachment = Instance.new("Attachment")
	attachment.Position = position or Vector3.zero
	attachment.Parent = parent
	return attachment
end

function BossFx.sequence(points: { { number } }): NumberSequence
	local keys = {}
	for _, point in points do
		table.insert(keys, NumberSequenceKeypoint.new(point[1], point[2], point[3] or 0))
	end
	return NumberSequence.new(keys)
end

-- kind: flame, smoke, shard, star, glow, skull. props override anything.
function BossFx.emitter(parent: Instance, kind: string, color: Color3, second: Color3, props: { [string]: any }?): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = BossFx.texture(kind)
	emitter.Color = ColorSequence.new(color, second)
	emitter.LightEmission = if kind == "smoke" then 0.25 else 0.9
	emitter.LightInfluence = 0
	emitter.Brightness = if kind == "smoke" then 1 else 2.5
	emitter.Transparency = BossFx.sequence({ { 0, 1 }, { 0.12, if kind == "smoke" then 0.35 else 0.05 }, { 0.65, 0.4 }, { 1, 1 } })
	emitter.Rotation = if kind == "flame" or kind == "skull" then NumberRange.new(-12, 12) else NumberRange.new(0, 360)
	emitter.RotSpeed = if kind == "flame" or kind == "skull" then NumberRange.new(-20, 20) else NumberRange.new(-70, 70)
	if (kind == "flame" or kind == "smoke") and BossFx.has(kind) then
		emitter.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
		emitter.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
	end
	for name, value in props or {} do
		(emitter :: any)[name] = value
	end
	emitter.Parent = parent
	return emitter
end

function BossFx.beam(from: Attachment, to: Attachment, texture: string, color: ColorSequence, width0: number, width1: number, speed: number, length: number): Beam
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = from, to
	beam.Texture = if BossFx.has(texture) then BossFx.texture(texture) else ""
	beam.TextureMode = Enum.TextureMode.Wrap
	beam.TextureLength, beam.TextureSpeed = length, speed
	beam.Color = color
	beam.Width0, beam.Width1 = width0, width1
	beam.LightEmission, beam.LightInfluence, beam.Brightness = 1, 0, 3
	beam.FaceCamera = true
	beam.Segments = 1
	beam.Parent = from
	return beam
end

function BossFx.light(parent: Instance, color: Color3, range: number, brightness: number): PointLight
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness, light.Shadows = color, math.min(range, 60), brightness, false
	light.Parent = parent
	return light
end

function BossFx.effect(class: string, props: { [string]: any }): any
	local effect = Instance.new(class) :: any
	for name, value in props do
		effect[name] = value
	end
	effect.Parent = Lighting
	return effect
end

function BossFx.shakeAllowed(): boolean
	local module = script.Parent:FindFirstChild("Data")
	local ok, profile = pcall(function()
		return if module then (require :: any)(module).profile() else nil
	end)
	local settings = if ok and type(profile) == "table" then profile.settings else nil
	return not (type(settings) == "table" and (settings.shake == false or settings.shake == 0))
end

-- Fetch the pictures early: until one has loaded, Roblox draws a beam or disc as a solid shape.
task.spawn(function()
	local pictures: { Instance } = {}
	for name in Ids do
		local picture = Instance.new("ImageLabel")
		picture.Image = BossFx.texture(name)
		table.insert(pictures, picture)
	end
	pcall(function()
		game:GetService("ContentProvider"):PreloadAsync(pictures)
	end)
end)

return BossFx
