-- Uruchamia prawdziwe skrypty serwera i klientów na atrapie Robloxa (tests/roblox).
-- `lune run tests/smoke.luau` z głównego folderu projektu; dopisek (np. `boss`) wybiera scenariusze po nazwie.
-- Nie zastępuje próby w Studio: nie ma tu fizyki, wyglądu, dźwięku ani opóźnień sieci.
local process = require("@lune/process")
local World = require("./roblox/world")

local DT = 1 / 30
local Vector3 = World.Vector3
local label = ""
local seen: { [string]: boolean } = {}
local problems = 0
local allowed: { string } = {} -- spodziewane ostrzeżenia (fragmenty tekstu)

local function problem(message: string)
	local key = label .. message
	if not seen[key] then
		seen[key] = true
		problems += 1
		print(`BŁĄD ({label}, {string.format("%.1f", World.now())} s) {message}`)
	end
end

local function check(ok: any, message: string): boolean
	if not ok then
		problem(message)
	end
	return not not ok
end

-- Skróty ------------------------------------------------------------------------

type Client = any
local function service(peer: any, name: string): any
	return peer.game:GetService(name)
end
local function shared(peer: any, name: string): any
	return World.require(peer, service(peer, "ReplicatedStorage").Shared:FindFirstChild(name))
end
local function serverModule(name: string): any
	return World.require(World.server, service(World.server, "ServerScriptService").Server:FindFirstChild(name))
end
local function clientModule(client: Client, name: string): any
	return World.require(client, client.localPlayer.PlayerScripts.Client:FindFirstChild(name, true))
end
local function rootOf(client: Client): any
	local character = client.player.Character
	return character and character:FindFirstChild("HumanoidRootPart")
end
local function get(client: Client, name: string): any
	return client.player:GetAttribute(name)
end
local function profileOf(client: Client): any
	return serverModule("Profiles").get(client.player)
end

-- Wszystko, co przyszło do klienta: inbox[klient][zdarzenie] = lista argumentów.
local inbox: { [Client]: { [string]: { any } } } = {}
local idle: { [Client]: boolean } = {} -- bot stoi i niczego nie wybiera
local offers: { [Client]: { serial: number, ids: { string } } } = {}
local sims: { any } = {}
local mortal = false
local played = 0 -- sekundy gry na poprzednich serwerach
local verbose = process.args[2] == "v" -- wypisuje przyrosty instancji

