-- Serwer i klienci w jednym procesie. Każdy ma własne drzewo `game`; zmiany na
-- serwerze trafiają do kolejki klienta i docierają w jego następnej klatce.
-- Uruchamiaj z głównego folderu projektu (ścieżki są względem niego).
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local I = require("./instance")
local clock = require("./clock")
local types = require("./services")

local rec = I.rec
local Vector3, CFrame = roblox.Vector3, roblox.CFrame

local REPLICATED = { "Workspace", "Players", "Lighting", "ReplicatedFirst", "ReplicatedStorage", "StarterGui", "StarterPlayer", "SoundService" }
local PRIVATE = { PlayerGui = true, PlayerScripts = true, Backpack = true }
local UNRELIABLE_LIMIT = 1000
local PLACE_ID = 4815162342

local M: any = {
	Vector2 = roblox.Vector2,
	Enum = roblox.Enum,
	Vector3 = Vector3,
	CFrame = CFrame,
	errors = clock.errors,
	warnings = clock.warnings,
	clients = {} :: { any },
	server = nil :: any,
	saves = types.saves, -- [klasa/nazwa][klucz], zostają między serwerami
	saveCalls = types.saveCalls,
	brokenAssets = types.brokenAssets,
	soundSeconds = types.soundSeconds,
}
-- W types obok typów są ustawienia atrapy; kod gry dostaje tylko to.
local GLOBALS = { "TweenInfo", "RaycastParams", "OverlapParams", "Random", "UserSettings" }
local nextUserId, nextJob = 0, 0
local userIds: { [string]: number } = {}

-- Skrypty ---------------------------------------------------------------------

local function describeType(value: any): string?
	local mt = if type(value) == "table" then getmetatable(value) else nil
	return if type(mt) == "table" then rawget(mt, "__type") else nil
end

local loadModule
local function environment(peer: any, script: any): any
	local env: any = {
		game = peer.game,
		workspace = peer.game:GetService("Workspace"),
		script = script,
		_G = peer.shared,
		shared = peer.shared,
		Instance = { new = I.create },
		task = table.freeze(table.clone(clock.task)),
		typeof = function(value)
			return describeType(value) or typeof(value)
		end,
		type = function(value)
			return if describeType(value) then "userdata" else type(value)
		end,
		time = function()
			return clock.now
		end,
		tick = function()
			return clock.epoch + clock.now
		end,
		os = {
			clock = function()
				return clock.now + 1000
			end,
			time = function()
				return math.floor(clock.epoch + clock.now)
			end,
			date = os.date,
		},
		print = function() end,
		warn = function(...)
			local words = {}
			for _, word in { ... } do
				table.insert(words, tostring(word))
			end
			table.insert(clock.warnings, `[{peer.name}] {table.concat(words, " ")}`)
		end,
		require = function(target)
			return loadModule(peer, script, target)
		end,
	}
	for _, name in {
		"math", "string", "table", "coroutine", "bit32", "buffer", "utf8", "debug", "assert", "error", "getmetatable",
		"setmetatable", "ipairs", "pairs", "next", "pcall", "xpcall", "rawequal", "rawget", "rawset", "rawlen", "select", "tonumber",
		"tostring", "unpack", "newproxy",
	} do
		env[name] = (getfenv(0) :: any)[name]
	end
	for _, name in {
		"Axes", "BrickColor", "CFrame", "Color3", "ColorSequence", "ColorSequenceKeypoint", "Content", "Enum", "Faces", "Font", "NumberRange",
		"NumberSequence", "NumberSequenceKeypoint", "PhysicalProperties", "Ray", "Rect", "Region3", "UDim", "UDim2", "Vector2", "Vector3",
	} do
		env[name] = (roblox :: any)[name]
	end
	for _, name in GLOBALS do
		env[name] = types[name]
	end
	-- W Robloxie `vector` i Vector3 to ten sam typ; w Lune nie, więc dajemy Vector3 (patrz load).
	env.vector = table.freeze(setmetatable({ create = Vector3.new, zero = Vector3.zero, one = Vector3.one }, {
		__index = function(_, name)
			error(`[ATRAPA] vector.{name} nie jest wspierane`, 2)
		end,
	}))
	return setmetatable(env, {
		__index = function(_, name)
			error(`nieznana zmienna globalna {name}`, 2)
		end,
	})
