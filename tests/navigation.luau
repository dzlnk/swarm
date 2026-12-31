-- lune run tests/navigation.luau [ścieżka do starego Sim, względem tests/, do porównania]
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
local function calmSim(seed, list, x, z)
	local sim = Sim.new(rng(seed), list)
	local player = sim:addPlayer(1, x, z)
	player.stats.maxHp = 1e9
	player.hp = 1e9
	player.stats.boltCooldown = 1e9
	player.boltTimer = 1e9
	return sim, player
end

local CLASS_RADIUS = { 1, 1.6, 2.6, 5 }

test("bez przeszkód wynik jest taki sam jak przed zmianą", function()
	local path = process.args[1]
	if not path then
		print("      (pominięte: brak ścieżki do starego Sim)")
		return
	end
	local Old = (require)(path)
	for seed = 1, 3 do
		local sims = { Old.new(rng(seed)), Sim.new(rng(seed)), Sim.new(rng(seed), {}) }
		for _, sim in sims do
			for id = 1, seed do
				sim:addPlayer(id, id * 5, 0).stats.maxHp = 1e6
				sim.players[id].hp = 1e6
			end
		end
		for step = 1, 20 * 200 do
			local want
			for _, sim in sims do
				for id, player in sim.players do
					player.x, player.z = 60 * math.sin(step / 90 + id), 60 * math.cos(step / 70)
					player.hp = math.max(player.hp, 1e5)
					while player.offer do
						sim:choose(id, 1)
					end
				end
				sim:step(DT)
				local events = sim:takeEvents()
				local parts = { sim.time, #sim.bolts, #sim.gems, #events.shots, #events.ended, sim.totalXp }
				for _, enemy in sim.enemies do
					table.insert(parts, enemy.x)
					table.insert(parts, enemy.z)
					table.insert(parts, enemy.hp)
				end
				local got = table.concat(parts, ",")
				want = want or got
				assert(got == want, `różnica w kroku {step}, ziarno {seed}`)
			end
		end
	end
end)

test("każdy rodzaj wroga dochodzi do gracza z każdej strony miasta", function()
	local list = city()
	local spots = { { 0, 0 }, { 21, 21 }, { 42, 60 }, { 63, 25 }, { -1.0, 10 }, { 63, -21 }, { -21, 105 }, { 147, 147 } }
	for _, spot in spots do
		assert(not touches(list, spot[1], spot[2], 0), `zły punkt testu {spot[1]},{spot[2]}`)
		for kind, def in Config.Enemies do
			for a = 0, 5 do
				local sim, player = calmSim(a + 1, list, spot[1], spot[2])
				local angle = a / 6 * 2 * math.pi
				local enemy = sim:spawnEnemy(
					kind,
					math.clamp(math.cos(angle) * 140, -140, 140),
					math.clamp(math.sin(angle) * 140, -140, 140)
				)
				local limit = 600 / def.speed
				local arrived = false
				for _ = 1, limit / DT do
					sim.spawnBudget = -10
					sim:step(DT)
					assert(not touches(list, enemy.x, enemy.z, CLASS_RADIUS[enemy.class] - 0.02), `{kind} w ścianie`)
					local d = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2)
					if d <= def.radius + 2 then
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
	local boss = sim:spawnEnemy("Boss", -126, -126)
	for _ = 1, 60 / DT do
		sim.spawnBudget = -10
		sim:step(DT)
		assert(boss.class == 4 and not touches(list, boss.x, boss.z, 4.98), "boss wchodzi w budynek")
	end
	assert(math.abs(boss.x - 126) + math.abs(boss.z - 126) < 10, "boss nie doszedł")
end)

