--!strict
-- Kryształy na ziemi: Part-y w Workspace.Gems. Każda runda ma własny GemView,
-- a nieużywane Part-y czekają we wspólnym zapasie poza światem.
local Workspace = game:GetService("Workspace")

export type Gem = { id: number, x: number, z: number, xp: number, heal: boolean }
export type GemEvents = {
	gemsAdded: { Gem },
	gemsChanged: { Gem },
	gemsTaken: { { gem: Gem, player: number } },
}

local GemView = {}
GemView.__index = GemView

local HEIGHT = 1.4
local MAX_SPARE = 200
local HEAL_SIZE = 1.9
local HEAL_COLOR = Color3.fromRGB(255, 90, 120)
-- Od największych; pierwszy pasujący próg wygrywa.
local LOOKS = {
	{ xp = 40, size = 2.4, color = Color3.fromRGB(255, 190, 50) },
	{ xp = 10, size = 1.8, color = Color3.fromRGB(190, 100, 255) },
	{ xp = 5, size = 1.4, color = Color3.fromRGB(80, 230, 120) },
	{ xp = 0, size = 1, color = Color3.fromRGB(70, 180, 255) },
}
local TILT = CFrame.Angles(math.rad(45), 0, math.rad(45))

local folder: Folder? = nil
local spare: { Part } = {}

local function getFolder(): Folder
	local current = folder
	if current and current.Parent then
		return current
	end
	local found = Workspace:FindFirstChild("Gems")
	if found and found:IsA("Folder") then
		folder = found
		return found
	end
	local new = Instance.new("Folder")
	new.Name = "Gems"
	new.Parent = Workspace
	folder = new
	return new
end

local function paint(part: Part, gem: Gem)
	if gem.heal then
		part.Shape = Enum.PartType.Ball
		part.Size = Vector3.one * HEAL_SIZE
		part.Color = HEAL_COLOR
		return
	end
	part.Shape = Enum.PartType.Block
	for _, look in LOOKS do
		if gem.xp >= look.xp then
			part.Size = Vector3.one * look.size
			part.Color = look.color
			return
		end
	end
end

local function take(): Part
	local old = table.remove(spare)
	if old then
		return old
	end
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	return part
end

local function release(part: Part)
	if #spare < MAX_SPARE and pcall(function()
		part.Parent = nil
	end) then
		table.insert(spare, part)
	else
		part:Destroy()
	end
end

function GemView.setup()
	getFolder()
end

function GemView.new(origin: Vector3)
	return setmetatable({ origin = origin, parts = {} :: { [number]: Part } }, GemView)
end

export type GemView = typeof(GemView.new(Vector3.zero))

local function remove(self: GemView, id: number)
	local part = self.parts[id]
	if part then
		self.parts[id] = nil
		release(part)
	end
end

local function add(self: GemView, gem: Gem)
	remove(self, gem.id)
	local part = take()
	part.Name = tostring(gem.id)
	part.CFrame = CFrame.new(self.origin + Vector3.new(gem.x, HEIGHT, gem.z)) * TILT
	part:SetAttribute("Heal", gem.heal)
	paint(part, gem)
	part.Parent = getFolder()
	self.parts[gem.id] = part
end

function GemView.apply(self: GemView, events: GemEvents)
	-- Kryształ dodany i zebrany w tym samym kroku w ogóle nie powstaje.
	local taken: { [number]: boolean } = {}
	for _, item in events.gemsTaken do
		taken[item.gem.id] = true
		remove(self, item.gem.id)
	end
	for _, gem in events.gemsAdded do
		if not taken[gem.id] then
			add(self, gem)
		end
	end
	for _, gem in events.gemsChanged do
		local part = self.parts[gem.id]
		if part then
			paint(part, gem)
		end
	end
end

function GemView.clear(self: GemView)
	for _, part in self.parts do
		release(part)
	end
	table.clear(self.parts)
end

return GemView