end

local function load(peer: any, script: any): () -> any
	local code = rec(script).code or error(`{I.fullName(script)} nie ma kodu`)
	if not code.compiled then
		-- Vector3 z Lune zna tylko duże litery pól, a Roblox obie.
		local text = string.gsub(string.gsub(code.text, "(origin)%.([xyz])%f[^%w_]", function(a, b)
			return `{a}.{string.upper(b)}`
		end), "(LobbyCenter)%.([xyz])%f[^%w_]", function(a, b)
			return `{a}.{string.upper(b)}`
		end)
		code.compiled = luau.compile(text, { debugLevel = 2 })
	end
	return luau.load(code.compiled, { debugName = "=" .. code.path, environment = environment(peer, script), injectGlobals = false }) :: any
end

function loadModule(peer: any, from: any, target: any): any
	if type(target) == "string" then
		local first, rest = string.match(target, "^(%.%.?)/(.+)$")
		local at = if first == "." then from.Parent elseif first == ".." then from.Parent.Parent elseif string.sub(target, 1, 6) == "@self/" then from else nil
		for name in string.gmatch(rest or string.sub(target, 7), "[^/]+") do
			at = at and (if name == ".." then at.Parent else at:FindFirstChild(name))
		end
		target = at or error(`require("{target}"): nie ma takiego modułu`, 3)
	end
	if not I.is(target) or rec(target).class ~= "ModuleScript" then
		error("require: oczekiwano ModuleScript", 3)
	end
	local known = peer.modules[target]
	if known == "loading" then
		error(`require: moduły wymagają się w kółko ({I.fullName(target)})`, 3)
	elseif not known then
		peer.modules[target] = "loading"
		local results = table.pack(load(peer, target)())
		if results.n ~= 1 then
			error(`{I.fullName(target)}: moduł musi zwrócić dokładnie jedną wartość`, 3)
		end
		known = { value = results[1] }
		peer.modules[target] = known
	end
	return known.value
end

local function runScripts(peer: any, root: any, class: string)
	for _, inst in I.descendants(root) do
		if rec(inst).class == class and inst.Enabled then
			clock.spawn(peer, function()
				load(peer, inst)()
			end)
		end
	end
end

-- Replikacja --------------------------------------------------------------------

local function push(peer: any, run: () -> ())
	table.insert(peer.inbox, run)
end

local function toClient(client: any, value: any): any
	return if I.is(value) then rec(value).twins[client] else value
end

local function send(inst: any, run: (client: any, twin: any) -> ())
	for client, twin in rec(inst).twins do
		push(client, function()
			if not rec(twin).destroyed then
				run(client, twin)
			end
		end)
	end
end

-- Kopia dla klienta powstaje od razu, a do drzewa trafia dopiero z kolejki.
local function makeTwin(client: any, inst: any): any?
	local r = rec(inst)
	if PRIVATE[r.class] and r.parent ~= client.player then
		return nil
	end
	local twin = I.new(r.class, r.source)
	local t = rec(twin)
	t.name, t.attrs, t.code, t.origin = r.name, table.clone(r.attrs), r.code, inst
	r.twins[client] = twin
	for name, value in r.props do
		if I.is(value) then
			push(client, function()
				I.raw(twin, name, toClient(client, value))
			end)
		else
			t.props[name] = value
		end
	end
	for _, child in r.children do
		local childTwin = makeTwin(client, child)
		if childTwin then
			I.setParent(childTwin, twin)
		end
	end
	return twin
end

local function markReplicated(inst: any, value: boolean?)
	rec(inst).replicated = value
	for _, child in rec(inst).children do
		markReplicated(child, value)
	end
end

