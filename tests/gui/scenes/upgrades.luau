-- Okna Upgrades, Arenas i Settings.
local R = require("@lune/roblox")
local Enum, Vector3 = R.Enum, R.Vector3
local World = require("../../roblox/world")
local I = require("../../roblox/instance")

local function text(ctx, path: string): string
	local at = ctx.player.PlayerGui
	for _, name in string.split(path, ".") do
		at = at:FindFirstChild(name, true) or error(`nie ma "{name}" w {path}`)
	end
	return at.Text
end
local function expect(what: string, got: any, wanted: any)
	if got ~= wanted then
		error(`{what}: jest "{got}", powinno być "{wanted}"`)
	end
end

return {
	upgrades = { run = function(ctx)
		ctx.open("Upgrades")
	end },
	-- Kraj bez płatnych losowań: szczęścia nie da się kupić, a lobby nie zachęca do niego wykrzyknikiem.
	upgradesNoLuck = { run = function(ctx)
		ctx.set({ NoPaidLuck = true })
		ctx.profile({ money = 420, perma = { money = 20, exp = 20, luck = 0, power = 20, health = 50 } })
		ctx.open("Upgrades")
		ctx.wait(0.3)
	end },
	-- Seria x10, potem pojedynczy zakup; wszystkie wzmocnienia włączone.
	upgradesBuy = { run = function(ctx)
		ctx.profile({ money = 48000, boosts = { money2 = 754, exp2 = 5400, luck2 = 61 } })
		ctx.open("Upgrades")
		ctx.wait(0.5)
		ctx.click("Upgrades.luck.Buy")
		ctx.wait(0.5)
		expect("jeden zakup", text(ctx, "Upgrades.luck.Level.Label"), "Lv 1 / 40")
		ctx.click("Upgrades.Mode2")
		ctx.wait(0.1)
		ctx.click("Upgrades.exp.Buy")
		ctx.wait(4)
		expect("seria x10", text(ctx, "Upgrades.exp.Level.Label"), "Lv 13 / 40")
	end },
	-- Bez pieniędzy i bez wzmocnień.
	upgradesPoor = { run = function(ctx)
		ctx.profile({ money = 120, boosts = {}, perma = { money = 0, exp = 0, luck = 40, power = 21, health = 49 } })
		ctx.open("Upgrades")
		ctx.wait(0.5)
		ctx.click("Upgrades.money.Buy")
	end },
	upgradesMax = { run = function(ctx)
		ctx.profile({ money = 3.4e9 })
		ctx.open("Upgrades")
		ctx.wait(0.5)
		ctx.click("Upgrades.Mode3")
	end },
	arenas = { run = function(ctx)
		ctx.open("Arenas")
	end },
	arenasLate = { run = function(ctx)
		ctx.profile({ best = { City = 134, Frost = 100, Inferno = 0 }, unlocked = { City = true, Frost = true, Inferno = true } })
		ctx.open("Arenas")
	end },
	arenasBottom = { run = function(ctx)
		ctx.open("Arenas")
		ctx.wait(0.5)
		ctx.find("Cards").CanvasPosition = R.Vector2.new(0, 700)
	end },
	-- PLAY zamyka okno.
	arenasPlay = { run = function(ctx)
		ctx.open("Arenas")
		ctx.wait(0.5)
		ctx.click("Arenas.Frost.Play")
		ctx.wait(0.5)
		if not ctx.find("Arenas") then
			error("zablokowana arena zamknęła okno")
		end
		ctx.click("Arenas.City.Play")
		ctx.wait(0.5)
		if ctx.find("Arenas") then
			error("okno nie zamknęło się po PLAY")
		end
	end },
	settings = { run = function(ctx)
		ctx.open("Settings")
	end },
	-- Brak zapisu, wyłączone wstrząsy, krok padem i przeciągnięcie myszą.
	settingsUnsaved = { run = function(ctx)
		ctx.profile({ saved = false })
		ctx.open("Settings")
		ctx.wait(0.5)
		ctx.click("Settings.shake.Toggle")
		ctx.wait(0.5)
		expect("wstrząsy", text(ctx, "Settings.shake.State"), "OFF")
		local Input = ctx.client.game:GetService("UserInputService")
		local Gui = ctx.client.game:GetService("GuiService")
		World.on(ctx.client, function()
			Gui.SelectedObject = ctx.find("Settings"):FindFirstChild("sfx", true):FindFirstChild("Slide")
		end)
		for _ = 1, 3 do
			World.fire(Input, "InputBegan", { KeyCode = Enum.KeyCode.DPadLeft, UserInputType = Enum.UserInputType.Gamepad1 })
		end
		ctx.wait(1)
		expect("pad", text(ctx, "Settings.sfx.Percent"), "70%")
		local hit = ctx.find("Settings"):FindFirstChild("music", true):FindFirstChild("Slide")
		-- Atrapa nie liczy AbsolutePosition, więc podajemy ją sami.
		local rail = hit:FindFirstChild("Rail")
		I.raw(rail, "AbsolutePosition", R.Vector2.new(100, 0))
		local press = { UserInputType = Enum.UserInputType.MouseButton1, Position = Vector3.new(100 + rail.AbsoluteSize.X * 0.25, 0, 0) }
		World.fire(hit, "InputBegan", press)
		World.fire(Input, "InputEnded", press)
		ctx.wait(0.5)
		expect("mysz", text(ctx, "Settings.music.Percent"), "25%")
		local Data = World.require(ctx.client, ctx.player:FindFirstChildOfClass("PlayerScripts").Client.Data)
		expect("zapis muzyki", Data.profile().settings.music, 0.25)
	end },
}
