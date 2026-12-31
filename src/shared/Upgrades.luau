--!strict
-- Lista ulepszeń i to, co robią. Nowe ulepszenie: wpis w List + linijka w stats().
local Config = require("./Config")

export type Levels = { [string]: number }
export type Stats = {
	maxHp: number,
	speed: number,
	pickup: number,
	regen: number,
	armor: number,
	boltDamage: number,
	boltCooldown: number,
	boltCount: number,
	boltPierce: number,
	bladeCount: number,
	bladeRadius: number,
	bladeDamage: number,
	auraRadius: number,
	auraDamage: number,
}
export type Upgrade = { id: string, name: string, text: string, icon: string, max: number }

local Upgrades = {}

Upgrades.List = {
	{ id = "damage", name = "Mocniejsze pociski", text = "+25% obrażeń wszystkich broni", icon = "💥", max = 8 },
	{ id = "rate", name = "Szybki spust", text = "Strzelasz o 15% częściej", icon = "⚡", max = 6 },
	{ id = "count", name = "Dodatkowy pocisk", text = "+1 pocisk w każdej salwie", icon = "🔫", max = 4 },
	{ id = "pierce", name = "Przebicie", text = "Pocisk trafia o 1 wroga więcej", icon = "🎯", max = 4 },
	{ id = "blades", name = "Wirujące ostrza", text = "+1 ostrze krążące wokół ciebie", icon = "🗡️", max = 5 },
	{ id = "aura", name = "Trująca aura", text = "Rani wrogów blisko ciebie, rośnie z poziomem", icon = "☣️", max = 5 },
	{ id = "hp", name = "Twardziel", text = "+40 maksymalnego zdrowia", icon = "❤️", max = 5 },
	{ id = "regen", name = "Regeneracja", text = "+2 zdrowia na sekundę", icon = "🌿", max = 4 },
	{ id = "armor", name = "Pancerz", text = "Każdy cios słabszy o 3", icon = "🛡️", max = 3 },
	{ id = "speed", name = "Szybkie buty", text = "+8% szybkości biegu", icon = "👟", max = 4 },
	{ id = "pickup", name = "Magnes", text = "Zbierasz kryształy z większej odległości", icon = "🧲", max = 4 },
} :: { Upgrade }

-- Pokazywane, gdy wszystko inne jest na maksimum.
Upgrades.Heal = { id = "heal", name = "Apteczka", text = "Leczy 50 zdrowia", icon = "🩹", max = math.huge } :: Upgrade

Upgrades.ById = { heal = Upgrades.Heal } :: { [string]: Upgrade }
for _, upgrade in Upgrades.List do
	Upgrades.ById[upgrade.id] = upgrade
end

function Upgrades.stats(levels: Levels): Stats
	local function lv(id: string): number
		return levels[id] or 0
	end
	local power = 1 + 0.25 * lv("damage")
	return {
		maxHp = Config.Player.hp + 40 * lv("hp"),
		speed = Config.Player.speed * (1 + 0.08 * lv("speed")),
		pickup = Config.Player.pickup * (1 + 0.5 * lv("pickup")),
		regen = 2 * lv("regen"),
		armor = 3 * lv("armor"),
		boltDamage = 15 * power,
		boltCooldown = 0.5 * 0.85 ^ lv("rate"),
		boltCount = 1 + lv("count"),
		boltPierce = lv("pierce"),
		bladeCount = lv("blades"),
		bladeRadius = 8,
		bladeDamage = 26 * power,
		auraRadius = if lv("aura") > 0 then 9 + 1.5 * lv("aura") else 0,
		auraDamage = 5 * lv("aura") * power,
	}
end

-- Losuje do trzech różnych ulepszeń, które nie są jeszcze na maksimum.
function Upgrades.roll(levels: Levels, random: () -> number): { string }
	local pool = {}
	for _, upgrade in Upgrades.List do
		if (levels[upgrade.id] or 0) < upgrade.max then
			table.insert(pool, upgrade.id)
		end
	end
	local picked = {}
	while #picked < 3 and #pool > 0 do
		table.insert(picked, table.remove(pool, math.floor(random() * #pool) + 1) :: string)
	end
	if #picked == 0 then
		table.insert(picked, "heal")
	end
	return picked
end

return Upgrades
