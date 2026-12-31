--!strict
-- Stałe ulepszenia kupowane w lobby za pieniądze. Działają w każdej rundzie.
export type Perma = { id: string, name: string, text: string, max: number, step: number, basePrice: number, growth: number }

local Perma = {}

Perma.List = {
	{ id = "money", name = "More Money", text = "+10% money from zombies", max = 50, step = 0.1, basePrice = 200, growth = 1.32 },
	{ id = "exp", name = "More EXP", text = "+8% EXP in a run", max = 40, step = 0.08, basePrice = 250, growth = 1.34 },
	{ id = "luck", name = "Luck", text = "+6% boss loot chance", max = 40, step = 0.06, basePrice = 400, growth = 1.36 },
	{ id = "power", name = "Power", text = "+8% damage", max = 50, step = 0.08, basePrice = 300, growth = 1.33 },
	{ id = "health", name = "Toughness", text = "+8% health", max = 50, step = 0.08, basePrice = 250, growth = 1.33 },
} :: { Perma }

Perma.ById = {} :: { [string]: Perma }
for _, perma in Perma.List do
	Perma.ById[perma.id] = perma
end

-- Cena przejścia z `level` na `level + 1`; nil, gdy to już maksimum.
function Perma.price(id: string, level: number): number?
	local perma = Perma.ById[id]
	if not perma or level >= perma.max then
		return nil
	end
	return math.floor(perma.basePrice * perma.growth ^ level)
end

-- Mnożnik przy danym poziomie, np. 1.3.
function Perma.multiplier(id: string, level: number): number
	return 1 + Perma.ById[id].step * level
end

return Perma
