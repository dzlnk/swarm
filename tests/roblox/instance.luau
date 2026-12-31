-- Atrapa instancji: klasy, właściwości i typy sprawdza baza z @lune/roblox,
-- a sygnały, atrybuty i drzewo są tutaj. Nieznana nazwa zawsze jest błędem.
local roblox = require("@lune/roblox")
local clock = require("./clock")

local database = roblox.getReflectionDatabase()
local KEY = {}

local M = {
	-- [klasa][nazwa]; uzupełnia services.luau
	methods = {} :: any,
	events = {} :: any,
	getters = {} :: any,
	setters = {} :: any,
	afterSet = {} :: any,
	defaults = {} :: any,
	callbacks = {} :: any, -- np. OnServerInvoke: można tylko ustawić
	hooks = {} :: any, -- changed(inst, kind, name, value), added(inst), removing(inst)
}

-- Klasy ---------------------------------------------------------------------

local infos: { [string]: any } = {}
local function info(className: string): any
	local known = infos[className]
	if known then
		return known
	end
	if not database:FindClass(className) or database:FindClass(className).Name ~= className then
		error(`nie ma klasy "{className}"`, 0)
	end
	local result = { name = className, chain = {}, props = {}, tags = {}, isA = {}, scratch = roblox.Instance.new(className) }
	local name: string? = className
	while name do
		local class = database:GetClass(name)
		table.insert(result.chain, name)
		result.isA[name] = true
		for propName, prop in class.Properties do
			if not result.props[propName] then
				local tags = {}
				for _, tag in prop.Tags do
					tags[tag] = true
				end
				result.props[propName] = {
					datatype = prop.Datatype,
					readOnly = tags.ReadOnly or prop.Scriptability == "Read",
					hidden = prop.Scriptability == "None" or tags.NotScriptable,
				}
			end
		end
		if name == className then
			for _, tag in class.Tags do
				result.tags[tag] = true
			end
		end
		name = class.Superclass
	end
	infos[className] = result
	return result
end

local function lookup(where: any, chain: { string }, name: string): any
	for _, class in chain do
		local found = where[class] and where[class][name]
		if found ~= nil then
			return found
		end
	end
	return nil
end

-- Sygnały -------------------------------------------------------------------

local Signal = {}
local signalMeta = {
	__type = "RBXScriptSignal",
	__index = function(_, key)
		return Signal[key] or error(`{key} nie istnieje w RBXScriptSignal`, 2)
	end,
}
local connectionMeta = { __type = "RBXScriptConnection" }
connectionMeta.__index = function(self, key)
	if key == "Connected" then
		return self[KEY].live
	elseif key == "Disconnect" then
		return function(this)
			local c = this[KEY]
			if c.live then
				c.live = false
				local at = table.find(c.list, c)
				if at then
					table.remove(c.list, at)
				end
			end
		end
	end
	return error(`{key} nie istnieje w RBXScriptConnection`, 2)
end

local function newSignal(): any
	return setmetatable({ [KEY] = {} }, signalMeta) :: any
end

function Signal.Connect(self, callback)
	if type(callback) ~= "function" then
		error("Connect: oczekiwano funkcji", 2)
	end
	local c = { live = true, list = self[KEY], callback = callback, peer = clock.peer }
	table.insert(c.list, c)
	if rawget(self, "onConnect") then
		clock.deferCall(clock.peer, self.onConnect)
	end
	return setmetatable({ [KEY] = c }, connectionMeta)
end
function Signal.Once(self, callback)
	local connection
	connection = Signal.Connect(self, function(...)
		connection:Disconnect()
		callback(...)
	end)
	return connection
end
function Signal.Wait(self)
	local thread = coroutine.running()
	Signal.Once(self, function(...)
		clock.resume(thread, ...)
	end)
	return coroutine.yield()
end

