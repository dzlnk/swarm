--!strict
-- Zapis postępu graczy. Jeden serwer naraz trzyma profil (blokada w zapisie),
-- a po nieudanym wczytaniu nigdy niczego nie zapisujemy.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))
local Perma = require(Shared:WaitForChild("Perma"))

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local ProfileRemote = Remotes:WaitForChild("Profile") :: RemoteEvent
local NoticeRemote = Remotes:WaitForChild("Notice") :: RemoteEvent

export type Profile = {
	money: number,
	swords: { [string]: boolean },
	armors: { [string]: boolean },
	sword: string,
	armor: string,
	perma: { [string]: number },
	best: { [string]: number },
	unlocked: { [string]: boolean },
	boosts: { [string]: number },
	kills: number,
	bossKills: number,
	runs: number,
	dailyAt: number,
	settings: { music: number, sfx: number, shake: boolean },
	saved: boolean,
}
type Session = {
	player: Player,
	key: string,
	profile: Profile,
	receipts: { string }, -- przyznane zakupy, od najstarszego
	stored: { [string]: boolean }, -- zakupy, które na pewno są już w DataStore
	memory: boolean,
	busy: boolean,
	lost: boolean, -- profil przejął inny serwer
	closed: boolean, -- gracz wyszedł; wolno już tylko zapisać końcowo
	sending: boolean,
	gone: number,
	savedAt: number,
	nextSave: number,
}

local Profiles = {}

Profiles.MaxMoney = 1e15
Profiles.BoostIds = { "money2", "exp2", "luck2" }

local STORE = "Profiles_v2"
local VERSION = 1
local AUTOSAVE_SECONDS = 60
-- Dłużej niż dwa autozapisy: blokada wygasa dopiero, gdy serwer naprawdę padł.
local LOCK_SECONDS = 170
local LOCK_WAIT_SECONDS = 36
local LOCK_RETRY_SECONDS = 4
local ATTEMPTS = 4
local BUDGET_WAIT_SECONDS = 6
local SEND_SECONDS = 0.2
local CLOSE_SECONDS = 25
local MAX_RECEIPTS = 200

local SERVER_ID = if game.JobId ~= "" then game.JobId else HttpService:GenerateGUID(false)

local sessions: { [Player]: Session } = {}
local releasing: { [number]: boolean } = {}
local store: DataStore? = nil
local started = false

-- Liczba skończona z zakresu albo wartość zastępcza (NaN też odpada).
local function number(value: any, fallback: number, low: number, high: number): number
	if type(value) ~= "number" or value ~= value then
		return fallback
	end
	return math.clamp(value, low, high)
end

local function whole(value: any, high: number): number
	return math.floor(number(value, 0, 0, high))
end

local function asTable(value: any): { [any]: any }
	return if type(value) == "table" then value else {}
end

-- Zawsze pełny, poprawny profil, niezależnie od tego, co przyszło z zapisu.
function Profiles.reconcile(raw: any): Profile
	local data = asTable(raw)
	local swords: { [string]: boolean } = { wood = true }
	for id, owned in asTable(data.swords) do
		local item = Items.ById[id]
		if owned == true and item and item.kind == "sword" then
			swords[id] = true
		end
	end
	local armors: { [string]: boolean } = { cloth = true }
	for id, owned in asTable(data.armors) do
		local item = Items.ById[id]
		if owned == true and item and item.kind == "armor" then
			armors[id] = true
		end
	end
	local perma: { [string]: number } = {}
	for _, entry in Perma.List do
		perma[entry.id] = whole(asTable(data.perma)[entry.id], entry.max)
	end
	local best: { [string]: number } = {}
	local unlocked: { [string]: boolean } = { City = true }
	for id in Config.Arenas do
		best[id] = whole(asTable(data.best)[id], 1e6)
		if asTable(data.unlocked)[id] == true then
			unlocked[id] = true
		end
	end
	for id, arena in Config.Arenas do
		if arena.next and best[id] >= Config.UnlockWave then
			unlocked[arena.next] = true
		end
	end
	local boosts: { [string]: number } = {}
	for _, id in Profiles.BoostIds do
		boosts[id] = number(asTable(data.boosts)[id], 0, 0, 1e7)
	end
	local settings = asTable(data.settings)
	return {
		money = whole(data.money, Profiles.MaxMoney),
		swords = swords,
		armors = armors,
		sword = if type(data.sword) == "string" and swords[data.sword] then data.sword else "wood",
		armor = if type(data.armor) == "string" and armors[data.armor] then data.armor else "cloth",
		perma = perma,
		best = best,
		unlocked = unlocked,
		boosts = boosts,
		kills = whole(data.kills, 1e15),
		bossKills = whole(data.bossKills, 1e15),
		runs = whole(data.runs, 1e15),
		-- Data z przyszłości zablokowałaby skrzynkę na zawsze.
		dailyAt = whole(data.dailyAt, os.time()),
		settings = {
			music = number(settings.music, 1, 0, 1),
			sfx = number(settings.sfx, 1, 0, 1),
			shake = settings.shake ~= false,
		},
		saved = true,
	}
