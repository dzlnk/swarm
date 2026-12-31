-- Uruchamia prawdziwe skrypty serwera i klientów na atrapie Robloxa (tests/roblox).
-- `lune run tests/smoke.luau` z głównego folderu projektu.
-- Nie zastępuje próby w Studio: nie ma tu fizyki, wyglądu, sieci ani układu GUI.
local World = require("./roblox/world")

local DT = 1 / 30
local label = ""
local seen: { [string]: boolean } = {}
local problems = 0

local function problem(message: string)
	local key = label .. message
	if not seen[key] then
		seen[key] = true
		problems += 1
		print(`BŁĄD ({label}, {string.format("%.1f", World.now())} s) {message}`)
	end
end

local function check(ok: any, message: string)
	if not ok then
		problem(message)
	end
end

-- Co klatkę: gracze-boty chodzą po kryształy i (chyba że test chce inaczej) wybierają ulepszenia.
local offers: { [any]: { serial: number, ids: { string } } } = {}
local idle: { [any]: boolean } = {}

local function service(peer: any, name: string): any
	return peer.game:GetService(name)
end

local function rootOf(client: any): any
	local character = client.player.Character
	return character and character:FindFirstChild("HumanoidRootPart")
end

local function bot(client: any)
	local offer = offers[client]
	if offer and not idle[client] then
		offers[client] = nil
		World.on(client, function()
			service(client, "ReplicatedStorage").Remotes.Choose:FireServer(offer.serial, 1)
		end)
	end
	local root = rootOf(client)
	if not root or not client.player:GetAttribute("Alive") then
		return
	end
	local best, distance = nil, math.huge
	for _, gem in service(World.server, "Workspace").Gems:GetChildren() do
		local gap = (gem.Position - root.Position) * World.Vector3.new(1, 0, 1)
		if gap.Magnitude < distance then
			best, distance = gap, gap.Magnitude
		end
	end
	if best and distance > 1 then
		client.player.Character:PivotTo(root.CFrame + best.Unit * math.min(distance, 18 * DT))
	end
end

local function step()
	World.step(DT)
	for _, client in table.clone(World.clients) do
		World.on(World.server, function()
			bot(client)
		end)
	end
	for _, message in World.errors do
		problem(message)
	end
	-- Main łapie błędy kroku gry i zamienia je na warn, więc ostrzeżenie też jest błędem.
	for _, message in World.warnings do
		problem("warn: " .. message)
	end
end

local function run(seconds: number)
	for _ = 1, math.ceil(seconds / DT) do
		step()
	end
end

local function waitFor(what: string, limit: number, test: () -> any): boolean
	for _ = 1, math.ceil(limit / DT) do
		if test() then
			return true
		end
		step()
	end
	problem(`nie doczekałem się: {what} (limit {limit} s)`)
	return false
end

local function join(name: string, viewport: any?): any
	local client = World.join(name, viewport)
	World.on(client, function()
		service(client, "ReplicatedStorage").Remotes.Offer.OnClientEvent:Connect(function(serial, ids)
			offers[client] = if #ids > 0 then { serial = serial, ids = ids } else nil
		end)
	end)
	return client
end

local function state(name: string): any
	return service(World.server, "ReplicatedStorage").State:GetAttribute(name)
end

local function levels(client: any): number
	local total = 0
	for name, value in client.player:GetAttributes() do
		if string.sub(name, 1, 3) == "Lv_" then
			total += value
		end
	end
	return total
end

local function kill(client: any)
	World.on(World.server, function()
		client.player.Character.Humanoid.Health = 0
	end)
end

local function gui(client: any, name: string): any
	return client.localPlayer.PlayerGui:FindFirstChild(name)
end

-- Ilu wrogów stoi na mapie u klienta (niewidoczne modele czekają wysoko).
local function visibleEnemies(client: any): number
	local n = 0
	for _, model in service(client, "Workspace").EnemyVisuals:GetChildren() do
		if model:IsA("Model") and model.PrimaryPart.Position.Y < 100 then
			n += 1
		end
	end
	return n
end

local function checkMirror(client: any)
	for name, value in client.player:GetAttributes() do
		check(client.localPlayer:GetAttribute(name) == value or name == "Time", `atrybut {name} nie dotarł do klienta`)
	end
end

