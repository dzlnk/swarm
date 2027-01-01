--!strict
-- Pieniądze, sklep, łupy z bossów, codzienna skrzynka, wzmocnienia i Robuxy.
-- Klientowi nie wierzymy w nic: każda akcja sprawdza typ, cenę i posiadanie.
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))
local Perma = require(Shared:WaitForChild("Perma"))
local Products = require(Shared:WaitForChild("Products"))
local Profiles = require(script.Parent:WaitForChild("Profiles"))

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local LootRemote = Remotes:WaitForChild("Loot") :: RemoteEvent
local NoticeRemote = Remotes:WaitForChild("Notice") :: RemoteEvent

type Profile = Profiles.Profile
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

local Economy = {}

local DAILY_SECONDS = 20 * 3600
local DAILY_MIN = 250
-- Skrzynka jest warta tyle fal z najlepszego miejsca, do którego gracz doszedł.
local DAILY_WAVES = 12
local DAILY_BOOST_SECONDS = 600
local MAX_LOOT_CHANCE = 0.9
local MAX_BOOST_SECONDS = 1e7
local BOOST_NAMES: { [string]: string } = { money2 = "2x Money", exp2 = "2x EXP", luck2 = "2x Luck" }
-- W czasie rundy licznik wzmocnień wysyłamy co tyle sekund, a nie co krok.
local BOOST_SEND_SECONDS = 5
local POLICY_RETRY_SECONDS = 60

local random = Random.new()
local started = false
local listeners: { (Player) -> () } = {}
-- Ułamki dolarów, które jeszcze nie złożyły się na całego.
local cents: { [Player]: number } = setmetatable({}, { __mode = "k" }) :: any

-- Szczęście za Robuxy to dla Robloxa płatna losowość, w części krajów zakazana.
-- true = zakazana, false = wolno, brak wpisu = jeszcze nie wiadomo.
local luckRestricted: { [Player]: boolean } = setmetatable({}, { __mode = "k" }) :: any

local function short(value: number): string
	for _, unit in { { 1e12, "T" }, { 1e9, "B" }, { 1e6, "M" }, { 1e3, "K" } } do
		local size, name = unit[1] :: number, unit[2] :: string
		if value >= size then
			return (string.format("%.1f", math.floor(value / size * 10) / 10):gsub("%.0$", "")) .. name
		end
	end
	return tostring(math.floor(value))
end

local function give(profile: Profile, amount: number)
	profile.money = math.clamp(profile.money + math.floor(amount), 0, Profiles.MaxMoney)
end

local function loadoutChanged(player: Player)
	for _, listener in listeners do
		task.spawn(listener, player)
	end
end

-- `fn(player)` po każdej zmianie, która wpływa na Economy.loadout.
function Economy.onLoadout(fn: (Player) -> ())
	table.insert(listeners, fn)
end

local function boost(profile: Profile, id: string): number
	return if (profile.boosts[id] or 0) > 0 then 2 else 1
end

local function addBoost(profile: Profile, id: string, seconds: number)
	profile.boosts[id] = math.min((profile.boosts[id] or 0) + seconds, MAX_BOOST_SECONDS)
end

function Economy.loadout(player: Player): Loadout
	local profile = Profiles.get(player) or Profiles.reconcile(nil)
	local sword, armor = Items.ById[profile.sword], Items.ById[profile.armor]
	return {
		swordDamage = sword.damage or 1,
		health = armor.health or 0,
		defense = armor.defense or 0,
		power = Perma.multiplier("power", profile.perma.power),
		healthMult = Perma.multiplier("health", profile.perma.health),
		money = Perma.multiplier("money", profile.perma.money) * boost(profile, "money2"),
		exp = Perma.multiplier("exp", profile.perma.exp) * boost(profile, "exp2"),
		luck = Perma.multiplier("luck", profile.perma.luck) * boost(profile, "luck2"),
	}
end

function Economy.addMoney(player: Player, amount: number)
	local profile = Profiles.get(player)
	-- Warunek odrzuca też NaN i nieskończoność.
	if not profile or not (amount > 0 and amount < math.huge) then
		return
	end
	local total = amount + (cents[player] or 0)
	cents[player] = total % 1
	if total >= 1 then
		give(profile, total)
		Profiles.changed(player)
	end
