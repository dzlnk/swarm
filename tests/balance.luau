--!strict
-- Boty grają całe rundy przez publiczne funkcje Sim i pokazują, czy gra jest
-- dobrze zbalansowana. Przeszkody pochodzą z prawdziwej mapy (assets/Map.rbxmx).
--   lune run tests/balance.luau                      szybko, po kilka rund
--   lune run tests/balance.luau -- 20                po 20 rund
--   lune run tests/balance.luau -- 20 dobry 1        tylko jeden bot i liczba graczy
--   lune run tests/balance.luau -- 20 ulepszenia     co daje każde ulepszenie
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local Config = require("../src/shared/Config")
local Sim = require("../src/shared/Sim")
local Upgrades = require("../src/shared/Upgrades")

type Bot = {
	name: string,
	moves: boolean,
	reaction: number, -- co ile sekund bot zmienia zdanie; działa z takim samym opóźnieniem
	sight: number,
	margin: number, -- jak blisko dopuszcza wrogów
	wobble: number, -- niedokładność kierunku w radianach
	slip: number, -- szansa, że przy decyzji się zagapi
	smart: boolean,
}
type Rules = { ban: string?, first: string? }
type Seen = { px: number, pz: number, moveX: number, moveZ: number, nextX: number, nextZ: number, timer: number }
type Report = {
	won: boolean,
	time: number,
	level: number,
	firstLevel: number?,
	capAt: number?,
	bossTimes: { number },
	bossesLeft: number,
	deaths: number,
}

-- Obrót przeszkód jest co 90°, więc wystarczy zamienić boki.
local function cityObstacles()
	local map = roblox.deserializeModel(fs.readFile("assets/Map.rbxmx"))[1] :: any
	local list = {}
	for _, part in map:FindFirstChild("Obstacles"):GetDescendants() do
		if part.ClassName == "Part" then
			local center, size = part.CFrame.Position, part.Size
			local turned = math.abs(part.CFrame.RightVector.X) < 0.5
			local x, z = if turned then size.Z / 2 else size.X / 2, if turned then size.X / 2 else size.Z / 2
			table.insert(list, { minX = center.X - x, maxX = center.X + x, minZ = center.Z - z, maxZ = center.Z + z })
		end
	end
	return list
end
local OBSTACLES = cityObstacles()

local BOTS: { Bot } = {
	{ name = "stoi", moves = false, reaction = 1, sight = 0, margin = 0, wobble = 0, slip = 0, smart = false },
	{ name = "średni", moves = true, reaction = 0.3, sight = 28, margin = 9, wobble = 0.35, slip = 0.06, smart = false },
	{ name = "dobry", moves = true, reaction = 0.15, sight = 45, margin = 11, wobble = 0.1, slip = 0, smart = true },
}

-- Kolejność, w jakiej dobry bot woli ulepszenia (z limitem poziomu na początek).
local WISHES: { { id: string, upTo: number } } = {
	{ id = "count", upTo = 1 },
	{ id = "damage", upTo = 2 },
	{ id = "blades", upTo = 2 },
	{ id = "rate", upTo = 2 },
	{ id = "aura", upTo = 2 },
	{ id = "pierce", upTo = 1 },
	{ id = "count", upTo = 4 },
	{ id = "damage", upTo = 8 },
	{ id = "rate", upTo = 6 },
	{ id = "hp", upTo = 1 },
	{ id = "blades", upTo = 5 },
	{ id = "aura", upTo = 5 },
	{ id = "regen", upTo = 2 },
	{ id = "armor", upTo = 3 },
	{ id = "pierce", upTo = 4 },
	{ id = "pickup", upTo = 1 },
	{ id = "speed", upTo = 4 },
	{ id = "hp", upTo = 5 },
	{ id = "regen", upTo = 4 },
	{ id = "pickup", upTo = 4 },
}