local function checkAttributes(client: any)
	for _, name in { "Hp", "MaxHp", "Level", "Xp", "XpNeed", "Kills", "RespawnIn", "Speed" } do
		check(type(client.player:GetAttribute(name)) == "number", `Player.{name} nie jest liczbą`)
	end
	check(type(client.player:GetAttribute("Alive")) == "boolean", "Player.Alive nie jest boolean")
end

local function startRound(clients: { any })
	waitFor("start rundy", 20, function()
		return state("Phase") == "Playing"
	end)
	waitFor("wszyscy żyją", 3, function()
		for _, client in clients do
			if not client.player:GetAttribute("Alive") then
				return false
			end
		end
		return true
	end)
	for _, client in clients do
		checkAttributes(client)
		check(client.player:GetAttribute("Level") == 1 and levels(client) == 0, "runda nie zaczyna się od poziomu 1")
		local root = rootOf(client)
		check(root and math.max(math.abs(root.Position.X), math.abs(root.Position.Z)) < 150, "gracz nie stoi w mieście")
	end
end

local function loseRound()
	for _, client in World.clients do
		kill(client)
	end
	waitFor("przegrana", 3, function()
		return state("Phase") == "Lost"
	end)
	run(0.5)
	for _, client in World.clients do
		check(client.player:GetAttribute("Alive") == false and levels(client) == 0, "po rundzie zostały Alive albo Lv_*")
		check(gui(client, "Hud").Result.Visible, "brak ekranu końca")
		check(not gui(client, "UpgradeCards").Enabled, "okno ulepszeń zostało po rundzie")
	end
end