end

function Economy.count(player: Player, name: string, n: number)
	local profile = Profiles.get(player)
	if not profile or not (n > 0 and n < math.huge) then
		return
	end
	if name == "kills" then
		profile.kills += n
	elseif name == "bossKills" then
		profile.bossKills += n
	elseif name == "runs" then
		profile.runs += n
	else
		return
	end
	Profiles.changed(player)
end

local function owned(profile: Profile, item: Items.Item): { [string]: boolean }
	return if item.kind == "sword" then profile.swords else profile.armors
end

-- Powtórka łupu to tyle, ile daje sam boss na tej fali.
local function duplicateMoney(arena: Config.Arena, wave: number): number
	local boss = Config.Enemies[Config.bossFor(arena.id, wave)]
	return math.floor(boss.money * arena.money * Config.MoneyPerWave ^ math.min(wave, 100))
end

-- Losuje łup z bossa. Zwraca tylko nowe rzeczy; powtórki zamieniają się w pieniądze.
function Economy.bossLoot(player: Player, arenaId: string, wave: number): { string }
	local result: { string } = {}
	local profile = Profiles.get(player)
	local arena = Config.Arenas[arenaId]
	if not profile or not arena or wave < 1 or not Config.isBossWave(wave) then
		return result
	end
	local bossWave = (wave - 1) % 100 + 1
	local luck = Economy.loadout(player).luck
	for _, list in { Items.Swords, Items.Armors } do
		for _, item in list do
			local drop = item.boss
			if drop and drop.arena == arenaId and drop.wave == bossWave then
				if random:NextNumber() < math.min(drop.chance * luck, MAX_LOOT_CHANCE) then
					local items = owned(profile, item)
					if items[item.id] then
						local money = duplicateMoney(arena, wave)
						give(profile, money)
						LootRemote:FireClient(player, { itemId = item.id, isNew = false, money = money })
					else
						items[item.id] = true
						table.insert(result, item.id)
						LootRemote:FireClient(player, { itemId = item.id, isNew = true, money = 0 })
					end
					Profiles.changed(player)
					Profiles.saveSoon(player)
				end
			end
		end
	end
	return result
end

-- Zwraca id areny, którą ta fala właśnie odblokowała.
function Economy.recordWave(player: Player, arenaId: string, clearedWave: number): string?
	local profile = Profiles.get(player)
	local arena = Config.Arenas[arenaId]
	if not profile or not arena or not (clearedWave >= 1 and clearedWave < 1e6) then
		return nil
	end
	if clearedWave > (profile.best[arenaId] or 0) then
		profile.best[arenaId] = math.floor(clearedWave)
		Profiles.changed(player)
	end
	local nextArena = arena.next
	if clearedWave >= Config.UnlockWave and nextArena and not profile.unlocked[nextArena] then
		profile.unlocked[nextArena] = true
		Profiles.changed(player)
		Profiles.saveSoon(player)
		NoticeRemote:FireClient(player, "good", `New arena unlocked: {Config.Arenas[nextArena].name}!`)
		return nextArena
	end
	return nil
end

-- Wzmocnienia ubywają tylko w czasie rundy.
function Economy.tick(player: Player, seconds: number)
	local profile = Profiles.get(player)
	if not profile or not (seconds > 0 and seconds < math.huge) then
		return
	end
	local send, ended = false, false
	for id, left in profile.boosts do
		if left > 0 then
			local now = math.max(left - seconds, 0)
			profile.boosts[id] = now
			if now == 0 then
				ended = true
				NoticeRemote:FireClient(player, "info", `{BOOST_NAMES[id] or id} has ended`)
			elseif math.floor(now / BOOST_SEND_SECONDS) ~= math.floor(left / BOOST_SEND_SECONDS) then
				send = true
			end
		end
	end
	if send or ended then
		Profiles.changed(player)
	end
	if ended then
		loadoutChanged(player)
	end
end

-- Ile mniej więcej zarabia fala: do wielkości codziennej skrzynki.
local function waveMoney(arena: Config.Arena, wave: number): number
	return Config.waveSize(wave) * 3 * arena.money * Config.MoneyPerWave ^ wave