I.hooks.changed = function(inst, kind, name, value)
	if rec(inst).replicated then
		send(inst, function(client, twin)
			if kind == "prop" then
				I.raw(twin, name, toClient(client, value))
			elseif kind == "attr" then
				I.setAttribute(twin, name, value)
			else
				twin.Name = value
			end
		end)
	end
end
I.hooks.added = function(inst, parent)
	local r = rec(inst)
	if rec(parent).replicated then
		local fresh = not r.replicated
		markReplicated(inst, true)
		for client, parentTwin in rec(parent).twins do
			local twin = if fresh then makeTwin(client, inst) else r.twins[client]
			if twin then
				push(client, function()
					if not rec(twin).destroyed and not rec(parentTwin).destroyed then
						I.setParent(twin, parentTwin)
					end
				end)
			end
		end
	elseif r.info.isA.LayerCollector and rec(parent).class == "PlayerGui" then
		I.fire(inst, "prop:AbsoluteSize")
	end
	if r.class == "Player" then
		I.fire(parent, "PlayerAdded", inst)
	end
end
I.hooks.removing = function(inst, parent)
	local r = rec(inst)
	if r.class == "Player" then
		I.fire(parent, "PlayerRemoving", inst)
	end
	if r.replicated then
		-- Przeniesienie w obrębie drzewa też niszczy i tworzy kopię od nowa (uproszczenie).
		send(inst, function(_, twin)
			I.destroy(twin)
		end)
		markReplicated(inst, nil)
		for _, each in I.descendants(inst, { inst }) do
			rec(each).twins = {}
		end
	end
end

-- Zdarzenia sieciowe ----------------------------------------------------------------

local function pack(value: any, convert: (any) -> any, where: string): any
	if I.is(value) then
		return convert(value)
	elseif type(value) == "function" or type(value) == "thread" or describeType(value) then
		return error(`{where}: nie można wysłać {describeType(value) or type(value)}`, 0)
	elseif type(value) ~= "table" then
		return if type(value) == "buffer" then buffer.fromstring(buffer.tostring(value)) else value
	end
	local count, copy = 0, {}
	for key, item in value do
		count += 1
		if type(key) ~= "string" and type(key) ~= "number" then
			error(`{where}: klucz tabeli typu {typeof(key)}`, 0)
		end
		copy[key] = pack(item, convert, where)
	end
	if #value > 0 and #value ~= count then
		error(`{where}: tabela z dziurami albo mieszanymi kluczami zgubi dane`, 0)
	elseif #value == 0 and count > 0 then
		for key in value do
			if type(key) == "number" then
				error(`{where}: tabela z numerami nie od 1`, 0)
			end
		end
	end
	return copy
end

local function deliver(peer: any, remote: any, event: string, convert: (any) -> any, ...)
	local unreliable = rec(remote).class == "UnreliableRemoteEvent"
	local args = table.pack(...)
	for i = 1, args.n do
		args[i] = pack(args[i], convert, I.fullName(remote))
		if unreliable and type(args[i]) == "buffer" and buffer.len(args[i]) > UNRELIABLE_LIMIT then
			error(`{I.fullName(remote)}: {buffer.len(args[i])} bajtów, limit to {UNRELIABLE_LIMIT}`, 3)
		end
	end
	push(peer, function()
		local target = if peer.isServer then rec(remote).origin else rec(remote).twins[peer]
		if not target or rec(target).destroyed then
			return
		end
		local signal = I.signal(target, event)
		local waiting = rec(target).waiting
		if #waiting > 0 or I.connections(target) == 0 then
			-- Zwykłe zdarzenia czekają na pierwszego odbiorcę, zawodne przepadają.
			if not unreliable then
				table.insert(waiting, args)
			end
		else
			I.fireSignal(signal, table.unpack(args, 1, args.n))
		end
	end)
end

