-- Tablica stylu: wszystkie klocki z Kit w jednym oknie.
local R = require("@lune/roblox")
local UDim2, Vector2 = R.UDim2, R.Vector2
return {
	kit = {
		run = function(ctx)
			local World = require("../../roblox/world")
			local gui = ctx.player:FindFirstChildOfClass("PlayerScripts").Client.gui
			local Kit = World.require(ctx.client, gui.Kit)
			World.on(ctx.client, function()
				local C = Kit.Color
				local screen = Kit.screen("KitDemo", 5)
				local window = Kit.window(screen.root, { title = "Style Kit", icon = "shop", color = C.green, width = 1040, height = 620 })
				window.resize(screen.space)
				local body = window.body
				local x = 20
				for i, spec in { { "Shop", "shop", C.green }, { "Swords", "sword", C.blue }, { "Gift", "gift", C.pink }, { "Soon", "lock", C.grey } } do
					local b = Kit.button(body, { text = spec[1], icon = spec[2], color = spec[3], size = UDim2.fromOffset(200, 64), position = UDim2.fromOffset(x, 20), iconScale = 1.15 })
					if i == 3 then
						Kit.badge(b.root, "!")
					end
					x += 222
				end
				for i, id in { "common", "rare", "epic", "legendary", "mythic" } do
					local color, name = Kit.rarity(id)
					local _, inner = Kit.card(body, { color = color, size = UDim2.fromOffset(186, 300), position = UDim2.fromOffset(20 + (i - 1) * 202, 110) })
					Kit.art(inner, { color = color, icon = ({ "starter", "moneyM", "hunter", "chest", "legend" })[i], size = UDim2.new(1, -12, 0, 130), position = UDim2.fromOffset(6, 6) })
					Kit.pill(inner, { text = string.upper(name), color = color, size = UDim2.fromOffset(120, 28), anchor = Vector2.new(0.5, 0.5), position = UDim2.new(0.5, 0, 0, 138) })
					Kit.text(inner, { text = "Item name", size = UDim2.new(1, -12, 0, 30), position = UDim2.fromOffset(6, 158) })
					Kit.text(inner, { text = "+35 damage", color = C.money, size = UDim2.new(1, -12, 0, 24), position = UDim2.fromOffset(6, 190) })
					Kit.button(inner, { text = Kit.short(1234567), icon = "cash", color = C.green, size = UDim2.new(1, -16, 0, 50), position = UDim2.new(0, 8, 1, -58) })
				end
				Kit.ribbon(body:FindFirstChild("Card"), "BEST VALUE!", C.red, 130)
				local bar = Kit.bar(body, { color = C.orange, size = UDim2.fromOffset(500, 34), position = UDim2.fromOffset(20, 440) })
				bar.set(0.62, "Wave 24  31 / 50", true)
				Kit.text(body, { text = "$633M", color = C.money, align = "Left", size = UDim2.fromOffset(200, 54), position = UDim2.fromOffset(550, 430) })
			end)
		end,
	},
}