end

function Economy.dailyMoney(profile: Profile): number
	local best = DAILY_MIN
	for id, arena in Config.Arenas do
		if profile.unlocked[id] then
			local wave = math.clamp(profile.best[id] or 0, 1, 100)
			best = math.max(best, waveMoney(arena, wave) * DAILY_WAVES)
		end
	end
	-- Dwie cyfry znaczące wyglądają lepiej niż 48317.
	local unit = 10 ^ math.max(math.floor(math.log10(best)) - 1, 0)
	return math.floor(best / unit) * unit
end

-- Nagrody produktu; rzecz, którą gracz już ma, zamienia się w swoją cenę.
local function reward(profile: Profile, product: Products.Product)
	for _, part in product.rewards do
		if part.money then
			give(profile, part.money)
		end
		if part.boost then
			addBoost(profile, part.boost, part.seconds or 0)
		end
		for _, id in part.items or {} do
			local item = Items.ById[id]
			if item then
				local items = owned(profile, item)
				if items[id] then
					give(profile, item.price or 0)
				else
					items[id] = true
				end
			end
		end
	end
end

local function ownsWholePack(profile: Profile, product: Products.Product): boolean
	local any = false
	for _, part in product.rewards do
		for _, id in part.items or {} do
			any = true
			local item = Items.ById[id]
			if item and not owned(profile, item)[id] then
				return false
			end
		end
	end
	return any
end

local actions: { [string]: (Player, Profile, any) -> (boolean, string?) } = {}

-- Pyta Roblox do skutku albo do wyjścia gracza (czeka). Wołane raz, po wejściu.
function Economy.checkPolicy(player: Player)
	local delay = 2
	while player.Parent == Players do
		local ok, result = pcall(function(): any
			return PolicyService:GetPolicyInfoForPlayerAsync(player).ArePaidRandomItemsRestricted
		end)
		if ok and type(result) == "boolean" then
			luckRestricted[player] = result
			if result then
				player:SetAttribute("NoPaidLuck", true)
			end
			return
		end
		if delay == 2 then
			warn(`Economy: policy of {player.UserId} is unknown: {result}`)
		end
		task.wait(delay)
		delay = math.min(delay * 2, POLICY_RETRY_SECONDS)
	end
end

local function sellsLuck(product: Products.Product): boolean
	for _, part in product.rewards do
		if part.boost == "luck2" then
			return true
		end
	end
	return false
end

function actions.buy(player, profile, id)
	local item = if type(id) == "string" then Items.ById[id] else nil
	if not item then
		return false, "Unknown item"
	end
	local items = owned(profile, item)
	if items[item.id] then
		return false, "You already own this"
	end
	local price = item.price
	if not price then
		return false, "Only bosses drop this"
	end
	if profile.money < price then
		return false, `You need ${short(math.ceil(price - profile.money))} more`
	end
	profile.money -= price
	items[item.id] = true
	Profiles.changed(player)
	Profiles.saveSoon(player)
	return true, nil
end

function actions.equip(player, profile, id)
	local item = if type(id) == "string" then Items.ById[id] else nil
	if not item then
		return false, "Unknown item"
	end
	if not owned(profile, item)[item.id] then
		return false, "You don't own this yet"
	end
	if item.kind == "sword" then
		profile.sword = item.id
	else
		profile.armor = item.id
	end
	Profiles.changed(player)
	loadoutChanged(player)
	return true, nil
end

function actions.perma(player, profile, id)
	local perma = if type(id) == "string" then Perma.ById[id] else nil
	if not perma then
		return false, "Unknown upgrade"
	end
	-- Pieniądze gry też można kupić za Robuxy.
	if perma.id == "luck" and luckRestricted[player] then
		return false, "Not available in your region"
	end
	local level = profile.perma[perma.id] or 0
	local price = Perma.price(perma.id, level)
	if not price then
		return false, "Max level reached"
	end
	if profile.money < price then
		return false, `You need ${short(math.ceil(price - profile.money))} more`
	end
	profile.money -= price
	profile.perma[perma.id] = level + 1
	Profiles.changed(player)
	Profiles.saveSoon(player)
	loadoutChanged(player)
	return true, nil
