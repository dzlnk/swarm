-- Metody, zdarzenia i wartości startowe klas. Tylko to, czego gra używa lub
-- rozsądnie może użyć. Brakuje nazwy? Sprawdź ją w dokumentacji i dopisz tutaj.
local roblox = require("@lune/roblox")
local I = require("./instance")
local clock = require("./clock")

local Vector3, Vector2, CFrame, Enum = roblox.Vector3, roblox.Vector2, roblox.CFrame, roblox.Enum
local rec = I.rec
local methods, getters, setters, afterSet, defaults = I.methods, I.getters, I.setters, I.afterSet, I.defaults

local workspaceCamera
local types: any = {}

local function events(class: string, names: { string })
	I.events[class] = {}
	for _, name in names do
		I.events[class][name] = true
	end
end

local function need(value: any, kind: string, where: string)
	if kind == "Instance" then
		if not I.is(value) then
			error(`{where}: oczekiwano Instance, jest {typeof(value)}`, 3)
		end
	elseif typeof(value) ~= kind then
		error(`{where}: oczekiwano {kind}, jest {typeof(value)}`, 3)
	end
end

local function find(list: { any }, test: (any) -> boolean): any
	for _, inst in list do
		if test(inst) then
			return inst
		end
	end
	return nil
end

-- Instance --------------------------------------------------------------------

events("Instance", { "Changed", "ChildAdded", "ChildRemoved", "DescendantAdded", "DescendantRemoving", "AncestryChanged", "AttributeChanged", "Destroying" })
methods.Instance = {
	IsA = function(self, class)
		return rec(self).info.isA[class] == true
	end,
	Clone = function(self)
		return I.clone(self)
	end,
	Destroy = function(self)
		I.destroy(self)
	end,
	ClearAllChildren = function(self)
		for _, child in table.clone(rec(self).children) do
			I.destroy(child)
		end
	end,
	GetChildren = function(self)
		return table.clone(rec(self).children)
	end,
	GetDescendants = function(self)
		return I.descendants(self)
	end,
	GetFullName = function(self)
		return I.fullName(self)
	end,
	IsDescendantOf = function(self, other)
		return I.isDescendantOf(self, other)
	end,
	IsAncestorOf = function(self, other)
		return I.isDescendantOf(other, self)
	end,
	FindFirstChild = function(self, name, recursive)
		need(name, "string", "FindFirstChild")
		return find(if recursive then I.descendants(self) else rec(self).children, function(c)
			return rec(c).name == name
		end)
	end,
	FindFirstChildOfClass = function(self, class)
		return find(rec(self).children, function(c)
			return rec(c).class == class
		end)
	end,
	FindFirstChildWhichIsA = function(self, class, recursive)
		return find(if recursive then I.descendants(self) else rec(self).children, function(c)
			return rec(c).info.isA[class] == true
		end)
	end,
	FindFirstAncestorOfClass = function(self, class)
		local at = rec(self).parent
		while at and rec(at).class ~= class do
			at = rec(at).parent
		end
		return at
	end,
	WaitForChild = function(self, name, timeout)
		need(name, "string", "WaitForChild")
		local start, warned = clock.now, false
		while true do
			local found = self:FindFirstChild(name)
			if found then
				return found
			elseif timeout and clock.now - start >= timeout then
				return nil
			elseif not timeout and not warned and clock.now - start > 5 then
				warned = true
				clock.report(`Infinite yield possible on {I.fullName(self)}:WaitForChild("{name}")`)
			end
			clock.task.wait()
		end
	end,
	GetAttribute = function(self, name)
		return rec(self).attrs[name]
	end,
	GetAttributes = function(self)
		return table.clone(rec(self).attrs)
	end,
	SetAttribute = function(self, name, value)
		need(name, "string", "SetAttribute")
		if value ~= nil then
			-- Nazwę i typ sprawdza Lune.
			local ok, message = pcall(function()
				rec(self).info.scratch:SetAttribute(name, value)
			end)
			if not ok or (type(value) == "number" and value ~= value) then
				error(`SetAttribute("{name}", {tostring(value)}): {tostring(message)}`, 2)
			end
		end
		I.setAttribute(self, name, value)
	end,
	GetAttributeChangedSignal = function(self, name)
		need(name, "string", "GetAttributeChangedSignal")
		return I.signal(self, "attr:" .. name)
	end,
	GetPropertyChangedSignal = function(self, name)
		if not I.hasProperty(self, name) then
			error(`{name} is not a valid property name of {rec(self).class}`, 2)
		end
		return I.signal(self, "prop:" .. name)
	end,
}

