--!strict
-- Kryształy na ziemi: Part-y w Workspace.Gems o nazwie równej numerowi kryształu.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Sim = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Sim"))

local GemView = {}

local HEIGHT = 1.4
local HEAL_SIZE = 1.9
local HEAL_COLOR = Color3.fromRGB(255, 90, 120)
-- Od największych; pierwszy pasujący próg wygrywa.
local LOOKS = {
	{ xp = 40, size = 2.4, color = Color3.fromRGB(255, 190, 50) },
	{ xp = 10, size = 1.8, color = Color3.fromRGB(190, 100, 255) },
	{ xp = 5, size = 1.4, color = Color3.fromRGB(80, 230, 120) },
	{ xp = 0, size = 1, color = Color3.fromRGB(70, 180, 255) },
}

local folder: Folder? = nil
local parts: { [number]: Part } = {}

local function getFolder(): Folder
	local current = folder
	if current and current.Parent then
		return current
	end
	local new = Instance.new("Folder")
	new.Name = "Gems"
	new.Parent = Workspace
	folder = new
	return new
end

local function paint(part: Part, gem: Sim.Gem)
	if gem.heal then
		part.Shape = Enum.PartType.Ball
		part.Size = Vector3.one * HEAL_SIZE
		part.Color = HEAL_COLOR
		return
	end
	for _, look in LOOKS do
		if gem.xp >= look.xp then
			part.Size = Vector3.one * look.size
			part.Color = look.color
			return
		end
	end
end

local function remove(id: number)
	local part = parts[id]
	if part then
		parts[id] = nil
		part:Destroy()
	end
end

local function add(gem: Sim.Gem)
	remove(gem.id)
	local part = Instance.new("Part")
	part.Name = tostring(gem.id)
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.CFrame = CFrame.new(gem.x, HEIGHT, gem.z) * CFrame.Angles(math.rad(45), 0, math.rad(45))
	part:SetAttribute("Heal", gem.heal)
	paint(part, gem)
	part.Parent = getFolder()
	parts[gem.id] = part
end

function GemView.setup()
	getFolder()
end

function GemView.apply(events: Sim.Events)
	-- Kryształ dodany i zebrany w tym samym kroku w ogóle nie powstaje.
	local taken: { [number]: boolean } = {}
	for _, item in events.gemsTaken do
		taken[item.gem.id] = true
		remove(item.gem.id)
	end
	for _, gem in events.gemsAdded do
		if not taken[gem.id] then
			add(gem)
		end
	end
	for _, gem in events.gemsChanged do
		local part = parts[gem.id]
		if part then
			paint(part, gem)
		end
	end
end

function GemView.clear()
	table.clear(parts)
	getFolder():ClearAllChildren()
end

return GemView
