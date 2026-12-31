-- Omijanie budynków: lune run tests/navigation.luau
local process = require("@lune/process")
local Config = require("../src/shared/Config")
local Navigation = require("../src/shared/Navigation")
local Sim = require("../src/shared/Sim")

local DT = Config.StepSeconds

local function rng(seed: number): () -> number
	local state = seed
	return function()
		state = (state * 16807) % 2147483647
		return state / 2147483647
	end
end

local function rect(minX, maxX, minZ, maxZ)
	return { minX = minX, maxX = maxX, minZ = minZ, maxZ = maxZ }
end

-- Budynki 28 × 28 rozdzielone ulicami po 14 studów; w części auta i zaułki.
local function city()
	local list = {}
	for bx = -3, 3 do
		for bz = -3, 3 do
			local x, z = bx * 42 + 21, bz * 42 + 21
			if bx == 0 and bz == 0 then
				continue -- plac
			elseif (bx + bz) % 3 == 0 then
				-- Zaułek szerokości 4 przez środek.
				table.insert(list, rect(x - 14, x - 2, z - 14, z + 14))
				table.insert(list, rect(x + 2, x + 14, z - 14, z + 14))
			elseif (bx + bz) % 3 == 1 then
				-- Budynek w kształcie U.
				table.insert(list, rect(x - 14, x - 6, z - 14, z + 14))
				table.insert(list, rect(x + 6, x + 14, z - 14, z + 14))
				table.insert(list, rect(x - 14, x + 14, z - 14, z - 4))
			else
				table.insert(list, rect(x - 14, x + 14, z - 14, z + 14))
			end
		end
	end
	return list
end

local function inside(o, x, z, r)
	return x > o.minX - r and x < o.maxX + r and z > o.minZ - r and z < o.maxZ + r
end

local function touches(list, x, z, r)
	for _, o in list do
		if inside(o, x, z, r) then
			return true
		end
	end
	return false
end

local passed = 0
local function test(name: string, run: () -> ())
	local ok, message = pcall(run)
	if not ok then
		print("BŁĄD  " .. name .. "\n" .. tostring(message))
		process.exit(1)
	end
	passed += 1
	print("ok    " .. name)
end

-- Bez broni i z ogromnym zdrowiem: sprawdzamy tylko chodzenie.
-- Fale nie ruszają, dopóki test nie ustawi waveTimer = 0.
local function calmSim(seed, list, x, z)
	local sim = Sim.new({ random = rng(seed), arena = "City", obstacles = list })
	local player = sim:addPlayer(1, x, z)
	sim.waveTimer = math.huge
	player.stats.maxHp = 1e9
	player.hp = 1e9
	player.swordTimer = math.huge
	return sim, player
end

local CLASS_RADIUS = { 1, 1.6, 2.7, 5 }

test("każdy rodzaj wroga dochodzi do gracza z każdej strony miasta", function()
	local list = city()
	local spots = { { 0, 0 }, { 21, 21 }, { 42, 60 }, { 63, 25 }, { -1.0, 10 }, { 63, -21 }, { -21, 105 }, { 147, 147 } }
	for _, spot in spots do
		assert(not touches(list, spot[1], spot[2], 0), `zły punkt testu {spot[1]},{spot[2]}`)
		for _, kind in { "Walker", "Runner", "Brute", "Spitter", "Bomber", "MagmaBrute", "Yeti", "Titan" } do
			local def = Config.Enemies[kind]
			-- Plujący zatrzymuje się w zasięgu strzału, wybuchowy tuż przed graczem.
			local near = if def.style == "spit" then 28 elseif def.style == "explode" then 5 else def.radius + 2
			for a = 0, 5 do
				local sim, player = calmSim(a + 1, list, spot[1], spot[2])
				local angle = a / 6 * 2 * math.pi
				local enemy = sim:spawnEnemy(
					kind,
					math.clamp(math.cos(angle) * 140, -140, 140),
					math.clamp(math.sin(angle) * 140, -140, 140)
				)
				enemy.nextAttack = math.huge
				local limit = 600 / def.speed
				local arrived = false
				for _ = 1, limit / DT do
					sim:step(DT)
					assert(not touches(list, enemy.x, enemy.z, CLASS_RADIUS[enemy.class] - 0.02), `{kind} w ścianie`)
					local d = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2)
					if d <= near then
						arrived = true
						break
					end
				end
				assert(arrived, `{kind} nie doszedł do {spot[1]},{spot[2]} (kąt {a}), stoi w {enemy.x},{enemy.z}`)
			end
		end
	end
