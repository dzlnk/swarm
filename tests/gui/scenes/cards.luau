-- Karty ulepszeń, łup z bossa i wyniki.
local RUN = { Phase = "Playing", Arena = "City", Wave = 24, Level = 7 }

-- Podgląd nie ma skryptów serwera, więc wybór karty odbiera tu zapis.
local function listenChoose(): { any }
	local World = require("../../roblox/world")
	local got = {}
	World.on(World.server, function()
		World.server.game:GetService("ReplicatedStorage").Remotes.Choose.OnServerEvent:Connect(function(_, serial, index)
			table.insert(got, { serial, index })
		end)
	end)
	return got
end

local function results(changes: { [string]: any }): { [string]: any }
	local data: { [string]: any } = { arena = "City", wave = 31, best = 63, isRecord = false, kills = 1842, level = 23, money = 12850, loot = {} }
	for key, value in changes do
		data[key] = value
	end
	return data
end

return {
	levelup = {
		background = "run",
		run = function(ctx)
			ctx.set(RUN)
			ctx.set({ Lv_damage = 3, Lv_speed = 1, Paused = true })
			ctx.event("Offer", 1, { "damage", "bolts", "speed" })
		end,
	},
	levelup_long = {
		background = "run",
		run = function(ctx)
			ctx.set(RUN)
			ctx.set({ Lv_crit = 4, Lv_bolts = 2, Lv_pierce = 3 })
			ctx.event("Offer", 1, { "crit", "pierce", "lifesteal" })
		end,
	},
	levelup_two = {
		background = "run",
		run = function(ctx)
			ctx.set(RUN)
			ctx.set({ Lv_might = 4 })
			ctx.event("Offer", 1, { "might", "heal" })
		end,
	},
	levelup_picked = {
		background = "run", settle = 0.4,
		run = function(ctx)
			local got = listenChoose()
			ctx.set(RUN)
			ctx.event("Offer", 7, { "damage", "aura", "pickup" })
			ctx.wait(1)
			ctx.click("Cards.Slot2.Card")
			ctx.click("Cards.Slot1.Card") -- zablokowana
			ctx.wait(0.1)
			assert(#got == 1 and got[1][1] == 7 and got[1][2] == 2, "Choose: zły wybór")
		end,
	},
	-- Dwóch graczy: pasek czasu na wybór. Pad: zaznaczona pierwsza karta.
	levelup_coop = {
		background = "run", settle = 4,
		run = function(ctx)
			local World = require("../../roblox/world")
			local Enum = require("@lune/roblox").Enum
			local I = require("../../roblox/instance")
			World.join("Friend", World.Vector2.new(1280, 720))
			ctx.wait(0.2)
			World.on(ctx.client, function()
				I.raw(ctx.client.game:GetService("UserInputService"), "PreferredInput", Enum.PreferredInput.Gamepad)
			end)
			ctx.set(RUN)
			ctx.set({ Lv_hp = 2, Paused = true })
			ctx.event("Offer", 1, { "hp", "blades", "reach" })
			ctx.wait(0.5)
			local selected = ctx.client.game:GetService("GuiService").SelectedObject
			assert(selected and selected.Parent.Name == "Slot1", "pad: brak zaznaczenia")
		end,
	},
	-- Drugi poziom od razu po pierwszym, potem zamknięcie. Zostaje pusty ekran gry.
	levelup_flow = {
		background = "run",
		run = function(ctx)
			local got = listenChoose()
			ctx.set(RUN)
			ctx.event("Offer", 1, { "damage", "aura", "pickup" })
			ctx.click("Cards.Slot1.Card") -- za wcześnie
			ctx.wait(1)
			assert(#got == 0, "wybór w czasie ochrony")
			ctx.click("Cards.Slot1.Card")
			ctx.event("Offer", 2, { "hp", "regen", "rate" })
			ctx.wait(1)
			assert(ctx.player:GetAttribute("UiOpen") == true, "karty powinny trzymać kursor")
			ctx.click("Cards.Slot3.Card")
			ctx.wait(2.2)
			ctx.click("Cards.Slot3.Card") -- brak odpowiedzi serwera, więc można ponowić
			ctx.wait(0.1)
			assert(#got == 3 and got[3][1] == 2 and got[3][2] == 3, "Choose: ponowienie")
			ctx.event("Offer", 2, {})
			assert(ctx.player:GetAttribute("UiOpen") == false, "karty nie oddały kursora")
			ctx.wait(1)
			assert(not ctx.find("Cards").Enabled, "karty zostały na ekranie")
		end,
	},
	loot_chest = {
		settle = 1.35,
		run = function(ctx)
			ctx.event("Loot", { itemId = "plague", isNew = true, money = 0 })
		end,
	},
	loot_new = {
		settle = 3,
		run = function(ctx)
			ctx.event("Loot", { itemId = "plague", isNew = true, money = 0 })
		end,
	},
	-- Pierwszy łup założony, drugi (powtórka) sam wchodzi za nim.
	loot_duplicate = {
		settle = 2,
		run = function(ctx)
			ctx.event("Loot", { itemId = "titan", isNew = true, money = 0 })
			ctx.event("Loot", { itemId = "butcher", isNew = false, money = 837 })
			ctx.wait(3)
			ctx.click("Rewards.Loot.Equip")
			ctx.wait(1)
		end,
	},
	loot_run = {
		background = "run", settle = 2.2,
		run = function(ctx)
			ctx.set(RUN)
			ctx.event("Loot", { itemId = "butcher", isNew = true, money = 0 })
			ctx.event("Loot", { itemId = "mutant", isNew = false, money = 1250 })
		end,
	},
	loot_run_duplicate = {
		background = "run", settle = 2,
		run = function(ctx)
			ctx.set(RUN)
			ctx.event("Loot", { itemId = "mutant", isNew = false, money = 1250 })
			assert(ctx.player:GetAttribute("UiOpen") ~= true, "łup w grze nie może blokować")
		end,
	},
	results = {
		background = "run", settle = 3,
		run = function(ctx)
			ctx.set({ Phase = "Results", Arena = "City" })
			ctx.event("Results", results({}))
		end,
	},
	results_loot = {
		background = "run", settle = 3,
		run = function(ctx)
			ctx.set({ Phase = "Results", Arena = "City" })
			ctx.event("Results", results({ wave = 54, best = 63, loot = { "butcher", "mutant" } }))
		end,
	},
	results_record_unlock = {
		background = "run", settle = 2.4,
		run = function(ctx)
			ctx.set({ Phase = "Results", Arena = "City" })
			ctx.event("Results", results({ wave = 103, best = 103, isRecord = true, kills = 5120, level = 61, money = 284500, loot = { "butcher", "mutant", "titan" }, unlocked = "Frost" }))
		end,
	},
	results_unlock = {
		background = "run", settle = 2.4,
		run = function(ctx)
			ctx.set({ Phase = "Results", Arena = "Frost" })
			ctx.event("Results", results({ arena = "Frost", wave = 100, best = 100, isRecord = true, unlocked = "Inferno" }))
		end,
	},
	-- "Lobby" zamyka wyniki i prosi serwer o powrót bez czekania na koniec odliczania.
	results_lobby = {
		background = "run",
		run = function(ctx)
			local World = require("../../roblox/world")
			local asked
			World.on(ctx.client, function()
				local Data = World.require(ctx.client, ctx.player:FindFirstChildOfClass("PlayerScripts").Client.Data)
				Data.action = function(name)
					asked = name
					return true
				end
			end)
			ctx.set({ Phase = "Results", Arena = "City" })
			ctx.event("Results", results({}))
			ctx.wait(1)
			ctx.click("Rewards.Results.Lobby")
			ctx.wait(0.2)
			assert(asked == "exit" and not ctx.find("Results"), "Lobby ma od razu wracać")
			assert(ctx.player:GetAttribute("UiOpen") == false, "wyniki nie oddały kursora")
		end,
	},
	-- "Play again" zamyka wyniki i oddaje kursor.
	results_again = {
		background = "run",
		run = function(ctx)
			ctx.set({ Phase = "Results", Arena = "City" })
			ctx.event("Results", results({}))
			ctx.wait(1)
			assert(ctx.player:GetAttribute("UiOpen") == true, "wyniki powinny trzymać kursor")
			ctx.click("Rewards.Results.Play")
			ctx.wait(1)
			assert(ctx.player:GetAttribute("UiOpen") == false, "wyniki nie oddały kursora")
			ctx.event("Results", results({ isRecord = true }))
			ctx.wait(0.5)
			ctx.set(RUN)
			ctx.wait(0.2)
			assert(not ctx.find("Results"), "wyniki zostały w grze")
			assert(ctx.player:GetAttribute("UiOpen") == false, "wyniki nie oddały kursora")
		end,
	},
}