function M.fireSignal(signal, ...)
	for _, c in table.clone(signal[KEY]) do
		if clock.deferred then
			local args = table.pack(...)
			clock.deferCall(c.peer, function()
				if c.live then
					c.callback(table.unpack(args, 1, args.n))
				end
			end)
		elseif c.live then
			clock.spawn(c.peer, c.callback, ...)
		end
	end
end

-- Instancje -----------------------------------------------------------------

local meta = { __type = "Instance" }
local M_new

function M.is(value): boolean
	return type(value) == "table" and getmetatable(value) == meta
end
function M.rec(inst): any
	return inst[KEY]
end
function M.signal(inst, name: string): any
	local r = inst[KEY]
	r.signals[name] = r.signals[name] or newSignal()
	return r.signals[name]
end
function M.fire(inst, name: string, ...)
	local signal = inst[KEY].signals[name]
	if signal then
		M.fireSignal(signal, ...)
	end
end
function M.connections(inst): number
	local n = 0
	for _, signal in inst[KEY].signals do
		n += #signal[KEY]
	end
	return n
end

function M_new(className: string, source: any?): any
	local r = {
		info = info(className),
		class = className,
		name = className,
		props = {},
		attrs = {},
		children = {},
		signals = {},
		twins = {},
		calls = {}, -- ustawione callbacki
		source = source, -- instancja z pliku .rbxmx, z niej czytamy brakujące wartości
	}
	return setmetatable({ [KEY] = r }, meta)
end
M.new = M_new

local function describe(inst): string
	return `{inst[KEY].class} "{M.fullName(inst)}"`
end
function M.fullName(inst): string
	local r = inst[KEY]
	return if r.parent and r.parent[KEY].class ~= "DataModel" then `{M.fullName(r.parent)}.{r.name}` else r.name
end

-- Zmiana wartości z kodu atrapy: bez sprawdzania „tylko do odczytu”.
function M.raw(inst, name: string, value: any)
	local r = inst[KEY]
	if r.props[name] == value and value ~= nil then
		return
	end
	local old = r.props[name]
	r.props[name] = value
	M.fire(inst, "Changed", name)
	M.fire(inst, "prop:" .. name)
	local after = lookup(M.afterSet, r.info.chain, name)
	if after then
		after(inst, value, old)
	end
	if M.hooks.changed then
		M.hooks.changed(inst, "prop", name, value)
	end
end

function M.isDescendantOf(inst, ancestor): boolean
	local at = inst[KEY].parent
	while at do
		if at == ancestor then
			return true
		end
		at = at[KEY].parent
	end
	return false
end

function M.setParent(inst, parent: any?)
	local r = inst[KEY]
	local old = r.parent
	if old == parent then
		return
	end
	if r.destroyed then
		error(`The Parent property of {r.name} is locked (instancja jest zniszczona)`, 3)
	end
	if parent and (parent == inst or M.isDescendantOf(parent, inst)) then
		error(`{r.name}: rodzic byłby własnym potomkiem`, 3)
	end
	if parent and parent[KEY].destroyed then
		error(`{r.name}: nowy rodzic {parent[KEY].name} jest zniszczony`, 3)
	end
	if old then
		if M.hooks.removing then
			M.hooks.removing(inst, old)
		end
		local above = old
		while above do
			M.fire(above, "DescendantRemoving", inst)
			above = above[KEY].parent
		end
		table.remove(old[KEY].children, table.find(old[KEY].children, inst))
	end
	r.parent = parent
	if old then
		M.fire(old, "ChildRemoved", inst)
	end
	if parent then
		table.insert(parent[KEY].children, inst)
		if M.hooks.added then
			M.hooks.added(inst, parent)
		end
		M.fire(parent, "ChildAdded", inst)
		local at = parent
		while at do
			M.fire(at, "DescendantAdded", inst)
			at = at[KEY].parent
		end
	end
	M.fire(inst, "Changed", "Parent")
	M.fire(inst, "prop:Parent")
	M.fire(inst, "AncestryChanged", inst, parent)