defaults.BaseScript = { Enabled = true }

-- Części i modele ----------------------------------------------------------------

events("BasePart", { "Touched", "TouchEnded" })
defaults.BasePart = { AssemblyLinearVelocity = Vector3.zero, AssemblyAngularVelocity = Vector3.zero, LocalTransparencyModifier = 0, CFrame = CFrame.identity }
defaults.Decal = { LocalTransparencyModifier = 0 }
getters.BasePart = {
	Position = function(self)
		return self.CFrame.Position
	end,
	Orientation = function(self)
		local x, y, z = self.CFrame:ToOrientation()
		return Vector3.new(math.deg(x), math.deg(y), math.deg(z))
	end,
}
setters.BasePart = {
	Position = function(self, value)
		I.raw(self, "CFrame", self.CFrame.Rotation + value)
	end,
	Orientation = function(self, value)
		I.raw(self, "CFrame", CFrame.new(self.CFrame.Position) * CFrame.fromOrientation(math.rad(value.X), math.rad(value.Y), math.rad(value.Z)))
	end,
}

local function halfExtents(part): any
	local size, c = part.Size / 2, part.CFrame
	local r, u, b = c.XVector, c.YVector, c.ZVector
	return Vector3.new(
		math.abs(r.X) * size.X + math.abs(u.X) * size.Y + math.abs(b.X) * size.Z,
		math.abs(r.Y) * size.X + math.abs(u.Y) * size.Y + math.abs(b.Y) * size.Z,
		math.abs(r.Z) * size.X + math.abs(u.Z) * size.Y + math.abs(b.Z) * size.Z
	)
end

local function partsOf(root): { any }
	local parts = {}
	for _, inst in I.descendants(root) do
		if rec(inst).info.isA.BasePart then
			table.insert(parts, inst)
		end
	end
	return parts
end

methods.PVInstance = {
	GetPivot = function(self)
		if rec(self).info.isA.BasePart then
			return self.CFrame * self.PivotOffset
		elseif self.PrimaryPart then
			return self.PrimaryPart.CFrame * self.PrimaryPart.PivotOffset
		end
		return self.WorldPivot
	end,
	PivotTo = function(self, target)
		need(target, "CFrame", "PivotTo")
		local inverse = self:GetPivot():Inverse()
		for _, part in if rec(self).info.isA.BasePart then { self } else partsOf(self) do
			I.raw(part, "CFrame", target * (inverse * part.CFrame))
		end
		if rec(self).info.isA.Model then
			I.raw(self, "WorldPivot", target)
		end
	end,
}
defaults.Model = { WorldPivot = CFrame.identity }
methods.Model = {
	-- Uproszczenie: ramka liczona w osiach świata, nie modelu.
	GetBoundingBox = function(self)
		local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
		for _, part in partsOf(self) do
			local half = halfExtents(part)
			low, high = low:Min(part.Position - half), high:Max(part.Position + half)
		end
		if low.X == math.huge then
			return self:GetPivot(), Vector3.zero
		end
		return CFrame.new((low + high) / 2), high - low
	end,
	GetExtentsSize = function(self)
		return select(2, self:GetBoundingBox())
	end,
}

methods.BasePart = {
	-- Uproszczenie: szuka tylko w najwyższym modelu, w którym jest część (albo wśród jej sąsiadów).
	GetJoints = function(self)
		local top, at = rec(self).parent, rec(self).parent
		while at do
			top = if rec(at).info.isA.Model and not rec(at).info.isA.Workspace then at else top
			at = rec(at).parent
		end
		local joints = {}
		for _, inst in if top then I.descendants(top) else {} do
			local isA = rec(inst).info.isA
			if (isA.JointInstance or isA.WeldConstraint) and (inst.Part0 == self or inst.Part1 == self) then
				table.insert(joints, inst)
			end
		end
		return joints
	end,
}
defaults.Motor6D = { Transform = CFrame.identity }

-- Uproszczenie: części traktowane jak prostopadłościany (bez kształtów i siatek).
local function allowed(params, parts: { any }): { any }
	if params and params.FilterType == Enum.RaycastFilterType.Include then
		parts = {}
		for _, root in params.FilterDescendantsInstances do
			if rec(root).info.isA.BasePart then
				table.insert(parts, root)
			end
			for _, part in partsOf(root) do
				table.insert(parts, part)
			end
		end
	end
	local result = {}
	for _, part in parts do
		local ok = if params and params.RespectCanCollide then part.CanCollide else part.CanQuery
		if ok and params and params.FilterType == Enum.RaycastFilterType.Exclude then
			for _, root in params.FilterDescendantsInstances do
				ok = ok and part ~= root and not I.isDescendantOf(part, root)
			end
		end
		if ok then
			table.insert(result, part)
		end
	end
	return result
