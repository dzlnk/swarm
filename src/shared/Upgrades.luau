--!strict
-- Ulepszenia zbierane w trakcie rundy i to, co robią. Nowe: wpis w List + linijka w stats().
-- Wszystko liczy się od zestawu gracza (miecz, zbroja, stałe ulepszenia) i w procentach,
-- dlatego ma sens także przy dziesiątkach tysięcy życia.
local Config = require("./Config")

export type Levels = { [string]: number }
-- `health` to samo zdrowie dodane przez zbroję (jak w Items), bez Config.Player.hp.
-- power, healthMult, money, exp i luck to mnożniki, defense to część obrażeń 0..1.
export type Loadout = {
	swordDamage: number,
	health: number,
	defense: number,
	power: number,
	healthMult: number,
	money: number,
	exp: number,
	luck: number,
}
export type Stats = {
	maxHp: number,
	speed: number,
	pickup: number,
	regen: number, -- część maksymalnego zdrowia na sekundę
	defense: number,
	lifesteal: number, -- część maksymalnego zdrowia za celne cięcie
	swordDamage: number,
	swordReach: number,
	swordArc: number, -- stopnie
	swordSeconds: number,
	critChance: number,
	critDamage: number, -- mnożnik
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
export type Upgrade = {
	id: string,
	name: string,
	text: string,
	icon: string,
	max: number,
	needs: string?, -- pojawia się dopiero, gdy gracz ma to ulepszenie
}

local Upgrades = {}

Upgrades.BaseLoadout = {
	swordDamage = 10,
	health = 0,
	defense = 0,
	power = 1,
	healthMult = 1,
	money = 1,
	exp = 1,
	luck = 1,
} :: Loadout

Upgrades.List = {
	{ id = "damage", name = "Raw Power", text = "+25% damage with all weapons", icon = "💥", max = 8 },
	{ id = "rate", name = "Frenzy", text = "Sword and bolts attack 14% faster", icon = "⚡", max = 6 },
	{ id = "reach", name = "Giant Blade", text = "+15% sword reach and a wider swing", icon = "⚔️", max = 5 },
	{ id = "crit", name = "Killer Instinct", text = "+8% critical chance, +20% critical damage", icon = "🎯", max = 5 },
	{ id = "bolts", name = "Magic Bolts", text = "+1 bolt that hunts the nearest zombies", icon = "🔮", max = 5 },
	{ id = "pierce", name = "Piercing Bolts", text = "Bolts hit 1 more zombie and deal +15% damage", icon = "🏹", max = 4, needs = "bolts" },
	{ id = "blades", name = "Blade Storm", text = "+1 blade spinning around you", icon = "🌀", max = 5 },
	{ id = "aura", name = "Burning Aura", text = "Burns every zombie near you, grows each level", icon = "🔥", max = 5 },
	{ id = "hp", name = "Iron Heart", text = "+20% max health", icon = "❤️", max = 6 },
	{ id = "regen", name = "Regeneration", text = "Heal 0.8% of max health every second", icon = "🌿", max = 5 },
	{ id = "lifesteal", name = "Vampire", text = "Every sword swing that hits heals 0.4% health", icon = "🩸", max = 4 },
	{ id = "speed", name = "Lightning Boots", text = "+8% movement speed", icon = "👟", max = 5 },
	{ id = "pickup", name = "Magnet", text = "+50% pickup range", icon = "🧲", max = 3 },
} :: { Upgrade }

-- Bez limitu: pokazywane, gdy wszystko inne jest na maksimum.
Upgrades.Might = { id = "might", name = "Limit Break", text = "+10% damage. No limits!", icon = "👑", max = math.huge } :: Upgrade
Upgrades.Heal = { id = "heal", name = "Second Wind", text = "Heal 50% of max health", icon = "🩹", max = math.huge } :: Upgrade
Upgrades.HealPart = 0.5

Upgrades.ById = { heal = Upgrades.Heal, might = Upgrades.Might } :: { [string]: Upgrade }
for _, upgrade in Upgrades.List do
	Upgrades.ById[upgrade.id] = upgrade
end

function Upgrades.stats(levels: Levels, loadout: Loadout?): Stats
	local gear = loadout or Upgrades.BaseLoadout
	local function lv(id: string): number
		return levels[id] or 0
	end
	local base = Config.Player
	local damage = gear.swordDamage * gear.power * (1 + 0.25 * lv("damage")) * 1.1 ^ lv("might")
	local rate = 1.14 ^ lv("rate")
	return {
		maxHp = (base.hp + gear.health) * gear.healthMult * (1 + 0.2 * lv("hp")),
		speed = base.speed * (1 + 0.08 * lv("speed")),
		pickup = base.pickup * (1 + 0.5 * lv("pickup")),
		regen = 0.008 * lv("regen"),
		defense = math.clamp(gear.defense, 0, 0.9),
		lifesteal = 0.004 * lv("lifesteal"),
		swordDamage = damage,
		swordReach = base.swordReach * (1 + 0.15 * lv("reach")),
		swordArc = math.min(base.swordArc + 14 * lv("reach"), 360),
		swordSeconds = base.swordSeconds / rate,
		critChance = math.min(base.critChance + 0.08 * lv("crit"), 1),
		critDamage = 2 + 0.2 * lv("crit"),
		boltDamage = 0.7 * damage * (1 + 0.15 * lv("pierce")),
		boltCooldown = 0.8 / rate,
		boltCount = lv("bolts"),
		boltPierce = lv("pierce"),
		bladeCount = lv("blades"),
		bladeRadius = 8,
		bladeDamage = 0.9 * damage,
		auraRadius = if lv("aura") > 0 then 9 + 1.5 * lv("aura") else 0,
		auraDamage = 0.15 * lv("aura") * damage,
	}
end

-- Losuje do trzech różnych ulepszeń, które nie są jeszcze na maksimum.
function Upgrades.roll(levels: Levels, random: () -> number): { string }
	local pool = {}
	for _, upgrade in Upgrades.List do
		if (levels[upgrade.id] or 0) < upgrade.max and (not upgrade.needs or (levels[upgrade.needs] or 0) > 0) then
			table.insert(pool, upgrade.id)
		end
	end
	local picked = {}
	while #picked < 3 and #pool > 0 do
		table.insert(picked, table.remove(pool, math.floor(random() * #pool) + 1) :: string)
	end
	if #picked == 0 then
		return { "might", "heal" }
	end
	return picked
end

return Upgrades