end

function M.destroy(inst)
	local r = inst[KEY]
	if r.destroyed then
		return
	end
	M.fire(inst, "Destroying")
	M.setParent(inst, nil)
	r.destroyed = true
	for _, child in table.clone(r.children) do
		M.destroy(child)
	end
	for _, signal in r.signals do
		for _, c in table.clone(signal[KEY]) do
			c.live = false
		end
		table.clear(signal[KEY])
	end
end

function M.enumOf(value: any): string?
	return if typeof(value) == "EnumItem" then string.match(tostring(value), "^Enum%.(%w+)") else nil
end

-- Sprawdza i normalizuje typ tak, jak robi to baza Robloxa w Lune.
function M.check(inst, name: string, value: any): any
	local r = inst[KEY]
	local prop = r.info.props[name]
	if prop.datatype == "Ref" then
		if value ~= nil and not M.is(value) then
			error(`{name} w {describe(inst)}: oczekiwano Instance albo nil, jest {typeof(value)}`, 0)
		end
		return value
	end
	if type(value) == "number" and value ~= value then
		error(`{name} w {describe(inst)}: NaN`, 0)
	elseif typeof(value) == "CFrame" or typeof(value) == "Vector3" then
		if value.X ~= value.X or value.Y ~= value.Y or value.Z ~= value.Z then
			error(`{name} w {describe(inst)}: NaN`, 0)
		end
	end
	local expected = prop.datatype
	if string.sub(expected, 1, 5) == "Enum." then
		if M.enumOf(value) ~= string.sub(expected, 6) then
			error(`{name} w {describe(inst)}: oczekiwano {expected}, jest {tostring(value)}`, 0)
		end
		return value
	end
	local ok, message = pcall(function()
		r.info.scratch[name] = value
	end)
	if not ok then
		error(`{name} w {describe(inst)}: zły typ {typeof(value)}, oczekiwano {expected}: {string.split(tostring(message), "\n")[1]}`, 0)
	end
	return value
end

meta.__tostring = function(self)
	return self[KEY].name
end
meta.__iter = function()
	error("nie można iterować po Instance")
end
meta.__len = function()
	error("# nie działa na Instance")
end

meta.__index = function(self, name)
	local r = rawget(self, KEY)
	if name == "Name" then
		return r.name
	elseif name == "Parent" then
		return r.parent
	elseif name == "ClassName" then
		return r.class
	end
	local value = r.props[name]
	if value ~= nil then
		return value
	end
	if lookup(M.callbacks, r.info.chain, name) then
		error(`{name} is a callback member of {r.class}; you can only set the callback value, get is not available`, 2)
	end
	local chain = r.info.chain
	local method = lookup(M.methods, chain, name)
	if method then
		return method
	end
	local getter = lookup(M.getters, chain, name)
	if getter then
		return getter(self)
	end
	if lookup(M.events, chain, name) then
		return M.signal(self, name)
	end
	local prop = r.info.props[name]
	if prop and not prop.hidden then
		if prop.datatype == "Ref" then
			return nil
		end
		local ok, read = pcall(function()
			return (r.source or roblox.Instance.new(r.class))[name]
		end)
		if not ok or read == nil then
			read = lookup(M.defaults, chain, name)
		end
		if read == nil then
			error(`[ATRAPA] brak wartości domyślnej {r.class}.{name}`, 2)
		end
		r.props[name] = read
		return read
	end
	for _, child in r.children do
		if child[KEY].name == name then
			return child
		end
	end
	return error(`{name} is not a valid member of {describe(self)} (albo atrapa go nie zna)`, 2)
end

