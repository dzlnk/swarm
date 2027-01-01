--!strict
-- Miecze i zbroje. Rzeczy z `price` są w sklepie za pieniądze, z `boss` wypadają z bossów.
export type Item = {
	id: string,
	kind: "sword" | "armor",
	name: string,
	rarity: string,
	order: number,
	price: number?,
	boss: { arena: string, wave: number, chance: number }?,
	damage: number?, -- miecz: obrażenia ciosu
	health: number?, -- zbroja: dodatkowe zdrowie
	defense: number?, -- zbroja: część obrażeń, którą zatrzymuje (0..1)
}

local Items = {}

Items.Rarities = {
	common = { name = "Common", color = { 190, 195, 205 }, order = 1 },
	rare = { name = "Rare", color = { 70, 150, 255 }, order = 2 },
	epic = { name = "Epic", color = { 175, 85, 255 }, order = 3 },
	legendary = { name = "Legendary", color = { 255, 180, 40 }, order = 4 },
	mythic = { name = "Mythic", color = { 255, 60, 90 }, order = 5 },
}

local function sword(id: string, name: string, rarity: string, damage: number, price: number?, boss: any?): Item
	return { id = id, kind = "sword", name = name, rarity = rarity, order = 0, damage = damage, price = price, boss = boss }
end
local function armor(id: string, name: string, rarity: string, health: number, defense: number, price: number?, boss: any?): Item
	return { id = id, kind = "armor", name = name, rarity = rarity, order = 0, health = health, defense = defense, price = price, boss = boss }
end
local function drop(arena: string, wave: number, chance: number)
	return { arena = arena, wave = wave, chance = chance }
end

-- Kolejność na liście = kolejność w sklepie.
Items.Swords = {
	sword("wood", "Wooden Sword", "common", 10, 0),
	sword("iron", "Iron Sword", "common", 18, 300),
	sword("steel", "Steel Sword", "common", 32, 3e3),
	sword("butcher", "Butcher's Cleaver", "rare", 48, nil, drop("City", 25, 0.35)),
	sword("toxic", "Toxic Blade", "rare", 60, 22e3),
	sword("plague", "Plague Scythe", "legendary", 130, nil, drop("City", 75, 0.12)),
	sword("frost", "Frost Blade", "rare", 150, 450e3),
	sword("glacier", "Glacier Sword", "epic", 380, 900e3),
	sword("yeti", "Yeti Fang", "epic", 520, nil, drop("Frost", 25, 0.3)),
	sword("aurora", "Aurora Blade", "legendary", 1200, nil, drop("Frost", 75, 0.1)),
	sword("lava", "Lava Blade", "epic", 1450, 10e6),
	sword("demon", "Demon Sword", "legendary", 6000, 110e6),
	sword("hellfire", "Hellfire", "legendary", 12000, nil, drop("Inferno", 25, 0.25)),
	sword("apocalypse", "Apocalypse", "mythic", 40000, nil, drop("Inferno", 100, 0.08)),
} :: { Item }

Items.Armors = {
	armor("cloth", "Torn Hoodie", "common", 0, 0, 0),
	armor("leather", "Leather Jacket", "common", 40, 0.05, 450),
	armor("riot", "Riot Armor", "common", 100, 0.1, 4e3),
	armor("mutant", "Mutant Hide", "rare", 170, 0.14, nil, drop("City", 50, 0.3)),
	armor("hazmat", "Hazmat Suit", "rare", 240, 0.16, 35e3),
	armor("titan", "Titan Plate", "legendary", 600, 0.24, nil, drop("City", 100, 0.15)),
	armor("fur", "Warrior Furs", "rare", 700, 0.22, 600e3),
	armor("crystal", "Crystal Armor", "epic", 1800, 0.28, 1e6),
	armor("wendigo", "Wendigo Hide", "epic", 2400, 0.31, nil, drop("Frost", 50, 0.25)),
	armor("ice", "Ice King Armor", "legendary", 5800, 0.38, nil, drop("Frost", 100, 0.12)),
	armor("obsidian", "Obsidian Armor", "epic", 6500, 0.36, 15e6),
	armor("dragon", "Dragon Armor", "legendary", 32000, 0.42, 160e6),
	armor("reaper", "Reaper's Cloak", "legendary", 50000, 0.45, nil, drop("Inferno", 50, 0.2)),
	armor("overlord", "Overlord Armor", "mythic", 150000, 0.52, nil, drop("Inferno", 100, 0.06)),
} :: { Item }

Items.ById = {} :: { [string]: Item }
for _, list in { Items.Swords, Items.Armors } do
	for i, item in list do
		item.order = i
		assert(not Items.ById[item.id], "powtórzone id przedmiotu: " .. item.id)
		Items.ById[item.id] = item
	end
end

return Items