end)

test("boss idzie ulicą 14 studów, nie zahaczając o budynki", function()
	local list = city()
	local sim = calmSim(3, list, 126, 126)
	local boss = sim:spawnEnemy("Titan", -126, -126)
	boss.nextAttack = math.huge
	for _ = 1, 60 / DT do
		sim:step(DT)
		assert(boss.class == 4 and not touches(list, boss.x, boss.z, 4.98), "boss wchodzi w budynek")
	end
	assert(math.abs(boss.x - 126) + math.abs(boss.z - 126) < 10, "boss nie doszedł")
end)

test("tłum: nikt nie utyka, nikt nie wchodzi w ściany", function()
	local list = city()
	for seed = 1, 4 do
		local sim, player = calmSim(seed, list, 0, 0)
		sim.wave, sim.waveTimer = 38 + seed, 0
		sim:addPlayer(2, 0, 0)
		sim:killPlayer(2) -- drugi gracz tylko powiększa falę
		sim.players[2].respawnAsked = true
		local worst, most = 0, 0
		local since = {}
		for step = 1, 20 * 420 do
			-- Gracz przebiega ulicami od skrzyżowania do skrzyżowania.
			local leg = step * DT * 10 / 42
			local side = leg % 4
			local px = if side < 1 then side elseif side < 2 then 1 elseif side < 3 then 3 - side else 0
			local pz = if side < 1 then 0 elseif side < 2 then side - 1 elseif side < 3 then 1 else 4 - side
			if step < 20 * 300 then
				player.x, player.z = px * 42 - 42, pz * 42 - 42
			end
			sim:step(DT)
			most = math.max(most, #sim.enemies)
			for _, enemy in sim.enemies do
				assert(
					not touches(list, enemy.x, enemy.z, CLASS_RADIUS[enemy.class] - 0.02),
					`{enemy.kind} w ścianie: {enemy.x},{enemy.z}`
				)
				-- Utknięcie: daleko od gracza i prawie bez ruchu.
				local mark = since[enemy.id]
				local far = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2) > 45
				if enemy.def.style == "spit" and enemy.sees then
					far = false
				end
				if not far or not mark or math.abs(mark.x - enemy.x) + math.abs(mark.z - enemy.z) > 6 then
					since[enemy.id] = { x = enemy.x, z = enemy.z, time = sim.time }
				else
					worst = math.max(worst, sim.time - mark.time)
				end
			end
		end
		assert(most >= 50, `za mało wrogów w teście: {most}`)
		assert(worst < 12, `wróg stał {worst} s`)
		print(`      ziarno {seed}: najdłuższy postój {string.format("%.1f", worst)} s, wrogów naraz {most}`)
	end
end)