local function eventGetter(event: string, server: boolean)
	return function(self)
		if clock.peer and clock.peer.isServer ~= server then
			error(`{event} nie działa po tej stronie`, 3)
		end
		local signal = I.signal(self, event)
		rec(self).waiting = rec(self).waiting or {}
		rawset(signal, "onConnect", function()
			local waiting = rec(self).waiting
			rec(self).waiting = {}
			for _, args in waiting do
				I.fireSignal(signal, table.unpack(args, 1, args.n))
			end
		end)
		return signal
	end
end
I.getters.BaseRemoteEvent = { OnServerEvent = eventGetter("OnServerEvent", true), OnClientEvent = eventGetter("OnClientEvent", false) }

local function fireClient(remote, player, ...)
	if not clock.peer.isServer then
		error("FireClient działa tylko na serwerze", 3)
	elseif not I.is(player) or rec(player).class ~= "Player" then
		error("FireClient: pierwszy argument musi być graczem", 3)
	end
	for _, client in M.clients do
		if client.player == player then
			deliver(client, remote, "OnClientEvent", function(inst)
				return rec(inst).twins[client]
			end, ...)
		end
	end
end
I.methods.BaseRemoteEvent = {
	FireServer = function(self, ...)
		if clock.peer.isServer then
			error("FireServer działa tylko na kliencie", 2)
		end
		deliver(M.server, self, "OnServerEvent", function(inst)
			return rec(inst).origin
		end, clock.peer.localPlayer, ...)
	end,
	FireClient = fireClient,
	FireAllClients = function(self, ...)
		for _, client in M.clients do
			fireClient(self, client.player, ...)
		end
	end,
}

-- RemoteFunction: odpowiedź wraca dopiero po podróży w obie strony. Jak w Robloxie, prośba
-- czeka na ustawienie OnServerInvoke, a błąd serwera wraca do klienta jako błąd.
I.callbacks.RemoteFunction = { OnServerInvoke = true, OnClientInvoke = true }
I.methods.RemoteFunction = {
	InvokeServer = function(self, ...)
		local client, thread = clock.peer, coroutine.running()
		if client.isServer then
			error("InvokeServer działa tylko na kliencie", 2)
		end
		local where = I.fullName(self)
		local args = table.pack(...)
		for i = 1, args.n do
			args[i] = pack(args[i], function(inst)
				return rec(inst).origin
			end, where)
		end
		push(M.server, function()
			local origin = rec(self).origin
			while not rec(origin).calls.OnServerInvoke do
				clock.task.wait()
			end
			if client.gone then
				return
			end
			local results = table.pack(pcall(rec(origin).calls.OnServerInvoke, client.player, table.unpack(args, 1, args.n)))
			if not results[1] then
				clock.report(`{where}: {results[2]}`)
			end
			for i = 2, results.n do
				results[i] = pack(results[i], function(inst)
					return rec(inst).twins[client]
				end, where)
			end
			push(client, function()
				clock.resume(thread, table.unpack(results, 1, results.n))
			end)
		end)
		local answer = table.pack(coroutine.yield())
		if not answer[1] then
			error(answer[2], 2)
		end
		return table.unpack(answer, 2, answer.n)
	end,
}

-- game ----------------------------------------------------------------------------

I.methods.DataModel = {
	GetService = function(self, name)
		for _, child in rec(self).children do
			if rec(child).class == name then
				return child
			end
		end
		local ok, service = pcall(I.new, name)
		if not ok or not rec(service).info.tags.Service then
			error(`'{name}' is not a valid Service name`, 2)
		end
		I.setParent(service, self)
		return service
	end,
	IsLoaded = function()
		return true
	end,
	BindToClose = function(_, callback)
		assert(type(callback) == "function", "BindToClose: oczekiwano funkcji")
		if not clock.peer.isServer then
			error("BindToClose działa tylko na serwerze", 2)
		end
		table.insert(clock.peer.closing, callback)
	end,
}
I.events.DataModel = { Loaded = true }

local function newPeer(name: string, isServer: boolean): any
	local peer = { name = name, isServer = isServer, inbox = {}, modules = {}, renderSteps = {}, shared = {}, closing = {}, game = I.new("DataModel") }
	rec(peer.game).props.PlaceId = if types.data.published then PLACE_ID else 0
	rec(peer.game).props.JobId = if types.data.published then `job-{nextJob}` else ""
	for _, service in REPLICATED do
		peer.game:GetService(service)
	end
	return peer
