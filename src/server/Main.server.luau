--!strict
-- Uruchamia moduły serwera, wita graczy i rozdziela ich prośby. Rozgrywka: Rounds.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Economy = require(script.Parent:WaitForChild("Economy"))
local Leaderboards = require(script.Parent:WaitForChild("Leaderboards"))
local Profiles = require(script.Parent:WaitForChild("Profiles"))
local Rounds = require(script.Parent:WaitForChild("Rounds"))
local World = require(script.Parent:WaitForChild("World"))

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local ChooseRemote = Remotes:WaitForChild("Choose") :: RemoteEvent
local ActionRemote = Remotes:WaitForChild("Action") :: RemoteFunction

local ACTIONS_PER_SECOND = 8
local ACTION_BURST = 16
local ECONOMY_ACTIONS: { [string]: boolean } = {
	buy = true,
	equip = true,
	perma = true,
	robux = true,
	setting = true,
	daily = true,
}

type Bucket = { tokens: number, at: number }
local buckets: { [Player]: Bucket } = {}

local function allow(player: Player): boolean
	local bucket = buckets[player]
	if not bucket then
		return false -- gracz już wyszedł albo jeszcze nie wszedł
	end
	local now = os.clock()
	bucket.tokens = math.min(ACTION_BURST, bucket.tokens + (now - bucket.at) * ACTIONS_PER_SECOND)
	bucket.at = now
	if bucket.tokens < 1 then
		return false
	end
	bucket.tokens -= 1
	return true
end

local function perform(player: Player, name: string, argument: any): (boolean, string?)
	if name == "play" or name == "exit" then
		return Rounds.action(player, name, argument)
	elseif not ECONOMY_ACTIONS[name] then
		return false, "Unknown action"
	end
	return Economy.action(player, name, argument)
end

local function onAction(player: Player, name: unknown, argument: unknown): (boolean, string?)
	if type(name) ~= "string" then
		return false, "Unknown action"
	elseif not allow(player) then
		return false, "Slow down!"
	end
	local worked, ok, reason = xpcall(perform, debug.traceback, player, name, argument)
	if not worked then
		warn(`Błąd akcji {name}: {ok}`)
		return false, "Something went wrong, try again"
	end
	return ok == true, reason
end

local function onPlayerAdded(player: Player)
	if buckets[player] or player.Parent ~= Players then
		return
	end
	buckets[player] = { tokens = ACTION_BURST, at = os.clock() }
	if not Rounds.join(player) then
		buckets[player] = nil
		return
	end
	task.spawn(Economy.checkPolicy, player)
	-- Lobby widać od razu; wejście na arenę czeka na zapis.
	local ok, problem = xpcall(Profiles.load, debug.traceback, player)
	if not ok then
		warn(`Nie udało się wczytać zapisu {player.Name}: {problem}`)
		if player.Parent == Players then
			player:Kick("Your save could not be loaded. Please rejoin in a moment.")
		end
		return
	end
	if buckets[player] then
		Rounds.refresh(player)
	end
end

local function onPlayerRemoving(player: Player)
	if not buckets[player] then
		return -- wyrzucony, zanim cokolwiek wczytaliśmy
	end
	buckets[player] = nil
	-- Najpierw runda (dopisuje ostatnie zyski), potem zapis.
	local ok, problem = xpcall(Rounds.leave, debug.traceback, player)
	if not ok then
		warn(`Błąd przy wyjściu {player.Name}: {problem}`)
	end
	Profiles.release(player)
end

World.setup()
Profiles.start()
Economy.start()
Economy.onLoadout(Rounds.refresh)
Rounds.start()

ActionRemote.OnServerInvoke = onAction
ChooseRemote.OnServerEvent:Connect(Rounds.choose)
Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(onPlayerRemoving)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayerAdded, player)
end

-- Na końcu i osobno: kłopot z tabelą wyników nie może zatrzymać gry.
task.spawn(Leaderboards.start)
