--!strict
-- Zapis i ekonomia na atrapach usług, z udawanym zegarem i wspólnym DataStore
-- dla kilku "serwerów". `lune run tests/economy.luau` z głównego folderu projektu.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local Config = require("../src/shared/Config")
local Items = require("../src/shared/Items")
local Perma = require("../src/shared/Perma")
local Products = require("../src/shared/Products")

local failed, passed = 0, 0
local function check(ok: any, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print(`BŁĄD {message} ({debug.info(2, "l")})`)
	end
end

-- Zegar i zadania -------------------------------------------------------------

local now = 1000
local EPOCH = 1_800_000_000
local queue: { { at: number, order: number, run: () -> () } } = {}
local order = 0

local function later(seconds: number, run: () -> ())
	order += 1
	table.insert(queue, { at = now + math.max(seconds, 1 / 60), order = order, run = run })
end
local function resume(thread: thread, ...: any)
	local ok, problem = coroutine.resume(thread, ...)
	if not ok then
		check(false, `wyjątek: {problem}\n{debug.traceback(thread)}`)
	end
end
local task = {
	wait = function(seconds: number?): number
		local thread = coroutine.running()
		later(seconds or 0, function()
			resume(thread)
		end)
		coroutine.yield()
		return seconds or 0
	end,
	spawn = function(run: any, ...: any)
		resume(coroutine.create(run), ...)
	end,
	delay = function(seconds: number, run: any, ...: any)
		local arguments = table.pack(...)
		later(seconds, function()
			resume(coroutine.create(run), table.unpack(arguments, 1, arguments.n))
		end)
	end,
}
local function advance(seconds: number)
	local target = now + seconds
	while true do
		local best = nil
		for index, item in queue do
			local other = best and queue[best]
			if item.at <= target and (not other or item.at < other.at or (item.at == other.at and item.order < other.order)) then
				best = index
			end
		end
		if not best then
			break
		end
		local item = table.remove(queue, best) :: any
		now = math.max(now, item.at)
		item.run()
	end
	now = target
end

-- Usługi ------------------------------------------------------------------------

local disk: { [string]: { [string]: any } } = {}
local broken = false -- każde zapytanie kończy się błędem
local writes = 0

local function deep(value: any): any
	if type(value) ~= "table" then
		assert(value == value and value ~= math.huge, "tego DataStore nie przyjmie")
		return value
	end
	local result = {}
	for key, item in value do
		result[key] = deep(item)
	end
	return result
end
local function dataStore(name: string): any
	disk[name] = disk[name] or {}
	local data = disk[name]
	return {
		UpdateAsync = function(_, key: string, change: any)
			task.wait(0.1)
			if broken then
				error("502: API Services rejected request")
			end
			local value = change(deep(data[key]))
			if value ~= nil then
				writes += 1
				data[key] = deep(value)
			end
			return deep(value)
		end,
		GetSortedAsync = function(_, _, size: number)
			local list = {}
			for key, value in data do
				table.insert(list, { key = key, value = value })
			end
			table.sort(list, function(a, b)
				return a.value > b.value
			end)
			return {
				GetCurrentPage = function()
					return table.move(list, 1, size, 1, {})
				end,
			}
		end,
	}
end

local function signal(): any
	local list = {}
	return {
		Connect = function(_, fn: any)
			table.insert(list, fn)
		end,
		fire = function(...: any)
			for _, fn in list do
				task.spawn(fn, ...)
			end
		end,
	}
end

-- Instancja bez zasad: wystarcza, żeby tablice wyników się narysowały.
local nodes: { any } = {}
local function node(class: string): any
	local self: any = { ClassName = class, attributes = {} }
	table.insert(nodes, self)
	function self.IsA(_, name)
		return name == class or (class == "Part" and name == "BasePart")
	end
	function self.GetAttribute(_, name)
		return self.attributes[name]
	end
	function self.IsDescendantOf()
		return true
	end
	function self.Destroy() end
	return self
end

type Options = { studio: boolean?, unpublished: boolean?, lobby: any? }
local function newServer(id: string, options: Options?): any
	local settings: Options = options or {}
	local server: any = { sent = {}, prompts = {}, closers = {}, warnings = {} }
	local players: any = { list = {}, PlayerRemoving = signal() }
	function players.GetPlayers()
		return table.clone(players.list)
	end
	function players.GetPlayerByUserId(_, userId)
		for _, player in players.list do
			if player.UserId == userId then
				return player
			end
		end
		return nil
	end
	local remotes: any = {}
	function remotes.WaitForChild(_, name)
		return {
			FireClient = function(_, player, ...)
				table.insert(server.sent, { name = name, player = player, args = { ... } })
			end,
		}
	end
	local shared: any = {}
	function shared.WaitForChild(_, name)
		return assert(({ Config = Config, Items = Items, Perma = Perma, Products = Products } :: any)[name], name)
	end
	local market: any = {
		PromptProductPurchase = function(_, player, productId)
			table.insert(server.prompts, { player = player, id = productId })
		end,
	}
	local services: { [string]: any } = {
		Players = players,
		MarketplaceService = market,
		PolicyService = {
			GetPolicyInfoForPlayerAsync = function()
				if server.restricted == nil then
					error("policy is down")
				end
				return { ArePaidRandomItemsRestricted = server.restricted }
			end,
		},
		ReplicatedStorage = {
			WaitForChild = function(_, name)
				return if name == "Shared" then shared else remotes
			end,
		},
		HttpService = {
			GenerateGUID = function()
				return "guid-" .. id
			end,
		},
		RunService = {
			IsStudio = function()
				return settings.studio == true
			end,
		},
		DataStoreService = {
			GetDataStore = function(_, name)
				if settings.unpublished then
					error("You must publish this place to the web to access DataStore.")
				end
				return dataStore(name)
			end,
			GetOrderedDataStore = function(_, name)
				if settings.unpublished then
					error("You must publish this place to the web to access DataStore.")
				end
				return dataStore(name)
			end,
			GetRequestBudgetForRequestType = function()
				return 50
			end,
		},
		UserService = {
			GetUserInfosByUserIdsAsync = function(_, ids)
				local list = {}
				for _, userId in ids do
					table.insert(list, { Id = userId, Username = "u" .. userId, DisplayName = "Name" .. userId })
				end
				return list
			end,
		},
		Workspace = {
			FindFirstChild = function()
				return settings.lobby
			end,
		},
	}
	local modules: { [string]: any } = {}
	local parent: any = {
		WaitForChild = function(_, name)
			return name
		end,
	}
	local environment: any = {
		game = {
			JobId = if settings.studio then "" else id,
			PlaceId = 1,
			GetService = function(_, name)
				return assert(services[name], name)
			end,
			BindToClose = function(_, fn)
				table.insert(server.closers, fn)
			end,
		},
		script = { Parent = parent },
		task = task,
		os = setmetatable({
			clock = function()
				return now
			end,
			time = function()
				return math.floor(EPOCH + now)
			end,
		}, { __index = os }) :: any,
		warn = function(...)
			table.insert(server.warnings, table.concat({ ... } :: { any }, " "))
		end,
		Random = {
			new = function()
				return {
					NextNumber = function()
						return server.roll or math.random()
					end,
				}
			end,
		},
		Instance = { new = node },
		Enum = setmetatable({}, {
			__index = function(_, group)
				return setmetatable({}, {
					__index = function(_, name)
						return `{group}.{name}`
					end,
				})
			end,
		}),
	}
	for _, name in { "Color3", "ColorSequence", "UDim", "UDim2" } do
		environment[name] = (roblox :: any)[name]
	end
	function environment.require(target: any): any
		if type(target) ~= "string" then
			return target
		end
		if not modules[target] then
			modules[target] = luau.load(fs.readFile(`src/server/{target}.luau`), { debugName = target, environment = environment })()
		end
		return modules[target]
	end
	server.players = players
	server.require = environment.require
	server.market = market
	server.Profiles = environment.require("Profiles")
	server.Economy = environment.require("Economy")
	server.Profiles.start()
	server.Economy.start()
	function server.join(userId: number): any
		local player: any = { UserId = userId, DisplayName = "P" .. userId, Parent = players }
		player.attributes = {}
		function player.SetAttribute(_, name, value)
			player.attributes[name] = value
		end
		function player.Kick(_, message)
			player.kicked = message
			server.leave(player)
		end
		table.insert(players.list, player)
		task.spawn(function()
			player.result = server.Profiles.load(player)
			player.loaded = true
		end)
		return player
	end
	function server.leave(player: any)
		local index = table.find(players.list, player)
		if index then
			table.remove(players.list, index)
			players.PlayerRemoving.fire(player)
			player.Parent = nil
			task.spawn(server.Profiles.release, player)
		end
	end
	function server.count(name: string): number
		local n = 0
		for _, message in server.sent do
			if message.name == name then
				n += 1
			end
		end
		return n
	end
	function server.stop()
		for _, fn in server.closers do
			task.spawn(fn)
		end
	end
	return server
end

local function stored(userId: number): any
	return disk.Profiles_v2[tostring(userId)]
end

-- Zapis ---------------------------------------------------------------------------

do
	local a = newServer("A")
	local p = a.join(1)
	advance(1)
	local profile = a.Profiles.get(p)
	check(profile and profile.saved and profile.money == 0 and profile.sword == "wood" and profile.unlocked.City, "nowy gracz ma pełny profil")
	check(a.count("Profile") == 1, "profil wysłany po wczytaniu")
	check(stored(1).lock.job == "A", "blokada założona")

	for _ = 1, 50 do
		a.Economy.addMoney(p, 10.5)
	end
	advance(1)
	check(profile.money == 525, `ułamki się sumują, jest {profile.money}`)
	check(a.count("Profile") == 2, "50 zmian to jedna wiadomość")
	for _, bad in { 0 / 0, math.huge, -5, 0 } do
		a.Economy.addMoney(p, bad)
	end
	check(profile.money == 525, "złe kwoty odrzucone")
	advance(70)
	check(stored(1).data.money == 525 and stored(1).data.saved == nil, "autozapis")
	local before = writes
	advance(300)
	check(writes - before >= 4 and writes - before <= 7, `autozapis co minutę, było {writes - before}`)

	-- Drugi serwer nie dostanie profilu, dopóki pierwszy go trzyma.
	local b = newServer("B")
	local twin = b.join(1)
	advance(60)
	check(twin.kicked and twin.result == nil and twin.loaded, "zajęty profil: grzeczne wyproszenie")
	check(stored(1).lock.job == "A", "blokada nietknięta")

	-- Przejście między serwerami: drugi czeka, aż pierwszy zapisze.
	twin = b.join(1)
	advance(5)
	a.Economy.addMoney(p, 100)
	a.leave(p)
	advance(10)
	check(twin.result and twin.result.money == 625, "nowy serwer widzi ostatnie pieniądze")
	check(stored(1).lock.job == "B", "blokada przeszła")
	b.leave(twin)
	advance(2)
	check(stored(1).lock == nil, "blokada zdjęta po wyjściu")

	-- Szybki powrót na ten sam serwer.
	twin = b.join(1)
	advance(1)
	b.Economy.addMoney(twin, 75)
	b.leave(twin)
	twin = b.join(1)
	advance(2)
	check(twin.result.money == 700, "szybki powrót nie gubi pieniędzy")

	-- Serwer padł: blokada wygasa, a stary serwer nie nadpisze nowego.
	broken = true
	advance(400)
	check(twin.result.saved == false, "gracz widzi, że zapis nie działa")
	check(stored(1).data.money == 700, "dane bez zmian")
	broken = false
	disk.Profiles_v2["1"].lock.time -= 1000
	local c = newServer("C")
	local again = c.join(1)
	advance(0.5)
	check(again.result and again.result.money == 700, "wygasła blokada przejęta")
	b.Economy.addMoney(twin, 1e6)
	c.Economy.addMoney(again, 1)
	advance(150)
	check(twin.kicked and stored(1).lock.job == "C" and stored(1).data.money == 701, "stary serwer nie nadpisuje")

	-- Wyjście w czasie wczytywania nie zostawia blokady.
	local quick = c.join(2)
	c.leave(quick)
	advance(2)
	check(stored(2).lock == nil and c.Profiles.get(quick) == nil, "wyjście w trakcie wczytywania")

	c.Economy.addMoney(again, 9)
	c.stop()
	advance(3)
	check(stored(1).data.money == 710 and stored(1).lock == nil, "zapis przy zamykaniu serwera")
end

do -- awarie i zepsute dane
	disk.Profiles_v2["5"] = { version = 1, data = { money = 12345 }, receipts = {} }
	broken = true
	local a = newServer("D")
	local p = a.join(5)
	advance(90)
	broken = false
	advance(90)
	check(p.kicked and stored(5).data.money == 12345 and stored(5).lock == nil, "po nieudanym wczytaniu nic nie nadpisane")

	disk.Profiles_v2["6"] = "śmieci"
	disk.Profiles_v2["7"] = { version = 99, data = { money = 5 } }
	local q, r = a.join(6), a.join(7)
	advance(30)
	check(q.kicked and stored(6) == "śmieci", "zepsuty zapis zostaje nietknięty")
	check(r.kicked and stored(7).version == 99 and stored(7).lock == nil, "nowszy zapis zostaje nietknięty")

	disk.Profiles_v2["8"] = {
		version = 1,
		data = {
			money = -50, swords = { iron = true, hack = true, riot = true, steel = 1 }, sword = "apocalypse", armor = 7,
			perma = { luck = 1e9, power = 2.7, hack = 3 }, best = { City = 130 }, dailyAt = 1e12,
			boosts = { luck2 = 30, hack = 5 }, settings = { music = 9, shake = false },
		},
	}
	local s = a.join(8)
	advance(1)
	local d = s.result
	check(d.money == 0 and d.swords.wood and d.swords.iron and not d.swords.hack and not d.swords.riot and not d.swords.steel, "naprawione pieniądze i miecze")
	check(d.sword == "wood" and d.armor == "cloth" and d.perma.luck == 50 and d.perma.power == 2 and d.perma.hack == nil, "naprawiony wybór i ulepszenia")
	check(d.unlocked.Frost and not d.unlocked.Inferno and d.best.Frost == 0, "arena odblokowana z rekordu")
	check(d.boosts.luck2 == 30 and d.boosts.exp2 == 0 and d.boosts.hack == nil, "wzmocnienia")
	check(d.settings.music == 1 and d.settings.sfx == 1 and d.settings.shake == false and d.dailyAt <= EPOCH + now, "ustawienia")

	-- Bez DataStore gra działa w pamięci.
	for _, options in { { studio = true, unpublished = true }, { studio = true } } :: { Options } do
		broken = true
		local studio = newServer("S", options)
		local t = studio.join(9)
		advance(10)
		check(t.result and t.result.saved == false and studio.count("Notice") == 1, "tryb pamięci w Studio")
		studio.Economy.addMoney(t, 500)
		local ok = studio.Economy.action(t, "buy", "iron")
		check(ok and t.result.swords.iron, "zakupy działają w pamięci")
		studio.leave(t)
		advance(100)
		broken = false
	end
	check(disk.Profiles_v2["9"] == nil, "tryb pamięci niczego nie zapisuje")
end

-- Ekonomia --------------------------------------------------------------------------

do
	local a = newServer("E")
	local p = a.join(20)
	local E = a.Economy
	check(E.action(p, "buy", "iron") == false, "akcja przed wczytaniem odrzucona")
	advance(1)
	local d = p.result
	local refreshed = 0
	E.onLoadout(function()
		refreshed += 1
	end)
	d.money = 1000
	check(E.action(p, "buy", "iron") and d.money == 700 and d.swords.iron, "kupno miecza")
	check(not E.action(p, "buy", "iron") and d.money == 700, "drugi raz się nie da")
	local ok, reason = E.action(p, "buy", "steel")
	check(not ok and reason == "You need $2.3K more", tostring(reason))
	d.money = 1e12
	for _, id in { "butcher", "apocalypse", "titan" } do
		check(not E.action(p, "buy", id), `{id} tylko z bossa`)
	end
	for _, bad in { 5, true, {}, 0 / 0, "hack", "__index" } :: { any } do
		for _, name in { "buy", "equip", "perma", "robux", "setting" } do
			check(not E.action(p, name, bad), `{name} odrzuca {tostring(bad)}`)
		end
	end
	check(not E.action(p, "buy", nil) and not E.action(p, "hack", nil) and not E.action(p, 5 :: any, nil), "brak argumentu, zła nazwa")
	check(d.money == 1e12, "nieudane akcje nic nie kosztują")
	check(not E.action(p, "equip", "steel") and E.action(p, "equip", "iron") and d.sword == "iron" and refreshed == 1, "zakładanie")
	check(E.loadout(p).swordDamage == 18, "obrażenia z miecza")

	local start = d.money
	check(E.action(p, "perma", "luck") and d.perma.luck == 1 and d.money == start - 400, "ulepszenie")
	d.perma.luck = 50
	check(not E.action(p, "perma", "luck") and d.perma.luck == 50, "ulepszenie ma koniec")

	check(E.action(p, "setting", { "music", 0.3 }) and d.settings.music == 0.3, "ustawienie {klucz, wartość}")
	check(E.action(p, "setting", { key = "shake", value = false }) and d.settings.shake == false, "ustawienie z nazwami")
	check(E.action(p, "setting", { "sfx", 50 }) and d.settings.sfx == 1, "głośność ograniczona")
	for _, bad in { { "music", 0 / 0 }, { "music", "x" }, { "shake", 1 }, { "money", 1e9 }, { "saved", true } } :: { any } do
		check(not E.action(p, "setting", bad), "złe ustawienie")
	end

	-- Codzienna skrzynka.
	d.money = 0
	check(E.action(p, "daily", nil) and d.money >= 250 and d.boosts.money2 == 600, "skrzynka")
	check(E.loadout(p).money == 2, "wzmocnienie podwaja pieniądze")
	ok, reason = E.action(p, "daily", nil)
	check(not ok and reason == "Next free chest in 20h 0m", tostring(reason))
	E.tick(p, 599)
	check(d.boosts.money2 == 1 and E.loadout(p).money == 2, "wzmocnienie trwa")
	refreshed = 0
	E.tick(p, 5)
	check(d.boosts.money2 == 0 and E.loadout(p).money == 1 and refreshed == 1, "wzmocnienie się kończy")
	d.dailyAt -= 20 * 3600
	check(E.action(p, "daily", nil), "po 20 godzinach znowu")
	E.tick(p, 1e6)
	local last = 0
	for _, step in { { "City", 1 }, { "City", 25 }, { "City", 50 }, { "City", 100 }, { "Frost", 50 }, { "Frost", 100 }, { "Inferno", 50 }, { "Inferno", 100 } } do
		E.recordWave(p, step[1] :: string, step[2] :: number)
		local money = E.dailyMoney(d)
		print(`  skrzynka po {step[1]} {step[2]}: ${money}`)
		check(money >= last and money % 1 == 0, "skrzynka rośnie z postępem")
		last = money
	end
end

do -- rekordy, łupy
	local a = newServer("F")
	local p = a.join(21)
	advance(1)
	local d, E = p.result, a.Economy
	check(E.recordWave(p, "City", 99) == nil and d.best.City == 99 and not d.unlocked.Frost, "99 nie odblokowuje")
	check(E.recordWave(p, "City", 100) == "Frost" and d.unlocked.Frost, "100 odblokowuje Frost")
	check(E.recordWave(p, "City", 101) == nil and E.recordWave(p, "City", 3) == nil and d.best.City == 101, "raz i bez cofania")
	check(E.recordWave(p, "Inferno", 100) == nil and E.recordWave(p, "Hack", 5) == nil, "ostatnia arena i nieznana")

	a.roll = 0
	check(#E.bossLoot(p, "City", 24) == 0 and #E.bossLoot(p, "Hack", 25) == 0, "łup tylko z bossa")
	local loot = E.bossLoot(p, "City", 25)
	check(#loot == 1 and loot[1] == "butcher" and d.swords.butcher, "łup z Butchera")
	local money = d.money
	check(#E.bossLoot(p, "City", 125) == 0 and d.money > money and a.count("Loot") == 2, "powtórka to pieniądze")
	check(#E.bossLoot(p, "Inferno", 100) == 2, "Overlord ma dwa łupy")
	d.perma.luck, d.boosts.luck2 = 40, 100
	a.roll = 0.899
	check(E.loadout(p).luck == 6.8 and #E.bossLoot(p, "Frost", 25) == 1, "szczęście podnosi szansę")
	a.roll = 0.9
	d.swords.yeti = nil
	check(#E.bossLoot(p, "Frost", 25) == 0, "szansa nigdy nie jest pewna")
	E.count(p, "kills", 3)
	E.count(p, "kills", 0 / 0)
	E.count(p, "money", 3)
	check(d.kills == 3, "licznik zabitych")
end

do -- Robuxy
	local a = newServer("G")
	local p = a.join(30)
	advance(1)
	local d, E = p.result, a.Economy
	local ok, reason = E.action(p, "robux", "money2")
	check(not ok and reason == "Coming soon" and #a.prompts == 0, "produkt bez id")

	local ids = { starter = 501, moneyS = 502, hunter = 503 }
	for key, id in ids do
		local product = Products.List[key]
		product.id = id
		Products.ById[id] = product
	end
	check(E.action(p, "robux", "starter") and a.prompts[1].id == 501, "okno zakupu")

	local function receipt(purchase: string, product: number, user: number?): any
		local result: any = nil
		task.spawn(function()
			result = a.market.ProcessReceipt({ PurchaseId = purchase, ProductId = product, PlayerId = user or 30 })
		end)
		advance(30)
		return result
	end
	local yes, no = "ProductPurchaseDecision.PurchaseGranted", "ProductPurchaseDecision.NotProcessedYet"
	check(receipt("x1", 999) == no and receipt("x2", 502, 77) == no and d.money == 0, "nieznany produkt lub gracz")
	check(receipt("r1", 501) == yes and d.money == 5000 and d.swords.steel and d.armors.riot, "paczka przyznana")
	check(stored(30).data.money == 5000 and stored(30).receipts[1] == "r1", "zapisana przed potwierdzeniem")
	check(receipt("r1", 501) == yes and d.money == 5000, "ten sam zakup liczy się raz")
	check(receipt("r2", 501) == yes and d.money == 17000, "powtórna paczka zamienia rzeczy w pieniądze")
	check(not E.action(p, "robux", "starter"), "nie sprzedajemy całej posiadanej paczki")

	broken = true
	check(receipt("r3", 502) == no and d.money == 27000, "bez zapisu nie ma potwierdzenia")
	check(not E.action(p, "robux", "moneyS"), "bez zapisu nie sprzedajemy")
	broken = false
	check(receipt("r3", 502) == yes and d.money == 27000, "ponowienie nie dubluje nagrody")

	a.leave(p)
	advance(2)
	local b = newServer("H")
	local back = b.join(30)
	advance(1)
	local again: any = nil
	task.spawn(function()
		again = b.market.ProcessReceipt({ PurchaseId = "r3", ProductId = 502, PlayerId = 30 })
	end)
	check(again == yes and back.result.money == 27000, "zakup pamiętany na innym serwerze")
	-- Zakup w chwili wyjścia: albo jest w zapisie, albo niepotwierdzony.
	again = nil
	task.spawn(function()
		again = b.market.ProcessReceipt({ PurchaseId = "r4", ProductId = 503, PlayerId = 30 })
	end)
	b.leave(back)
	advance(30)
	check((again == yes) == (table.find(stored(30).receipts, "r4") ~= nil) and stored(30).lock == nil, "zakup przy wyjściu")
	for _, server in { a, b } do
		local copy = 0
		for _, message in server.sent do
			if message.name == "Profile" and message.args[1].receipts then
				copy += 1
			end
		end
		check(copy == 0, "klient nie dostaje listy zakupów")
	end
end

do -- płatna losowość zakazana w kraju gracza
	local a = newServer("P")
	local E = a.Economy
	local ids = { luck2 = 511, hunter = 503, money2 = 512 }
	for key, id in ids do
		Products.List[key].id = id
		Products.ById[id] = Products.List[key]
	end
	local reason = "Not available in your region"
	local function refuses(p: any, name: string, argument: string): boolean
		local ok, why = E.action(p, name, argument)
		return not ok and why == reason
	end
	local p, q = a.join(60), a.join(61)
	advance(1)
	p.result.money, q.result.money = 1e6, 1e6
	check(refuses(p, "robux", "luck2"), "przed sprawdzeniem szczęścia nie sprzedajemy")
	task.spawn(E.checkPolicy, p)
	advance(1)
	check(refuses(p, "robux", "luck2") and refuses(p, "robux", "hunter"), "po błędzie szczęścia nie sprzedajemy")
	check(E.action(p, "robux", "money2") and E.action(p, "perma", "luck") and p.attributes.NoPaidLuck == nil, "po błędzie reszta działa")
	a.restricted = false
	advance(5)
	check(E.action(p, "robux", "luck2") and E.action(p, "robux", "hunter") and p.attributes.NoPaidLuck == nil, "ponowienie odblokowuje")
	a.restricted = true
	task.spawn(E.checkPolicy, q)
	check(q.attributes.NoPaidLuck == true, "atrybut dla GUI")
	check(refuses(q, "robux", "luck2") and refuses(q, "robux", "hunter") and refuses(q, "perma", "luck"), "zakaz")
	check(q.result.money == 1e6 and q.result.perma.luck == 0, "odmowa nic nie kosztuje")
	check(E.action(q, "perma", "power") and E.action(q, "robux", "money2"), "zakaz dotyczy tylko szczęścia")
end

do -- zakup czeka na profil zablokowany przez poprzedni serwer
	local a, b = newServer("R1"), newServer("R2")
	local old = a.join(62)
	advance(1)
	b.join(62)
	Products.ById[502] = Products.List.moneyS
	local result: any = nil
	task.spawn(function()
		result = b.market.ProcessReceipt({ PurchaseId = "late", ProductId = 502, PlayerId = 62 })
	end)
	advance(25)
	check(result == nil, "zakup czeka na profil")
	a.leave(old)
	advance(10)
	check(result == "ProductPurchaseDecision.PurchaseGranted" and stored(62).data.money == 10000, "zakup przyznany po wczytaniu")
end

do -- tablice wyników
	local waves, kills = node("Part"), node("Part")
	waves.attributes.Board, kills.attributes.Board = "Waves", "Kills"
	waves.Size, kills.Size = roblox.Vector3.new(12, 14, 1), roblox.Vector3.new(12, 6, 1)
	local lobby = {
		GetDescendants = function()
			return { waves, kills }
		end,
	}
	local a = newServer("L", { lobby = lobby })
	a.require("Leaderboards").start()
	advance(1)
	local function texts(): { [string]: boolean }
		local found = {}
		for _, item in nodes do
			if item.ClassName == "TextLabel" and (item.Name == "Empty" or item.Parent.Visible ~= false) and item.Visible ~= false then
				found[item.Text] = true
			end
		end
		return found
	end
	check(texts()["No heroes yet!\nBe the first on this board."], "pusta tablica")
	local p, q = a.join(40), a.join(41)
	advance(1)
	p.result.best.City = 57
	q.result.best.Frost = 3
	p.result.kills = 12345
	advance(16)
	local shown = texts()
	check(shown["City 57"] and shown["Frost 3"] and shown["12.3K"] and shown.P40, "wyniki graczy widać")
	a.leave(p)
	advance(3)
	check(disk.TopWaves_v2["40"] == 1057 and disk.TopKills_v2["40"] == 12345, "rekord zapisany przy wyjściu")
	advance(200)
	shown = texts()
	check(disk.TopWaves_v2["41"] == 2003 and shown["City 57"] and shown.P40, "ranking z zapisu")
	local count = #nodes
	advance(600)
	check(#nodes == count, "odświeżanie nie tworzy nowych obiektów")
	check(#a.warnings == 0, "bez ostrzeżeń: " .. table.concat(a.warnings, "; "))
end

print(`{passed} dobrze, {failed} źle`)
process.exit(if failed == 0 then 0 else 1)