end

local function build(peer: any, name: string, node: any, parent: any): any
	local path = node["$path"]
	path = if type(path) == "table" then path.optional else path
	local inst: any
	if path and string.find(path, "%.rbxmx?$") then
		if not fs.isFile(path) or not M.useAssets then
			return nil
		end
		inst = I.import(roblox.deserializeModel(fs.readFile(path))[1])
	elseif path and fs.isFile(path) then
		local stem, class = name, "ModuleScript"
		if string.find(path, "%.server%.luau$") then
			class = "Script"
		elseif string.find(path, "%.client%.luau$") then
			class = "LocalScript"
		end
		inst = I.new(class)
		name = stem
		rec(inst).code = { path = path, text = fs.readFile(path) }
	elseif rec(parent).class == "DataModel" then
		inst = parent:GetService(node["$className"] or name)
	else
		local special = name == "StarterPlayerScripts" or name == "StarterCharacterScripts"
		inst = I.new(node["$className"] or if special then name else "Folder")
	end
	rec(inst).name = name
	for key, value in node["$properties"] or {} do
		(inst :: any)[key] = if type(value) == "table"
			then roblox.Color3.new(table.unpack(value))
			elseif key == "BaseMaterial" then (roblox.Enum.Material :: any)[value]
			else value
	end
	if path and fs.isDir(path) then
		local files = fs.readDir(path)
		table.sort(files)
		for _, file in files do
			if string.sub(file, 1, 1) == "." then
				continue
			elseif string.find(file, "^init%.") then
				error(`[ATRAPA] {path}/{file}: pliki init nie są wspierane`)
			end
			local childName = string.gsub(string.gsub(string.gsub(file, "%.luau$", ""), "%.server$", ""), "%.client$", "")
			if childName ~= file or fs.isDir(`{path}/{file}`) then
				build(peer, childName, { ["$path"] = `{path}/{file}` }, inst)
			end
		end
	end
	for key, child in node do
		if string.sub(key, 1, 1) ~= "$" then
			build(peer, key, child, inst)
		end
	end
	if rec(inst).parent == nil then
		I.setParent(inst, parent)
	end
	return inst
end

-- Gracze -----------------------------------------------------------------------------

-- Uproszczone R15: prawdziwe nazwy części i stawów, zwykłe pudełka.
local BODY = {
	{ "LowerTorso", nil, "Root", { 2, 0.4, 1 }, -0.8 },
	{ "UpperTorso", "LowerTorso", "Waist", { 2, 1.6, 1 }, 0.2 },
	{ "Head", "UpperTorso", "Neck", { 1.2, 1.2, 1.2 }, 1.6 },
	{ "LeftUpperArm", "UpperTorso", "LeftShoulder", { 1, 1.2, 1 }, 0.4, -1.5 },
	{ "LeftLowerArm", "LeftUpperArm", "LeftElbow", { 1, 1.1, 1 }, -0.2, -1.5 },
	{ "LeftHand", "LeftLowerArm", "LeftWrist", { 1, 0.3, 1 }, -0.9, -1.5 },
	{ "RightUpperArm", "UpperTorso", "RightShoulder", { 1, 1.2, 1 }, 0.4, 1.5 },
	{ "RightLowerArm", "RightUpperArm", "RightElbow", { 1, 1.1, 1 }, -0.2, 1.5 },
	{ "RightHand", "RightLowerArm", "RightWrist", { 1, 0.3, 1 }, -0.9, 1.5 },
	{ "LeftUpperLeg", "LowerTorso", "LeftHip", { 1, 1.2, 1 }, -1.4, -0.5 },
	{ "LeftLowerLeg", "LeftUpperLeg", "LeftKnee", { 1, 1.2, 1 }, -2.1, -0.5 },
	{ "LeftFoot", "LeftLowerLeg", "LeftAnkle", { 1, 0.3, 1 }, -2.8, -0.5 },
	{ "RightUpperLeg", "LowerTorso", "RightHip", { 1, 1.2, 1 }, -1.4, 0.5 },
	{ "RightLowerLeg", "RightUpperLeg", "RightKnee", { 1, 1.2, 1 }, -2.1, 0.5 },
	{ "RightFoot", "RightLowerLeg", "RightAnkle", { 1, 0.3, 1 }, -2.8, 0.5 },
}