local function backToLobby()
	waitFor("powrót do lobby", 12, function()
		return state("Phase") == "Lobby"
	end)
	run(3)
	check(#service(World.server, "Workspace").Gems:GetChildren() == 0, "kryształy zostały po rundzie")
	for _, client in World.clients do
		check(visibleEnemies(client) == 0, "wrogowie zostali u klienta w lobby")
		check(client.player.Character.Humanoid.Health > 0, "gracz w lobby nie żyje")
		check(math.abs(rootOf(client).Position.Z - 600) < 120, "gracz nie stoi w lobby")
		check(service(client, "Workspace").CurrentCamera.CameraType.Name == "Custom", "kamera nie wróciła w lobby")
	end
end

local function measure(): { [string]: number }
	local result = {}
	for _, peer in { World.server, table.unpack(World.clients) } do
		local count = World.count(peer)
		local pool = if peer.isServer then 0 else #service(peer, "Workspace").WeaponFx:GetChildren()
		check(pool < 600, `{peer.name}: zestaw efektów urósł do {pool}`)
		result[peer.name .. " instancje"] = count.instances - pool
		result[peer.name .. " połączenia"] = count.connections
		result[peer.name .. " timery"] = count.timers
	end
	return result
end

local function scenario(name: string, options: World.Options)
	label = name
	table.clear(offers)
	table.clear(idle)
	local began = os.clock()
	World.start(options)
	local Shared = service(World.server, "ReplicatedStorage").Shared
	local config = World.require(World.server, Shared.Config)
	local phone = World.Vector2.new(390, 844)
	local a, b = join("Ala"), join("Bartek", phone)

	-- Lobby
	run(2)
	check(state("Phase") == "Lobby" and state("Countdown") > 0, "gra nie zaczyna się w lobby")
	for _, client in { a, b } do
		checkAttributes(client)
		check(gui(client, "Hud") and gui(client, "UpgradeCards"), `{client.name}: brak HUD`)
		check(gui(client, "Hud").Lobby.Visible, "HUD lobby niewidoczny")
	end

	-- Runda 1: wrogowie i wybór ulepszenia
	idle[a], idle[b] = true, true
	startRound({ a, b })
	waitFor("wrogowie u klienta", 5, function()
		return visibleEnemies(a) > 0 and visibleEnemies(b) > 0
	end)
	check(service(a, "Workspace").CurrentCamera.CameraType.Name == "Scriptable", "kamera z góry nie działa")
	waitFor("oferta ulepszeń", 60, function()
		return offers[a] and offers[b]
	end)
	run(0.5)
	check(state("Paused") == true, "gra nie czeka na wybór")
	check(gui(a, "UpgradeCards").Enabled, "okno ulepszeń się nie otworzyło")
	World.on(b, function()
		local choose = service(b, "ReplicatedStorage").Remotes.Choose
		local serial = offers[b].serial
		for _, bad in { 0 / 0, 1.5, 0, 99, math.huge, "1", {}, true } :: { any } do
			choose:FireServer(serial, bad)
			choose:FireServer(bad, 1)
		end
		choose:FireServer()
	end)
	run(0.3)
	check(levels(b) == 0, "serwer przyjął zły wybór")
	local before = offers[a]
	World.fire(gui(a, "UpgradeCards").Holder.Panel.Card2, "Activated")
	World.on(b, function()
		service(b, "ReplicatedStorage").Remotes.Choose:FireServer(offers[b].serial, 2)
	end)
	run(0.3)
	check(a.player:GetAttribute("Lv_" .. before.ids[2]) and levels(b) >= 1, "wybór ulepszenia nie zadziałał")
	check(not offers[a] or offers[a].serial > before.serial, "okno ulepszeń się nie zamknęło")
	idle[a], idle[b] = nil, nil
	run(1)
	checkMirror(a)
	check(a.player:GetAttribute("Kills") + b.player:GetAttribute("Kills") > 0, "brak zabitych")

	-- Śmierć i powrót
	kill(a)
	waitFor("śmierć gracza", 2, function()
		return a.player:GetAttribute("Alive") == false and a.player:GetAttribute("RespawnIn") > 0
	end)
	check(state("Phase") == "Playing", "śmierć jednego gracza skończyła rundę")
	waitFor("powrót gracza", 60, function()
		return a.player:GetAttribute("Alive") and a.player.Character.Humanoid.Health > 0
	end)
	check(gui(a, "Hud"), "HUD zniknął po odrodzeniu")

	-- Późne dołączenie, piąty gracz, wyjścia
	local c = join("Celina")
	waitFor("późny gracz gra", 5, function()
		return c.player:GetAttribute("Alive")
	end)
	run(0.5)
	check(gui(c, "Hud").Top.Visible and visibleEnemies(c) > 0, "późny gracz nie widzi rundy")
	local d = join("Darek")
	run(1)
	local e = join("Ela")
	run(1)
	check(e.gone and e.kicked, "piąty gracz nie został wyrzucony")
	check(#World.clients == 4, "zła liczba graczy")
	World.leave(d)
	run(1)
	local f = join("Filip")
	step()
	World.leave(f) -- wyjście w trakcie wczytywania postaci
	run(1)
	check(#service(World.server, "Players"):GetPlayers() == 3, "gracz został po wyjściu")
	check(#service(a, "Players"):GetPlayers() == 3, "klient nadal widzi gracza, który wyszedł")
	World.leave(c)
	run(1)
	loseRound()
	backToLobby()
	local first = measure()

	-- Runda 2: boss
	local bossTimes = config.BossTimes
	config.BossTimes = { 5 }
	startRound({ a, b })
	waitFor("pasek bossa", 60, function()
		return gui(a, "Hud").Top.BossBar.Visible
	end)
	run(5)
	check(state("Phase") == "Playing", "runda 2 skończyła się za wcześnie")
	config.BossTimes = bossTimes
	loseRound()
	backToLobby()

	-- Runda 3: wygrana
	local seconds = config.RoundSeconds
	config.RoundSeconds = 15
	startRound({ a, b })
	waitFor("wygrana", 120, function()
		return state("Phase") == "Won"
	end)
	run(1)
	check(gui(a, "Hud").Result.Visible, "brak ekranu wygranej")
	config.RoundSeconds = seconds
	backToLobby()
	for what, count in measure() do
		check(count <= first[what], `{what}: było {first[what]}, po dwóch rundach {count}`)
	end

	-- Pusty serwer wraca do lobby i przyjmuje następnych
	World.leave(a)
	World.leave(b)
	run(2)
	local g = join("Gosia")
	run(2)
	check(state("Phase") == "Lobby" and rootOf(g), "pusty serwer nie przyjął nowego gracza")
	print(`{name}: {math.floor(World.now())} s gry w {string.format("%.1f", os.clock() - began)} s`)
end

scenario("sygnały od razu", {})
scenario("sygnały odłożone", { deferred = true, assets = true })

if problems > 0 then
	error(`smoke: {problems} problemów`, 0)
end
print("OK: smoke")