end

methods.WorldRoot = {
	BulkMoveTo = function(_, parts, cframes, mode)
		if #parts ~= #cframes then
			error(`BulkMoveTo: {#parts} części, {#cframes} pozycji`, 2)
		end
		if mode ~= nil and I.enumOf(mode) ~= "BulkMoveMode" then
			error("BulkMoveTo: zły tryb", 2)
		end
		for i, part in parts do
			if not I.is(part) or not rec(part).info.isA.BasePart then
				error(`BulkMoveTo: element {i} nie jest BasePart`, 2)
			end
			I.raw(part, "CFrame", I.check(part, "CFrame", cframes[i]))
		end
	end,
	Raycast = function(self, origin, direction, params)
		need(origin, "Vector3", "Raycast")
		need(direction, "Vector3", "Raycast")
		local best, hit = 1, nil
		for _, part in allowed(params, if params then {} else partsOf(self)) do
			local o = part.CFrame:PointToObjectSpace(origin)
			local d = part.CFrame:VectorToObjectSpace(direction)
			local half = part.Size / 2
			local near, far = -math.huge, math.huge
			for _, axis in { "X", "Y", "Z" } do
				local oa, da, ha = (o :: any)[axis], (d :: any)[axis], (half :: any)[axis]
				if math.abs(da) < 1e-9 then
					if math.abs(oa) > ha then
						near = math.huge
					end
				else
					local a, b = (-ha - oa) / da, (ha - oa) / da
					near, far = math.max(near, math.min(a, b)), math.min(far, math.max(a, b))
				end
			end
			if near >= 0 and near <= far and near <= best then
				best, hit = near, part
			end
		end
		return if hit then { Instance = hit, Position = origin + direction * best, Distance = direction.Magnitude * best } else nil
	end,
	GetPartBoundsInBox = function(self, box, size, params)
		need(box, "CFrame", "GetPartBoundsInBox")
		local fake = { CFrame = box, Size = size }
		local half, found = halfExtents(fake), {}
		for _, part in allowed(params, if params then {} else partsOf(self)) do
			local gap, reach = part.Position - box.Position, halfExtents(part) + half
			if math.abs(gap.X) < reach.X and math.abs(gap.Y) < reach.Y and math.abs(gap.Z) < reach.Z then
				table.insert(found, part)
			end
		end
		return found
	end,
}
methods.Workspace = {
	GetServerTimeNow = function()
		return clock.epoch + clock.now
	end,
}
defaults.Camera = { ViewportSize = Vector2.new(1280, 720) }

-- Postać i gracze -------------------------------------------------------------------

events("Humanoid", { "Died", "HealthChanged", "StateChanged", "Running", "Jumping", "Touched" })
defaults.Humanoid = { Health = 100, MoveDirection = Vector3.zero, Sit = false, PlatformStand = false, FloorMaterial = Enum.Material.Plastic }
getters.Humanoid = {
	RootPart = function(self)
		return self.Parent and self.Parent:FindFirstChild("HumanoidRootPart")
	end,
}
setters.Humanoid = {
	Health = function(self, value)
		if rec(self).dead then
			value = 0
		end
		I.raw(self, "Health", math.clamp(value, 0, self.MaxHealth))
	end,
}
afterSet.Humanoid = {
	Health = function(self, value)
		I.fire(self, "HealthChanged", value)
		if value <= 0 and not rec(self).dead and self.Parent then
			rec(self).dead = true
			I.fire(self, "Died")
		end
	end,
	MaxHealth = function(self, value)
		if self.Health > value then
			self.Health = value
		end
	end,
}
methods.Humanoid = {
	SetStateEnabled = function() end,
	ChangeState = function(self, state)
		if state == Enum.HumanoidStateType.Dead then
			self.Health = 0
		end
	end,
	TakeDamage = function(self, amount)
		self.Health -= amount
	end,
	UnequipTools = function() end,
}

events("Players", { "PlayerAdded", "PlayerRemoving" })
methods.Players = {
	GetPlayers = function(self)
		local list = {}
		for _, child in rec(self).children do
			if rec(child).class == "Player" then
				table.insert(list, child)
			end
		end
		return list
	end,
	GetPlayerByUserId = function(self, id)
		need(id, "number", "GetPlayerByUserId")
		return find(self:GetPlayers(), function(p)
			return p.UserId == id
		end)
	end,
	GetPlayerFromCharacter = function(self, character)
		return find(self:GetPlayers(), function(p)
			return p.Character == character
		end)
	end,
}
events("Player", { "CharacterAdded", "CharacterRemoving", "CharacterAppearanceLoaded", "Idled", "Chatted" })
afterSet.Player = {
	Character = function(self, value, old)
		if old then
			I.fire(self, "CharacterRemoving", old)
		end
		if value then
			I.fire(self, "CharacterAdded", value)
		end
	end,
}