end

-- Kopia do zapisu, żeby gra nie zmieniała tabeli w trakcie wysyłania.
local function copy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local result = {}
	for key, item in value do
		result[key] = copy(item)
	end
	return result
end

local function waitForBudget()
	local deadline = os.clock() + BUDGET_WAIT_SECONDS
	while os.clock() < deadline do
		local ok, budget = pcall(function(): number
			return DataStoreService:GetRequestBudgetForRequestType(Enum.DataStoreRequestType.UpdateAsync)
		end)
		if not ok or budget > 0 then
			return
		end
		task.wait(0.5)
	end
end

local function update(key: string, change: (any) -> (any, { number }?), attempts: number): (boolean, any)
	local target = store
	if not target then
		return false, "no store"
	end
	local problem: any = nil
	for attempt = 1, attempts do
		waitForBudget()
		local ok, result = pcall(function(): any
			return (target:UpdateAsync(key, function(old: any): (any, { number }?)
				return change(old)
			end))
		end)
		if ok then
			return true, result
		end
		problem = result
		if attempt < attempts then
			task.wait(2 ^ (attempt - 1))
		end
	end
	return false, problem
end

type Loaded = { status: "ok" | "locked" | "bad" | "newer" | "failed", data: any, receipts: { string } }

local function read(userId: number, attempts: number): Loaded
	local loaded: Loaded = { status = "failed", data = nil, receipts = {} }
	local ok, problem = update(tostring(userId), function(old: any): (any, { number }?)
		loaded = { status = "ok", data = nil, receipts = {} }
		if old == nil then
			old = { version = VERSION, data = Profiles.reconcile(nil), receipts = {} }
		elseif type(old) ~= "table" or type(old.data) ~= "table" then
			loaded.status = "bad"
			return nil
		elseif type(old.version) == "number" and old.version > VERSION then
			loaded.status = "newer"
			return nil
		end
		local lock = old.lock
		if type(lock) == "table" and lock.job ~= SERVER_ID and math.abs(os.time() - number(lock.time, 0, 0, 1e12)) < LOCK_SECONDS then
			loaded.status = "locked"
			return nil
		end
		loaded.data = old.data
		for _, id in asTable(old.receipts) do
			if type(id) == "string" then
				table.insert(loaded.receipts, id)
			end
		end
		old.lock = { job = SERVER_ID, time = os.time() }
		return old, { userId }
	end, attempts)
	if not ok then
		warn(`Profiles: load of {userId} failed: {problem}`)
		loaded.status = "failed"
	end
	return loaded
end

-- true dopiero wtedy, gdy zapis na pewno zawiera stan z chwili wywołania.
local function save(session: Session, final: boolean): boolean
	while session.busy do
		task.wait()
	end
	if session.memory or session.lost or (session.closed and not final) then
		return false
	end
	session.busy = true
	session.savedAt = os.clock()
	session.nextSave = os.clock() + AUTOSAVE_SECONDS
	local data = copy(session.profile)
	data.saved = nil
	local receipts = table.clone(session.receipts)
	local lost = false
	local ok, problem = update(session.key, function(old: any): (any, { number }?)
		lost = false
		local lock = asTable(asTable(old).lock)
		if old ~= nil and lock.job ~= SERVER_ID then
			lost = true
			return nil
		end
		return {
			version = VERSION,
			data = data,
			receipts = receipts,
			lock = if final then nil else { job = SERVER_ID, time = os.time() },
		}, { session.player.UserId }
	end, ATTEMPTS)
	session.busy = false
	if lost then
		session.lost = true
		if not final then
			session.player:Kick("Your save was opened on another server. Please rejoin!")
		end
		return false
	end
	if ok then
		for _, id in receipts do
			session.stored[id] = true
		end
	else
		warn(`Profiles: save of {session.key} failed: {problem}`)
		session.nextSave = math.min(session.nextSave, os.clock() + 20)
	end
	-- Klient pokazuje ostrzeżenie, dopóki zapis nie działa.
	if session.profile.saved ~= ok then
		session.profile.saved = ok
		Profiles.changed(session.player)
	end
	return ok
end

local function open(player: Player, loaded: Loaded, memory: boolean): Profile
	local profile = Profiles.reconcile(loaded.data)
	profile.saved = not memory
	local stored = {}
	for _, id in loaded.receipts do
		stored[id] = true
	end
	sessions[player] = {
		player = player,
		key = tostring(player.UserId),
		profile = profile,
		receipts = loaded.receipts,
		stored = stored,
		memory = memory,
		busy = false,
		lost = false,
		closed = false,
		sending = false,
		gone = 0,
		savedAt = os.clock(),
		-- Rozrzut, żeby zapisy graczy nie wypadały w tej samej chwili.
		nextSave = os.clock() + AUTOSAVE_SECONDS * (0.7 + 0.3 * math.random()),
	}
	return profile
end