test("tłum: nikt nie utyka, nikt nie wchodzi w ściany", function()
	local list = city()
	for seed = 1, 4 do
		local sim, player = calmSim(seed, list, 0, 0)
		local worst = 0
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
			for _, enemy in sim.enemies do
				assert(
					not touches(list, enemy.x, enemy.z, CLASS_RADIUS[enemy.class] - 0.02),
					`{enemy.kind} w ścianie: {enemy.x},{enemy.z}`
				)
				-- Utknięcie: daleko od gracza i prawie bez ruchu.
				local mark = since[enemy.id]
				local far = math.sqrt((enemy.x - player.x) ^ 2 + (enemy.z - player.z) ^ 2) > 45
				if not far or not mark or math.abs(mark.x - enemy.x) + math.abs(mark.z - enemy.z) > 6 then
					since[enemy.id] = { x = enemy.x, z = enemy.z, time = sim.time }
				else
					worst = math.max(worst, sim.time - mark.time)
				end
			end
		end
		assert(#sim.enemies >= 100, "za mało wrogów w teście")
		assert(worst < 12, `wróg stał {worst} s`)
		print(`      ziarno {seed}: najdłuższy postój {string.format("%.1f", worst)} s, wrogów {#sim.enemies}`)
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
		sim.time = 170
		sim.nextBoss = 1
		sim.time = 180
		sim.spawnBudget = 10
		sim:step(DT)
		assert(#sim.enemies >= 10)
		for _, enemy in sim.enemies do
			assert(not touches(list, enemy.x, enemy.z, 0.98), "start w ścianie")
			assert(not inside(rect(8, 34, 8, 34), enemy.x, enemy.z, 0), "start w zamkniętym podwórku")
			local d = math.sqrt((enemy.x - x) ^ 2 + (enemy.z - z) ^ 2)
			assert(d > 35, `start za blisko gracza: {d}`)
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
		sim.spawnBudget = -10
		sim:step(DT)
	end
	assert(math.abs(enemy.x - player.x) + math.abs(enemy.z - player.z) < 6, "wróg został na zewnątrz")
end)

test("pociski zatrzymują się na budynkach i nie są marnowane", function()
	local wall = rect(10, 14, -20, 20)
	local sim = Sim.new(rng(1), { wall })
	local player = sim:addPlayer(1, 0, 0)
	player.shield = 1e9
	local hidden = sim:spawnEnemy("Tank", 30, 0)
	hidden.hp = 1e9
	sim.spawnBudget = -1e9
	sim:step(DT)
	assert(#sim:takeEvents().shots == 0, "strzał w ścianę")
	hidden.x, hidden.z = 30, 0
	local seen = sim:spawnEnemy("Tank", -40, 0)
	seen.hp = 1e9
	player.boltTimer = 0
	sim:step(DT)
	local shots = sim:takeEvents().shots
	assert(#shots == 1 and shots[1].dx < -0.9, "powinien strzelić w widocznego")
	-- Cel znika, a na drodze pocisku jest ściana: numer musi trafić do ended.
	sim.enemies = {}
	local second = Sim.new(rng(1), { rect(10, 14, -20, 20) })
	local shooter = second:addPlayer(1, 0, 0)
	second.spawnBudget = -1e9
	second:spawnEnemy("Walker", 7, 0)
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

test("pełna runda: strzały, kryształy i pociski poza ścianami", function()
	local list = city()
	local kills = 0
	for seed = 1, 3 do
		local sim = Sim.new(rng(seed), list)
		for id = 1, 4 do
			sim:addPlayer(id, id * 3, 0)
		end
		local steps = 0
		while not sim.result and steps < 20 * 700 do
			steps += 1
			for id, player in sim.players do
				player.x, player.z = 40 * math.sin(steps / 200 + id), 0
				while player.offer do
					sim:choose(id, 1)
				end
				player.stats.maxHp = 1e9
				player.hp = 1e9
			end
			sim:step(DT)
			local events = sim:takeEvents()
			kills += #events.kills
			for _, gem in events.gemsAdded do
				assert(not touches(list, gem.x, gem.z, 0.98), "kryształ w ścianie")
				assert(sim.nav:route(1, gem.x, gem.z, sim.players, sim.time), "kryształ nie do zdobycia")
			end
			for _, bolt in sim.bolts do
				assert(not touches(list, bolt.x, bolt.z, -0.01), "pocisk w ścianie")
			end
		end
		assert(sim.result == "win", `wynik: {sim.result}, czas {sim.time}`)
	end
	print(`      zabitych: {kills}`)
end)

test("czas kroku przy 120 wrogach", function()
	local list = city()
	local started = os.clock()
	Navigation.new(list)
	local build = (os.clock() - started) * 1000
	for _, layout in { {}, list } do
		local sim = Sim.new(rng(5), layout)
		for id = 1, 4 do
			local player = sim:addPlayer(id, 0, 0)
			player.stats.boltCount = 5
			player.stats.boltDamage = 0
		end
		for i = 1, 120 do
			local kinds = { "Walker", "Runner", "Tank" }
			sim:spawnEnemy(if i <= 2 then "Boss" else kinds[i % 3 + 1], (i * 37) % 280 - 140, (i * 91) % 280 - 140)
		end
		local total, worst, count = 0, 0, 0
		for step = 1, 2000 do
			for id, player in sim.players do
				player.x, player.z = 120 * math.sin(step / 300 + id * 1.6), if id % 2 == 0 then 42 else -42
				player.hp = 100
			end
			local before = os.clock()
			sim:step(DT)
			local spent = (os.clock() - before) * 1000
			sim:takeEvents()
			total += spent
			worst = math.max(worst, spent)
			count += 1
		end
		assert(#sim.enemies == 120)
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
