--!strict
-- Zasady i liczby gry. Przedmioty: Items, stałe ulepszenia: Perma, ulepszenia w rundzie: Upgrades.

export type EnemyType = {
	id: number,
	name: string,
	hp: number,
	speed: number,
	damage: number,
	radius: number,
	height: number,
	xp: number,
	money: number,
	from: number, -- od której fali
	weight: number, -- jak często (0 = tylko boss)
	style: string, -- "melee" | "spit" | "explode" | "boss"
	attacks: { string }?, -- boss: rodzaje ataków
	color: { number },
}
export type Arena = {
	id: string,
	order: number,
	name: string,
	origin: any, -- Vector3 (vector.create działa też w testach poza Robloxem)
	power: number, -- mnożnik życia i obrażeń zombie
	money: number, -- mnożnik pieniędzy
	enemies: { string },
	bosses: { [number]: string },
	next: string?,
}

local Config = {
	MaxPlayers = 4,
	ResultsSeconds = 8,
	StepSeconds = 1 / 20,
	ArenaHalfSize = 150,
	LobbyCenter = vector.create(0, 0, 600),

	-- Najwyżej 120: pozycje wrogów muszą się zmieścić w jednym pakiecie (1000 bajtów).
	MaxEnemies = 120,
	MaxGems = 150,

	BossEvery = 25,
	UnlockWave = 100,
	BossIntroSeconds = 7,
	WavePauseSeconds = 2,

	Player = {
		hp = 100,
		speed = 20,
		radius = 1.5,
		pickup = 11,
		respawnSeconds = 30,
		respawnHp = 0.5,
		shieldSeconds = 3,
		hurtSeconds = 0.6,
		swordReach = 9,
		swordArc = 150, -- stopnie
		swordSeconds = 0.5,
		critChance = 0.08,
	},

	-- Przy kilku graczach gra czeka na wybór ulepszenia najwyżej tyle sekund.
	CoopChoiceSeconds = 12,

	EnemyAttackSeconds = 1,
	HpPerWave = 1.073,
	DamagePerWave = 1.0385,
	MoneyPerWave = 1.03,
	-- Łagodny początek na pierwszej arenie: w 1. fali zombie biją za tyle, a pełną siłę mają od podanej fali.
	EasyStart = { damage = 0.5, untilWave = 9 },
	ExtraPlayerEnemies = 0.6,
	ExtraPlayerEnemyHp = 0.5,
	ExtraPlayerBossHp = 0.9,
	SpawnMinDistance = 40,
	SpawnMaxDistance = 65,

	HealDropChance = 0.02,
	HealPart = 0.25,

	Enemies = {
		-- City
		Walker = { id = 1, name = "Zombie", hp = 34, speed = 10, damage = 7, radius = 1.6, height = 5.5, xp = 1, money = 2, from = 1, weight = 10, style = "melee", color = { 92, 145, 78 } },
		Runner = { id = 2, name = "Runner", hp = 24, speed = 17, damage = 5.5, radius = 1.3, height = 5, xp = 1, money = 3, from = 4, weight = 5, style = "melee", color = { 196, 142, 60 } },
		Brute = { id = 3, name = "Brute", hp = 190, speed = 7.5, damage = 15, radius = 2.6, height = 8.5, xp = 5, money = 12, from = 15, weight = 2, style = "melee", color = { 92, 84, 140 } },
		Spitter = { id = 4, name = "Spitter", hp = 42, speed = 9, damage = 9.5, radius = 1.6, height = 5.5, xp = 2, money = 5, from = 10, weight = 3, style = "spit", color = { 120, 200, 60 } },
		-- Frost
		Frozen = { id = 5, name = "Frozen", hp = 32, speed = 11, damage = 8, radius = 1.5, height = 5.5, xp = 1, money = 2, from = 1, weight = 10, style = "melee", color = { 150, 190, 215 } },
		SnowRunner = { id = 6, name = "Snow Runner", hp = 22, speed = 18, damage = 6.5, radius = 1.4, height = 5, xp = 1, money = 3, from = 4, weight = 5, style = "melee", color = { 200, 225, 240 } },
		FrostBrute = { id = 7, name = "Frost Brute", hp = 205, speed = 7.5, damage = 17, radius = 2.5, height = 8.5, xp = 5, money = 12, from = 15, weight = 2, style = "melee", color = { 90, 130, 190 } },
		IceSpitter = { id = 8, name = "Ice Spitter", hp = 40, speed = 11, damage = 11, radius = 1.5, height = 6, xp = 2, money = 5, from = 10, weight = 3, style = "spit", color = { 110, 220, 255 } },
		-- Inferno
		Burned = { id = 9, name = "Burned", hp = 37, speed = 10.5, damage = 8.5, radius = 1.6, height = 5.5, xp = 1, money = 2, from = 1, weight = 10, style = "melee", color = { 90, 50, 40 } },
		Imp = { id = 10, name = "Imp", hp = 25, speed = 18.5, damage = 7, radius = 1.3, height = 4, xp = 1, money = 3, from = 4, weight = 5, style = "melee", color = { 210, 50, 40 } },
		MagmaBrute = { id = 11, name = "Magma Brute", hp = 220, speed = 7.5, damage = 18, radius = 2.7, height = 9, xp = 5, money = 12, from = 15, weight = 2, style = "melee", color = { 255, 110, 30 } },
		Bomber = { id = 12, name = "Bomber", hp = 50, speed = 13, damage = 25, radius = 1.9, height = 5.5, xp = 3, money = 6, from = 10, weight = 3, style = "explode", color = { 255, 170, 40 } },
		-- Bosses, City
		Butcher = { id = 20, name = "The Butcher", hp = 3000, speed = 9, damage = 15, radius = 4, height = 14, xp = 40, money = 400, from = 25, weight = 0, style = "boss", attacks = { "slam", "charge" }, color = { 165, 52, 52 } },
		Mutant = { id = 21, name = "The Mutant", hp = 5500, speed = 10, damage = 20, radius = 4.5, height = 16, xp = 60, money = 900, from = 50, weight = 0, style = "boss", attacks = { "slam", "summon", "charge" }, color = { 90, 170, 70 } },
		Plague = { id = 22, name = "Plague Doctor", hp = 4300, speed = 9, damage = 22, radius = 4, height = 16, xp = 80, money = 1800, from = 75, weight = 0, style = "boss", attacks = { "rain", "summon" }, color = { 120, 70, 150 } },
		Titan = { id = 23, name = "City Titan", hp = 1900, speed = 8, damage = 26, radius = 5, height = 22, xp = 120, money = 5000, from = 100, weight = 0, style = "boss", attacks = { "slam", "rain", "charge", "summon" }, color = { 80, 85, 95 } },
		-- Bosses, Frost
		Yeti = { id = 30, name = "Yeti", hp = 3300, speed = 10, damage = 16, radius = 4, height = 14, xp = 40, money = 400, from = 25, weight = 0, style = "boss", attacks = { "slam", "charge" }, color = { 225, 235, 245 } },
		Wendigo = { id = 31, name = "Wendigo", hp = 5500, speed = 12, damage = 21, radius = 4, height = 16, xp = 60, money = 900, from = 50, weight = 0, style = "boss", attacks = { "charge", "slam" }, color = { 110, 90, 75 } },
		IceWitch = { id = 32, name = "Ice Witch", hp = 4000, speed = 9, damage = 23, radius = 3.5, height = 16, xp = 80, money = 1800, from = 75, weight = 0, style = "boss", attacks = { "rain", "summon" }, color = { 120, 200, 255 } },
		IceKing = { id = 33, name = "Ice King", hp = 2000, speed = 8.5, damage = 25, radius = 5, height = 22, xp = 120, money = 5000, from = 100, weight = 0, style = "boss", attacks = { "slam", "rain", "charge", "summon" }, color = { 70, 130, 230 } },
		-- Bosses, Inferno
		Hellhound = { id = 40, name = "Hellhound", hp = 6000, speed = 14, damage = 16, radius = 4.5, height = 11, xp = 40, money = 400, from = 25, weight = 0, style = "boss", attacks = { "charge", "slam" }, color = { 230, 90, 40 } },
		Reaper = { id = 41, name = "The Reaper", hp = 6500, speed = 11, damage = 21, radius = 4, height = 18, xp = 60, money = 900, from = 50, weight = 0, style = "boss", attacks = { "charge", "slam", "summon" }, color = { 45, 40, 55 } },
		LavaGolem = { id = 42, name = "Lava Golem", hp = 3800, speed = 7.5, damage = 24, radius = 5, height = 19, xp = 80, money = 1800, from = 75, weight = 0, style = "boss", attacks = { "slam", "rain" }, color = { 255, 110, 30 } },
		Overlord = { id = 43, name = "The Overlord", hp = 2200, speed = 10, damage = 20, radius = 5, height = 25, xp = 150, money = 8000, from = 100, weight = 0, style = "boss", attacks = { "slam", "rain", "charge", "summon" }, color = { 200, 30, 40 } },
	} :: { [string]: EnemyType },

	Arenas = {
		City = { id = "City", order = 1, name = "Abandoned City", origin = vector.create(0, 0, 0), power = 1, money = 1, enemies = { "Walker", "Runner", "Brute", "Spitter" }, bosses = { [25] = "Butcher", [50] = "Mutant", [75] = "Plague", [100] = "Titan" }, next = "Frost" },
		Frost = { id = "Frost", order = 2, name = "Frozen Outpost", origin = vector.create(1000, 0, 0), power = 32, money = 50, enemies = { "Frozen", "SnowRunner", "FrostBrute", "IceSpitter" }, bosses = { [25] = "Yeti", [50] = "Wendigo", [75] = "IceWitch", [100] = "IceKing" }, next = "Inferno" },
		Inferno = { id = "Inferno", order = 3, name = "Inferno", origin = vector.create(2000, 0, 0), power = 385, money = 2500, enemies = { "Burned", "Imp", "MagmaBrute", "Bomber" }, bosses = { [25] = "Hellhound", [50] = "Reaper", [75] = "LavaGolem", [100] = "Overlord" }, next = nil },
	} :: { [string]: Arena },
}

function Config.isBossWave(wave: number): boolean
	return wave % Config.BossEvery == 0
end

-- Po setnej fali bossowie wracają od początku, coraz silniejsi.
function Config.bossFor(arena: string, wave: number): string
	return Config.Arenas[arena].bosses[(wave - 1) % 100 + 1]
end

-- Ilu zombie jest w zwykłej fali dla jednego gracza.
function Config.waveSize(wave: number): number
	return math.min(9 + math.floor(wave * 0.95), 75)
end

-- Ile XP trzeba, żeby przejść z poziomu `level` na następny.
function Config.xpForLevel(level: number): number
	return math.floor(5 + (level - 1) * 3 + 0.12 * (level - 1) ^ 2.2)
end

return Config
