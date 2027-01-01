--!strict
-- Wszystkie dźwięki gry. Same dane; odtwarza je src/client/Audio.luau.
-- id 0 = cisza. `backup` wchodzi sam, gdy główny plik się nie wczyta.

export type Effect = {
	id: number,
	backup: number?,
	volume: number,
	pitch: { min: number, max: number },
	limit: number, -- ile naraz
	gap: number, -- najmniej sekund między odtworzeniami
	start: number?, -- ile sekund pominąć na początku
	backupStart: number?,
	hold: number?, -- przy pełnym limicie nowy ucina najstarszy dopiero po tylu sekundach
	climb: { step: number, max: number }?, -- seria podnosi wysokość dźwięku
	world: boolean?, -- zwykle gra w miejscu na arenie
	near: number?, -- do tej odległości pełna głośność (studs)
	far: number?, -- dalej już nie słychać
}
export type Music = {
	id: number,
	backup: number?,
	volume: number,
	from: number,
	to: number?, -- koniec pętli; bez niego koniec pliku
	overlap: number, -- przez tyle sekund dwie kopie przechodzą jedna w drugą
	fade: number, -- jak szybko muzyka wchodzi (i wycisza poprzednią)
	restart: boolean?, -- zawsze od początku; inaczej wraca tam, gdzie przerwała
}

local STEADY = { min = 1, max = 1 }