local function last(client: Client, name: string): any
	local list = inbox[client][name]
	return list[#list]
end
local function noticed(client: Client, text: string): boolean
	for _, item in inbox[client].Notice do
		if string.find(item[2], text, 1, true) then
			return true
		end
	end
	return false
end

local function simOf(client: Client): any
	for i = #sims, 1, -1 do
		if sims[i].players[client.player.UserId] then
			return sims[i]
		end
	end
	return nil
end

-- Boty: chodzą po kryształy, patrzą na najbliższego wroga i biorą pierwsze ulepszenie.
local function bot(client: Client)
	if idle[client] then
		return
	end
	local offer = offers[client]
	if offer then
		offers[client] = nil
		World.on(client, function()
			service(client, "ReplicatedStorage").Remotes.Choose:FireServer(offer.serial, 1)
		end)
	end
	local root = rootOf(client)
	if not root or get(client, "Phase") ~= "Playing" or get(client, "Paused") then
		return
	end
	local flat = Vector3.new(1, 0, 1)
	local position = root.Position
	local best, distance = nil, 90
	for _, gem in service(World.server, "Workspace").Gems:GetChildren() do
		local gap = (gem.Position - position) * flat
		if gap.Magnitude < distance then
			best, distance = gap, gap.Magnitude
		end
	end
	-- Miecz trafia tylko przed graczem, więc bot patrzy na najbliższego wroga.
	local look, nearest = root.CFrame.LookVector * flat, math.huge
	local sim = simOf(client)
	local origin = sim and sim.arena.origin
	for _, enemy in if sim then sim.enemies else {} do
		local gap = Vector3.new(origin.X + enemy.x, position.Y, origin.Z + enemy.z) - position
		if gap.Magnitude < nearest and gap.Magnitude > 0.1 then
			look, nearest = gap, gap.Magnitude
		end
	end
	local move = if best and distance > 1 then best.Unit * math.min(distance, 18 * DT) else Vector3.zero
	World.on(World.server, function()
		client.player.Character:PivotTo(World.CFrame.lookAlong(position + move, look))
	end)
end

local function drain(list: { string }, kind: string)
	for _, message in list do
		local expected = false
		for _, text in allowed do
			expected = expected or string.find(message, text, 1, true) ~= nil
		end
		if not expected then
			problem(kind .. string.gsub(message, "^%[[%d%.]+ s, ", "["))
		end
	end
	table.clear(list)
end

-- Gracze nie giną od ciosów, żeby test nie zależał od umiejętności bota (chyba że mortal).
local function protect()
	for _, client in if mortal then {} else World.clients do
		local sim = simOf(client)
		local player = sim and sim.players[client.player.UserId]
		if player and player.alive then
			player.hp = player.stats.maxHp
			player.shield = math.max(player.shield, 1)
			player.stats.defense = 1 -- z każdego ciosu zostaje 1 punkt obrażeń
		end
	end
end

local function step()
	protect()
	World.step(DT)
	for _, client in table.clone(World.clients) do
		bot(client)
	end
	drain(World.errors, "")
	-- Rounds i inne moduły łapią błędy i zamieniają je na warn, więc ostrzeżenie też jest błędem.
	drain(World.warnings, "warn: ")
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

local function join(name: string, viewport: any?, touch: boolean?): Client
	local client = World.join(name, viewport, touch)
	inbox[client] = {}
	World.on(client, function()
		local remotes = service(client, "ReplicatedStorage").Remotes
		for _, event in { "Notice", "Loot", "Results", "BossIntro", "Offer", "Profile", "Fx" } do
			local list = {}
			inbox[client][event] = list
			remotes[event].OnClientEvent:Connect(function(...)
				table.insert(list, if event == "Notice" or event == "Offer" then { ... } else (...))
				if #list > 400 then
					table.remove(list, 1)
				end
				if event == "Offer" then
					local serial, ids = ...
					offers[client] = if #ids > 0 then { serial = serial, ids = ids } else nil
				end
			end)
		end
	end)
	return client
end

-- Prośba przez prawdziwe Data.action klienta; czeka na odpowiedź.
local function action(client: Client, name: string, argument: any?): (boolean?, string?)
	local answer: { any }? = nil
	World.on(client, function()
		answer = { clientModule(client, "Data").action(name, argument) }
	end)
	waitFor(`odpowiedź na {name}`, 5, function()
		return answer
	end)
	local result = answer or {}
	return result[1], result[2]
end
local function expect(client: Client, ok: boolean, name: string, argument: any?, reason: string?)
	local got, why = action(client, name, argument)
	check(got == ok, `{name}({tostring(argument)}) dało {tostring(got)}: {tostring(why)}`)
	if not ok then
		check(type(why) == "string" and #why > 0, `{name}: odmowa bez powodu`)
	end
	if reason then
		check(why ~= nil and string.find(why, reason, 1, true), `{name}: powód "{tostring(why)}", oczekiwano "{reason}"`)
	end
end

-- Widoczny element GUI o tej nazwie (razem ze wszystkimi rodzicami) albo nil.
local function shown(client: Client, screen: string, name: string): any
	local gui = client.localPlayer.PlayerGui:FindFirstChild(screen)
	for _, item in if gui and gui.Enabled then gui:GetDescendants() else {} do
		if item.Name == name and item:IsA("GuiObject") then
			local at = item
			while at ~= gui and (not at:IsA("GuiObject") or at.Visible) do
				at = at.Parent
			end
			if at == gui then
				return item
			end
		end
	end
	return nil
end
local function click(client: Client, screen: string, name: string)
	local item = shown(client, screen, name)
	local button = item and (if item:IsA("GuiButton") then item else item:FindFirstChildWhichIsA("GuiButton", true))
	if check(button and button.Active, `{client.name}: nie da się kliknąć {screen}.{name}`) then
		World.on(client, function()
			World.fire(button, "Activated")
		end)
	end
end

-- Lobby: idzie w linii prostej (atrapa nie ma fizyki) aż na środek części.
local function walkTo(client: Client, part: any)
	idle[client] = true
	local goal = part.Position + Vector3.new(0, 3, 0)
	waitFor(`dojście do {part.Name}`, 20, function()
		local root = rootOf(client)
		local gap = goal - root.Position
		if gap.Magnitude < 0.5 or get(client, "Phase") ~= "Lobby" then
			return true
		end
		World.on(World.server, function()
			client.player.Character:PivotTo(root.CFrame + gap.Unit * math.min(gap.Magnitude, 26 * DT))
		end)
		return false
	end)
	idle[client] = nil
end
local function lobbyPart(attribute: string, value: string): any
	for _, item in service(World.server, "Workspace").Lobby:GetDescendants() do
		if item:IsA("BasePart") and item.Name ~= "PortalGate" and item:GetAttribute(attribute) == value then
			return item
		end
	end
	return error(`w lobby nie ma części {attribute}={value}`, 0)
end

-- Ilu wrogów stoi na arenie u klienta (nieużywane modele czekają wysoko).
local function visibleEnemies(client: Client): number
	local n = 0
	for _, model in service(client, "Workspace").EnemyVisuals:GetChildren() do
		local part = if model:IsA("Model") then model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true) else nil
		if part and part.Position.Y < 200 then
			n += 1
		end
	end
	return n
end

local function playing(client: Client): string
	local best, loudest = "", 0.001
	for _, sound in service(client, "SoundService").Music:GetChildren() do
		if sound:IsA("Sound") and sound.IsPlaying and sound.Volume > loudest then
			best, loudest = string.gsub(sound.Name, "%d$", ""), sound.Volume
		end
	end
	return best
end

-- Sprawdzenia powtarzane w wielu scenariuszach -------------------------------------

local NUMBERS = {
	"Wave", "WaveKills", "WaveNeed", "BossHp", "Hp", "MaxHp", "Level", "Xp", "XpNeed", "Kills", "RespawnIn", "Speed", "RunMoney",
}
local function checkAttributes(client: Client)
	for _, name in NUMBERS do
		check(type(get(client, name)) == "number", `{client.name}: {name} nie jest liczbą`)
	end
	for _, name in { "Phase", "Arena", "Boss", "Sword", "Armor" } do
		check(type(get(client, name)) == "string", `{client.name}: {name} nie jest tekstem`)
	end
	check(type(get(client, "Paused")) == "boolean", "Paused nie jest boolean")
	for name, value in client.player:GetAttributes() do
		check(client.localPlayer:GetAttribute(name) == value, `{client.name}: atrybut {name} nie dotarł do klienta`)
	end
end

local function checkLobby(client: Client)
	run(0.2)
	local name = client.name
	checkAttributes(client)
	check(get(client, "Phase") == "Lobby" and get(client, "Arena") == "", `{name}: nie jest w lobby`)
	check(rootOf(client) and math.abs(rootOf(client).Position.Z - 600) < 120, `{name}: nie stoi w lobby`)
	check(client.player.Character.Humanoid.Health > 0, `{name}: w lobby nie żyje`)
	check(service(client, "Workspace").CurrentCamera.CameraType.Name == "Custom", `{name}: kamera w lobby nie jest zwykła`)
	check(visibleEnemies(client) == 0, `{name}: wrogowie w lobby`)
	check(not service(client, "Workspace"):FindFirstChild("ArenaVisual"), `{name}: wygląd areny został w lobby`)
	check(client.localPlayer:GetAttribute("Cinematic") ~= true, `{name}: Cinematic w lobby`)
	check(client.localPlayer:GetAttribute("UiOpen") ~= true, `{name}: UiOpen w lobby bez okna`)
	check(shown(client, "LobbyHud", "Play") and not shown(client, "RunHud", "Exit"), `{name}: zły HUD w lobby`)
	check(playing(client) == "lobby", `{name}: w lobby gra "{playing(client)}"`)
	local fade = client.localPlayer.PlayerGui:FindFirstChild("ArenaFade")
	check(fade and not fade:FindFirstChildWhichIsA("Frame").Visible, `{name}: zaciemnienie nie zniknęło`)
	check(client.localPlayer.Character:FindFirstChild("GearView"), `{name}: brak miecza na postaci`)
	for attribute in client.player:GetAttributes() do
		check(string.sub(attribute, 1, 3) ~= "Lv_", `{name}: {attribute} zostało po rundzie`)
	end
end

local function waitLobby(client: Client)
	waitFor(`{client.name}: lobby`, 14, function()
		return get(client, "Phase") == "Lobby" and rootOf(client) and client.player.Character.Humanoid.Health > 0
	end)
	run(4)
	-- Okno wyników zostaje w lobby, dopóki gracz go nie zamknie.
	click(client, "Rewards", "Lobby")
	run(0.3)
	checkLobby(client)
	local playing = false
	for _, other in World.clients do
		playing = playing or get(other, "Phase") ~= "Lobby"
	end
	local left = #service(World.server, "Workspace").Gems:GetChildren()
	check(playing or left == 0, `po rundzie zostało kryształów: {left}`)
end

local function waitArena(client: Client, arena: string)
	waitFor(`{client.name}: start na {arena}`, 5, function()
		return get(client, "Phase") == "Playing" and get(client, "Arena") == arena
	end)
	run(1.5)
	local origin = shared(World.server, "Config").Arenas[arena].origin
	local offset = rootOf(client).Position - origin
	check(math.max(math.abs(offset.X), math.abs(offset.Z)) < 150, `{client.name}: nie stoi na arenie {arena}`)
	local visual = service(client, "Workspace"):FindFirstChild("ArenaVisual")
	check(visual and visual:GetAttribute("Arena") == arena and #visual:GetChildren() > 0, `{client.name}: brak wyglądu areny {arena}`)
	local camera = service(client, "Workspace").CurrentCamera
	check(camera.CameraType.Name == "Scriptable", `{client.name}: kamera rundy nie działa`)
	check((camera.CFrame.Position - rootOf(client).Position).Magnitude < 25, `{client.name}: kamera daleko od gracza`)
	checkAttributes(client)
end

local function killPlayer(client: Client)
	World.on(World.server, function()
		client.player.Character.Humanoid.Health = 0
	end)
end

-- Skrót: obecna fala staje się falą `wave`, a jej resztki padają od jednego ciosu.
local function finishWaveAs(client: Client, wave: number)
	local sim = simOf(client)
	waitFor("trwa fala", 8, function()
		return sim.fighting
	end)
	sim.wave = wave
	waitFor(`koniec fali {wave}`, 120, function()
		-- Od razu wszyscy obok gracza, żeby bot nie musiał ich szukać.
		local player = sim.players[client.player.UserId]
		for _, enemy in sim.enemies do
			enemy.hp = math.min(enemy.hp, 1)
			if math.abs(enemy.x - player.x) + math.abs(enemy.z - player.z) > 12 then
				enemy.x, enemy.z = player.x + 3, player.z
			end
		end
		return sim.wave == wave and not sim.fighting
	end)
	check(profileOf(client).best[sim.arena.id] >= wave, `rekord fali {wave} nie zapisany`)
end

-- Cała walka z bossem: wejście, ataki, śmierć.
local function bossFight(clients: { Client }, wave: number, seconds: number)
	local first = clients[1]
	local arena = get(first, "Arena")
	local kind = shared(World.server, "Config").bossFor(arena, wave)
	for _, client in clients do
		table.clear(inbox[client].BossIntro)
		table.clear(inbox[client].Fx)
	end
	finishWaveAs(first, wave - 1)
	waitFor(`boss {kind}`, 5, function()
		return get(first, "Boss") == kind
	end)
	run(1)
	for _, client in clients do
		local intro = last(client, "BossIntro")
		check(intro and intro.kind == kind and intro.seconds == 7, `{client.name}: brak BossIntro {kind}`)
		check(get(client, "Paused") == true, `{client.name}: gra nie stoi w czasie wejścia bossa`)
		check(client.localPlayer:GetAttribute("Cinematic") == true, `{client.name}: wejście {kind} nie przejęło kamery`)
		check(get(client, "WaveNeed") == 1 and get(client, "BossHp") == 1, `{client.name}: pasek bossa {kind}`)
	end
	waitFor(`koniec wejścia {kind}`, 9, function()
		return not simOf(first):isPaused()
	end)
	run(0.7)
	local sim = simOf(first)
	for _, client in clients do
		check(client.localPlayer:GetAttribute("Cinematic") ~= true, `{client.name}: {kind} nie oddał kamery`)
		check(visibleEnemies(client) > 0, `{client.name}: nie widać bossa {kind}`)
		check(playing(client) == "boss", `{client.name}: przy bossie gra "{playing(client)}"`)
	end
	local untilTime = World.now() + seconds
	while World.now() < untilTime do
		if sim.boss then
			sim.boss.hp = math.max(sim.boss.hp, sim.boss.maxHp * 0.3)
		end
		step()
	end
	local telegraphs = 0
	for _, fx in inbox[first].Fx do
		telegraphs += #(fx.telegraphs or {})
	end
	check(telegraphs > 0, `{kind} nie zapowiedział żadnego ataku`)
	local bosses = profileOf(first).bossKills
	waitFor(`śmierć {kind}`, 60, function()
		local boss, player = sim.boss, sim.players[first.player.UserId]
		if boss then
			boss.hp = 1
			boss.x, boss.z = player.x + 4, player.z
		end
		return sim.boss == nil
	end)
	run(0.5)
	check(profileOf(first).bossKills == bosses + 1, `{kind}: licznik bossów`)
	check(profileOf(first).best[arena] >= wave, `{kind}: rekord fali {wave}`)
	check(get(first, "Boss") == "", `{kind}: atrybut Boss został`)
end

local function measure(): { [string]: number }
	local result = {}
	for _, peer in { World.server, table.unpack(World.clients) } do
		local count = World.count(peer)
		result[peer.name .. " instancje"] = count.instances
		result[peer.name .. " połączenia"] = count.connections
		result[peer.name .. " timery"] = count.timers
	end
	return result
end
local function compare(before: { [string]: number }, slack: number)
	for what, count in measure() do
		if verbose and before[what] and count ~= before[what] then
			print(`  {label}: {what} {before[what]} -> {count}`)
		end
		-- Pule modeli i efektów mogą trochę urosnąć, ale nie z każdą rundą o tyle samo.
		local room = if string.find(what, "instancje") then slack elseif string.find(what, "timery") then 6 else 0
		check(not before[what] or count <= before[what] + room, `{what}: było {before[what]}, jest {count}`)
	end
end

local function begin(name: string, options: World.Options)
	label = name
	for _, list in { offers, idle, inbox, sims, allowed } :: { any } do
		table.clear(list)
	end
	mortal = false
	played += World.now()
	World.start(options)
	local Sim = shared(World.server, "Sim")
	local new = Sim.new
	Sim.new = function(simOptions)
		local sim = new(simOptions)
		table.insert(sims, sim)
		return sim
	end
end

local PHONE = World.Vector2.new(390, 844)

-- Scenariusze ----------------------------------------------------------------------

local scenarios: { { name: string, run: () -> () } } = {}
local function scenario(name: string, options: World.Options, body: () -> ())
	table.insert(scenarios, {
		name = name,
		run = function()
			local began = os.clock()
			begin(name, options)
			played = 0
			body()
			print(`{name}: {math.floor(played + World.now())} s gry w {string.format("%.1f", os.clock() - began)} s`)
		end,
	})
end

local function offerAndChoice(a: Client)
	idle[a] = true
	waitFor("oferta ulepszeń", 60, function()
		return offers[a]
	end)
	run(0.3)
	local offer = offers[a]
	check(get(a, "Paused") == true, "gra nie czeka na wybór")
	check(#offer.ids >= 2, "za mało ulepszeń do wyboru")
	World.on(a, function()
		local choose = service(a, "ReplicatedStorage").Remotes.Choose
		for _, bad in { 0 / 0, 1.5, 0, 99, math.huge, "1", {}, true } :: { any } do
			choose:FireServer(offer.serial, bad)
			choose:FireServer(bad, 1)
		end
		choose:FireServer()
	end)
	run(0.3)
	check(offers[a] == offer and get(a, "Paused") == true, "serwer przyjął zły wybór")
	run(1)
	local slot = shown(a, "Cards", "Slot2")
	if check(slot, "nie widać kart ulepszeń") then
		check(a.localPlayer:GetAttribute("UiOpen") == true, "karty nie uwalniają kursora")
		click(a, "Cards", "Slot2")
	end
	run(0.3)
	check(get(a, "Lv_" .. offer.ids[2]) == 1, `ulepszenie {offer.ids[2]} nie zadziałało`)
	check(not offers[a] or offers[a].serial > offer.serial, "oferta się nie zamknęła")
	idle[a] = nil
end

local function story()
	local a, b = join("Ala"), join("Bartek", PHONE, true)
	run(3)
	for _, client in { a, b } do
		checkLobby(client)
		check(last(client, "Profile") and last(client, "Profile").saved == true, `{client.name}: profil nie przyszedł`)
		check(get(client, "Sword") == "wood" and get(client, "Armor") == "cloth", `{client.name}: zły ekwipunek na start`)
	end
	local boards = 0
	for _, item in service(a, "Workspace").Lobby:GetDescendants() do
		boards += if item.Name == "Leaderboard" then 1 else 0
	end
	check(boards >= 2, `tablic wyników: {boards}`)

	-- Zamknięta arena i złe prośby
	walkTo(a, lobbyPart("Arena", "Frost"))
	run(0.5)
	check(get(a, "Phase") == "Lobby" and noticed(a, "to unlock"), "portal zamkniętej areny nie odmówił")
	expect(a, false, "play", "Frost", "Clear wave 100")
	for _, bad in { "Nope", 5, {}, true } :: { any } do
		expect(a, false, "play", bad)
	end
	expect(a, false, "exit", nil)
	expect(a, false, "hack", nil, "Unknown action")
	run(2)

	-- Portal i pierwsza fala
	walkTo(a, lobbyPart("Arena", "City"))
	waitArena(a, "City")
	check(get(b, "Phase") == "Lobby", "drugi gracz też wszedł na arenę")
	waitFor("wrogowie u klienta", 6, function()
		return visibleEnemies(a) > 0
	end)
	check(visibleEnemies(b) == 0, "wrogowie u gracza w lobby")
	check(playing(a) == "City", `na arenie gra "{playing(a)}"`)
	offerAndChoice(a)
	waitFor("druga fala", 120, function()
		return get(a, "Wave") >= 2
	end)
	run(0.5)
	check(get(a, "Kills") > 0 and get(a, "RunMoney") > 0, "brak zabitych albo pieniędzy")
	check(profileOf(a).money == get(a, "RunMoney"), "pieniądze rundy nie trafiły do profilu")
	run(0.5)
	check(math.abs(last(a, "Profile").money - profileOf(a).money) < 200, "klient nie dostał nowego stanu pieniędzy")
	checkAttributes(a)

	-- Drugi gracz dołącza w trakcie, boss na fali 25
	expect(b, true, "play", "City")
	waitArena(b, "City")
	check(noticed(a, "Bartek joined"), "brak wiadomości o dołączeniu")
	check(simOf(a) == simOf(b), "gracze mają osobne rundy na tej samej arenie")
	expect(b, false, "play", "City", "already")
	bossFight({ a, b }, 25, 14)

	-- Śmierć jednego, powrót obok kolegi, potem przegrana
	killPlayer(a)
	waitFor("śmierć", 2, function()
		return get(a, "Phase") == "Dead" and get(a, "RespawnIn") > 0
	end)
	check(get(b, "Phase") == "Playing", "śmierć jednego skończyła rundę")
	waitFor("powrót po śmierci", 40, function()
		return get(a, "Phase") == "Playing"
	end)
	run(1)
	check(a.player.Character.Humanoid.Health > 0, "po powrocie gracz nie żyje")
	check((rootOf(a).Position - rootOf(b).Position).Magnitude < 60, "powrót daleko od kolegi")
	check(a.localPlayer.Character:FindFirstChild("GearView"), "po powrocie nie ma miecza")
	local earned = get(a, "RunMoney")
	killPlayer(a)
	killPlayer(b)
	waitFor("wyniki", 3, function()
		return get(a, "Phase") == "Results" and get(b, "Phase") == "Results"
	end)
	run(0.5)
	local results = last(a, "Results")
	check(results and results.arena == "City" and results.wave == 25 and results.best == 25, "złe wyniki")
	check(results and results.isRecord == true and results.kills > 0 and results.money >= earned, "złe wyniki (rekord, zabici, pieniądze)")
	waitLobby(a)
	waitLobby(b)
	check(#service(World.server, "Workspace").Gems:GetChildren() == 0, "kryształy zostały po rundzie")
	local base = measure()

	-- Sklep
	World.on(World.server, function()
		serverModule("Economy").addMoney(a.player, 50000)
	end)
	local money = profileOf(a).money
	expect(a, true, "buy", "iron")
	check(profileOf(a).money == money - 300 and profileOf(a).swords.iron, "zakup nie zadziałał")
	expect(a, false, "buy", "iron", "already own")
	expect(a, false, "buy", "butcher2")
	expect(a, false, "buy", "hellfire", "bosses")
	expect(a, false, "buy", "demon", "more")
	expect(a, false, "equip", "steel", "own this")
	expect(a, true, "equip", "iron")
	expect(a, true, "perma", "power")
	expect(a, true, "setting", { "music", 0.5 })
	expect(a, false, "robux", "nope")
	run(0.7)
	check(get(a, "Sword") == "iron" and a.localPlayer:GetAttribute("Sword") == "iron", "Sword nie zmienił się po założeniu")
	check(last(a, "Profile").sword == "iron" and last(a, "Profile").perma.power == 1, "klient nie dostał zakupów")
	check(service(a, "SoundService").Music.Volume <= 0.51, "ustawienie głośności nie działa")

	-- Pola w lobby: okno sklepu, zakup kliknięciem i darmowa skrzynia
	walkTo(a, lobbyPart("Panel", "Swords"))
	run(0.5)
	check(shown(a, "Windows", "Swords"), "pole Swords nie otworzyło okna")
	check(a.localPlayer:GetAttribute("UiOpen") == true, "okno nie ustawiło UiOpen")
	click(a, "Windows", "Item_steel")
	run(0.2)
	click(a, "Windows", "Main")
	run(0.6)
	check(profileOf(a).swords.steel, "zakup w oknie nie zadziałał")
	local before = profileOf(a).money
	walkTo(a, lobbyPart("Panel", "Daily"))
	run(1)
	check(not shown(a, "Windows", "Swords") and a.localPlayer:GetAttribute("UiOpen") ~= true, "zejście z pola nie zamknęło okna")
	check(profileOf(a).money > before and profileOf(a).boosts.money2 > 0, "darmowa skrzynia nic nie dała")
	expect(a, false, "daily", nil, "Next free chest")

	-- Robuxy: okno zakupu i paragon liczony tylko raz
	local product
	for key, item in shared(World.server, "Products").List do
		if item.type == "product" and item.rewards[1] and item.rewards[1].money then
			product = { key = key, item = item }
		end
	end
	if check(product, "nie ma produktu z pieniędzmi") then
		if product.item.id == 0 then
			expect(a, false, "robux", product.key, "Coming soon")
			product.item.id = 777
			shared(World.server, "Products").ById[777] = product.item
		end
		expect(a, true, "robux", product.key)
		check(#World.prompts() == 1 and World.prompts()[1].player == a.player, "okno zakupu się nie otworzyło")
		local had = profileOf(a).money
		for i = 1, 2 do
			local answer = World.receipt(a, product.item.id, "zakup-1")
			waitFor("paragon", 10, function()
				return answer.decision
			end)
			check(tostring(answer.decision) == "Enum.ProductPurchaseDecision.PurchaseGranted", `paragon {i}: {tostring(answer.decision)}`)
		end
		check(profileOf(a).money - had >= product.item.rewards[1].money, "zakup nie dodał pieniędzy")
		check(profileOf(a).money - had < product.item.rewards[1].money * 2, "zakup policzony dwa razy")
	end

	-- Exit przyciskiem i potwierdzeniem; „Play again” z wyników; druga prośba pomija wyniki
	expect(a, true, "play", "City")
	waitArena(a, "City")
	run(4)
	for attempt = 1, 2 do
		waitFor("koniec wyboru ulepszenia", 5, function()
			return not shown(a, "Cards", "Slot1")
		end)
		check(shown(a, "RunHud", "Hp"), "brak paska życia w rundzie")
		click(a, "RunHud", "Exit")
		run(0.4)
		click(a, "ExitDialog", "Leave")
		waitFor("wyniki po Exit", 3, function()
			return get(a, "Phase") == "Results"
		end)
		run(1)
		if attempt == 1 then
			click(a, "Rewards", "Play")
			waitArena(a, "City")
			run(2)
		end
	end
	expect(a, true, "exit", nil)
	waitLobby(a)

	-- Wyjście z gry w trakcie rundy i powrót z zapisem
	expect(b, true, "play", "City")
	waitArena(b, "City")
	run(6)
	local saved = table.clone(profileOf(b))
	World.leave(b)
	run(2)
	check(#service(World.server, "Players"):GetPlayers() == 1, "gracz został po wyjściu")
	check(#service(a, "Players"):GetPlayers() == 1, "klient nadal widzi gracza, który wyszedł")
	check(#service(World.server, "Workspace").Gems:GetChildren() == 0, "kryształy zostały po wyjściu jedynego gracza")
	b = join("Bartek", PHONE, true)
	run(4)
	checkLobby(b)
	check(profileOf(b) and profileOf(b).best.City == 25 and profileOf(b).money >= saved.money, "powrót bez zapisu")
	idle[a], idle[b] = nil, nil
	run(4)
	compare(base, 100)

	-- Prawdziwa śmierć od ciosów, bez taryfy ulgowej
	expect(a, true, "play", "City")
	waitArena(a, "City")
	finishWaveAs(a, 40)
	table.clear(inbox[a].Fx)
	mortal = true
	simOf(a).players[a.player.UserId].stats.defense = 0
	local gems = 0
	waitFor("śmierć od zombie", 90, function()
		-- Nikt nie zbiera kryształów, żeby po rundzie było co sprzątać.
		local sim = simOf(a)
		if sim then
			sim.players[a.player.UserId].stats.pickup = 0
			gems = math.max(gems, #service(World.server, "Workspace").Gems:GetChildren())
		end
		for _, enemy in if sim then sim.enemies else {} do
			enemy.hp = math.min(enemy.hp, 1)
		end
		return get(a, "Phase") == "Results"
	end)
	mortal = false
	local hurt = 0
	for _, fx in inbox[a].Fx do
		hurt += #(fx.hurt or {})
	end
	check(gems > 0, "w rundzie nie było kryształów")
	check(hurt > 0, "zombie nie zadały obrażeń")
	waitLobby(a)

	-- Nowy serwer
	local expected = table.clone(profileOf(a))
	World.close(DT)
	begin(label, { deferred = false, assets = true, keepSaves = true })
	a = join("Ala")
	run(4)
	checkLobby(a)
	local loaded = profileOf(a)
	check(loaded and loaded.sword == "iron" and loaded.money == expected.money and loaded.perma.power == 1, "nowy serwer nie wczytał zapisu")
	check(get(a, "Sword") == "iron", "nowy serwer: zły miecz na postaci")
	check(loaded.settings.music == 0.5 and loaded.dailyAt == expected.dailyAt, "nowy serwer: zgubione ustawienia")
	World.close(DT)
end

scenario("historia", { assets = true }, story)

-- Wszyscy bossowie, odblokowanie kolejnych aren i stała liczba instancji.
scenario("bossowie", { deferred = true, assets = true }, function()
	local a = join("Ala")
	run(3)
	local base
	for index, arena in { "City", "Frost", "Inferno" } do
		walkTo(a, lobbyPart("Arena", arena))
		waitArena(a, arena)
		run(3)
		for wave = 25, 100, 25 do
			bossFight({ a }, wave, 9)
			run(3)
		end
		local nextArena = shared(World.server, "Config").Arenas[arena].next
		if nextArena then
			check(profileOf(a).unlocked[nextArena] and noticed(a, "New arena unlocked"), `{nextArena} się nie odblokowała`)
		end
		killPlayer(a)
		waitFor("wyniki", 3, function()
			return get(a, "Phase") == "Results"
		end)
		run(0.3)
		check(last(a, "Results").unlocked == nextArena and last(a, "Results").wave >= 100, `{arena}: wyniki bez odblokowanej areny`)
		waitLobby(a)
		if index == 1 then
			base = measure()
		end
	end
	compare(base, 100)
end)

-- Wszystkie okna na komputerze, padzie i telefonie; każdy przycisk da się kliknąć bez błędu.
scenario("okna", { deferred = true, assets = true }, function()
	local pc, phone = join("Ala"), join("Bartek", PHONE, true)
	run(3)
	local panels = { "Swords", "Armors", "Inventory", "Upgrades", "Arenas", "Settings", "RobuxShop" }
	local Enum = World.Enum
	for _, client in { pc, phone } do
		World.on(World.server, function()
			serverModule("Economy").addMoney(client.player, 1e6)
		end)
	end
	local before
	for round = 1, 3 do
		if round == 2 then
			World.prefer(pc, Enum.PreferredInput.Gamepad)
			World.resize(phone, World.Vector2.new(844, 390))
		end
		for _, name in panels do
			for _, client in { pc, phone } do
				World.on(client, function()
					clientModule(client, "App").open(name)
				end)
			end
			run(0.4)
			for _, client in { pc, phone } do
				local window = shown(client, "Windows", name)
				if not check(window, `{client.name}: okno {name} się nie otworzyło`) then
					continue
				end
				if round < 3 then
					for _, item in window:GetDescendants() do
						-- Close i PLAY zamykają okno, więc sprawdzają je inne miejsca.
						if item:IsA("GuiButton") and item.Name ~= "Close" and item.Name ~= "Play" and item.Parent then
							World.fire(item, "Activated")
						end
					end
				end
				World.resize(client, client.localPlayer.Parent.Parent:GetService("Workspace").CurrentCamera.ViewportSize)
			end
			run(0.6)
			World.key(pc, Enum.KeyCode.ButtonB, Enum.UserInputType.Gamepad1)
			if shown(phone, "Windows", "Close") then
				click(phone, "Windows", "Close")
			end
			run(0.6)
			for _, client in { pc, phone } do
				check(client.localPlayer:GetAttribute("UiOpen") ~= true, `{client.name}: okno {name} się nie zamknęło`)
			end
		end
		run(8)
		if round == 2 then
			before = measure()
		end
	end
	compare(before, 60)

	-- Wejście na arenę z okna i karty klawiszem
	World.on(pc, function()
		clientModule(pc, "App").open("Arenas")
	end)
	run(0.5)
	click(pc, "Windows", "Play")
	waitArena(pc, "City")
	idle[pc] = true
	waitFor("oferta", 60, function()
		simOf(pc).players[pc.player.UserId].stats.pickup = 60
		for _, enemy in simOf(pc).enemies do
			local player = simOf(pc).players[pc.player.UserId]
			enemy.x, enemy.z, enemy.hp = player.x - math.sin(player.yaw) * 4, player.z - math.cos(player.yaw) * 4, 1
		end
		return offers[pc]
	end)
	local ids = offers[pc].ids
	run(1.5)
	World.key(pc, Enum.KeyCode.One, Enum.UserInputType.Keyboard)
	run(0.5)
	check(get(pc, "Lv_" .. ids[1]) == 1, "klawisz 1 nie wybrał karty")
	World.close(DT)
end)

-- Bez plików z mapą i ekwipunkiem, w Studio bez zapisu; pełny serwer, wyjścia w złej chwili.
scenario("bez plików", { studio = true }, function()
	allowed = { "DataStores are unavailable" }
	local a, b = join("Ala"), join("Bartek")
	run(3)
	checkLobby(a)
	check(noticed(a, "Saving is off"), "brak wiadomości o wyłączonym zapisie")
	check(profileOf(a) and profileOf(a).saved == false, "profil bez zapisu udaje zapisany")
	walkTo(a, lobbyPart("Arena", "City"))
	waitArena(a, "City")
	local c, d = join("Celina"), join("Darek")
	run(2)
	local e = join("Ela")
	run(1)
	check(e.gone and e.kicked, "piąty gracz nie został wyrzucony")
	check(#World.clients == 4, "zła liczba graczy")
	World.leave(d)
	run(1)
	local f = join("Filip")
	step()
	World.leave(f) -- w trakcie wczytywania postaci
	run(1)
	expect(b, true, "play", "City")
	World.leave(b) -- w trakcie wejścia na arenę
	run(1)
	check(#service(World.server, "Players"):GetPlayers() == 2, "zła liczba graczy po wyjściach")
	expect(c, true, "play", "City")
	waitArena(c, "City")
	bossFight({ a, c }, 25, 6)
	World.leave(a) -- zostaje drugi
	run(3)
	check(get(c, "Phase") == "Playing", "wyjście kolegi skończyło rundę")
	-- „Zagraj jeszcze raz” prosto z wyników
	killPlayer(c)
	waitFor("wyniki", 3, function()
		return get(c, "Phase") == "Results"
	end)
	expect(c, true, "play", "City")
	waitArena(c, "City")
	check(get(c, "Level") == 1 and get(c, "Wave") <= 1, "nowa runda nie zaczyna się od zera")
	World.leave(c)
	run(2)
	local g = join("Gosia")
	run(4)
	checkLobby(g)
	World.close(DT)
end)

-- Awaria zapisu: gracz nie może zacząć od zera ani stracić postępu.
scenario("awaria zapisu", { assets = true }, function()
	local a = join("Ala")
	run(3)
	World.on(World.server, function()
		serverModule("Economy").addMoney(a.player, 5000)
	end)
	expect(a, true, "buy", "steel")
	World.leave(a)
	run(3)
	allowed = { "502", "load of" }
	World.breakSaves(true)
	local again = join("Ala")
	run(45)
	check(again.gone and again.kicked and string.find(again.kicked, "safe"), "przy awarii gracz wszedł z pustym profilem")
	World.breakSaves(false)
	again = join("Ala")
	run(4)
	check(profileOf(again) and profileOf(again).swords.steel, "awaria skasowała postęp")

	-- Dźwięk, którego nie da się wczytać, ma zapasowy.
	World.close(DT)
	begin(label, { assets = true, keepSaves = true })
	allowed = { "się nie wczytał, gra zapasowy" }
	local sounds = shared(World.server, "Sounds")
	World.brokenAssets[`rbxassetid://{sounds.Music.lobby.id}`] = true
	again = join("Ala")
	run(6)
	check(playing(again) == "lobby", "zapasowa muzyka nie gra")
	World.close(DT)
end)

local wanted = process.args[1]
for _, item in scenarios do
	if not wanted or string.find(item.name, wanted, 1, true) then
		item.run()
	end
end
if problems > 0 then
	error(`smoke: {problems} problemów`, 0)
end
print("OK: smoke")