local function pick(offer: { string }, levels: { [string]: number }, bot: Bot, rules: Rules): number
	local allowed = {}
	for index, id in offer do
		if id == rules.first then
			return index
		end
		if id ~= rules.ban then
			table.insert(allowed, index)
		end
	end
	if #allowed == 0 then
		return 1
	end
	if bot.smart then
		for _, wish in WISHES do
			if (levels[wish.id] or 0) < wish.upTo then
				for _, index in allowed do
					if offer[index] == wish.id then
						return index
					end
				end
			end
		end
	end
	return allowed[math.random(#allowed)]
end

-- Ocenia 16 kierunków i postój: kara za bliskość wrogów i ściany, nagroda za kryształy.
local function decide(sim: Sim.Sim, player: Sim.Player, bot: Bot): (number, number)
	local limit = Config.ArenaHalfSize - 3
	local nav = sim.nav
	local near = {}
	for _, enemy in sim.enemies do
		local dx, dz = enemy.x - player.x, enemy.z - player.z
		local distance = math.sqrt(dx * dx + dz * dz)
		if distance < bot.sight then
			table.insert(near, { x = enemy.x, z = enemy.z, speed = enemy.def.speed, reach = enemy.def.radius + 2, weight = enemy.def.damage / 8 })
		end
	end
	local gemX, gemZ, gemScore = 0, 0, 0
	for _, gem in sim.gems do
		local distance = math.sqrt((gem.x - player.x) ^ 2 + (gem.z - player.z) ^ 2)
		local value = if gem.heal then (if player.hp < player.stats.maxHp * 0.7 then 12 else 0) else math.min(gem.xp, 8)
		local score = value / (distance + 6)
		-- Kryształ za budynkiem kusi mniej, żeby bot nie stał z nosem w ścianie.
		if score > gemScore and nav and not nav:isLineClear(1, player.x, player.z, gem.x, gem.z) then
			score *= 0.2
		end
		if distance < 70 and score > gemScore then
			gemX, gemZ, gemScore = gem.x, gem.z, score
		end
	end

	local bestX, bestZ, best = 0, 0, -math.huge
	for i = 0, 16 do
		local dirX, dirZ = 0, 0
		if i > 0 then
			dirX, dirZ = math.cos(i * math.pi / 8), math.sin(i * math.pi / 8)
		end
		local score = 0
		for _, ahead in { 0.35, 0.9, 1.6 } do
			local reach = player.stats.speed * ahead
			local x, z = player.x + dirX * reach, player.z + dirZ * reach
			-- Za ścianę się nie przejdzie: bot ocenia miejsce, w którym naprawdę stanie.
			if i > 0 and nav and not nav:isLineClear(1, player.x, player.z, x, z) then
				reach = math.min(reach, math.max(0, nav:rayLength(player.x, player.z, dirX, dirZ, reach) - Config.Player.radius))
				x, z = player.x + dirX * reach, player.z + dirZ * reach
			end
			for _, enemy in near do
				local ex, ez = x - enemy.x, z - enemy.z
				local gap = math.sqrt(ex * ex + ez * ez) - enemy.speed * ahead * 0.6 - enemy.reach
				if gap < bot.margin then
					score -= ((bot.margin - gap) / bot.margin) ^ 2 * enemy.weight / (0.6 + ahead)
				end
			end
			local wall = math.max(math.abs(x), math.abs(z)) - (limit - 18)
			if wall > 0 then
				score -= (wall / 18) ^ 2 * 0.8
			end
		end
		if gemScore > 0 then
			local before = math.sqrt((gemX - player.x) ^ 2 + (gemZ - player.z) ^ 2)
			local x, z = player.x + dirX * player.stats.speed * 0.5, player.z + dirZ * player.stats.speed * 0.5
			local after = math.sqrt((gemX - x) ^ 2 + (gemZ - z) ^ 2)
			score += (before - after) / 9 * 0.5
		end
		if i > 0 and nav then
			local reach = player.stats.speed * 0.4
			if not nav:isLineClear(1, player.x, player.z, player.x + dirX * reach, player.z + dirZ * reach) then
				score -= 1.5
			end
		end
		if score > best then
			bestX, bestZ, best = dirX, dirZ, score
		end
	end
	return bestX, bestZ
end

local function playRound(bot: Bot, count: number, seed: number, rules: Rules): Report
	math.randomseed(seed)
	local sim = Sim.new(math.random, OBSTACLES)
	local seen: { [number]: Seen } = {}
	for id = 1, count do
		local angle = id / count * 2 * math.pi
		sim:addPlayer(id, math.cos(angle) * 6, math.sin(angle) * 6)
		seen[id] = { px = 0, pz = 0, moveX = 0, moveZ = 0, nextX = 0, nextZ = 0, timer = 0 }
	end
	local report: Report =
		{ won = false, time = 0, level = 1, firstLevel = nil, capAt = nil, bossTimes = {}, bossesLeft = 0, deaths = 0 }
	local bosses: { [Sim.Enemy]: number } = {}
	local dt = Config.StepSeconds
	local limit = Config.ArenaHalfSize - 2

	while not sim.result do
		for id, player in sim.players do
			while player.offer do
				report.firstLevel = report.firstLevel or sim.time
				sim:choose(id, pick(player.offer, player.levels, bot, rules))
			end
			if player.alive and bot.moves then
				local mind = seen[id]
				mind.timer -= dt
				if mind.timer <= 0 then
					mind.timer += bot.reaction
					mind.moveX, mind.moveZ = mind.nextX, mind.nextZ
					local x, z = decide(sim, player, bot)
					if math.random() < bot.slip then
						x, z = 0, 0
					end
					local turn = (math.random() * 2 - 1) * bot.wobble
					mind.nextX = x * math.cos(turn) - z * math.sin(turn)
					mind.nextZ = x * math.sin(turn) + z * math.cos(turn)
				end
				player.x = math.clamp(player.x + mind.moveX * player.stats.speed * dt, -limit, limit)
				player.z = math.clamp(player.z + mind.moveZ * player.stats.speed * dt, -limit, limit)
				if sim.nav then
					local x, z = sim.nav:pushOut(1, player.x, player.z)
					if x then
						player.x, player.z = x, z
					end
				end
			end
		end
		sim:step(dt)

		local events = sim:takeEvents()
		report.deaths += #events.died
		for _, id in events.respawn do
			local x, z = 0, 0
			for _, friend in sim.players do
				if friend.alive then
					x, z = friend.x, friend.z
				end
			end
			sim:revive(id, x, z)
		end
		if events.boss then
			for _, enemy in sim.enemies do
				if enemy.kind == "Boss" and not bosses[enemy] then
					bosses[enemy] = sim.time
				end
			end
		end
		for boss, since in bosses do
			if boss.dead then
				table.insert(report.bossTimes, sim.time - since)
				bosses[boss] = nil
			end
		end
		if not report.capAt and #sim.enemies >= Config.MaxEnemies then
			report.capAt = sim.time
		end
	end
	for _ in bosses do
		report.bossesLeft += 1
	end
	report.won = sim.result == "win"
	report.time = sim.time
	report.level = sim.players[1].level
	return report
end

local function quantile(values: { number }, q: number): number?
	if #values == 0 then
		return nil
	end
	table.sort(values)
	return values[math.floor((#values - 1) * q + 0.5) + 1]
end

local function clock(seconds: number?): string
	return if seconds then string.format("%d:%02d", seconds // 60, seconds % 60) else "-"
end

-- Tekst dopełniony spacjami; liczymy znaki, nie bajty, bo są polskie litery.
local function cell(value: string, width: number): string
	return value .. string.rep(" ", math.max(1, width - (utf8.len(value) or #value)))
end

local function row(cells: { string }, widths: { number })
	local line = ""
	for i, value in cells do
		line ..= cell(value, widths[i])
	end
	print(line)
end

local function playMany(bot: Bot, count: number, rounds: number, rules: Rules): { Report }
	local reports = {}
	for i = 1, rounds do
		reports[i] = playRound(bot, count, i * 7919 + count, rules)
	end
	return reports
end

local function wins(reports: { Report }): number
	local n = 0
	for _, report in reports do
		n += if report.won then 1 else 0
	end
	return n
end

local function survived(reports: { Report }): { number }
	local times = {}
	for _, report in reports do
		table.insert(times, report.time)
	end
	return times
end

local function main(given: { string })
	local args = {}
	for _, arg in given do
		if arg ~= "--" then
			table.insert(args, arg)
		end
	end
	local rounds = tonumber(args[1]) or 3
	local onlyBot, onlyCount = args[2], tonumber(args[3])
	local started = os.clock()

	if onlyBot == "ulepszenia" then
		-- Średni bot: raz nigdy nie bierze ulepszenia, raz bierze je zawsze, gdy może.
		local widths = { 12, 16, 16, 16, 16 }
		row({ "ulepszenie", "bez: wygrane", "bez: mediana", "zawsze: wygr.", "zawsze: med." }, widths)
		local bot = BOTS[if args[3] == "dobry" then 3 else 2]
		local base = playMany(bot, 1, rounds, {})
		row({ "(zwykła gra)", `{wins(base)}/{rounds}`, clock(quantile(survived(base), 0.5)) }, widths)
		for _, upgrade in Upgrades.List do
			local without = playMany(bot, 1, rounds, { ban = upgrade.id })
			local always = playMany(bot, 1, rounds, { first = upgrade.id })
			row({
				upgrade.id,
				`{wins(without)}/{rounds}`,
				clock(quantile(survived(without), 0.5)),
				`{wins(always)}/{rounds}`,
				clock(quantile(survived(always), 0.5)),
			}, widths)
		end
		return
	end

	local widths = { 8, 7, 9, 21, 9, 12, 10, 14, 10, 7 }
	row({
		"bot", "gracze", "wygrane", "koniec 25/50/75%", "1. poz.", "poziom(wyg)", "limit", "boss 50/90%", "żywe bossy", "zgony",
	}, widths)
	for _, bot in BOTS do
		for _, count in { 1, 2, 4 } do
			if (onlyBot and onlyBot ~= bot.name) or (onlyCount and onlyCount ~= count) then
				continue
			end
			local reports = playMany(bot, count, rounds, {})
			local first, caps, bossTimes, levels, winLevels = {}, {}, {}, {}, {}
			local left, deaths = 0, 0
			for _, report in reports do
				if report.firstLevel then
					table.insert(first, report.firstLevel)
				end
				if report.capAt then
					table.insert(caps, report.capAt)
				end
				for _, seconds in report.bossTimes do
					table.insert(bossTimes, seconds)
				end
				table.insert(levels, report.level)
				if report.won then
					table.insert(winLevels, report.level)
				end
				left += report.bossesLeft
				deaths += report.deaths
			end
			local times = survived(reports)
			local boss50, boss90 = quantile(bossTimes, 0.5), quantile(bossTimes, 0.9)
			row({
				bot.name,
				tostring(count),
				`{wins(reports)}/{rounds}`,
				`{clock(quantile(times, 0.25))} {clock(quantile(times, 0.5))} {clock(quantile(times, 0.75))}`,
				string.format("%.0f s", quantile(first, 0.5) or 0),
				`{quantile(levels, 0.5)} ({quantile(winLevels, 0.5) or "-"})`,
				if #caps > 0 then `{clock(quantile(caps, 0.5))} x{#caps}` else "-",
				if boss50 and boss90 then string.format("%.0f/%.0f s", boss50, boss90) else "-",
				tostring(left),
				string.format("%.1f", deaths / rounds),
			}, widths)
		end
	end
	print(string.format("limit = kiedy pierwszy raz było %d wrogów i w ilu rundach. Czas liczenia: %.0f s", Config.MaxEnemies, os.clock() - started))
end

main(process.args :: any)
