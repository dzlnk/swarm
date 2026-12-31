--!strict
-- Wszystkie liczby do balansowania gry są tutaj.

export type EnemyType = {
	id: number,
	hp: number,
	speed: number,
	damage: number,
	radius: number,
	xp: number,
	from: number,
	weight: number,
	scale: number,
	color: { number },
}

local Config = {
	MaxPlayers = 4,
	RoundSeconds = 600, -- tyle trzeba przetrwać, żeby wygrać
	IntermissionSeconds = 15, -- odliczanie w lobby przed rundą
	ResultsSeconds = 10,
	StepSeconds = 1 / 20,

	ArenaHalfSize = 150,
	-- Maksymalnie 120: pozycje wszystkich wrogów muszą się zmieścić w jednym
	-- pakiecie UnreliableRemoteEvent (1000 bajtów).
	MaxEnemies = 120,
	MaxGems = 150,

	Player = {
		hp = 100,
		speed = 18,
		radius = 1.5,
		pickup = 11,
		respawnSeconds = 45,
		respawnHp = 0.5,
		shieldSeconds = 3,
		hurtSeconds = 0.8, -- przerwa między ciosami, żeby tłum nie zabijał w sekundę
	},

	-- Przy kilku graczach gra czeka na wybór ulepszenia najwyżej tyle sekund.
	CoopChoiceSeconds = 12,

	EnemyAttackSeconds = 1,
	EnemyHpPerMinute = 0.6,
	EnemyDamagePerMinute = 0.45,
	StartEnemies = 8, -- tylu zombie pojawia się od razu (najwyżej 10)
	SpawnPerSecond = 1.1,
	SpawnPerMinute = 0.55,
	ExtraPlayerSpawn = 1.5,
	ExtraPlayerEnemyHp = 0.8,
	ExtraPlayerBossHp = 1,
	SpawnMinDistance = 48,
	SpawnMaxDistance = 65,

	HealDropChance = 0.015,
	HealAmount = 25,

	BossTimes = { 180, 360, 540 },

	-- from = od której sekundy się pojawia, weight = jak często
	Enemies = {
		Walker = { id = 1, hp = 18, speed = 9, damage = 5, radius = 1.6, xp = 1, from = 0, weight = 10, scale = 1, color = { 92, 145, 78 } },
		Runner = { id = 2, hp = 14, speed = 15, damage = 4, radius = 1.3, xp = 1, from = 30, weight = 5, scale = 0.8, color = { 196, 142, 60 } },
		Tank = { id = 3, hp = 90, speed = 6.5, damage = 9, radius = 2.6, xp = 5, from = 90, weight = 2, scale = 1.6, color = { 92, 84, 140 } },
		Boss = { id = 4, hp = 360, speed = 7.5, damage = 11, radius = 5, xp = 40, from = 0, weight = 0, scale = 3.2, color = { 165, 52, 52 } },
	} :: { [string]: EnemyType },
}

-- Ile XP trzeba, żeby przejść z poziomu `level` na następny.
function Config.xpForLevel(level: number): number
	return math.floor(4 + (level - 1) + 0.05 * (level - 1) ^ 3)
end

return Config
