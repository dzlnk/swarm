--!strict
-- Sklep za Robuxy. `id` = 0 oznacza, że produkt nie istnieje jeszcze na koncie Roblox:
-- GUI pokazuje wtedy "Soon". Po utworzeniu produktu wpisz tu jego id i cenę.
-- Nic losowego: kupujący zawsze wie, co dostaje.
export type Reward = { money: number?, boost: string?, seconds: number?, items: { string }? }
export type Product = {
	key: string,
	name: string,
	text: string,
	type: "product" | "pass",
	id: number,
	robux: number,
	group: "boosts" | "money" | "packs",
	badge: string?,
	rewards: { Reward },
}

local Products = {}

Products.Order = {
	{ key = "money2", name = "2x Money", text = "Double money for 30 minutes of play", type = "product", id = 0, robux = 49, group = "boosts", rewards = { { boost = "money2", seconds = 1800 } } },
	{ key = "exp2", name = "2x EXP", text = "Double EXP for 30 minutes of play", type = "product", id = 0, robux = 39, group = "boosts", rewards = { { boost = "exp2", seconds = 1800 } } },
	{ key = "luck2", name = "2x Luck", text = "Double luck for 30 minutes of play", type = "product", id = 0, robux = 59, group = "boosts", rewards = { { boost = "luck2", seconds = 1800 } } },
	{ key = "moneyS", name = "Handful of Cash", text = "+$10,000", type = "product", id = 0, robux = 49, group = "money", rewards = { { money = 10e3 } } },
	{ key = "moneyM", name = "Bag of Cash", text = "+$100,000", type = "product", id = 0, robux = 199, group = "money", badge = "2.5X VALUE", rewards = { { money = 100e3 } } },
	{ key = "moneyL", name = "Vault of Cash", text = "+$1,000,000", type = "product", id = 0, robux = 799, group = "money", badge = "BEST VALUE!", rewards = { { money = 1e6 } } },
	{ key = "starter", name = "Starter Pack", text = "Steel Sword, Riot Armor and $5,000", type = "product", id = 0, robux = 149, group = "packs", rewards = { { money = 5e3, items = { "steel", "riot" } } } },
	{ key = "hunter", name = "Hunter Pack", text = "Toxic Blade, Hazmat Suit and every boost for 1 hour", type = "product", id = 0, robux = 399, group = "packs", badge = "ALL BOOSTS", rewards = { { items = { "toxic", "hazmat" } }, { boost = "money2", seconds = 3600 }, { boost = "exp2", seconds = 3600 }, { boost = "luck2", seconds = 3600 } } },
	{ key = "legend", name = "Legend Pack", text = "Glacier Sword, Crystal Armor and $500,000", type = "product", id = 0, robux = 1499, group = "packs", badge = "MOST OP!", rewards = { { money = 500e3, items = { "glacier", "crystal" } } } },
} :: { Product }

Products.List = {} :: { [string]: Product }
Products.ById = {} :: { [number]: Product }
for _, product in Products.Order do
	Products.List[product.key] = product
	if product.id ~= 0 then
		Products.ById[product.id] = product
	end
end

return Products