-- Interfejs i wejście ------------------------------------------------------------------

events("GuiObject", { "InputBegan", "InputChanged", "InputEnded", "MouseEnter", "MouseLeave", "SelectionGained", "SelectionLost" })
events("GuiButton", { "Activated", "MouseButton1Click", "MouseButton1Down", "MouseButton1Up" })
defaults.GuiObject = { Font = Enum.Font.Unknown }
getters.GuiBase2d = {
	-- Uproszczenie: bez UIListLayout, UIGridLayout, UIPadding i ograniczeń rozmiaru.
	AbsoluteSize = function(self)
		local r = rec(self)
		if r.info.isA.LayerCollector then
			return if r.parent and rec(r.parent).class == "PlayerGui" then workspaceCamera(self).ViewportSize else Vector2.zero
		elseif not r.info.isA.GuiObject or not r.parent or not rec(r.parent).info.isA.GuiBase2d then
			return Vector2.zero
		end
		local outer, size = r.parent.AbsoluteSize, self.Size
		return Vector2.new(outer.X * size.X.Scale + size.X.Offset, outer.Y * size.Y.Scale + size.Y.Offset)
	end,
}
function workspaceCamera(inst): any
	local at = inst
	while rec(at).parent do
		at = rec(at).parent
	end
	return if rec(at).class == "DataModel" then at:GetService("Workspace").CurrentCamera else { ViewportSize = Vector2.zero }
end

events("UserInputService", {
	"InputBegan", "InputChanged", "InputEnded", "LastInputTypeChanged", "JumpRequest", "WindowFocused", "WindowFocusReleased",
	"GamepadConnected", "GamepadDisconnected", "TouchStarted", "TouchMoved", "TouchEnded",
})
defaults.UserInputService = {
	TouchEnabled = false,
	KeyboardEnabled = true,
	MouseEnabled = true,
	GamepadEnabled = false,
	PreferredInput = Enum.PreferredInput.KeyboardAndMouse,
	MouseBehavior = Enum.MouseBehavior.Default,
	MouseIconEnabled = true,
}
methods.UserInputService = {
	GetLastInputType = function()
		return Enum.UserInputType.MouseMovement
	end,
	IsKeyDown = function(_, key)
		if I.enumOf(key) ~= "KeyCode" then
			error("IsKeyDown: oczekiwano Enum.KeyCode", 2)
		end
		return false
	end,
	IsMouseButtonPressed = function(_, button)
		if I.enumOf(button) ~= "UserInputType" then
			error("IsMouseButtonPressed: oczekiwano Enum.UserInputType", 2)
		end
		return false
	end,
	-- Test może ustawić peer.mouseDelta; ruch liczy się przez jedną klatkę.
	GetMouseDelta = function()
		return clock.peer.mouseDelta or Vector2.zero
	end,
}
defaults.GuiService = { ReducedMotionEnabled = false, PreferredTransparency = 1, MenuIsOpen = false }
methods.GuiService = {
	GetGuiInset = function()
		return Vector2.new(0, 58), Vector2.zero
	end,
	Select = function(self, parent)
		need(parent, "Instance", "GuiService:Select")
		if not rec(parent).info.isA.GuiObject and not rec(parent).info.isA.LayerCollector then
			error("GuiService:Select: oczekiwano elementu GUI", 2)
		end
		I.raw(self, "SelectedObject", find(I.descendants(parent), function(item)
			return rec(item).info.isA.GuiButton and item.Selectable and item.Visible
		end))
	end,
	IsTenFootInterface = function()
		return false
	end,
}
events("GuiService", { "MenuOpened", "MenuClosed" })
methods.StarterGui = {
	SetCoreGuiEnabled = function(_, kind, enabled)
		need(kind, "EnumItem", "SetCoreGuiEnabled")
		need(enabled, "boolean", "SetCoreGuiEnabled")
	end,
	-- Prawdziwe SetCore potrafi rzucić błędem tuż po starcie; atrapa zawsze przyjmuje.
	SetCore = function(_, name)
		need(name, "string", "SetCore")
	end,
}

-- Usługi --------------------------------------------------------------------------------

