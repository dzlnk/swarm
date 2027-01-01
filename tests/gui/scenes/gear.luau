-- Swords, Armors i Inventory.
local R = require("@lune/roblox")
local function scene(run, settle)
	return { run = run, settle = settle }
end
local RICH = { money = 250000 }
local FOUND = {
	money = 5.2e6, sword = "yeti", armor = "titan",
	swords = { wood = true, iron = true, steel = true, butcher = true, toxic = true, frost = true, yeti = true },
	armors = { cloth = true, leather = true, riot = true, mutant = true, titan = true, fur = true }, unlocked = { City = true, Frost = true },
}
local NEW = { money = 40, sword = "wood", armor = "cloth", swords = { wood = true }, armors = { cloth = true } }
local function text(ctx, name)
	return ctx.find("Preview"):FindFirstChild(name, true).Face.Label.Text
end
local function expect(ctx, wanted)
	local got = text(ctx, "Main")
	if got ~= wanted then
		error(`przycisk: "{got}", oczekiwano "{wanted}"`)
	end
end
return {
	swords = scene(function(ctx)
		ctx.open("Swords")
	end),
	-- Kupno i założenie; stan przycisku sprawdzany po każdym kroku.
	swordsBuy = scene(function(ctx)
		ctx.profile({ money = 30000 })
		ctx.open("Swords")
		ctx.wait(0.5)
		expect(ctx, "Equipped")
		ctx.click("Windows.Item_toxic")
		ctx.wait(0.2)
		expect(ctx, "Buy $22K")
		ctx.click("Windows.Preview.Main")
		ctx.wait(1)
		expect(ctx, "Equip")
		ctx.click("Windows.Preview.Main")
		ctx.wait(1)
		expect(ctx, "Equipped")
		ctx.click("Windows.Item_frost")
		ctx.wait(0.2)
		expect(ctx, "Need $442K more")
		ctx.click("Windows.Item_toxic")
	end),
	swordsPoor = scene(function(ctx)
		ctx.open("Swords")
		ctx.click("Windows.Item_frost")
	end),
	swordsBoss = scene(function(ctx)
		ctx.open("Swords")
		ctx.click("Windows.Item_plague")
	end),
	armors = scene(function(ctx)
		ctx.profile(RICH)
		ctx.open("Armors")
		ctx.click("Windows.Item_fur")
	end),
	armorsBoss = scene(function(ctx)
		ctx.open("Armors")
		ctx.click("Windows.Item_titan")
	end),
	inventory = scene(function(ctx)
		ctx.profile(FOUND)
		ctx.open("Inventory")
		ctx.wait(0.3)
		ctx.click("Windows.Item_butcher")
	end),
	inventoryNew = scene(function(ctx)
		ctx.profile(NEW)
		ctx.open("Inventory")
		ctx.click("Windows.TabArmors")
	end),
	loot = scene(function(ctx)
		ctx.profile(FOUND)
		ctx.open("Inventory")
		ctx.click("Windows.TabLoot")
	end),
	lootNew = scene(function(ctx)
		ctx.profile(NEW)
		ctx.open("Inventory")
		ctx.click("Windows.TabLoot")
	end),
	-- Dół książki łupów: zamknięta arena.
	lootEnd = scene(function(ctx)
		ctx.profile(FOUND)
		ctx.open("Inventory")
		ctx.click("Windows.TabLoot")
		ctx.wait(0.3)
		ctx.find("LootBook").CanvasPosition = R.Vector2.new(0, 560)
	end),
	-- Modele 3D zamiast ikon, zamknięcie okna i ponowne otwarcie, przejście do sklepu z ekwipunku.
	gear3d = scene(function(ctx)
		local World = require("../../roblox/world")
		World.on(ctx.client, function()
			local storage = ctx.client.game:GetService("ReplicatedStorage")
			local function new(class, name, parent)
				local object = require("../../roblox/instance").create(class)
				object.Name = name
				object.Parent = parent
				return object
			end
			local swords = new("Folder", "Swords", new("Folder", "Gear", storage))
			for _, id in { "steel", "toxic", "plague" } do
				local model = new("Model", id, swords)
				new("Part", "Blade", model)
			end
		end)
		ctx.open("Swords")
		ctx.click("Windows.Item_toxic")
		ctx.wait(0.5)
		ctx.click("Windows.Item_plague")
		local views = 0
		for _, object in ctx.find("Item_toxic"):GetDescendants() do
			-- Z wgranymi arkuszami jest ikona, a model 3D tylko bez nich (NO_SHEETS=1).
			views += if object:IsA("ViewportFrame") or (object.Name == "Icon" and object:IsA("ImageLabel") and object.Image ~= "") then 1 else 0
		end
		if views < 1 then
			error("brak obrazka miecza")
		end
		ctx.open("Inventory")
		ctx.wait(0.3)
		ctx.click("Windows.More")
		ctx.wait(0.3)
		if not ctx.find("SwordsGrid") or ctx.find("TabLoot") then
			error("sklep się nie otworzył")
		end
	end),
}