end

function actions.setting(player, profile, argument)
	if type(argument) ~= "table" then
		return false, "Unknown setting"
	end
	local key, value = argument[1], argument[2]
	if key == nil then
		key, value = argument.key, argument.value
	end
	if key == "music" or key == "sfx" then
		if type(value) ~= "number" or value ~= value then
			return false, "Wrong value"
		end
		local volume = math.clamp(value, 0, 1)
		if key == "music" then
			profile.settings.music = volume
		else
			profile.settings.sfx = volume
		end
	elseif key == "shake" then
		if type(value) ~= "boolean" then
			return false, "Wrong value"
		end
		profile.settings.shake = value
	else
		return false, "Unknown setting"
	end
	Profiles.changed(player)
	return true, nil
end

function actions.daily(player, profile)
	local now = os.time()
	local left = profile.dailyAt + DAILY_SECONDS - now
	if left > 0 then
		local minutes = math.ceil(left / 60)
		local text = if minutes >= 60 then `{minutes // 60}h {minutes % 60}m` else `{minutes}m`
		return false, `Next free chest in {text}`
	end
	local money = Economy.dailyMoney(profile)
	profile.dailyAt = now
	give(profile, money)
	addBoost(profile, "money2", DAILY_BOOST_SECONDS)
	Profiles.changed(player)
	Profiles.saveSoon(player)
	NoticeRemote:FireClient(player, "good", `Free chest: +${short(money)} and 2x Money for {DAILY_BOOST_SECONDS // 60} minutes!`)
	loadoutChanged(player)
	return true, nil
end

function actions.robux(player, profile, key)
	local product = if type(key) == "string" then Products.List[key] else nil
	if not product then
		return false, "Unknown product"
	end
	-- Karnety wymagałyby osobnego sprawdzania własności; na razie ich nie ma.
	if product.id == 0 or product.type ~= "product" then
		return false, "Coming soon"
	end
	if sellsLuck(product) and luckRestricted[player] ~= false then
		return false, "Not available in your region"
	end
	if not profile.saved then
		return false, "Saving is unavailable right now, try again later"
	end
	if ownsWholePack(profile, product) then
		return false, "You already own everything in this pack"
	end
	local ok, problem = pcall(function()
		MarketplaceService:PromptProductPurchase(player, product.id)
	end)
	if not ok then
		warn(`Economy: prompt for {product.key} failed: {problem}`)
		return false, "The shop is unavailable, try again later"
	end
	return true, nil
end

function Economy.action(player: Player, name: string, argument: any): (boolean, string?)
	local run = if type(name) == "string" then actions[name] else nil
	if not run then
		return false, "Unknown action"
	end
	local profile = Profiles.get(player)
	if not profile then
		return false, "Your progress is still loading"
	end
	return run(player, profile, argument)
end

local function processReceipt(receipt: { [string]: any }): Enum.ProductPurchaseDecision
	local later = Enum.ProductPurchaseDecision.NotProcessedYet
	local product = Products.ById[receipt.ProductId]
	if not product or product.type ~= "product" then
		warn(`Economy: receipt for an unknown product {receipt.ProductId}`)
		return later
	end
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	if not player then
		return later
	end
	-- Roblox ponawia stare zakupy zaraz po wejściu, często przed wczytaniem profilu, a potem
	-- dopiero przy następnym zakupie lub wejściu. Czekamy więc, aż profil się wczyta.
	while not Profiles.get(player) do
		if player.Parent ~= Players then
			return later
		end
		task.wait(0.25)
	end
	local granted = false
	local saved = Profiles.receipt(player, tostring(receipt.PurchaseId), function(profile)
		reward(profile, product)
		granted = true
	end)
	if granted then
		loadoutChanged(player)
		NoticeRemote:FireClient(player, "good", `Thank you! You got {product.name}`)
	end
	return if saved then Enum.ProductPurchaseDecision.PurchaseGranted else later
end

function Economy.start()
	if started then
		return
	end
	started = true
	MarketplaceService.ProcessReceipt = processReceipt
end

return Economy
