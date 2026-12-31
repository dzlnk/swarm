-- Atrapa src/client/Data.luau: profil w pamięci i uproszczone zasady serwera.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Items = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Items"))
local Perma = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Perma"))

local Data = {}
local profile: any = {
	money = 15400,
	swords = { wood = true, iron = true, steel = true, butcher = true }, armors = { cloth = true, leather = true, riot = true },
	sword = "steel", armor = "leather",
	perma = { money = 6, exp = 3, luck = 0, power = 4, health = 50 },
	best = { City = 63, Frost = 0, Inferno = 0 }, unlocked = { City = true },
	boosts = { money2 = 754 }, kills = 3127, bossKills = 4, runs = 12, dailyAt = 0,
	settings = { music = 0.6, sfx = 1, shake = true }, saved = true,
}
local listeners: { any } = {}
local function changed()
	profile = table.clone(profile)
	for _, listener in table.clone(listeners) do
		listener(profile)
	end
end
function Data.start() end
function Data.profile()
	return profile
end
function Data.onProfile(listener)
	table.insert(listeners, listener)
	listener(profile)
	return function()
		local at = table.find(listeners, listener)
		if at then
			table.remove(listeners, at)
		end
	end
end
function Data.preview(changes)
	for key, value in changes do
		profile[key] = value
	end
	changed()
end
function Data.action(name, argument)
	task.wait(0.1)
	if name == "buy" then
		local item = Items.ById[argument]
		if profile.money < (item.price or math.huge) then
			return false, "Not enough money"
		end
		profile.money -= item.price
		local list = if item.kind == "sword" then "swords" else "armors"
		profile[list] = table.clone(profile[list])
		profile[list][argument] = true
	elseif name == "equip" then
		profile[Items.ById[argument].kind] = argument
	elseif name == "perma" then
		local price = Perma.price(argument, profile.perma[argument])
		if not price or profile.money < price then
			return false, "Not enough money"
		end
		profile.money -= price
		profile.perma = table.clone(profile.perma)
		profile.perma[argument] += 1
	elseif name == "setting" then
		profile.settings = table.clone(profile.settings)
		profile.settings[argument.key] = argument.value
	elseif name == "daily" then
		profile.money += 500
		profile.dailyAt = os.time()
	end
	changed()
	return true
end
return Data
