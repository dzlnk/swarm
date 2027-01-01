-- Części mieczy i zbroi z assets/Gear.rbxmx dla icons_items.py: `lune run assets/gui/src/gear_to_json.luau wyjście.json`
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local out = {}
for _, folder in roblox.deserializeModel(fs.readFile("assets/Gear.rbxmx"))[1]:GetChildren() do
	for _, model in folder:GetChildren() do
		local parts = {}
		for _, part in model:GetDescendants() do
			if part:IsA("BasePart") and part.Transparency < 0.95 then
				local c = part.Color
				table.insert(parts, {
					shape = if part.ClassName == "WedgePart" then "Wedge" else part.Shape.Name,
					size = { part.Size.X, part.Size.Y, part.Size.Z }, cf = { part.CFrame:GetComponents() },
					color = string.format("#%02x%02x%02x", math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255)),
					material = part.Material.Name, alpha = 1 - part.Transparency,
				})
			end
		end
		out[model.Name] = { kind = folder.Name, parts = parts }
	end
end
fs.writeFile(process.args[1], serde.encode("json", out))