events("RunService", { "Heartbeat", "Stepped", "RenderStepped", "PreRender", "PreAnimation", "PreSimulation", "PostSimulation" })
local function clientOnly(name: string)
	return function(self)
		if clock.peer and clock.peer.isServer then
			error(`RunService.{name} działa tylko na kliencie`, 3)
		end
		return I.signal(self, name)
	end
end
getters.RunService = { RenderStepped = clientOnly("RenderStepped"), PreRender = clientOnly("PreRender") }
methods.RunService = {
	IsServer = function()
		return clock.peer.isServer
	end,
	IsClient = function()
		return not clock.peer.isServer
	end,
	IsStudio = function()
		return false
	end,
	BindToRenderStep = function(self, name, priority, callback)
		need(name, "string", "BindToRenderStep")
		need(priority, "number", "BindToRenderStep")
		need(callback, "function", "BindToRenderStep")
		if clock.peer.isServer then
			error("BindToRenderStep działa tylko na kliencie", 2)
		end
		table.insert(clock.peer.renderSteps, { name = name, priority = priority, callback = callback })
		table.sort(clock.peer.renderSteps, function(a, b)
			return a.priority < b.priority
		end)
	end,
	UnbindFromRenderStep = function(_, name)
		for i, bound in clock.peer.renderSteps do
			if bound.name == name then
				table.remove(clock.peer.renderSteps, i)
				return
			end
		end
		error(`UnbindFromRenderStep: nie ma "{name}"`, 2)
	end,
}
methods.Debris = {
	AddItem = function(_, item, seconds)
		need(item, "Instance", "AddItem")
		clock.after(clock.peer, seconds or 10, function()
			I.destroy(item)
		end)
	end,
}
-- Dźwięk wczytuje się chwilę i gra w wirtualnym czasie. Długości można podać w M.soundSeconds[id].
events("Sound", { "Ended", "Loaded" })
types.soundSeconds = {} :: { [string]: number }
types.brokenAssets = {} :: { [string]: boolean }
local LOAD_SECONDS = 0.3
local function soundLoaded(self): boolean
	local r = rec(self)
	return self.SoundId ~= "" and not types.brokenAssets[self.SoundId] and clock.now >= (r.setAt or r.madeAt or 0) + LOAD_SECONDS
end
local function soundLength(self): number
	return if soundLoaded(self) then types.soundSeconds[self.SoundId] or 2.5 else 0
end
local function soundPosition(self): number
	local r = rec(self)
	local position = r.position or 0
	if not r.playing then
		return position
	end
	local length = types.soundSeconds[self.SoundId] or 2.5
	position += math.max(0, clock.now - math.max(r.since, (r.setAt or r.madeAt or 0) + LOAD_SECONDS)) * self.PlaybackSpeed
	if position >= length then
		if self.Looped then
			return position % length
		end
		r.playing, r.position = false, 0
		I.fire(self, "Ended", self.SoundId)
		return 0
	end
	return position
end
local function soundSet(self, position: number, playing: boolean)
	local r = rec(self)
	r.madeAt = r.madeAt or clock.now
	r.position, r.playing, r.since = position, playing, clock.now
end
defaults.Sound = { PlaybackLoudness = 0 }
getters.Sound = {
	IsLoaded = soundLoaded,
	TimeLength = soundLength,
	TimePosition = soundPosition,
	IsPlaying = function(self)
		soundPosition(self)
		return rec(self).playing == true and rec(self).parent ~= nil
	end,
	IsPaused = function(self)
		soundPosition(self)
		return rec(self).playing ~= true
	end,
}
setters.Sound = {
	TimePosition = function(self, value)
		soundSet(self, value, rec(self).playing == true)
	end,
}
afterSet.Sound = {
	SoundId = function(self)
		rec(self).setAt = clock.now
	end,
}
methods.Sound = {
	Play = function(self)
		if not rec(self).parent then
			error("[ATRAPA] Sound:Play() na dźwięku poza drzewem nic nie zagra", 2)
		end
		soundSet(self, 0, true)
	end,
	Stop = function(self)
		soundSet(self, 0, false)
	end,
	Pause = function(self)
		soundSet(self, soundPosition(self), false)
	end,
	Resume = function(self)
		soundSet(self, soundPosition(self), true)
	end,
}
methods.AssetService = {
	CreateMeshPartAsync = function(_, content, options)
		need(options, "table", "CreateMeshPartAsync")
		clock.task.wait(LOAD_SECONDS)
		return I.new("MeshPart")
	end,
}
methods.ContentProvider = {
	PreloadAsync = function(_, list, callback)
		need(list, "table", "PreloadAsync")
		local ids = {}
		for _, item in list do
			if type(item) == "string" then
				table.insert(ids, item)
			else
				need(item, "Instance", "PreloadAsync")
				for _, each in I.descendants(item, { item }) do
					if rec(each).info.isA.Sound and each.SoundId ~= "" then
						table.insert(ids, each.SoundId)
					end
				end
			end
		end
		clock.task.wait(LOAD_SECONDS)
		for _, id in ids do
			if callback then
				callback(id, if types.brokenAssets[id] then Enum.AssetFetchStatus.Failure else Enum.AssetFetchStatus.Success)
			end
		end
	end,
}
methods.SoundService = { PlayLocalSound = function() end }
methods.Trail = { Clear = function() end }
methods.ParticleEmitter = { Emit = function() end, Clear = function() end }