local Effects: { [string]: Effect } = {
	-- Okna i przyciski
	ui_click = { id = 15675059323, backup = 15675032796, volume = 0.6, pitch = { min = 0.98, max = 1.03 }, limit = 3, gap = 0.03, hold = 0 },
	ui_hover = { id = 17208343514, backup = 10066931761, volume = 0.5, pitch = { min = 0.97, max = 1.03 }, limit = 2, gap = 0.05, hold = 0 },
	ui_open = { id = 15675024286, backup = 10128766965, volume = 0.35, pitch = STEADY, limit = 2, gap = 0.05, start = 0.1, hold = 0 },
	ui_close = { id = 10066914500, backup = 15675012262, volume = 0.7, pitch = STEADY, limit = 2, gap = 0.05, start = 0.05, hold = 0 },
	ui_buy = { id = 10066947742, backup = 9113728049, volume = 0.8, pitch = STEADY, limit = 2, gap = 0.08, hold = 0 },
	ui_error = { id = 9113085665, backup = 10066926605, volume = 0.35, pitch = STEADY, limit = 1, gap = 0.12, hold = 0 },
	ui_equip = { id = 9119742750, backup = 9113154926, volume = 0.6, pitch = { min = 0.97, max = 1.03 }, limit = 2, gap = 0.06, hold = 0 },
	card_pick = { id = 10066968815, backup = 15675055424, volume = 0.8, pitch = STEADY, limit = 2, gap = 0.08, hold = 0 },
	loot = { id = 9125644323, backup = 9116421639, volume = 0.7, pitch = STEADY, limit = 2, gap = 0.15 },

	-- Przebieg gry
	level_up = { id = 9116422213, backup = 9119220836, volume = 0.6, pitch = STEADY, limit = 2, gap = 0.3 },
	wave_start = { id = 9114630843, backup = 9114631260, volume = 0.5, pitch = STEADY, limit = 1, gap = 1, start = 0.2 },
	wave_clear = { id = 9125641284, backup = 12222253, volume = 0.8, pitch = STEADY, limit = 1, gap = 1, start = 0.35 },
	unlock = { id = 9125492333, backup = 9116426727, volume = 0.5, pitch = STEADY, limit = 1, gap = 0.5, start = 0.1 },
	portal = { id = 9114055470, backup = 9125635650, volume = 0.6, pitch = STEADY, limit = 1, gap = 0.5, start = 0.1, backupStart = 0.25 },
	hurt = { id = 9120417141, backup = 9120417872, volume = 0.8, pitch = { min = 0.92, max = 1.06 }, limit = 2, gap = 0.35 },
	death = { id = 9125652432, backup = 9125652466, volume = 0.5, pitch = STEADY, limit = 1, gap = 1, start = 0.1 },
	step_lobby = { id = 0, volume = 0.5, pitch = STEADY, limit = 1, gap = 0.2 }, -- kroki odtwarza sam Roblox

	-- Walka: grają bardzo często
	swing = { id = 9120742710, backup = 12222200, volume = 0.4, pitch = { min = 0.92, max = 1.1 }, limit = 3, gap = 0.08, start = 0.03, world = true },
	hit = { id = 9114482141, backup = 9117969687, volume = 0.5, pitch = { min = 0.88, max = 1.14 }, limit = 4, gap = 0.05, hold = 0.2, world = true },
	crit = { id = 9119072660, backup = 9119746598, volume = 0.5, pitch = { min = 0.96, max = 1.08 }, limit = 2, gap = 0.1, start = 0.03, world = true },
	kill = { id = 9113663566, backup = 12222152, volume = 0.5, pitch = { min = 0.85, max = 1.15 }, limit = 4, gap = 0.06, start = 0.1, hold = 0.25, world = true },
	money = { id = 127645268874265, backup = 9113850236, volume = 0.6, pitch = { min = 0.98, max = 1.02 }, limit = 2, gap = 0.12, climb = { step = 0.02, max = 0.2 }, world = true },
	gem = { id = 9119834248, backup = 9126074189, volume = 0.4, pitch = { min = 0.95, max = 0.98 }, limit = 3, gap = 0.05, hold = 0.15, climb = { step = 0.03, max = 0.5 }, world = true },
	shoot = { id = 9125624733, backup = 9113149257, volume = 0.4, pitch = { min = 0.92, max = 1.1 }, limit = 3, gap = 0.09, start = 0.1, world = true },
	explode = { id = 9116973611, backup = 9120705982, volume = 0.6, pitch = { min = 0.88, max = 1.1 }, limit = 3, gap = 0.1, near = 20, far = 170, world = true },
	spit = { id = 9114810804, backup = 9114810985, volume = 0.5, pitch = { min = 0.9, max = 1.12 }, limit = 3, gap = 0.12, start = 0.15, world = true },

	-- Bossowie
	boss_warning = { id = 9118845472, backup = 9119164820, volume = 0.7, pitch = STEADY, limit = 1, gap = 3, start = 0.05 },
	boss_intro = { id = 9117876706, backup = 9126102254, volume = 0.8, pitch = STEADY, limit = 1, gap = 1, start = 0.1, near = 60, far = 400 },
	boss_roar = { id = 9113980319, backup = 9116302511, volume = 0.9, pitch = { min = 0.92, max = 1.04 }, limit = 2, gap = 0.4, start = 0.05, near = 50, far = 400, world = true },
	boss_slam = { id = 9125484526, backup = 9114362135, volume = 0.7, pitch = { min = 0.9, max = 1.06 }, limit = 3, gap = 0.12, start = 0.05, near = 35, far = 300, world = true },
	boss_charge = { id = 9114315023, backup = 9125989548, volume = 0.7, pitch = { min = 0.94, max = 1.05 }, limit = 2, gap = 0.3, start = 0.15, near = 35, far = 300, world = true },
	boss_step = { id = 9114362135, backup = 9125484526, volume = 0.6, pitch = { min = 0.7, max = 0.8 }, limit = 2, gap = 0.2, near = 60, far = 400 },
	boss_whoosh = { id = 9120742710, backup = 12222200, volume = 0.7, pitch = { min = 0.45, max = 0.55 }, limit = 2, gap = 0.2, start = 0.03, near = 60, far = 400 },
	boss_burst = { id = 9116973611, backup = 9120705982, volume = 0.8, pitch = { min = 0.65, max = 0.75 }, limit = 2, gap = 0.2, near = 60, far = 400 },
	boss_name = { id = 9114631260, backup = 9114630843, volume = 0.7, pitch = { min = 0.8, max = 0.8 }, limit = 1, gap = 1, start = 0.6, backupStart = 0.2 },
	boss_death = { id = 9114224354, backup = 9113987603, volume = 0.8, pitch = STEADY, limit = 1, gap = 0.5, near = 60, far = 400, world = true },
}

local Tracks: { [string]: Music } = {
	lobby = { id = 1842976958, backup = 1836105254, volume = 0.25, from = 0.1, to = 140.5, overlap = 2.5, fade = 2 },
	City = { id = 1847683623, backup = 1838643094, volume = 0.35, from = 0.2, to = 104.9, overlap = 2.5, fade = 2 },
	Frost = { id = 1837093783, backup = 1838643463, volume = 0.4, from = 0.3, to = 190.9, overlap = 3, fade = 2.5 },
	-- Zakres pętli niezmierzony; plik ma 139 s.
	Inferno = { id = 9044608698, backup = 9042632927, volume = 0.3, from = 0, overlap = 3, fade = 2 },
	boss = { id = 1837301451, backup = 9039866403, volume = 0.45, from = 0.1, to = 228.7, overlap = 2.5, fade = 0.8, restart = true },
	results = { id = 15675069601, backup = 1840068145, volume = 0.8, from = 0, to = 95.5, overlap = 2, fade = 0.6, restart = true },
}

return { Effects = Effects, Music = Tracks }