local function newCharacter(player: any): any
	local model = I.new("Model")
	model.Name = player.Name
	local parts = {}
	local function part(name: string, size: any, x: number, y: number)
		local p = I.new("Part")
		p.Name, p.Size, p.CFrame = name, size, CFrame.new(x, 100 + y, 0)
		p.Parent = model
		parts[name] = p
		return p
	end
	local root = part("HumanoidRootPart", Vector3.new(2, 2, 1), 0, 0)
	root.Transparency = 1
	for _, piece in BODY :: { any } do
		local size = piece[4]
		local p = part(piece[1], Vector3.new(size[1], size[2], size[3]), piece[6] or 0, piece[5])
		local from = parts[piece[2] or "HumanoidRootPart"]
		local joint = I.new("Motor6D")
		joint.Name, joint.Part0, joint.Part1 = piece[3], from, p
		joint.C0 = from.CFrame:Inverse() * p.CFrame
		joint.Parent = p
	end
	model.PrimaryPart = root
	local humanoid = I.new("Humanoid")
	humanoid.RigType = roblox.Enum.HumanoidRigType.R15
	humanoid.HipHeight = 2
	I.new("Animator").Parent = humanoid
	humanoid.Parent = model
	for _, item in M.server.game:GetService("StarterPlayer").StarterCharacterScripts:GetChildren() do
		item:Clone().Parent = model
	end
	return model
end

I.methods.Player = {
	LoadCharacterAsync = function(self)
		if not clock.peer.isServer then
			error("LoadCharacterAsync działa tylko na serwerze", 2)
		elseif not self.Parent then
			error("LoadCharacterAsync: gracz nie jest już w grze", 2)
		end
		local old = self.Character
		if old then
			I.raw(self, "Character", nil)
			I.destroy(old)
		end
		clock.task.wait(0.1) -- wczytywanie wyglądu
		if not self.Parent then
			error("LoadCharacterAsync: gracz wyszedł w trakcie wczytywania", 2)
		end
		for _, client in M.clients do
			if client.player == self then
				push(client, function()
					for _, gui in client.localPlayer.PlayerGui:GetChildren() do
						if rec(gui).info.isA.LayerCollector and gui.ResetOnSpawn then
							I.destroy(gui)
						end
					end
				end)
			end
		end
		local model = newCharacter(self)
		I.setParent(model, M.server.game:GetService("Workspace"))
		I.raw(self, "Character", model)
		runScripts(M.server, model, "Script")
		I.fire(self, "CharacterAppearanceLoaded", model)
	end,
	Kick = function(self, message)
		assert(message == nil or type(message) == "string", "Kick: oczekiwano tekstu")
		for _, client in M.clients do
			if client.player == self then
				client.kicked = message or ""
				clock.deferCall(M.server, M.leave, client)
			end
		end
	end,
}