local function mix(from: any, to: any, alpha: number): any
	if type(from) == "number" then
		return from + (to - from) * alpha
	elseif typeof(from) == "boolean" or alpha >= 1 then
		return to
	end
	return from:Lerp(to, alpha)
end

events("TweenBase", { "Completed" })
methods.TweenService = {
	Create = function(_, inst, tweenInfo, goals)
		need(inst, "Instance", "TweenService:Create")
		if getmetatable(tweenInfo :: any) == nil or getmetatable(tweenInfo :: any).__type ~= "TweenInfo" then
			error("TweenService:Create: oczekiwano TweenInfo", 2)
		end
		for name, goal in goals do
			if not rec(inst).info.props[name] then
				error(`TweenService:Create: {rec(inst).class} nie ma {name}`, 2)
			end
			I.check(inst, name, goal)
		end
		local tween = I.new("Tween")
		rec(tween).tween = { inst = inst, info = tweenInfo, goals = goals, run = 0 }
		return tween
	end,
}
-- Uproszczenie: każda krzywa jest liniowa; Repeat i Reverses nie są wspierane.
methods.TweenBase = {
	Play = function(self)
		local t = rec(self).tween
		if t.info.RepeatCount ~= 0 or t.info.Reverses then
			error("[ATRAPA] tween z powtórzeniami nie jest wspierany", 2)
		end
		t.run += 1
		local run, start, from = t.run, clock.now + t.info.DelayTime, {}
		for name in t.goals do
			from[name] = t.inst[name]
		end
		clock.task.spawn(function()
			repeat
				clock.task.wait()
				if t.run ~= run then
					return
				end
				local alpha = math.clamp((clock.now - start) / math.max(t.info.Time, 1e-6), 0, 1)
				for name, goal in t.goals do
					t.inst[name] = mix(from[name], goal, alpha)
				end
			until alpha >= 1
			I.fire(self, "Completed", Enum.PlaybackState.Completed)
		end)
	end,
	Cancel = function(self)
		rec(self).tween.run += 1
		I.fire(self, "Completed", Enum.PlaybackState.Cancelled)
	end,
}

-- Zapis, sklep i nazwy graczy ---------------------------------------------------------------

methods.HttpService = {
	GenerateGUID = function(_, wrap)
		local id = string.format("%08X-0000-4000-8000-%012X", math.random(0, 2 ^ 31 - 1), math.random(0, 2 ^ 31 - 1))
		return if wrap == false then id else `\{{id}}`
	end,
}

-- Dane przeżywają World.start, żeby test mógł wrócić na „inny serwer”.
types.saves = {} :: { [string]: { [string]: any } }
types.saveCalls = {} :: { [string]: number }
types.data = { published = true, fails = false }
local BUDGET_CAP = 100
local function budget(kind: any): any
	local owner = clock.peer
	owner.budgets = owner.budgets or {}
	local name = kind.Name
	local b = owner.budgets[name] or { left = 60, at = clock.now }
	owner.budgets[name] = b
	b.left = math.min(BUDGET_CAP, b.left + (clock.now - b.at) * (if string.find(name, "Sorted") then 5 else 60) / 60)
	b.at = clock.now
	return b
end