test("wrogowie pojawiają się w wolnych miejscach z drogą do gracza", function()
	local list = city()
	-- Zamknięte podwórko na placu: nic nie może się w nim pojawić.
	table.insert(list, rect(8, 34, 8, 10))
	table.insert(list, rect(8, 34, 32, 34))
	table.insert(list, rect(8, 10, 8, 34))
	table.insert(list, rect(32, 34, 8, 34))
	local random = rng(9)
	for seed = 1, 150 do
		local x, z = 0, 0
		repeat
			x, z = random() * 290 - 145, random() * 290 - 145
		until not touches(list, x, z, 1) and not inside(rect(8, 34, 8, 34), x, z, 0)
		local sim = calmSim(seed, list, x, z)
		sim.wave, sim.waveTimer = 59, 0
		for _ = 1, 3 do
			sim.burstTimer = 0
			sim:step(DT)
		end
		assert(#sim.enemies >= 10)
		for _, enemy in sim.enemies do
			assert(not touches(list, enemy.x, enemy.z, 0.98), "start w ścianie")
			assert(not inside(rect(8, 34, 8, 34), enemy.x, enemy.z, 0), "start w zamkniętym podwórku")
			local d = math.sqrt((enemy.x - x) ^ 2 + (enemy.z - z) ^ 2)
			assert(d > 28, `start za blisko gracza: {d}`)
			assert(sim.nav:route(1, enemy.x, enemy.z, sim.players, sim.time), "brak drogi")
		end
	end
end)

test("gracz zamknięty ze wszystkich stron: wrogowie i tak do niego trafią", function()
	local list = {
		rect(-40, 40, -40, -36),
		rect(-40, 40, 36, 40),
		rect(-40, -36, -40, 40),
		rect(36, 40, -40, 40),
	}
	local sim, player = calmSim(1, list, 0, 0)
	local enemy = sim:spawnEnemy("Walker", 100, 0)
	for _ = 1, 30 / DT do
		sim:step(DT)
	end
	assert(math.abs(enemy.x - player.x) + math.abs(enemy.z - player.z) < 6, "wróg został na zewnątrz")
end)

test("pociski zatrzymują się na budynkach i nie są marnowane", function()
	local wall = rect(10, 14, -20, 20)
	local sim = calmSim(1, { wall }, 0, 0)
	local player = sim.players[1]
	player.stats.boltCount = 1
	player.shield = 1e9
	local hidden = sim:spawnEnemy("Brute", 30, 0)
	hidden.hp = 1e9
	sim:step(DT)
	assert(#sim:takeEvents().shots == 0, "strzał w ścianę")
	hidden.x, hidden.z = 30, 0
	local seen = sim:spawnEnemy("Brute", -40, 0)
	seen.hp = 1e9
	player.boltTimer = 0
	sim:step(DT)
	local shots = sim:takeEvents().shots
	assert(#shots == 1 and shots[1].dx < -0.9, "powinien strzelić w widocznego")
	-- Cel znika, a na drodze pocisku jest ściana: numer musi trafić do ended.
	sim.enemies = {}
	local second, shooter = calmSim(1, { rect(10, 14, -20, 20) }, 0, 0)
	second:spawnEnemy("Walker", 7, 0)
	shooter.stats.boltCount = 1
	shooter.stats.boltPierce = 5
	second:step(DT)
	local id = second:takeEvents().shots[1].id
	local ended = false
	for _ = 1, 10 do
		second:step(DT)
		for _, gone in second:takeEvents().ended do
			ended = ended or gone == id
		end
		for _, bolt in second.bolts do
			assert(bolt.x <= 10.001, "pocisk w ścianie")
		end
	end
	assert(ended, "brak ended po trafieniu w ścianę")
end)

test("miecz, plucie i szarża liczą się ze ścianami", function()
	local list = { rect(4, 6, -60, 60) }
	local sim, player = calmSim(1, list, 0, 0)
	player.swordTimer, player.yaw = 0, -math.pi / 2 -- patrzy na +X
	player.stats.swordReach = 9
	local enemy = sim:spawnEnemy("Spitter", 9, 0)
	sim:step(DT)
	assert(enemy.hp == enemy.maxHp, "miecz tnie przez ścianę")
	assert(#sim.events.spits == 0, "plucie przez ścianę")
	sim.enemies = {}
	player.x, player.z = 0, 0
	local open, target = calmSim(1, { rect(30, 34, -140, 140) }, 0, 20)
	local boss = open:spawnEnemy("Yeti", 0, -20)
	boss.attackIndex, boss.nextAttack = 1, 0 -- następna w kolejce: szarża
	open:step(DT)
	local charge = open.events.telegraphs[1]
	assert(charge and charge.type == "charge", "brak szarży")
	target.x = 20
	for _ = 1, 3 / DT do
		open:step(DT)
		assert(not touches({ rect(30, 34, -140, 140) }, boss.x, boss.z, 4.98), "boss w ścianie")
	end
end)

test("ta sama tabela przeszkód: gotowa siatka, świeże pola", function()
	local list = city()
	local started = os.clock()
	local first = Navigation.new(list)
	local full = os.clock() - started
	first:route(1, 100, 0, { { x = 0, z = 0, alive = true } }, 500)
	started = os.clock()
	local second = Navigation.new(list)
	assert(os.clock() - started < full / 5, "siatka budowana od nowa")
	assert(first.classes[1].field and not second.classes[1].field, "stare pole w nowej rundzie")
	assert(second:route(1, 100, 0, { { x = -100, z = 0, alive = true } }, 0), "brak drogi")
end)

test("fale w mieście: kryształy i pociski poza ścianami, żadna fala nie staje", function()
	local list = city()
	for seed, arena in { "City", "Frost", "Inferno" } do
		local kills = 0
		local sim = Sim.new({ random = rng(seed), arena = arena, obstacles = list })
		for id = 1, 3 do
			sim:addPlayer(id, id * 3, 0)
		end
		sim.wave = 21
		local steps, waveStart, longest = 0, 0, 0
		while sim.wave < 29 do
			steps += 1
			for id, player in sim.players do
				player.x, player.z = 40 * math.sin(steps / 200 + id), 0
				player.yaw = steps / 10
				while player.offer do
					sim:choose(id, 1)
				end
				player.stats.boltCount = 3
				player.stats.boltDamage = 80 * sim.arena.power
				player.hp = player.stats.maxHp
				player.shield = 1
			end
			sim:step(DT)
			local events = sim:takeEvents()
			kills += #events.kills
			if events.waveStarted then
				waveStart = sim.time
			end
			longest = math.max(longest, sim.time - waveStart)
			assert(longest < 150, `fala {sim.wave} stanęła, wrogów {#sim.enemies}`)
			for _, gem in events.gemsAdded do
				assert(not touches(list, gem.x, gem.z, 0.98), "kryształ w ścianie")
				assert(sim.nav:route(1, gem.x, gem.z, sim.players, sim.time), "kryształ nie do zdobycia")
			end
			for _, bolt in sim.bolts do
				assert(not touches(list, bolt.x, bolt.z, -0.01), "pocisk w ścianie")
			end
		end
		print(`      {arena}: zabitych {kills}, najdłuższa fala {math.round(longest)} s`)
	end
end)

test("czas kroku przy 120 wrogach", function()
	local list = city()
	local started = os.clock()
	Navigation.new(list)
	local build = (os.clock() - started) * 1000
	for _, layout in { {}, list } do
		local sim = Sim.new({ random = rng(5), arena = "City", obstacles = layout })
		sim.waveTimer = math.huge
		for id = 1, 4 do
			local player = sim:addPlayer(id, 0, 0)
			player.stats.boltCount = 5
			player.stats.boltDamage, player.stats.swordDamage = 0, 0
		end
		for i = 1, 120 do
			local kinds = { "Walker", "Runner", "Brute", "Spitter" }
			sim:spawnEnemy(if i <= 1 then "Titan" else kinds[i % 4 + 1], (i * 37) % 280 - 140, (i * 91) % 280 - 140)
		end
		local total, worst, count = 0, 0, 0
		for step = 1, 2000 do
			for id, player in sim.players do
				player.x, player.z = 120 * math.sin(step / 300 + id * 1.6), if id % 2 == 0 then 42 else -42
				player.hp, player.shield = 100, 1
			end
			local before = os.clock()
			sim:step(DT)
			local spent = (os.clock() - before) * 1000
			sim:takeEvents()
			total += spent
			worst = math.max(worst, spent)
			count += 1
		end
		assert(#sim.enemies == 120, "liczba wrogów")
		assert(total / count < 8, "za wolny krok")
		print(
			string.format(
				"      %d przeszkód: średnio %.2f ms, najwięcej %.2f ms",
				#layout,
				total / count,
				worst
			)
		)
	end
	print(string.format("      budowa siatki: %.0f ms", build))
end)

print(`{passed} testów w porządku`)