function M.join(name: string, viewport: any?, touch: boolean?): any
	-- Ta sama nazwa to to samo konto, także na następnym serwerze.
	if not userIds[name] then
		nextUserId += 1
		userIds[name] = nextUserId
	end
	local client = newPeer(name, false)
	local player = I.new("Player")
	client.player = player
	player.Name = name
	I.raw(player, "UserId", userIds[name])
	I.raw(player, "DisplayName", name)
	I.new("PlayerGui").Parent = player
	table.insert(M.clients, client)

	for _, service in REPLICATED do
		local from, to = M.server.game:GetService(service), client.game:GetService(service)
		local f, t = rec(from), rec(to)
		f.twins[client], t.origin = to, from
		t.attrs = table.clone(f.attrs)
		for prop, value in f.props do
			if not I.is(value) then
				t.props[prop] = value
			end
		end
		for _, child in f.children do
			local twin = makeTwin(client, child)
			if twin then
				I.setParent(twin, to)
			end
		end
	end
	local camera = I.new("Camera")
	rec(camera).props.ViewportSize = viewport
	local workspace = client.game:GetService("Workspace")
	I.setParent(camera, workspace)
	rec(workspace).props.CurrentCamera = camera
	if touch then
		local input = rec(client.game:GetService("UserInputService")).props
		input.TouchEnabled, input.MouseEnabled, input.KeyboardEnabled = true, false, false
		input.PreferredInput = roblox.Enum.PreferredInput.Touch
	end

	clock.spawn(M.server, function()
		I.setParent(player, M.server.game:GetService("Players"))
	end)
	push(client, function()
		client.localPlayer = rec(player).twins[client]
		rec(client.game:GetService("Players")).props.LocalPlayer = client.localPlayer
		local scripts = I.new("PlayerScripts")
		for _, item in client.game:GetService("StarterPlayer").StarterPlayerScripts:GetChildren() do
			item:Clone().Parent = scripts
		end
		scripts.Parent = client.localPlayer
		runScripts(client, scripts, "LocalScript")
	end)
	return client
end

function M.leave(client: any)
	local at = table.find(M.clients, client)
	if not at then
		return
	end
	local player, character = client.player, client.player.Character
	clock.spawn(M.server, function()
		I.setParent(player, nil)
		if character then
			I.raw(player, "Character", nil)
			I.destroy(character)
		end
		I.destroy(player)
	end)
	client.gone = true
	table.remove(M.clients, at)
	for _, inst in I.descendants(M.server.game) do
		rec(inst).twins[client] = nil
	end
end

-- Dla testu -----------------------------------------------------------------------------

-- studio: gra nieopublikowana, więc bez DataStore. keepSaves: dane z poprzedniego serwera zostają.
export type Options = { deferred: boolean?, assets: boolean?, studio: boolean?, keepSaves: boolean? }

function M.start(options: Options)
	-- Następny serwer startuje później niż poprzedni, bo daty w zapisie muszą być z przeszłości.
	clock.epoch = if options.keepSaves then clock.epoch + math.ceil(clock.now) else 1.7e9
	clock.reset(options.deferred == true)
	math.randomseed(1)
	M.useAssets = options.assets == true
	table.clear(M.clients)
	nextJob += 1
	types.data.published = options.studio ~= true
	types.data.fails = false
	table.clear(types.brokenAssets)
	if not options.keepSaves then
		table.clear(types.saves)
		table.clear(types.saveCalls)
		table.clear(userIds)
		nextUserId = 0
	end
	M.server = newPeer("serwer", true)
	clock.peer = M.server
	local project = serde.decode("json", fs.readFile("default.project.json"))
	for name, node in project.tree do
		if string.sub(name, 1, 1) ~= "$" then
			build(M.server, name, node, M.server.game)
		end
	end
	for _, service in REPLICATED do
		markReplicated(M.server.game:GetService(service), true)
	end
	runScripts(M.server, M.server.game:GetService("ServerScriptService"), "Script")
	clock.flush()
	clock.peer = nil
end

local function drain(peer: any)
	local inbox = peer.inbox
	peer.inbox = {}
	for _, run in inbox do
		clock.spawn(peer, run)
	end
	clock.flush()
end

function M.step(dt: number)
	clock.now += dt
	drain(M.server)
	clock.runTimers()
	clock.flush()
	for _, peer in { M.server, table.unpack(M.clients) } do
		if peer.gone then
			continue
		end
		local run = peer.game:GetService("RunService")
		if not peer.isServer then
			drain(peer)
			for _, bound in table.clone(peer.renderSteps) do
				clock.spawn(peer, bound.callback, dt)
			end
			I.fire(run, "PreRender", dt)
			I.fire(run, "RenderStepped", dt)
		end
		I.fire(run, "PreAnimation", dt)
		I.fire(run, "PreSimulation", dt)
		I.fire(run, "Stepped", clock.now, dt)
		I.fire(run, "PostSimulation", dt)
		I.fire(run, "Heartbeat", dt)
		clock.flush()
	end
