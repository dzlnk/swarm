-- Podgląd GUI bez Roblox Studio: uruchamia prawdziwy kod GUI na atrapie i zapisuje drzewo do JSON.
-- Nie uruchamiaj wprost, tylko przez tests/gui/shot.sh.
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")
local World = require("../roblox/world")
local I = require("../roblox/instance")

local repo, scenes, out, sizes = process.args[1], process.args[2], process.args[3], process.args[4]
local Scenes = require("./scenes")

local PROPS = {
	"Position", "Size", "AnchorPoint", "Rotation", "ZIndex", "LayoutOrder", "Visible", "ClipsDescendants", "BackgroundColor3", "BackgroundTransparency",
	"Text", "TextColor3", "TextTransparency", "TextScaled", "TextSize", "TextWrapped", "TextXAlignment", "TextYAlignment", "FontFace", "RichText", "MaxVisibleGraphemes",
	"Image", "ImageColor3", "ImageTransparency", "ImageRectOffset", "ImageRectSize", "ScaleType", "TileSize", "GroupTransparency",
	"CanvasSize", "CanvasPosition", "ScrollBarThickness", "CornerRadius", "Thickness", "Color", "Transparency", "ApplyStrokeMode", "Enabled",
	"Scale", "Padding", "PaddingTop", "PaddingBottom", "PaddingLeft", "PaddingRight", "FillDirection", "HorizontalAlignment", "VerticalAlignment",
	"SortOrder", "Wraps", "CellSize", "CellPadding", "FillDirectionMaxCells", "AspectRatio", "DominantAxis", "MinSize", "MaxSize", "DisplayOrder",
}
local function encode(value: any): any
	local kind = typeof(value)
	if kind == "UDim2" then
		return { value.X.Scale, value.X.Offset, value.Y.Scale, value.Y.Offset }
	elseif kind == "UDim" then
		return { value.Scale, value.Offset }
	elseif kind == "Vector2" then
		return { value.X, value.Y }
	elseif kind == "Color3" then
		return { math.round(value.R * 255), math.round(value.G * 255), math.round(value.B * 255) }
	elseif kind == "EnumItem" then
		return value.Name
	elseif kind == "Font" then
		return { family = string.match(value.Family, "([%w]+)%.json"), weight = value.Weight.Name }
	elseif kind == "ColorSequence" or kind == "NumberSequence" then
		local list = {}
		for _, k in value.Keypoints do
			table.insert(list, { k.Time, encode(k.Value) })
		end
		return list
	elseif kind == "number" then
		return if value == math.huge then 1e9 else value
	elseif kind == "string" or kind == "boolean" then
		return value
	end
	return nil
end
local function dump(inst: any): any
	local r = I.rec(inst)
	local node: any = { class = r.class, name = r.name, props = {}, children = {} }
	for _, name in PROPS do
		if r.info.props[name] and not r.info.props[name].hidden then
			local ok, value = pcall(function()
				return inst[name]
			end)
			if ok then
				node.props[name] = encode(value)
			end
		end
	end
	for _, child in r.children do
		if I.rec(child).info.isA.GuiBase2d or I.rec(child).info.isA.UIBase then
			table.insert(node.children, dump(child))
		end
	end
	return node
end

local failed = false
local result = {}
for _, sceneName in string.split(scenes, ",") do
	local scene = (Scenes :: any)[sceneName] or error(`nie ma sceny "{sceneName}"`)
	for _, size in string.split(sizes, ",") do
		local w, h = string.match(size, "^(%d+)x(%d+)$")
		local viewport = World.Vector2.new(tonumber(w), tonumber(h))
		World.start({ assets = true })
		local client = World.join("Player", viewport)
		local steps = function(seconds: number)
			for _ = 1, math.ceil(seconds * 30) do
				World.step(1 / 30)
			end
		end
		World.step(1 / 30)
		local player = client.localPlayer
		local StarterClient = player:FindFirstChildOfClass("PlayerScripts").Client
		if math.min(viewport.X, viewport.Y) < 600 then
			I.raw(client.game:GetService("UserInputService"), "PreferredInput", (require("@lune/roblox") :: any).Enum.PreferredInput.Touch)
		end
		local ctx = {
			client = client, player = player, wait = steps,
			remotes = client.game:GetService("ReplicatedStorage").Remotes,
			set = function(attributes: { [string]: any })
				World.on(client, function()
					for name, value in attributes do
						player:SetAttribute(name, value)
					end
				end)
			end,
			profile = function(changes: { [string]: any })
				local Data = World.require(client, StarterClient.Data)
				World.on(client, function()
					Data.preview(changes)
				end)
			end,
			event = function(name: string, ...)
				local args = table.pack(...)
				local remote = client.game:GetService("ReplicatedStorage").Remotes[name]
				World.on(client, function()
					I.fireSignal(remote.OnClientEvent, table.unpack(args, 1, args.n))
				end)
			end,
			open = function(panel: string)
				local App = World.require(client, StarterClient.gui.App)
				World.on(client, function()
					App.open(panel)
				end)
			end,
			-- Klika przycisk po ścieżce nazw od PlayerGui, np. "Windows.Root.Swords".
			click = function(path: string)
				local at = player.PlayerGui
				for _, name in string.split(path, ".") do
					at = at:FindFirstChild(name, true) or error(`click: nie ma "{name}" w {path}`)
				end
				World.fire(at, "Activated")
			end,
			find = function(name: string)
				return player.PlayerGui:FindFirstChild(name, true)
			end,
		}
		steps(0.5)
		scene.run(ctx)
		steps(scene.settle or 1.5)
		local list = {}
		for _, gui in player.PlayerGui:GetChildren() do
			if I.rec(gui).class == "ScreenGui" and gui.Enabled then
				table.insert(list, dump(gui))
			end
		end
		table.insert(result, { scene = sceneName, width = viewport.X, height = viewport.Y, background = scene.background or "lobby", guis = list })
		for _, messages in { World.errors, World.warnings } do
			for _, message in messages do
				failed = true
				print(`BŁĄD {sceneName} {size}: {message}`)
			end
		end
	end
end
fs.writeFile(out, serde.encode("json", result))
if failed then
	process.exit(1)
end
