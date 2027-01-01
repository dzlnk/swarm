--!strict
-- Bot o przeciętnych umiejętnościach przechodzi grę od zera: gra rundę po rundzie
-- w prawdziwym Sim, a pomiędzy nimi kupuje to, co opłaca się najbardziej.
-- Pokazuje, ile trwa dojście do bossów i aren i czy po drodze nie ma ściany.
--   lune run tests/balance.luau                                 pierwsze 8 rund
--   lune run tests/balance.luau -- progress 1 200 80 /tmp/s.json
--       ziarno, najwyżej tyle rund, tyle sekund liczenia; plik pozwala kontynuować
--   lune run tests/balance.luau -- team City 25 3               1-4 graczy z typowym sprzętem, 3 próby
--   lune run tests/balance.luau -- first 20                     pierwsza runda nowego gracza
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local Config = require("../src/shared/Config")
local Items = require("../src/shared/Items")
local Perma = require("../src/shared/Perma")
local Sim = require("../src/shared/Sim")
local Upgrades = require("../src/shared/Upgrades")

type Profile = {
	money: number,
	owned: { [string]: boolean },
	sword: string,
	armor: string,
	perma: { [string]: number },
	best: { [string]: number },
	unlocked: { [string]: boolean },
	lastIncome: number,
	rate: { [string]: number }, -- zarobek na sekundę w ostatniej rundzie na arenie
}
type Mind = {
	timer: number,
	moveX: number,
	moveZ: number,
	nextX: number,
	nextZ: number,
	aim: number, -- niedokładność celowania
	noticed: { [Sim.Hazard]: number }, -- od kiedy bot widzi zapowiedź (inf = przegapił)
	trace: { number }, -- zdrowie 0..1 co krok, ostatnie 10 s
}
type Report = {
	wave: number, -- ostatnia przeszła fala
	time: number, -- czas gry razem z kartami i wejściami bossów
	level: number,
	money: { number },
	waves: { number },
	bosses: { { wave: number, seconds: number, won: boolean } },
	loot: { string },
	fall: number?, -- od ostatniego momentu z 90% zdrowia do śmierci
	drop: number, -- największa część zdrowia stracona w 2 s
	deaths: number,
}

local DT = Config.StepSeconds
local REACTION = 0.3
local WOBBLE = 0.45
local SLIP = 0.1
local MISS = 0.2 -- szansa, że bot przegapi zapowiedź ataku
local CARD_SECONDS = 3
local LOBBY_SECONDS = 35
local RUN_LIMIT = 3 * 3600

local obstacles: { [string]: { any } } = {}

-- Obrót przeszkód jest co 90°, więc wystarczy zamienić boki.
local function readObstacles(arena: string): { any }
	if obstacles[arena] then
		return obstacles[arena]
	end
	local map = roblox.deserializeModel(fs.readFile(`assets/arenas/{arena}.rbxmx`))[1] :: any
	local origin = Config.Arenas[arena].origin
	local list = {}
	for _, part in map:FindFirstChild("Obstacles"):GetDescendants() do
		if part.ClassName == "Part" then
			local center, size = part.CFrame.Position - roblox.Vector3.new(origin.x, 0, origin.z), part.Size
			local turned = math.abs(part.CFrame.RightVector.X) < 0.5
			local x, z = if turned then size.Z / 2 else size.X / 2, if turned then size.X / 2 else size.Z / 2
			table.insert(list, { minX = center.X - x, maxX = center.X + x, minZ = center.Z - z, maxZ = center.Z + z })
		end
	end
	obstacles[arena] = list
	return list
end

-- Bot -----------------------------------------------------------------------

local GOOD = { damage = 3, bolts = 3, blades = 2.5, rate = 2.5, aura = 2, crit = 2, hp = 2, regen = 1.5, lifesteal = 1.5, reach = 1.5 }