-- Zwraca nil, gdy gracz wyszedł albo został wyproszony, bo zapisu nie dało się wczytać.
function Profiles.load(player: Player): Profile?
	local known = sessions[player]
	if known then
		return known.profile
	end
	local userId = player.UserId
	-- Szybki powrót na ten sam serwer: najpierw musi się skończyć poprzedni zapis.
	while releasing[userId] do
		task.wait(0.1)
	end

	local offline = RunService:IsStudio() or game.PlaceId == 0
	local loaded: Loaded = { status = "failed", data = nil, receipts = {} }
	if store then
		local deadline = os.clock() + LOCK_WAIT_SECONDS
		repeat
			loaded = read(userId, if offline then 2 else ATTEMPTS + 1)
			if loaded.status ~= "locked" then
				break
			end
			task.wait(LOCK_RETRY_SECONDS)
		until os.clock() > deadline or player.Parent ~= Players
	end

	-- Drugie wywołanie load mogło skończyć wcześniej.
	local other = sessions[player]
	if other then
		return other.profile
	end
	if player.Parent ~= Players then
		if loaded.status == "ok" then
			open(player, loaded, false)
			Profiles.release(player)
		end
		return nil
	end

	if loaded.status == "ok" then
		local profile = open(player, loaded, false)
		Profiles.changed(player)
		return profile
	elseif loaded.status == "failed" and offline then
		local profile = open(player, { status = "ok", data = nil, receipts = {} }, true)
		Profiles.changed(player)
		NoticeRemote:FireClient(player, "info", "Saving is off here. Progress lasts until you leave.")
		return profile
	elseif loaded.status == "locked" then
		player:Kick("Your progress is still being saved by your last server. Please rejoin in a few minutes!")
	elseif loaded.status == "newer" then
		player:Kick("This server is out of date. Please rejoin to get the new version!")
	else
		player:Kick("We could not load your progress. It is safe! Please rejoin in a moment.")
	end
	return nil
end

function Profiles.get(player: Player): Profile?
	local session = sessions[player]
	return session and session.profile
end

-- Wysyła profil klientowi, najwyżej kilka razy na sekundę.
function Profiles.changed(player: Player)
	local session = sessions[player]
	if not session or session.sending then
		return
	end
	session.sending = true
	task.delay(SEND_SECONDS, function()
		session.sending = false
		if sessions[player] == session then
			ProfileRemote:FireClient(player, session.profile)
		end
	end)
end

-- Ważna zmiana (zakup, łup, odblokowanie): zapisz za chwilę, a nie za minutę.
function Profiles.saveSoon(player: Player)
	local session = sessions[player]
	if session then
		session.nextSave = math.min(session.nextSave, math.max(os.clock() + 2, session.savedAt + 10))
	end
end

-- Przyznaje zakup dokładnie raz. true dopiero po udanym zapisie razem z nagrodą.
function Profiles.receipt(player: Player, purchaseId: string, grant: (Profile) -> ()): boolean
	local session = sessions[player]
	if not session or session.memory or session.lost then
		return false
	end
	if session.stored[purchaseId] then
		return true
	end
	if not table.find(session.receipts, purchaseId) then
		grant(session.profile)
		table.insert(session.receipts, purchaseId)
		-- Najstarsze usuwamy tylko wtedy, gdy są już zapisane.
		while #session.receipts > MAX_RECEIPTS and session.stored[session.receipts[1]] do
			table.remove(session.receipts, 1)
		end
		Profiles.changed(player)
	end
	save(session, false)
	return session.stored[purchaseId] == true
end

-- Zapis końcowy i zdjęcie blokady; czeka na wynik.
function Profiles.release(player: Player)
	local session = sessions[player]
	if not session then
		return
	end
	sessions[player] = nil
	session.closed = true
	local userId = player.UserId
	releasing[userId] = true
	local ok, problem = pcall(save, session, true)
	releasing[userId] = nil
	if not ok then
		warn(`Profiles: release of {userId} failed: {problem}`)
	end
end

function Profiles.start()
	if started then
		return
	end
	started = true
	local ok, result = pcall(function(): DataStore
		return DataStoreService:GetDataStore(STORE)
	end)
	if ok then
		store = result
	else
		warn(`Profiles: DataStores are unavailable, progress will not be saved: {result}`)
	end

	task.spawn(function()
		while true do
			task.wait(1)
			local now = os.clock()
			for player, session in table.clone(sessions) do
				-- Zguba: gracz zniknął, a nikt nie zwolnił profilu.
				if player.Parent == Players then
					session.gone = 0
				else
					session.gone += 1
					if session.gone >= 5 then
						task.spawn(Profiles.release, player)
						continue
					end
				end
				if not session.memory and not session.busy and not session.lost and now >= session.nextSave then
					task.spawn(save, session, false)
				end
			end
		end
	end)

	game:BindToClose(function()
		for player in table.clone(sessions) do
			task.spawn(Profiles.release, player)
		end
		local deadline = os.clock() + CLOSE_SECONDS
		while next(releasing) and os.clock() < deadline do
			task.wait(0.1)
		end
	end)
end

return Profiles