-- Kopia, która przepuszcza tylko to, co naprawdę zapisze DataStore.
local function savable(value: any, path: string): any
	local kind = type(value)
	if kind == "string" or kind == "boolean" then
		return value
	elseif kind == "number" then
		if value ~= value or math.abs(value) == math.huge then
			error(`DataStore: {path} = {value}`, 0)
		end
		return value
	elseif kind ~= "table" or getmetatable(value) ~= nil then
		return error(`DataStore: {path}: Cannot store {typeof(value)} in data store`, 0)
	end
	local result, count = {}, 0
	for key, item in value do
		count += 1
		if type(key) ~= "string" and not (type(key) == "number" and #value > 0) then
			error(`DataStore: {path}: klucz {tostring(key)}`, 0)
		end
		result[key] = savable(item, `{path}.{key}`)
	end
	if #value > 0 and count ~= #value then
		error(`DataStore: {path}: mieszane klucze`, 0)
	end
	return result
end

local function openStore(class: string)
	return function(self, name, scope)
		need(name, "string", class)
		if clock.peer == nil or not clock.peer.isServer then
			error("DataStore can't be accessed from client", 2)
		elseif not types.data.published then
			error("You must publish this place to the web to access DataStore.", 2)
		elseif #name == 0 or #name > 50 or scope ~= nil then
			error(`{class}: zła nazwa`, 2)
		end
		local r = rec(self)
		r.stores = r.stores or {}
		local key = `{class}/{name}`
		if not r.stores[key] then
			local store = I.new(class)
			store.Name = name
			rec(store).saveKey = key
			types.saves[key] = types.saves[key] or {}
			r.stores[key] = store
		end
		return r.stores[key]
	end
end

local function request(self, kind: any, what: string)
	types.saveCalls[what] = (types.saveCalls[what] or 0) + 1
	local b = budget(kind)
	while b.left < 1 do -- Roblox ustawia prośby w kolejce
		clock.task.wait(0.5)
		b = budget(kind)
	end
	b.left -= 1
	clock.task.wait(0.1)
	if types.data.fails then
		error(`502: API Services rejected request with error ({what} {self.Name})`, 0)
	end
	return types.saves[rec(self).saveKey]
end

methods.DataStoreService = {
	GetDataStore = openStore("DataStore"),
	GetOrderedDataStore = openStore("OrderedDataStore"),
	GetRequestBudgetForRequestType = function(_, kind)
		if I.enumOf(kind) ~= "DataStoreRequestType" then
			error("GetRequestBudgetForRequestType: oczekiwano DataStoreRequestType", 2)
		end
		return math.floor(budget(kind).left)
	end,
}
methods.GlobalDataStore = {
	UpdateAsync = function(self, key, change)
		need(key, "string", "UpdateAsync")
		need(change, "function", "UpdateAsync")
		if #key == 0 or #key > 50 then
			error("UpdateAsync: zły klucz", 2)
		end
		local ordered = rec(self).class == "OrderedDataStore"
		local kind = if ordered then Enum.DataStoreRequestType.SetIncrementSortedAsync else Enum.DataStoreRequestType.UpdateAsync
		local data = request(self, kind, if ordered then "ordered" else "update")
		local old = data[key]
		local thread = coroutine.create(change)
		local ok, value, users = coroutine.resume(thread, if old == nil then nil else savable(old, key))
		if not ok then
			error(value, 0)
		elseif coroutine.status(thread) ~= "dead" then
			error("UpdateAsync: Callbacks cannot yield", 0)
		elseif value == nil then
			return nil
		elseif ordered and (type(value) ~= "number" or value % 1 ~= 0) then
			error("OrderedDataStore: wartość musi być liczbą całkowitą", 0)
		elseif users ~= nil and (type(users) ~= "table" or type(users[1]) ~= "number") then
			error("UpdateAsync: userIds musi być tablicą liczb", 0)
		end
		data[key] = savable(value, key)
		return savable(value, key)
	end,
}
methods.OrderedDataStore = {
	GetSortedAsync = function(self, ascending, size)
		need(ascending, "boolean", "GetSortedAsync")
		if type(size) ~= "number" or size < 1 or size > 100 then
			error("GetSortedAsync: pagesize od 1 do 100", 2)
		end
		local list = {}
		for key, value in request(self, Enum.DataStoreRequestType.GetSortedAsync, "sorted") do
			table.insert(list, { key = key, value = value })
		end
		table.sort(list, function(a, b)
			return if ascending then a.value < b.value else a.value > b.value
		end)
		local pages = I.new("DataStorePages")
		rec(pages).page = table.move(list, 1, math.min(size, #list), 1, {})
		return pages
	end,
}
defaults.Pages = { IsFinished = true }
methods.Pages = {
	GetCurrentPage = function(self)
		return rec(self).page
	end,
}
types.policy = { ArePaidRandomItemsRestricted = false } :: { [string]: any }
methods.PolicyService = {
	GetPolicyInfoForPlayerAsync = function(_, player)
		need(player, "Instance", "GetPolicyInfoForPlayerAsync")
		clock.task.wait(0.2)
		return table.clone(types.policy)
	end,
}
methods.UserService = {
	GetUserInfosByUserIdsAsync = function(_, ids)
		need(ids, "table", "GetUserInfosByUserIdsAsync")
		clock.task.wait(0.1)
		local infos = {}
		for _, id in ids do
			need(id, "number", "GetUserInfosByUserIdsAsync")
			table.insert(infos, { Id = id, Username = "user" .. id, DisplayName = "User " .. id, HasVerifiedBadge = false })
		end
		return infos
	end,
}

I.callbacks.MarketplaceService = { ProcessReceipt = true }
events("MarketplaceService", { "PromptProductPurchaseFinished", "PromptGamePassPurchaseFinished" })
methods.MarketplaceService = {
	PromptProductPurchase = function(self, player, id)
		need(player, "Instance", "PromptProductPurchase")
		need(id, "number", "PromptProductPurchase")
		if not rec(player).info.isA.Player then
			error("PromptProductPurchase: oczekiwano gracza", 2)
		end
		local r = rec(self)
		r.prompts = r.prompts or {}
		table.insert(r.prompts, { player = player, id = id })
	end,
}
defaults.UserGameSettings = { GamepadCameraSensitivity = 1, MouseSensitivity = 1 }
methods.UserGameSettings = {
	GetCameraYInvertValue = function()
		return 1
	end,
}
types.UserSettings = function()
	return {
		GetService = function(_, name)
			if name ~= "UserGameSettings" then
				error(`'{name}' is not a valid Service name`, 2)
			end
			local peer = clock.peer
			peer.gameSettings = peer.gameSettings or I.new("UserGameSettings")
			return peer.gameSettings
		end,
	}
end

-- Typy, których Lune nie ma ------------------------------------------------------------------

local function record(typeName: string, fields: { [string]: any }, checked: { [string]: string }): any
	return setmetatable({}, {
		__type = typeName,
		__index = function(_, key)
			if fields[key] == nil then
				error(`{key} nie istnieje w {typeName}`, 2)
			end
			return fields[key]
		end,
		__newindex = function(_, key, value)
			local kind = checked[key]
			if not kind then
				error(`{key} nie istnieje w {typeName} albo jest tylko do odczytu`, 2)
			elseif typeof(value) ~= kind then
				error(`{typeName}.{key}: oczekiwano {kind}`, 2)
			end
			fields[key] = value
		end,
	})
end

types.TweenInfo = {
	new = function(time, style, direction, count, reverses, delayTime)
		if (time ~= nil and type(time) ~= "number") or (style ~= nil and I.enumOf(style) ~= "EasingStyle") or (direction ~= nil and I.enumOf(direction) ~= "EasingDirection") then
			error("TweenInfo.new: złe argumenty", 2)
		end
		return record("TweenInfo", {
			Time = time or 1,
			EasingStyle = style or Enum.EasingStyle.Quad,
			EasingDirection = direction or Enum.EasingDirection.Out,
			RepeatCount = count or 0,
			Reverses = reverses or false,
			DelayTime = delayTime or 0,
		}, {})
	end,
}
local filter = { FilterType = "EnumItem", FilterDescendantsInstances = "table", CollisionGroup = "string", RespectCanCollide = "boolean" }
local function filterDefaults(): { [string]: any }
	return { FilterType = Enum.RaycastFilterType.Exclude, FilterDescendantsInstances = {}, CollisionGroup = "Default", RespectCanCollide = false }
end
types.RaycastParams = {
	new = function()
		local fields, checked = filterDefaults(), table.clone(filter)
		fields.IgnoreWater, checked.IgnoreWater = false, "boolean"
		return record("RaycastParams", fields, checked)
	end,
}
types.OverlapParams = {
	new = function()
		local fields, checked = filterDefaults(), table.clone(filter)
		fields.MaxParts, checked.MaxParts = 0, "number"
		return record("OverlapParams", fields, checked)
	end,
}
-- Inne liczby niż w Robloxie, ale powtarzalne.
types.Random = {
	new = function(seed: number?)
		local state = (seed or 12345) % 2147483647 + 1
		local function roll(): number
			state = state * 48271 % 2147483647
			return state / 2147483647
		end
		return record("Random", {
			NextNumber = function(_, low, high)
				return (low or 0) + roll() * ((high or 1) - (low or 0))
			end,
			NextInteger = function(_, low, high)
				if low % 1 ~= 0 or high % 1 ~= 0 or low > high then
					error("NextInteger: zły zakres", 2)
				end
				return low + math.floor(roll() * (high - low + 1))
			end,
			Shuffle = function(_, list)
				for i = #list, 2, -1 do
					local j = 1 + math.floor(roll() * i)
					list[i], list[j] = list[j], list[i]
				end
			end,
		}, {})
	end,
}

return types
