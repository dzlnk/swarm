--!strict
-- Zapis gracza po stronie klienta i prośby do serwera. Zmianę ustawienia widać
-- (i słychać) od razu, a serwer dostaje tylko najnowszą wartość z suwaka.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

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
	settings: { [string]: any }, -- music, sfx: 0..1; shake: boolean
	saved: boolean,
}
type Listener = (profile: Profile) -> ()

local TIMEOUT = 15
-- Serwer przyjmuje 8 próśb na sekundę; suwak nie może zabrać miejsca zakupom.
local SETTING_SECONDS = 0.25

local Data = {}

local started = false
local received: Profile? = nil -- ostatni profil z serwera
local latest: Profile? = nil -- ten sam z niepotwierdzonymi ustawieniami
local listeners: { [number]: Listener } = {}
local listenerCount = 0
local busy: { [string]: boolean } = {}
local sentAt: { [string]: number } = {}
local pending: { [string]: any } = {} -- ustawienia, których serwer jeszcze nie potwierdził
local sending: { [string]: boolean } = {}

local function rebuild()
	local base = received
	if not base then
		return
	end
	local profile = base
	if next(pending) ~= nil then
		profile = table.clone(base)
		profile.settings = table.clone(base.settings)
		for key, value in pending do
			profile.settings[key] = value
		end
	end
	latest = profile
	for id, listener in table.clone(listeners) do
		if listeners[id] and latest == profile then
			task.spawn(listener, profile)
		end
	end
end

local function invoke(name: string, argument: any): (boolean, string?)
	local thread = coroutine.running()
	local done = false
	local function finish(ok: boolean, reason: string?)
		if not done then
			done = true
			task.defer(thread, ok, reason)
		end
	end
	local timer = task.delay(TIMEOUT, finish, false, "The server is not responding, try again")
	task.spawn(function()
		local worked, ok, reason = pcall(function(): (any, any)
			local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Action") :: RemoteFunction
			return remote:InvokeServer(name, argument)
		end)
		if done then
			return
		end
		task.cancel(timer)
		if worked then
			finish(ok == true, if type(reason) == "string" then reason else nil)
		else
			warn(`Data: {name}: {ok}`)
			finish(false, "Connection problem, try again")
		end
	end)
	return coroutine.yield()
end

local function changeSetting(key: string, value: any): (boolean, string?)
	pending[key] = value
	rebuild()
	if sending[key] then
		return true, nil -- wyśle to pętla, która już działa
	end
	sending[key] = true
	local ok: boolean, reason: string? = true, nil
	while true do
		local sent = pending[key]
		ok, reason = invoke("setting", { key, sent })
		-- Chwila przerwy, a zarazem czas na potwierdzający profil.
		task.wait(SETTING_SECONDS)
		if pending[key] == sent then
			break
		end
	end
	sending[key] = nil
	local base = received
	if ok and base then
		-- Profil z serwera mógł się spóźnić, a stara wartość nie może wrócić na chwilę.
		local confirmed = table.clone(base)
		confirmed.settings = table.clone(base.settings)
		confirmed.settings[key] = pending[key]
		received = confirmed
	end
	pending[key] = nil
	rebuild()
	return ok, reason
end

local function keyOf(name: string, argument: any): string
	if type(argument) ~= "table" then
		return `{name}:{argument}`
	end
	local parts: { string } = {}
	for key, value in argument do
		table.insert(parts, `{key}={value}`)
	end
	table.sort(parts)
	return `{name}:{table.concat(parts, ",")}`
end

function Data.profile(): Profile?
	return latest
end

-- Woła fn od razu (jeśli profil jest znany) i po każdej zmianie.
function Data.onProfile(fn: Listener): () -> ()
	listenerCount += 1
	local id = listenerCount
	listeners[id] = fn
	local now = latest
	if now then
		task.spawn(fn, now)
	end
	return function()
		listeners[id] = nil
	end
end

-- Czeka na odpowiedź serwera. Drugie takie samo wywołanie w trakcie pierwszego jest odrzucane.
function Data.action(name: string, argument: any?): (boolean, string?)
	if name == "setting" and type(argument) == "table" then
		local key = if argument[1] ~= nil then argument[1] else argument.key
		local value = if argument[1] ~= nil then argument[2] else argument.value
		if value ~= value then
			return false, "Wrong value"
		elseif type(key) == "string" and value ~= nil then
			return changeSetting(key, value)
		end
	end
	local key = keyOf(name, argument)
	if busy[key] then
		return false, "One moment..."
	end
	busy[key] = true
	sentAt[name] = os.clock()
	local ok, reason = invoke(name, argument)
	busy[key] = nil
	return ok, reason
end

-- Ile sekund temu gracz ostatnio poprosił o `name`.
function Data.sinceAction(name: string): number
	return os.clock() - (sentAt[name] or -math.huge)
end

function Data.start()
	if started then
		return
	end
	started = true
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Profile") :: RemoteEvent
	-- Profile wysłane wcześniej czekają w kolejce na to połączenie.
	remote.OnClientEvent:Connect(function(profile: any)
		if type(profile) == "table" then
			received = profile
			rebuild()
		end
	end)
end

return Data