-- Połowę kart wybiera z sensem, resztę na chybił trafił.
local function pickCard(offer: { string }): number
	if math.random() < 0.5 then
		return math.random(#offer)
	end
	local best, bestValue = 1, -1
	for i, id in offer do
		local value = ((GOOD :: any)[id] or 1) * (0.7 + 0.6 * math.random())
		if value > bestValue then
			best, bestValue = i, value
		end
	end
	return best
end

local function hazardPenalty(hazard: Sim.Hazard, x: number, z: number): number
	if hazard.type == "summon" then
		return 0
	elseif hazard.type == "charge" then
		local dx, dz = hazard.x2 - hazard.x, hazard.z2 - hazard.z
		local length = math.max(math.sqrt(dx * dx + dz * dz), 0.1)
		local rx, rz = x - hazard.x, z - hazard.z
		local along = (rx * dx + rz * dz) / length
		local side = math.abs(rx * dz - rz * dx) / length
		local inside = hazard.radius / 2 + 1.5 - side
		return if along > -1 and along < length + 1 and inside > 0 then 3 + inside else 0
	end
	local inside = hazard.radius + 1.5 - math.sqrt((x - hazard.x) ^ 2 + (z - hazard.z) ^ 2)
	return if inside > 0 then (if hazard.type == "spit" then 1 else 3) + inside * 0.5 else 0
end

-- Ocenia 16 kierunków i postój: trzyma wrogów na długość miecza, ucieka z zapowiedzi,
-- zbiera kryształy. Tego, co za plecami, prawie nie widzi.
local function decide(sim: Sim.Sim, player: Sim.Player, mind: Mind): (number, number)
	local nav = sim.nav
	local limit = Config.ArenaHalfSize - 3
	local near = {}
	local target: Sim.Enemy?, targetDistance = nil, math.huge
	local part = player.hp / player.stats.maxHp
	local margin = if part < 0.4 then 5 else 2.6
	for _, enemy in sim.enemies do
		local dx, dz = enemy.x - player.x, enemy.z - player.z
		local distance = math.sqrt(dx * dx + dz * dz)
		if distance < targetDistance then
			target, targetDistance = enemy, distance
		end
		if distance < 20 and enemy.def.style ~= "spit" then
			local ahead = (-math.sin(player.yaw) * dx - math.cos(player.yaw) * dz) / math.max(distance, 0.1)
			local weight = if ahead < -0.2 then 0.35 else 1
			if enemy.def.style == "boss" then
				weight *= 3
			elseif enemy.fuseAt then
				weight *= 4
			end
			table.insert(near, { x = enemy.x, z = enemy.z, speed = enemy.def.speed, reach = enemy.def.radius + (if enemy.fuseAt then 7 else 2), weight = weight })
		end
	end
	local gemX, gemZ, gemScore = 0, 0, 0
	for _, gem in sim.gems do
		local distance = math.sqrt((gem.x - player.x) ^ 2 + (gem.z - player.z) ^ 2)
		if distance < 45 then
			local score = (if gem.heal then (if part < 0.7 then 14 else 0) else math.min(gem.xp, 6)) / (distance + 6)
			if score > gemScore then
				gemX, gemZ, gemScore = gem.x, gem.z, score
			end
		end
	end
	local dangers = {}
	for _, hazard in sim.hazards do
		local since = mind.noticed[hazard]
		if not since then
			since = if math.random() < MISS then math.huge else sim.time + 0.1 + 0.25 * math.random()
			mind.noticed[hazard] = since :: number
		end
		if sim.time >= since :: number then
			table.insert(dangers, hazard)
		end
	end

	local bestX, bestZ, best = 0, 0, -math.huge
	for i = 0, 16 do
		local dirX, dirZ = 0, 0
		if i > 0 then
			dirX, dirZ = math.cos(i * math.pi / 8), math.sin(i * math.pi / 8)
		end
		local score = 0
		for _, ahead in { 0.35, 0.9 } do
			local reach = player.stats.speed * ahead
			local x, z = player.x + dirX * reach, player.z + dirZ * reach
			if i > 0 and nav and not nav:isLineClear(1, player.x, player.z, x, z) then
				reach = math.min(reach, math.max(0, nav:rayLength(player.x, player.z, dirX, dirZ, reach) - 1.5))
				x, z = player.x + dirX * reach, player.z + dirZ * reach
				score -= 0.6
			end
			for _, enemy in near do
				local gap = math.sqrt((x - enemy.x) ^ 2 + (z - enemy.z) ^ 2) - enemy.speed * ahead * 0.4 - enemy.reach
				if gap < margin then
					score -= math.min((margin - gap) / margin, 2) ^ 2 * enemy.weight / (0.6 + ahead)
				end
			end
			for _, hazard in dangers do
				score -= hazardPenalty(hazard, x, z)
			end
			local wall = math.max(math.abs(x), math.abs(z)) - (limit - 18)
			if wall > 0 then
				score -= (wall / 18) ^ 2 * 0.8
			end
			if target then
				local want = player.stats.swordReach + target.def.radius - 2
				local gap = math.sqrt((x - target.x) ^ 2 + (z - target.z) ^ 2) - want
				if gap > 0 then
					score -= math.min(gap, 40) / 14 * (if part < 0.4 then 0.5 else 1)
				end
			end
			if gemScore > 0 then
				score -= math.sqrt((x - gemX) ^ 2 + (z - gemZ) ^ 2) / 20 * math.min(gemScore * 3, 1)
			end
		end
		if score > best then
			bestX, bestZ, best = dirX, dirZ, score
		end
	end
	return bestX, bestZ
end

local function steer(sim: Sim.Sim, player: Sim.Player, mind: Mind)
	mind.timer -= DT
	if mind.timer <= 0 then
		mind.timer += REACTION * (0.7 + 0.6 * math.random())
		mind.moveX, mind.moveZ = mind.nextX, mind.nextZ
		local x, z = decide(sim, player, mind)
		if math.random() < SLIP then
			x, z = 0, 0
		end
		local turn = (math.random() * 2 - 1) * WOBBLE
		mind.nextX = x * math.cos(turn) - z * math.sin(turn)
		mind.nextZ = x * math.sin(turn) + z * math.cos(turn)
		mind.aim = (math.random() * 2 - 1) * 0.5
	end
	local limit = Config.ArenaHalfSize - 2
	local x = math.clamp(player.x + mind.moveX * player.stats.speed * DT, -limit, limit)
	local z = math.clamp(player.z + mind.moveZ * player.stats.speed * DT, -limit, limit)
	if sim.nav then
		local outX, outZ = sim.nav:pushOut(1, x, z)
		if outX then
			x, z = outX, outZ
		end
	end
	player.x, player.z = x, z

	local best, bestDistance = nil, math.huge
	for _, enemy in sim.enemies do
		local distance = (enemy.x - x) ^ 2 + (enemy.z - z) ^ 2
		if distance < bestDistance then
			best, bestDistance = enemy, distance
		end
	end
	if best then
		local wanted = math.atan2(-(best.x - x), -(best.z - z)) + mind.aim
		local turn = (wanted - player.yaw + math.pi) % (2 * math.pi) - math.pi
		player.yaw += math.clamp(turn, -6 * DT, 6 * DT)
	end
end

-- Runda ---------------------------------------------------------------------

local function play(arena: string, loadouts: { Upgrades.Loadout }, seed: number, from: number?, to: number?): Report
	math.randomseed(seed)
	local sim = Sim.new({ random = math.random, arena = arena, obstacles = readObstacles(arena) })
	local first = from or 1
	sim.wave = first - 1
	local minds: { [number]: Mind } = {}
	local report: Report =
		{ wave = first - 1, time = 0, level = 1, money = {}, waves = {}, bosses = {}, loot = {}, fall = nil, drop = 0, deaths = 0 }
	for id, loadout in loadouts do
		local angle = id / #loadouts * 2 * math.pi
		local player = sim:addPlayer(id, math.cos(angle) * 6, math.sin(angle) * 6, loadout)
		minds[id] = { timer = 0, moveX = 0, moveZ = 0, nextX = 0, nextZ = 0, aim = 0, noticed = setmetatable({}, { __mode = "k" }) :: any, trace = {} }
		report.money[id] = 0
		if first > 1 then
			-- Start w środku: tyle ulepszeń, ile mniej więcej daje dojście tutaj.
			local xp = 0
			for wave = 1, first - 1 do
				xp += if Config.isBossWave(wave) then 60 else Config.waveSize(wave) * (if wave >= 15 then 1.55 else 1.1) * 0.9
			end
			xp *= loadout.exp * (1 + Config.ExtraPlayerEnemies * (#loadouts - 1))
			while xp >= Config.xpForLevel(player.level) do
				xp -= Config.xpForLevel(player.level)
				player.level += 1
				local offer = Upgrades.roll(player.levels, math.random)
				local id2 = offer[pickCard(offer)]
				if id2 ~= "heal" then
					player.levels[id2] = (player.levels[id2] or 0) + 1
				end
			end
			player.stats = Upgrades.stats(player.levels, loadout)
			player.hp = player.stats.maxHp
		end
	end
	local pauses, started, high = 0, 0, 0
	while not sim.result and sim.time < RUN_LIMIT do
		for id, player in sim.players do
			local asked = false
			while player.offer do
				sim:choose(id, pickCard(player.offer))
				asked = true
			end
			if asked and id == 1 then
				pauses += CARD_SECONDS
			end
		end
		if sim.introLeft > 0 then
			pauses += sim.introLeft
			sim.introLeft = DT
			sim:step(DT)
			started = sim.time
		else
			for id, player in sim.players do
				if player.alive then
					steer(sim, player, minds[id])
				end
			end
			sim:step(DT)
		end
		for id, player in sim.players do
			local trace = minds[id].trace
			local part = math.max(player.hp, 0) / player.stats.maxHp
			if id == 1 and part >= 0.9 then
				high = sim.time
			end
			table.insert(trace, 1, part)
			local old = trace[math.floor(2 / DT) + 1]
			if old then
				report.drop = math.max(report.drop, old - part)
				table.remove(trace)
			end
		end
		local events = sim:takeEvents()
		for _, money in events.money do
			report.money[money.userId] += money.amount
		end
		report.deaths += #events.died
		if events.waveStarted then
			started = sim.time
		end
		for _, id in events.respawn do
			for _, friend in sim.players do
				if friend.alive then
					sim:revive(id, friend.x, friend.z)
					break
				end
			end
		end
		for _, boss in events.bossKilled do
			table.insert(report.bosses, { wave = boss.wave, seconds = sim.time - started, won = true })
			for _, list in { Items.Swords, Items.Armors } do
				for _, item in list do
					local drop = item.boss
					if drop and drop.arena == arena and drop.wave == (boss.wave - 1) % 100 + 1 then
						if math.random() < math.min(drop.chance * loadouts[1].luck, 0.9) then
							table.insert(report.loot, item.id)
						end
					end
				end
			end
		end
		if events.waveCleared then
			report.wave = events.waveCleared
			table.insert(report.waves, sim.time - started)
			if to and report.wave >= to then
				break
			end
		end
	end
	if sim.boss then
		table.insert(report.bosses, { wave = sim.wave, seconds = sim.time - started, won = false })
	end
	if sim.result then
		report.fall = sim.time - high
	end
	report.time = sim.time + pauses
	report.level = sim.players[1].level
	return report
end

-- Sklep ---------------------------------------------------------------------

local function newProfile(): Profile
	return {
		money = 0,
		owned = { wood = true, cloth = true },
		sword = "wood",
		armor = "cloth",
		perma = { money = 0, exp = 0, luck = 0, power = 0, health = 0 },
		best = { City = 0, Frost = 0, Inferno = 0 },
		unlocked = { City = true },
		lastIncome = 0,
		rate = {},
	}
end

local function loadoutOf(profile: Profile): Upgrades.Loadout
	local sword, armor = Items.ById[profile.sword], Items.ById[profile.armor]
	local function perma(id: string): number
		return Perma.multiplier(id, profile.perma[id])
	end
	return {
		swordDamage = sword.damage or 1,
		health = armor.health or 0,
		defense = armor.defense or 0,
		power = perma("power"),
		healthMult = perma("health"),
		money = perma("money"),
		exp = perma("exp"),
		luck = perma("luck"),
	}
end

local function toughness(item: Items.Item): number
	return (Config.Player.hp + (item.health or 0)) / (1 - (item.defense or 0))
end

local function equipBest(profile: Profile)
	for id in profile.owned do
		local item = Items.ById[id]
		if item.kind == "sword" then
			if (item.damage or 0) > (Items.ById[profile.sword].damage or 0) then
				profile.sword = id
			end
		elseif toughness(item) > toughness(Items.ById[profile.armor]) then
			profile.armor = id
		end
	end
end

local WORTH = { power = 1, health = 0.8, money = 0.9, exp = 0.5, luck = 0.25 }

-- Kupuje jak rozsądny gracz: najpierw to, co daje najwięcej za dolara; na rzecz,
-- na którą starczy za kilka rund, odkłada i kupuje tylko drobiazgi.
local function shop(profile: Profile): { string }
	local bought = {}
	while true do
		equipBest(profile)
		local goal = math.huge
		local best: { id: string, price: number, value: number, item: boolean }? = nil
		local function consider(id: string, price: number, gain: number, item: boolean)
			if gain <= 0 then
				return
			end
			if price > profile.money then
				if item and price <= profile.money + 5 * profile.lastIncome then
					goal = math.min(goal, price)
				end
				return
			end
			local value = gain / price
			if not best or value > best.value then
				best = { id = id, price = price, value = value, item = item }
			end
		end
		local sword, armor = Items.ById[profile.sword], Items.ById[profile.armor]
		for id, item in Items.ById do
			if item.price and not profile.owned[id] then
				local gain = if item.kind == "sword"
					then math.log((item.damage or 1) / (sword.damage or 1))
					else math.log(toughness(item) / toughness(armor)) * 0.8
				-- Nowa rzecz cieszy bardziej niż procent.
				consider(id, item.price, gain * 2, true)
			end
		end
		for _, perma in Perma.List do
			local level = profile.perma[perma.id]
			local price = Perma.price(perma.id, level)
			if price and (profile.money >= price) then
				local gain = math.log(Perma.multiplier(perma.id, level + 1) / Perma.multiplier(perma.id, level))
				consider(perma.id, price, gain * (WORTH :: any)[perma.id], false)
			end
		end
		local pick = best
		if not pick then
			break
		end
		if not pick.item and goal < math.huge and pick.price > math.min(goal * 0.1, profile.lastIncome * 0.3) then
			break
		end
		profile.money -= pick.price
		if pick.item then
			profile.owned[pick.id] = true
			table.insert(bought, string.upper(pick.id))
		else
			profile.perma[pick.id] += 1
			table.insert(bought, pick.id)
		end
	end
	equipBest(profile)
	return bought
end

-- Najnowsza arena; jeśli poprzednia zarabia dużo szybciej, gracz przeważnie do niej wraca.
local function chooseArena(profile: Profile): string
	local newest = if profile.unlocked.Inferno then "Inferno" elseif profile.unlocked.Frost then "Frost" else "City"
	local before = if newest == "Inferno" then "Frost" else "City"
	local rate = profile.rate[newest]
	if newest ~= "City" and rate and rate < 0.7 * (profile.rate[before] or 0) and math.random() < 0.65 then
		return before
	end
	return newest
end

-- Wydruki -------------------------------------------------------------------

local function median(values: { number }): number
	if #values == 0 then
		return 0
	end
	local copy = table.clone(values)
	table.sort(copy)
	return copy[(#copy + 1) // 2]
end

local function short(value: number): string
	for _, unit in { { 1e12, "T" }, { 1e9, "B" }, { 1e6, "M" }, { 1e3, "k" } } do
		if value >= unit[1] :: number then
			return string.format("%.3g%s", value / unit[1] :: number, unit[2] :: string)
		end
	end
	return string.format("%d", value)
end

local function hours(seconds: number): string
	return string.format("%d:%02d", seconds // 3600, seconds % 3600 // 60)
end

local function summary(names: { string }): string
	local counts, order = {}, {}
	for _, name in names do
		if not counts[name] then
			table.insert(order, name)
		end
		counts[name] = (counts[name] or 0) + 1
	end
	for i, name in order do
		order[i] = if counts[name] > 1 then `{name}x{counts[name]}` else name
	end
	return table.concat(order, " ")
end

type State = {
	run: number,
	clock: number,
	profile: Profile,
	marks: { string },
	dry: number, -- rund z rzędu bez zakupu
	worstDry: number,
	flat: number, -- rund z rzędu bez rekordu
	worstFlat: number,
}

local function progress(seed: number, runs: number, cpu: number, path: string?)
	local state: State = {
		run = 0,
		clock = 0,
		profile = newProfile(),
		marks = {},
		dry = 0,
		worstDry = 0,
		flat = 0,
		worstFlat = 0,
	}
	if path and fs.isFile(path) then
		state = serde.decode("json", fs.readFile(path))
	end
	local profile = state.profile
	local began = os.clock()
	local function mark(text: string)
		table.insert(state.marks, `{text} {hours(state.clock)} (runda {state.run})`)
	end
	if state.run == 0 then
		print("runda  czas arena    fala min  poz fale_s  boss(s)            spadek zarobek  moc/zdrowie  zakupy")
	end
	while state.run < runs and os.clock() - began < cpu do
		state.run += 1
		local arena = chooseArena(profile)
		local loadout = loadoutOf(profile)
		local report = play(arena, { loadout }, seed * 7919 + state.run)
		state.clock += report.time + LOBBY_SECONDS
		profile.money += report.money[1]
		profile.lastIncome = report.money[1]
		profile.rate[arena] = report.money[1] / report.time
		for _, id in report.loot do
			if profile.owned[id] then
				local boss = Config.Enemies[Config.bossFor(arena, (Items.ById[id].boss :: any).wave)]
				profile.money += boss.money * Config.Arenas[arena].money * Config.MoneyPerWave ^ (Items.ById[id].boss :: any).wave
			else
				profile.owned[id] = true
				mark(`łup {id}`)
			end
		end
		local before = profile.best[arena]
		if report.wave > before then
			state.flat = 0
			profile.best[arena] = report.wave
			for wave = 25, 100, 25 do
				if before < wave and report.wave >= wave then
					mark(`{arena} {wave}`)
				end
			end
			local nextArena = Config.Arenas[arena].next
			if report.wave >= Config.UnlockWave and nextArena then
				profile.unlocked[nextArena] = true
			end
		else
			state.flat += 1
			state.worstFlat = math.max(state.worstFlat, state.flat)
		end
		local bought = shop(profile)
		state.dry = if #bought > 0 then 0 else state.dry + 1
		state.worstDry = math.max(state.worstDry, state.dry)
		local bosses = {}
		for _, boss in report.bosses do
			table.insert(bosses, string.format("%d%s", boss.seconds, if boss.won then "" else "!"))
		end
		print(string.format(
			"%4d %6s %-7s %4d %4.1f %4d %3.0f/%-3.0f %-20s %3.0f%%/%2.0fs %6s %6s/%-6s %s",
			state.run,
			hours(state.clock),
			arena,
			report.wave,
			report.time / 60,
			report.level,
			median(report.waves),
			median(table.move(report.waves, math.max(#report.waves - 5, 1), #report.waves, 1, {})),
			table.concat(bosses, " "),
			report.drop * 100,
			report.fall or 0,
			short(report.money[1]),
			short(loadout.swordDamage * loadout.power),
			short((100 + loadout.health) * loadout.healthMult / (1 - loadout.defense)),
			summary(bought)
		))
		if path then
			fs.writeFile(path, serde.encode("json", state))
		end
		if profile.best.Inferno >= 100 then
			break
		end
	end
	print(`Najdłużej bez zakupu: {state.worstDry} rund, bez rekordu: {state.worstFlat} rund`)
	print(table.concat(state.marks, "\n"))
end

-- Sprzęt, z jakim gracz zwykle pierwszy raz dochodzi do danego bossa.
local TYPICAL: { [string]: { [number]: { sword: string, armor: string, power: number, health: number, exp: number } } } = {
	City = {
		[25] = { sword = "steel", armor = "riot", power = 5, health = 4, exp = 2 },
		[50] = { sword = "toxic", armor = "hazmat", power = 10, health = 9, exp = 6 },
		[75] = { sword = "toxic", armor = "hazmat", power = 15, health = 14, exp = 10 },
		[100] = { sword = "frost", armor = "fur", power = 16, health = 15, exp = 12 },
	},
	Frost = {
		[25] = { sword = "glacier", armor = "crystal", power = 20, health = 20, exp = 17 },
		[50] = { sword = "yeti", armor = "crystal", power = 26, health = 26, exp = 22 },
		[75] = { sword = "lava", armor = "obsidian", power = 28, health = 28, exp = 24 },
		[100] = { sword = "lava", armor = "obsidian", power = 32, health = 32, exp = 28 },
	},
	Inferno = {
		[25] = { sword = "demon", armor = "dragon", power = 38, health = 37, exp = 33 },
		[50] = { sword = "demon", armor = "dragon", power = 40, health = 40, exp = 35 },
		[75] = { sword = "hellfire", armor = "reaper", power = 44, health = 44, exp = 38 },
		[100] = { sword = "hellfire", armor = "reaper", power = 48, health = 48, exp = 40 },
	},
}

local function team(arena: string, wave: number, tries: number)
	local gear = TYPICAL[arena][wave]
	local profile = newProfile()
	profile.sword, profile.armor = gear.sword, gear.armor
	profile.perma.power, profile.perma.health, profile.perma.exp = gear.power, gear.health, gear.exp
	print("gracze  boss: czas (! = porażka)          zgony  fala_s  spadek w 2 s  cała runda od 1. fali: gdzie koniec")
	for count = 1, 4 do
		local loadouts = {}
		for id = 1, count do
			loadouts[id] = loadoutOf(profile)
		end
		local fights, waves, ends, deaths, drop = {}, {}, {}, 0, 0
		for try = 1, tries do
			local report = play(arena, loadouts, try * 104729 + count, wave - 3, wave)
			local boss = report.bosses[#report.bosses]
			table.insert(fights, if boss then string.format("%d%s", boss.seconds, if boss.won then "" else "!") else "-")
			for i = 1, #report.waves - (if boss and boss.won then 1 else 0) do
				table.insert(waves, report.waves[i])
			end
			deaths += report.deaths
			drop = math.max(drop, report.drop)
			table.insert(ends, tostring(play(arena, loadouts, try * 7907 + count, 1, 100).wave))
		end
		print(string.format("%d       %-34s %4.1f  %5.0f  %4.0f%%         %s", count, table.concat(fights, " "), deaths / tries, median(waves), drop * 100, table.concat(ends, " ")))
	end
end

-- Pierwsza runda nowego gracza, wiele razy.
local function newcomers(tries: number)
	local waves, minutes, money, falls = {}, {}, {}, {}
	for try = 1, tries do
		local report = play("City", { loadoutOf(newProfile()) }, try * 7919 + 1)
		table.insert(waves, report.wave)
		table.insert(minutes, report.time / 60)
		table.insert(money, report.money[1])
		table.insert(falls, report.fall or 0)
	end
	print("pierwsza runda     najmniej  ćwiartka  mediana  3/4  najwięcej")
	for _, line in { { "fala", waves }, { "minuty", minutes }, { "pieniądze", money }, { "od 90% do śmierci", falls } } do
		local values = line[2] :: { number }
		table.sort(values)
		local cells = {}
		for i = 0, 4 do
			table.insert(cells, string.format("%7.1f", values[math.floor((#values - 1) * i / 4 + 0.5) + 1]))
		end
		print(line[1], table.concat(cells, "  "))
	end
end

local args = {}
for _, arg in process.args do
	if arg ~= "--" then
		table.insert(args, arg)
	end
end
local clockStart = os.clock()
if args[1] == "team" then
	team(args[2] or "City", tonumber(args[3]) or 25, tonumber(args[4]) or 3)
elseif args[1] == "first" then
	newcomers(tonumber(args[2]) or 20)
else
	progress(tonumber(args[2]) or 1, tonumber(args[3]) or 8, tonumber(args[4]) or 80, args[5])
end
print(string.format("Liczenie: %.0f s", os.clock() - clockStart))
