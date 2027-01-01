--!strict
--!native
--!optimize 2
-- Enemy models: rigid MeshParts moved by pose data. No Humanoid, Animator or joints, so 120 of them stay cheap.
-- Clips are baked once into tables of model-space CFrames (30 per second) and shared by all rigs of a kind.
local AssetService = game:GetService("AssetService")
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Catalog = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("EnemyCatalog")) :: { [string]: any }

local FPS = 30
local MAX_FLASHES = 8
local ONCE_FADE, LOOP_FADE = 0.08, 0.2
local DEGREES = math.pi / 180 / 40 -- angles are stored in 1/40 degree

type Clip = { dur: number, frames: number, loop: boolean, events: { [string]: number }, poses: { { CFrame } } }
type Kind = { key: string, height: number, big: boolean, parts: { any }, raw: any, clips: { [string]: Clip }, template: Model?, loading: boolean, failed: string? }

local kinds: { [string]: Kind } = {}
local highlights: { Highlight } = {}
local highlightCount = 0

local EnemyRig = {}
EnemyRig.__index = EnemyRig

-- Clips -----------------------------------------------------------------------

local CODES = table.create(256, 0)
for i = 1, 64 do
	CODES[string.byte("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", i)] = i - 1
end

local function decode(text: string): (buffer, number)
	local length = #text // 4 * 3
	local out = buffer.create(length)
	local at = 0
	for i = 1, #text, 4 do
		local a, b, c, d = string.byte(text, i, i + 3)
		local value = CODES[a] * 262144 + CODES[b] * 4096 + (CODES[c] or 0) * 64 + (CODES[d] or 0)
		buffer.writeu8(out, at, value // 65536)
		buffer.writeu8(out, at + 1, value // 256 % 256)
		buffer.writeu8(out, at + 2, value % 256)
		at += 3
	end
	return out, length - (if string.sub(text, -2) == "==" then 2 elseif string.sub(text, -1) == "=" then 1 else 0)
end

local function bake(kind: Kind, name: string): Clip?
	local ready = kind.clips[name]
	if ready then
		return ready
	end
	local source = kind.raw.clips[name]
	if not source then
		return nil
	end
	local parts, frames, posScale = kind.parts, source.frames, kind.raw.posScale
	local data, length = decode(source.data)
	local tracks: { { CFrame } } = {}
	local at = 0
	while at < length do
		local segment, count = buffer.readu8(data, at) + 1, buffer.readu16(data, at + 1)
		at += 3
		local track = table.create(frames + 1)
		local f0, rx0, ry0, rz0, px0, py0, pz0 = 0, 0, 0, 0, 0, 0, 0
		for key = 1, count do
			local f = buffer.readu16(data, at)
			local rx = buffer.readi16(data, at + 2) * DEGREES
			local ry = buffer.readi16(data, at + 4) * DEGREES
			local rz = buffer.readi16(data, at + 6) * DEGREES
			local px = buffer.readi16(data, at + 8) * posScale
			local py = buffer.readi16(data, at + 10) * posScale
			local pz = buffer.readi16(data, at + 12) * posScale
			at += 14
			if key == 1 then
				track[f + 1] = CFrame.new(px, py, pz) * CFrame.fromOrientation(rx, ry, rz)
			else
				for frame = f0 + 1, f do
					local x = (frame - f0) / (f - f0)
					track[frame + 1] = CFrame.new(px0 + (px - px0) * x, py0 + (py - py0) * x, pz0 + (pz - pz0) * x)
						* CFrame.fromOrientation(rx0 + (rx - rx0) * x, ry0 + (ry - ry0) * x, rz0 + (rz - rz0) * x)
				end
			end
			f0, rx0, ry0, rz0, px0, py0, pz0 = f, rx, ry, rz, px, py, pz
		end
		tracks[segment] = track
	end
	local poses = table.create(frames + 1)
	for frame = 1, frames + 1 do
		local joints, pose = table.create(#parts), table.create(#parts)
		for i, part in parts do
			local joint = if part.parent == 0 then part.joint else joints[part.parent] * part.joint
			local track = tracks[i]
			if track then
				joint *= track[frame]
			end
			joints[i] = joint
			pose[i] = joint * part.offset
		end
		poses[frame] = pose
	end
	local clip = { dur = source.dur, frames = frames, loop = source.loop, events = source.events, poses = poses }
	kind.clips[name] = clip
	return clip
end

-- Models ----------------------------------------------------------------------

local function getKind(key: string): Kind?
	local kind = kinds[key]
	if kind then
		return kind
	end
	local entry = Catalog[key]
	local clips = script.Parent and script.Parent:FindFirstChild("EnemyClips")
	local module = clips and clips:FindFirstChild(key)
	if not entry or not module then
		return nil
	end
	local parts = {}
	for i, part in entry.parts do
		local pivot = Vector3.new(part.pivot.x, part.pivot.y, part.pivot.z)
		local center = Vector3.new(part.center.x, part.center.y, part.center.z)
		local parent = if part.parent > 0 then entry.parts[part.parent].pivot else vector.zero
		parts[i] = {
			name = part.name,
			parent = part.parent,
			joint = CFrame.new(pivot - Vector3.new(parent.x, parent.y, parent.z)),
			offset = CFrame.new(center - pivot),
			size = Vector3.new(part.size.x, part.size.y, part.size.z),
			mesh = part.mesh,
			texture = part.texture,
			glow = part.glow,
		}
	end
	local new: Kind = {
		key = key, height = entry.height, big = entry.height > 10, parts = parts, raw = (require :: any)(module),
		clips = {}, template = nil, loading = false, failed = nil,
	}
	kinds[key] = new
	return new
end

local function buildTemplate(kind: Kind)
	kind.loading = true
	local model = Instance.new("Model")
	model.Name = kind.key
	local made: { [number]: MeshPart } = {}
	local waiting, problem = #kind.parts, nil :: string?
	for i, info in kind.parts do
		task.spawn(function()
			local ok, result
			for attempt = 1, 3 do
				ok, result = pcall(function()
					return (AssetService :: any):CreateMeshPartAsync(Content.fromUri(`rbxassetid://{info.mesh}`), {
						CollisionFidelity = Enum.CollisionFidelity.Box,
						RenderFidelity = if kind.big then Enum.RenderFidelity.Automatic else Enum.RenderFidelity.Performance,
					})
				end)
				if ok then
					break
				end
				task.wait(attempt)
			end
			if ok and result then
				local part = result :: MeshPart
				part.Name = info.name
				part.Size = info.size
				part.Anchored = true
				part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
				part.CastShadow = kind.big and not info.glow
				if info.glow then
					part.Material = Enum.Material.Neon
					part.Color = Color3.fromRGB(info.glow[1], info.glow[2], info.glow[3])
				else
					part.Material = Enum.Material.SmoothPlastic
					part.Color = Color3.new(1, 1, 1)
					part.TextureID = `rbxassetid://{info.texture}`
				end
				made[i] = part
			else
				problem = tostring(result)
			end
			waiting -= 1
		end)
	end
	while waiting > 0 do
		task.wait()
	end
	if problem then
		kind.failed = problem
		kind.loading = false
		warn(`EnemyRig: {kind.key} did not load: {problem}`)
		return
	end
	for i in kind.parts do
		made[i].Parent = model
	end
	model.PrimaryPart = made[1]
	pcall(ContentProvider.PreloadAsync, ContentProvider, model:GetChildren())
	for _, name in { "idle", "walk", "attack", "hit", "death", "spawn" } do
		bake(kind, name)
		if kind.big then
			task.wait()
		end
	end
	kind.template = model
	kind.loading = false
end

-- Loads a kind ahead of time. Yields; true when it can be used.
function EnemyRig.load(key: string): boolean
	local kind = getKind(key)
	if not kind then
		return false
	end
	if not kind.template and not kind.loading and not kind.failed then
		buildTemplate(kind)
	end
	while kind.loading do
		task.wait()
	end
	return kind.template ~= nil
end

-- True once the kind can be drawn without waiting.
function EnemyRig.ready(key: string): boolean
	local kind = getKind(key)
	return kind ~= nil and kind.template ~= nil
end

-- nil while the model is still loading (ask again later); throws when it cannot be used at all.
function EnemyRig.new(key: string): any
	local kind = getKind(key)
	if not kind then
		error(`no model for {key}`)
	end
	assert(kind)
	if kind.failed then
		error(kind.failed)
	end
	local template = kind.template
	if not template then
		if not kind.loading then
			task.spawn(buildTemplate, kind)
		end
		return nil
	end
	local model = template:Clone()
	local parts, byName = table.create(#kind.parts), {}
	for i, info in kind.parts do
		local part = model:FindFirstChild(info.name) :: BasePart
		parts[i] = part
		byName[info.name] = part
	end
	local self = setmetatable({
		key = key, kind = kind, height = kind.height, model = model, parts = parts, byName = byName,
		clip = bake(kind, "idle") :: Clip, clipName = "idle", time = 0, rate = 1, hitAt = 0, tempo = 0.93 + math.random() * 0.14,
		current = table.create(#parts, CFrame.identity) :: { CFrame }, from = nil :: { CFrame }?, fade = 0, fadeLength = 0.1,
		root = CFrame.identity, highlight = nil :: Highlight?,
	}, EnemyRig)
	self:reset()
	return self
end

-- Starts a clip. lead = seconds until its "hit" moment, so that the blow lands with the server's telegraph.
function EnemyRig.play(self: any, name: string, lead: number?)
	local clip = bake(self.kind, name) or bake(self.kind, "attack")
	if not clip or (clip.loop and self.clip == clip) then
		return
	end
	self.from = table.clone(self.current)
	self.fadeLength = (if clip.loop then LOOP_FADE else ONCE_FADE) * (if self.kind.big then 1.8 else 1)
	self.fade = self.fadeLength
	if name == "spawn" or name == "intro" then
		self.from = nil
	end
	self.clip, self.clipName = clip, name
	self.time = if clip.loop then math.random() * clip.dur else 0
	self.rate, self.hitAt = 1, 0
	local hit = clip.events.hit
	if lead and hit and lead > 0.05 then
		self.rate = math.clamp(hit / lead, 0.35, 3)
		self.hitAt = hit
		-- Too short a warning for the whole wind-up: start later in the clip.
		self.time = math.max(0, hit - lead * self.rate)
	end
end

function EnemyRig.pose(self: any, root: CFrame, dt: number, parts: { BasePart }, cframes: { CFrame })
	local clip: Clip = self.clip
	local time = self.time + dt * (if self.time < self.hitAt then self.rate elseif clip.loop then self.tempo else 1)
	if clip.loop then
		time %= clip.dur
	elseif time > clip.dur then
		time = clip.dur
	end
	self.time, self.root = time, root
	local exact = time / clip.dur * clip.frames
	local first = math.min(exact // 1, clip.frames - 1)
	local part = exact - first
	local a, b = clip.poses[first + 1], clip.poses[first + 2]
	local current, own, from = self.current, self.parts, self.from
	local count = #parts
	if from then
		self.fade -= dt
		local x = 1 - math.max(self.fade, 0) / self.fadeLength
		x = x * x * (3 - 2 * x)
		for i, item in own do
			local pose = from[i]:Lerp(a[i]:Lerp(b[i], part), x)
			current[i] = pose
			parts[count + i] = item
			cframes[count + i] = root * pose
		end
		if self.fade <= 0 then
			self.from = nil
		end
	else
		for i, item in own do
			local pose = a[i]:Lerp(b[i], part)
			current[i] = pose
			parts[count + i] = item
			cframes[count + i] = root * pose
		end
	end
end

-- Moments of a clip, for effects: rig:events("intro").burst
function EnemyRig.events(self: any, name: string): { [string]: number }
	local source = self.kind.raw.clips[name]
	return if source then source.events else {}
end

function EnemyRig.flash(self: any, on: boolean)
	local highlight: Highlight? = self.highlight
	if on and not highlight then
		highlight = table.remove(highlights)
		if not highlight then
			if highlightCount >= MAX_FLASHES then
				return
			end
			highlightCount += 1
			local new = Instance.new("Highlight")
			new.FillColor = Color3.new(1, 1, 1)
			new.FillTransparency = 0.3
			new.OutlineTransparency = 1
			new.DepthMode = Enum.HighlightDepthMode.Occluded
			new.Parent = Workspace.Terrain -- outlives the folders that the renderer clears
			highlight = new
		end
		assert(highlight)
		highlight.Adornee = self.model
		highlight.Enabled = true
		self.highlight = highlight
	elseif not on and highlight then
		highlight.Enabled = false
		highlight.Adornee = nil
		self.highlight = nil
		table.insert(highlights, highlight)
	end
end

function EnemyRig.reset(self: any)
	self:flash(false)
	self.clip, self.clipName = bake(self.kind, "idle"), "idle"
	self.time, self.rate, self.hitAt, self.from, self.fade = math.random() * self.clip.dur, 1, 0, nil, 0
	for i, pose in self.clip.poses[1] do
		self.current[i] = pose
	end
end

function EnemyRig.destroy(self: any)
	self:flash(false)
	self.model:Destroy()
end

return EnemyRig