end

-- Zamknięcie serwera: gracze wychodzą, a BindToClose ma najwyżej 30 sekund.
function M.close(dt: number)
	for _, client in table.clone(M.clients) do
		M.leave(client)
	end
	local left = 0
	for _, callback in M.server.closing do
		left += 1
		clock.spawn(M.server, function()
			callback()
			left -= 1
		end)
	end
	local deadline = clock.now + 30
	while left > 0 do
		M.step(dt)
		if clock.now > deadline then
			clock.report("BindToClose trwa ponad 30 s, Roblox przerwałby zapis")
			break
		end
	end
	M.server.gone = true
end

-- Zapisy zaczynają się (albo przestają) nie udawać, jak przy awarii Robloxa.
function M.breakSaves(fails: boolean)
	types.data.fails = fails
end

-- Roblox przysyła paragon; wynik to decyzja gry (nil, dopóki nie odpowie).
function M.receipt(client: any, productId: number, purchaseId: string): { decision: any }
	local answer: { decision: any } = { decision = nil }
	local callback = rec(M.server.game:GetService("MarketplaceService")).calls.ProcessReceipt or error("nie ma ProcessReceipt")
	clock.spawn(M.server, function()
		answer.decision = callback({
			PlayerId = client.player.UserId,
			PlaceIdWherePurchased = PLACE_ID,
			PurchaseId = purchaseId,
			ProductId = productId,
			CurrencyType = roblox.Enum.CurrencyType.Robux,
			CurrencySpent = 1,
		})
	end)
	return answer
end

function M.prompts(): { { player: any, id: number } }
	return rec(M.server.game:GetService("MarketplaceService")).prompts or {}
end

-- Wykonuje kod testu tak, jakby działał na danym komputerze.
function M.on(peer: any, run: () -> ())
	clock.spawn(peer, run)
	clock.flush()
end

-- Ten sam moduł, którego używa gra na danym komputerze (np. żeby skrócić rundę).
function M.require(peer: any, module: any): any
	return loadModule(peer, nil, module)
end

-- Obrót telefonu albo zmiana rozmiaru okna.
function M.resize(client: any, viewport: any)
	M.on(client, function()
		I.raw(client.game:GetService("Workspace").CurrentCamera, "ViewportSize", viewport)
		for _, gui in client.localPlayer.PlayerGui:GetChildren() do
			if rec(gui).info.isA.LayerCollector then
				I.fire(gui, "prop:AbsoluteSize")
			end
		end
	end)
end

-- Klawisz albo przycisk pada: naciśnięcie i puszczenie.
function M.key(client: any, key: any, kind: any)
	M.on(client, function()
		local input = I.new("InputObject")
		local props = rec(input).props
		props.KeyCode, props.UserInputType, props.Position, props.Delta = key, kind, Vector3.zero, Vector3.zero
		local service = client.game:GetService("UserInputService")
		props.UserInputState = roblox.Enum.UserInputState.Begin
		I.fire(service, "InputBegan", input, false)
		props.UserInputState = roblox.Enum.UserInputState.End
		I.fire(service, "InputEnded", input, false)
	end)
end

function M.prefer(client: any, input: any)
	M.on(client, function()
		I.raw(client.game:GetService("UserInputService"), "PreferredInput", input)
	end)
end

function M.now(): number
	return clock.now
end

function M.fire(inst: any, event: string, ...)
	I.signal(inst, event)
	I.fire(inst, event, ...)
	clock.flush()
end

function M.count(peer: any): { instances: number, connections: number, timers: number }
	local list = I.descendants(peer.game)
	local connections = 0
	for _, inst in list do
		connections += I.connections(inst)
	end
	return { instances = #list, connections = connections, timers = clock.pending(peer) }
end

return M