meta.__newindex = function(self, name, value)
	local r = rawget(self, KEY)
	if name == "Parent" then
		if value ~= nil and not M.is(value) then
			error(`Parent: oczekiwano Instance, jest {typeof(value)}`, 2)
		end
		M.setParent(self, value)
		return
	elseif name == "Name" then
		if type(value) ~= "string" then
			error("Name: oczekiwano string", 2)
		end
		r.name = value
		M.fire(self, "prop:Name")
		if M.hooks.changed then
			M.hooks.changed(self, "name", "Name", value)
		end
		return
	end
	if lookup(M.callbacks, r.info.chain, name) then
		if value ~= nil and type(value) ~= "function" then
			error(`{name} w {describe(self)}: oczekiwano funkcji, jest {typeof(value)}`, 2)
		end
		r.calls[name] = value
		return
	end
	local prop = r.info.props[name]
	if not prop or prop.hidden then
		error(`{name} is not a valid property of {describe(self)}`, 2)
	elseif prop.readOnly then
		error(`{name} w {describe(self)} jest tylko do odczytu`, 2)
	end
	local ok, checked = pcall(M.check, self, name, value)
	if not ok then
		error(checked, 2)
	end
	local setter = lookup(M.setters, r.info.chain, name)
	if setter then
		setter(self, checked)
	else
		M.raw(self, name, checked)
	end
end

function M.setAttribute(inst, name: string, value: any)
	local r = inst[KEY]
	if r.attrs[name] == value then
		return
	end
	r.attrs[name] = value
	M.fire(inst, "AttributeChanged", name)
	M.fire(inst, "attr:" .. name)
	if M.hooks.changed then
		M.hooks.changed(inst, "attr", name, value)
	end
end

function M.descendants(inst, into: { any }?): { any }
	local list = into or {}
	for _, child in inst[KEY].children do
		table.insert(list, child)
		M.descendants(child, list)
	end
	return list
end

function M.clone(inst, map: any?): any
	local r = inst[KEY]
	local copies = map or {}
	local copy = M_new(r.class, r.source)
	local c = copy[KEY]
	c.name, c.props, c.attrs, c.code = r.name, table.clone(r.props), table.clone(r.attrs), r.code
	copies[inst] = copy
	for _, child in r.children do
		M.setParent(M.clone(child, copies), copy)
	end
	if not map then
		-- Odwołania wewnątrz kopii (np. PrimaryPart) wskazują na kopie.
		for _, made in copies do
			for name, value in made[KEY].props do
				if M.is(value) and copies[value] then
					made[KEY].props[name] = copies[value]
				end
			end
		end
	end
	return copy
end

function M.hasProperty(inst, name: string): boolean
	return name == "Parent" or name == "Name" or inst[KEY].info.props[name] ~= nil
end

function M.create(className: string, parent: any?): any
	local ok, known = pcall(info, className)
	if type(className) ~= "string" or not ok then
		error(`Unable to create an Instance of type "{className}"`, 2)
	elseif known.tags.NotCreatable or known.tags.Service then
		error(`Unable to create an Instance of type "{className}" (klasy nie da się tworzyć)`, 2)
	elseif parent ~= nil then
		error("Instance.new z drugim argumentem jest niezalecane w tym projekcie", 2)
	end
	return M_new(className)
end

-- Instancje z pliku modelu; wartości zostają w `source` i są czytane leniwie.
function M.import(source: any): any
	local map = {}
	local function build(from)
		local inst = M_new(from.ClassName, from)
		local r = inst[KEY]
		r.name, r.attrs = from.Name, from:GetAttributes()
		map[from] = inst
		for _, child in from:GetChildren() do
			M.setParent(build(child), inst)
		end
		return inst
	end
	local root = build(source)
	for from, inst in map do
		for name, prop in inst[KEY].info.props do
			if prop.datatype == "Ref" and not prop.hidden then
				local ok, target = pcall(function()
					return from[name]
				end)
				if ok and target and map[target] then
					inst[KEY].props[name] = map[target]
				end
			end
		end
	end
	return root
end

return M
