--!strict
-- Seven second boss entrance: camera, light, particles and the boss's own "intro" clip on one timeline.
-- One white impact image per intro, no strobing (photosensitivity).
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BossAura = require(script.Parent:WaitForChild("BossAura"))
local BossFx = require(script.Parent:WaitForChild("BossFx"))
local EnemyRig = require(script.Parent:WaitForChild("EnemyRig"))
local Catalog = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("EnemyCatalog")) :: any
local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")) :: any

local STEP = "SwarmBossCutscene"
local BURST, ROAR, CARD, LENGTH = 3.2, 3.35, 5.55, 7
local BLACK, WHITE = Color3.new(), Color3.new(1, 1, 1)

type Rock = { part: Part, from: Vector3, speed: Vector3, spin: Vector3, born: number, life: number }
type Wave = { disc: BossFx.Disc, born: number, life: number, size: number, hold: boolean }

local BossIntro = {}
local stopCurrent: (() -> ())? = nil

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end
local function easeOut(x: number): number
	return 1 - (1 - math.clamp(x, 0, 1)) ^ 3
end
local function span(t: number, a: number, b: number): number
	return math.clamp((t - a) / (b - a), 0, 1)
end
local function mix(a: number, b: number, x: number): number
	return a + (b - a) * x
end

local function buildGui(theme: BossFx.Theme, key: string)
	local player = Players.LocalPlayer
	local gui = Instance.new("ScreenGui")
	gui.Name = "BossIntro"
	gui.IgnoreGuiInset, gui.ResetOnSpawn, gui.DisplayOrder = true, false, 50
	local function bar(top: boolean): Frame
		local frame = Instance.new("Frame")
		frame.BackgroundColor3, frame.BorderSizePixel = BLACK, 0
		frame.AnchorPoint = Vector2.new(0, if top then 0 else 1)
		frame.Position, frame.Size = UDim2.fromScale(0, if top then 0 else 1), UDim2.fromScale(1, 0)
		frame.Parent = gui
		return frame
	end
	local top, bottom = bar(true), bar(false)
	local flash = Instance.new("Frame")
	flash.Size, flash.BorderSizePixel, flash.BackgroundTransparency = UDim2.fromScale(1, 1), 0, 1
	flash.BackgroundColor3, flash.ZIndex = theme.hot, 5
	flash.Parent = gui
	local card = Instance.new("CanvasGroup")
	card.AnchorPoint, card.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.81)
	card.Size, card.BackgroundTransparency, card.GroupTransparency = UDim2.fromScale(0.8, 0.17), 1, 1
	card.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Parent = card
	local plate = Instance.new("Frame")
	plate.AnchorPoint, plate.Position, plate.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.42), UDim2.fromScale(1, 0.62)
	plate.BackgroundColor3, plate.BorderSizePixel = theme.dark, 0
	plate.Parent = card
	local fade = Instance.new("UIGradient")
	fade.Transparency = BossFx.sequence({ { 0, 1 }, { 0.25, 0.15 }, { 0.75, 0.15 }, { 1, 1 } })
	fade.Parent = plate
	local function text(value: string, y: number, h: number, color: Color3, font: string, stroke: number): TextLabel
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency, label.TextScaled = 1, true
		label.AnchorPoint, label.Position, label.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, y), UDim2.fromScale(0.9, h)
		label.Text, label.TextColor3 = value, color
		label.FontFace = Font.new(`rbxasset://fonts/families/{font}.json`, Enum.FontWeight.Heavy)
		local line = Instance.new("UIStroke")
		line.Thickness, line.Color, line.LineJoinMode = stroke, BLACK, Enum.LineJoinMode.Round
		line.Parent = label
		label.Parent = card
		return label
	end
	local name = text(theme.title, 0.42, 0.62, WHITE, "FredokaOne", 5)
	local shine = Instance.new("UIGradient")
	shine.Rotation = 90
	shine.Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(0.45, theme.hot), ColorSequenceKeypoint.new(1, theme.main) })
	shine.Parent = name
	text(theme.epithet, 0.88, 0.2, theme.hot, "Montserrat", 3)
	local wave = 0
	for _, arena in Config.Arenas do
		for number, boss in arena.bosses do
			if boss == key then
				wave = number
			end
		end
	end
	if wave > 0 then
		text(if wave == 100 then "FINAL BOSS" else "BOSS", 0.05, 0.17, theme.second, "Montserrat", 3)
	end
	gui.Parent = player:WaitForChild("PlayerGui")
	return { gui = gui, top = top, bottom = bottom, flash = flash, card = card, scale = scale }
end

function BossIntro.play(key: string, ground: CFrame, options: any?): () -> ()
	if stopCurrent then
		stopCurrent()
	end
	local settings = options or {}
	local clock = settings.clock or os.clock -- tests can hold the picture still
	local started = clock() - (settings.elapsed or 0)
	if not EnemyRig.load(key) then
		error(`no model for {key}`)
	end
	local rig = EnemyRig.new(key)
	assert(rig, "model not ready")
	local player = Players.LocalPlayer
	local camera = Workspace.CurrentCamera :: Camera
	local theme = BossFx.theme(key)
	local glow = theme.glow
	local quality = BossFx.quality()
	local calm = GuiService.ReducedMotionEnabled
	local shaking = BossFx.shakeAllowed() and not calm
	local height: number = rig.height
	local scale = height / 14
	local origin = ground.Position
	local floor = CFrame.new(origin)
	local folder = Instance.new("Folder")
	folder.Name = "BossIntro"
	folder.Parent = Workspace
	rig.model.Parent = folder
	rig:play("intro")
	local events = rig:events("intro")
	local savedType, savedView, savedCFrame = camera.CameraType, camera.FieldOfView, camera.CFrame
	player:SetAttribute("Cinematic", true)
	local ui = buildGui(theme, key)

	-- Light and lens
	local grade = BossFx.effect("ColorCorrectionEffect", { Name = "BossGrade" })
	local bloom = BossFx.effect("BloomEffect", { Name = "BossBloom", Intensity = 0.4, Size = 24, Threshold = 1.2 })
	local lens = BossFx.effect("DepthOfFieldEffect", { Name = "BossLens", FarIntensity = 0, NearIntensity = 0, InFocusRadius = height, FocusDistance = height })

	-- Standing effects
	local core = BossFx.part(folder, Vector3.new(height * 0.5, height * 0.8, height * 0.5), floor * CFrame.new(0, height * 0.45, 0))
	local base = BossFx.part(folder, Vector3.new(height * 1.1, 0.4, height * 1.1), floor * CFrame.new(0, 0.3, 0))
	local dome = BossFx.part(folder, Vector3.one * height * 2.4, floor * CFrame.new(0, height * 0.5, 0))
	local light = BossFx.light(core, theme.main:Lerp(WHITE, 0.7 * (1 - math.min(glow, 1))), 60, 0)
	local lamp = BossFx.part(folder, Vector3.one, floor)
	local fill = BossFx.light(lamp, theme.hot:Lerp(WHITE, 0.6), height * 2, 0) -- the boss, not the buildings behind him
	local rune = BossFx.disc(folder, "rune", floor * CFrame.new(0, 0.2, 0), 1, theme.main, 2.6 * glow)
	local rune2 = BossFx.disc(folder, "rune", floor * CFrame.new(0, 0.26, 0), 1, theme.second, 2 * glow)
	local gather = BossFx.emitter(dome, "star", theme.hot, theme.main, {
		Enabled = false, Rate = 130 * quality, Shape = Enum.ParticleEmitterShape.Sphere, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward, Lifetime = NumberRange.new(0.7, 1), Speed = NumberRange.new(height * 1.1, height * 1.4),
		Size = BossFx.sequence({ { 0, 0 }, { 0.3, scale * 1.3 }, { 1, 0 } }), Orientation = Enum.ParticleOrientation.VelocityParallel,
	})
	local fuel = BossFx.emitter(base, theme.fuel, theme.main, theme.dark, {
		Enabled = false, Rate = 60 * quality * theme.fuelRate, Lifetime = NumberRange.new(0.8, 1.4), Speed = NumberRange.new(10 * scale, 20 * scale),
		Size = if theme.fuel == "shard" then BossFx.sequence({ { 0, 0 }, { 0.3, scale * 2, scale }, { 1, 0 } }) else BossFx.sequence({ { 0, scale * 2 }, { 0.3, scale * 5, scale }, { 1, scale } }),
	})
	local dust = BossFx.emitter(base, "smoke", theme.rock, theme.dark, {
		Enabled = false, Rate = 0, Lifetime = NumberRange.new(0.9, 1.8), Speed = NumberRange.new(16 * scale, 34 * scale), Drag = 3, SpreadAngle = Vector2.new(85, 85),
		Size = BossFx.sequence({ { 0, scale * 2 }, { 1, scale * 8 } }), LightEmission = 0, LightInfluence = 0.6,
	})
	local sparks = BossFx.emitter(core, "star", theme.hot, theme.main, {
		Enabled = false, Rate = 0, Lifetime = NumberRange.new(0.5, 1.2), Speed = NumberRange.new(30 * scale, 75 * scale), Drag = 2.5, SpreadAngle = Vector2.new(180, 180),
		Size = BossFx.sequence({ { 0, scale * 2.2 }, { 1, 0 } }), Acceleration = Vector3.new(0, -30, 0),
	})
	local accent = BossFx.emitter(core, if theme.extra == "bolt" then "glow" else theme.extra, theme.hot, theme.main, {
		Enabled = false, Rate = 26 * quality, Lifetime = NumberRange.new(0.8, 1.5), Speed = NumberRange.new(10 * scale, 24 * scale), SpreadAngle = Vector2.new(180, 180),
		Size = BossFx.sequence({ { 0, scale * 0.5 }, { 0.5, scale * 2 }, { 1, 0 } }),
	})
	local footPoint, skyPoint = BossFx.attachment(base), BossFx.attachment(base, Vector3.new(0, 220, 0))
	local tones = ColorSequence.new(theme.hot, theme.main)
	local pillar = BossFx.beam(footPoint, skyPoint, "beam", tones, 0, 0, -3, 60)
	local halo = BossFx.beam(footPoint, skyPoint, "beam", ColorSequence.new(theme.main, theme.second), 0, 0, -1.4, 90)
	halo.Transparency = NumberSequence.new(0.55)
	-- Thin rays rising from the edge of the circle
	local rays: { { beam: Beam, a: Attachment, b: Attachment } } = {}
	for i = 1, if quality > 0.6 then 8 else 4 do
		local a, b = BossFx.attachment(base), BossFx.attachment(base)
		table.insert(rays, { beam = BossFx.beam(a, b, "beam", tones, 0, 0, -4, 30), a = a, b = b })
	end
	local bolts: { { beam: Beam, a: Attachment, b: Attachment, next: number } } = {}
	if theme.extra == "bolt" or theme.fuel == "smoke" then
		for _ = 1, if quality > 0.6 then 5 else 2 do
			local a, b = BossFx.attachment(core), BossFx.attachment(core)
			local beam = BossFx.beam(a, b, "bolt", tones, scale * 3, scale * 2, 0, height * 1.4)
			beam.Enabled = false
			table.insert(bolts, { beam = beam, a = a, b = b, next = 0 })
		end
	end
	local silhouette = Instance.new("Highlight")
	silhouette.Adornee, silhouette.FillColor, silhouette.OutlineColor = rig.model, BLACK, theme.main
	silhouette.FillTransparency, silhouette.OutlineTransparency = 1, 1
	silhouette.DepthMode = Enum.HighlightDepthMode.Occluded
	silhouette.Parent = folder

	local rocks: { Rock }, waves: { Wave } = {}, {}
	local trauma, kick, now = 0, 0, 0
	local parts: { BasePart }, frames: { CFrame } = {}, {}

	local function cue(name: string, position: Vector3?)
		if settings.onCue then
			task.spawn(settings.onCue, name, position or origin)
		end
	end
	local function throwRocks(count: number, power: number)
		for _ = 1, math.ceil(count * quality) do
			local turn, size = math.random() * 6.28, (0.4 + math.random() ^ 2 * 1.8) * scale
			local out = Vector3.new(math.cos(turn), 0, math.sin(turn))
			local part = BossFx.part(folder, Vector3.new(size, size * 0.8, size * 1.1), floor, theme.rock:Lerp(BLACK, math.random() * 0.35), Enum.Material.Slate)
			table.insert(rocks, { part = part, from = origin + out * height * (0.25 + math.random() * 0.3), speed = out * power * (6 + math.random() * 18) + Vector3.new(0, power * (22 + math.random() * 34), 0), spin = Vector3.new(math.random(), math.random(), math.random()) * 9, born = now, life = 2.4 })
		end
	end
	local function shockwave(size: number, seconds: number, color: Color3, delay: number?)
		table.insert(waves, { disc = BossFx.disc(folder, "shock", floor * CFrame.new(0, 0.35 + #waves * 0.03, 0), 0.1, color, 3 * glow), born = now + (delay or 0), life = seconds, size = size, hold = false })
	end
	local function impact(power: number, big: boolean)
		trauma = math.min(1, trauma + 0.55 * power)
		dust:Emit(math.ceil(26 * power * quality))
		throwRocks(12 * power, 0.75 + 0.35 * power)
		shockwave(height * 3.4 * power, 0.7, theme.hot)
		if big then
			shockwave(height * 4.6 * power, 1.1, theme.main, 0.12)
			local crack = BossFx.disc(folder, "crack", floor * CFrame.new(0, 0.16, 0) * CFrame.Angles(0, math.random() * 6.28, 0), height * 2.2 * power, theme.main, 2.4)
			table.insert(waves, { disc = crack, born = now, life = 3.4, size = height * 2.2 * power, hold = true })
		end
	end

	local fired: { [string]: boolean } = {}
	local function once(name: string, at: number?): boolean
		if at and now >= at and not fired[name] then
			fired[name] = true
			return now - at < 0.4 -- a late start skips what is already over
		end
		return false
	end
	local headPart: BasePart = rig.byName.Head or rig.byName.HeadM or rig.byName.Chest or rig.parts[1]
	local auraOn, finished = false, false
	local lens0 = camera.CFrame -- where this cutscene put the camera last frame
	local seed = math.random() * 100

	-- Street lamps and signs that stand right in front of the lens are hidden for the moment.
	local hidden: { [BasePart]: boolean } = {}
	local nextLook = 0
	local around = OverlapParams.new()
	around.FilterType = Enum.RaycastFilterType.Exclude
	local function clearView(eye: Vector3, target: Vector3)
		local reach = (target - eye).Magnitude * 0.6
		local found: { [BasePart]: boolean } = {}
		for _, part in Workspace:GetPartBoundsInBox(CFrame.lookAt(eye, target) * CFrame.new(0, 0, -reach / 2), Vector3.new(reach * 1.3, reach * 0.8, reach), around) do
			-- buildings and everything that lies on the floor stay
			if math.max(part.Size.X, part.Size.Y, part.Size.Z) < height * 1.5 and part.Position.Y > origin.Y + 2 then
				found[part] = true
				part.LocalTransparencyModifier = 1
			end
		end
		for part in hidden do
			if not found[part] then
				part.LocalTransparencyModifier = 0
			end
		end
		hidden = found
	end

	local function finish()
		if finished then
			return
		end
		finished = true
		if stopCurrent == finish then
			stopCurrent = nil
		end
		RunService:UnbindFromRenderStep(STEP)
		pcall(BossAura.detach, rig)
		for part in hidden do
			part.LocalTransparencyModifier = 0
		end
		for _, effect in { grade, bloom, lens, ui.gui } do
			effect:Destroy()
		end
		pcall(rig.destroy, rig)
		folder:Destroy()
		camera.CameraType, camera.FieldOfView = savedType, savedView
		player:SetAttribute("Cinematic", false)
	end
	stopCurrent = finish

	-- Keep the camera out of walls.
	local sight = RaycastParams.new()
	sight.FilterType = Enum.RaycastFilterType.Exclude
	local ignore: { Instance } = { folder }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	sight.FilterDescendantsInstances = ignore
	around.FilterDescendantsInstances = ignore

	local side = theme.side
	-- Long bosses (the hound) carry the head far in front of their centre: move the whole shot there and step back.
	local lead, face = 0, Vector3.one * height * 0.25 -- face: size of the head
	for _, part in Catalog[key].parts do
		if part.name == headPart.Name then
			face = part.size
			lead = math.max(0, (part.size.Z / 2 - part.center.Z) / height - 0.35)
		end
	end
	local ahead, away = Vector3.new(0, 0, -lead * 0.75), 1 + lead * 0.45
	-- The camera circles only as far as no building comes between it and the boss.
	local function orbit(x: number, turn: number): Vector3
		local angle = -side * mix(0.35, 0.35 + 1.35 * turn, x)
		local far = mix(1.45, 1.6, x)
		return Vector3.new(math.sin(angle) * far, mix(0.12, 0.4, x), -math.cos(angle) * far)
	end
	local room: number? = nil
	local function orbitRoom(): number
		local free = 0
		local target = ground:PointToWorldSpace(Vector3.new(0, 0.46, 0) * height)
		for i = 1, 8 do
			local eye = ground:PointToWorldSpace(orbit(i / 8, 1) * height)
			-- both flanks count too, or a corner could cover half of him
			local flank = (eye - target):Cross(Vector3.yAxis).Unit * height * 0.4
			local blocked = false
			for _, offset in { Vector3.zero, flank, -flank } do
				if Workspace:Raycast(target + offset, eye - target - offset * 0.8, sight) then
					blocked = true
					break
				end
			end
			if blocked then
				break
			end
			free = i / 8
		end
		return free
	end
	local function framed(t: number): (Vector3, Vector3, number)
		-- positions in the boss's frame: -Z is in front of him, units are his height
		local head = ground:PointToObjectSpace(headPart.Position) / height
		if t < 2.6 then
			local x = smooth(span(t, 0, 2.6))
			local angle = side * mix(0.75, 0.3, x)
			local far = mix(1.75, 1.15, x)
			return Vector3.new(math.sin(angle) * far, mix(0.16, 0.1, x), -math.cos(angle) * far), Vector3.new(0, mix(0.32, math.max(head.Y * 0.85, 0.35), x), 0), mix(60, 50, x)
		elseif t < BURST then
			local x = easeOut(span(t, 2.6, BURST))
			-- in front of the face, wherever it points, a little from below
			local far = (math.max(face.Y, face.X * 0.6) * mix(2, 1.55, x) + face.Z / 2) / height
			local facing = ground:VectorToObjectSpace(headPart.CFrame.LookVector)
			facing = (facing + Vector3.new(side * 0.22, -0.55, -0.35)).Unit
			local eye = head + facing * far
			return Vector3.new(eye.X, math.max(eye.Y, 0.06), eye.Z), head, mix(48, 42, x)
		elseif t < 4.2 then
			local x = span(t, ROAR, 4.2)
			local view = if t < ROAR then 45 elseif t < ROAR + 0.1 then mix(45, 85, span(t, ROAR, ROAR + 0.1)) else mix(85, 66, easeOut(span(t, ROAR + 0.1, ROAR + 0.7)))
			return Vector3.new(-side * 0.3, 0.07, -mix(1.05, 1.3, easeOut(x))), Vector3.new(0, 0.6, 0), view
		elseif t < 5.7 then
			local x = smooth(span(t, 4.2, 5.7))
			local turn = room or orbitRoom()
			room = turn
			return orbit(x, turn), Vector3.new(0, 0.46, 0), 64
		end
		local x = easeOut(span(t, 5.7, 6.7))
		return Vector3.new(side * 0.42, 0.13, -mix(1.35, 1.12, x)), Vector3.new(0, 0.56, 0), mix(62, 55, x)
	end

	local function shot(t: number): (Vector3, Vector3, number)
		local eye, look, view = framed(t)
		if lead > 0 and (t < 2.6 or t >= BURST) then
			return Vector3.new(eye.X * away, eye.Y, eye.Z * away) + ahead, look + ahead, view
		elseif lead > 0 then
			return look + (eye - look) * (1 + lead * 0.6), look, view
		end
		return eye, look, view
	end

	local function step(dt: number)
		now = clock() - started
		local t = now
		if t >= LENGTH - 0.02 or player:GetAttribute("Phase") == "Lobby" then
			finish()
			return
		end
		-- hold the pose on the impact image
		local pause = if t > BURST and t < ROAR then 0.25 else 1
		rig.time = if t < BURST then t elseif t < ROAR then BURST + (t - BURST) * pause else t
		if theme.stare and t >= 2.6 and t < BURST then
			rig.time = theme.stare + (t - 2.6) * 0.3 -- a pose that shows the face, hidden between two cuts
		end
		table.clear(parts)
		table.clear(frames)
		rig:pose(ground, 0, parts, frames)
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)

		if once("start", 0) then
			cue("boss_intro")
		end
		for name, at in events do
			if once("event_" .. name, at) then
				if string.sub(name, 1, 4) == "step" then
					trauma = math.min(1, trauma + 0.28)
					dust:Emit(math.ceil(10 * quality))
					throwRocks(3, 0.5)
					cue("boss_step")
				elseif name == "land" then
					impact(1, true)
					cue("boss_slam")
				elseif name == "signature" then
					impact(1.15, true)
					sparks:Emit(math.ceil(50 * quality))
					cue("boss_slam")
				elseif name == "rise" then
					impact(0.55, false)
					cue("boss_step")
				elseif name == "ignite" then
					sparks:Emit(math.ceil(60 * quality))
					kick = 1
					cue("boss_burst")
				elseif string.sub(name, 1, 6) == "whoosh" then
					kick = 1
					cue("boss_whoosh")
				end
			end
		end
		if once("gather", 0.8) then
			gather.Enabled = true
			cue("boss_charge")
		end
		if t >= 2.85 then
			gather.Enabled = false
		end
		if once("burst", BURST) then
			cue("boss_burst")
		end
		if once("roar", ROAR) then
			impact(1.5, true)
			shockwave(height * 6, 1.4, theme.second, 0.3)
			sparks:Emit(math.ceil(130 * quality))
			trauma = 1
			cue("boss_roar", headPart.Position)
		end
		if t > ROAR and not auraOn then
			auraOn = true
			fuel.Enabled, accent.Enabled = true, true
			BossAura.attach(rig)
		end
		if t > 5.9 then
			fuel.Rate, accent.Enabled = 20 * quality * theme.fuelRate, false
		end

		-- Energy: circle, rays and pillar
		local open, power = easeOut(span(t, 0.1, 1.5)), smooth(span(t, 0.8, 2.8))
		local gone = smooth(span(t, 5.2, 6.4))
		local wide = height * 1.9 * open * (1 + 0.5 * easeOut(span(t, ROAR, ROAR + 0.4)))
		rune.part.Size, rune2.part.Size = Vector3.new(wide, 0.05, wide), Vector3.new(wide * 0.62, 0.05, wide * 0.62)
		rune.part.CFrame = floor * CFrame.new(0, 0.2, 0) * CFrame.Angles(0, t * 0.5 + power * 2, 0)
		rune2.part.CFrame = floor * CFrame.new(0, 0.26, 0) * CFrame.Angles(0, -t * 0.9 - power * 3, 0)
		rune.image.ImageTransparency, rune2.image.ImageTransparency = gone, gone
		local quiet = t > 2.9 and t < ROAR
		local strength = glow * (if quiet then 0 elseif t < 2.9 then power * 0.35 else (1.9 - 0.9 * easeOut(span(t, ROAR, 4))) * (1 - gone))
		local pulse = 1 + 0.12 * math.sin(t * 34)
		pillar.Width0, pillar.Width1 = height * 0.42 * strength * pulse, height * 0.42 * strength * pulse
		halo.Width0, halo.Width1 = height * 1.1 * strength, height * 1.3 * strength
		for i, ray in rays do
			local turn = i / #rays * 6.283 + t * 0.8
			local out = Vector3.new(math.cos(turn), 0, math.sin(turn)) * wide * 0.47
			local rise = height * (0.35 + 0.5 * (math.sin(i * 7.3 + t * 5) * 0.5 + 0.5)) * (if quiet then 0 else power) * (1 - gone)
			ray.a.Position, ray.b.Position = out, out + Vector3.new(0, rise, 0)
			ray.beam.Width0, ray.beam.Width1 = scale * 1.3, 0
			ray.beam.Enabled = rise > 0.2 and (origin + out - lens0.Position).Magnitude > height * 0.95
		end
		for _, bolt in bolts do
			if t > bolt.next then
				local turn = math.random() * 6.28
				bolt.a.Position = Vector3.new(math.cos(turn) * height * 0.25, (math.random() - 0.3) * height * 0.7, math.sin(turn) * height * 0.25)
				bolt.b.Position = Vector3.new(math.cos(turn) * height * 0.95, -height * 0.42 + math.random() * height * 0.6, math.sin(turn) * height * 0.95)
				bolt.beam.Enabled = t > 1 and not quiet and t < 5.6 and math.random() < 0.6
				bolt.next = t + 0.07 + math.random() * 0.14
			end
		end
		light.Brightness = if quiet then 0.3 else (power * 4 + 5 * (1 - span(t, ROAR, 4.4)) * (if t > ROAR then 1 else 0)) * (1 - gone * 0.6) * glow * theme.lamp

		-- Rocks and rings
		for i = #rocks, 1, -1 do
			local rock = rocks[i]
			local age = t - rock.born
			local at = rock.from + rock.speed * age - Vector3.new(0, 48 * age * age, 0)
			if age > rock.life or at.Y < origin.Y - 3 then
				rock.part:Destroy()
				table.remove(rocks, i)
			else
				-- no rock between the camera and the boss, or right in front of the lens
				local seen, distance = lens0:PointToObjectSpace(at), (origin - lens0.Position).Magnitude
				local near = -seen.Z < distance and math.abs(seen.X) < -seen.Z * 0.32 + rock.part.Size.X
				rock.part.Transparency = if near or seen.Magnitude < distance * 0.6 then 1 else 0
				rock.part.CFrame = CFrame.new(at) * CFrame.Angles(rock.spin.X * age, rock.spin.Y * age, rock.spin.Z * age)
			end
		end
		for i = #waves, 1, -1 do
			local wave = waves[i]
			local x = (t - wave.born) / wave.life
			if x >= 1 then
				wave.disc.part:Destroy()
				table.remove(waves, i)
			elseif x > 0 then
				local size = if wave.hold then wave.size * easeOut(x * 9) else math.max(0.1, wave.size * easeOut(x))
				wave.disc.part.Size = Vector3.new(size, 0.05, size)
				wave.disc.image.ImageTransparency = if wave.hold then smooth((x - 0.55) / 0.45) else x ^ 1.6
			end
		end

		-- Picture
		local dim = smooth(span(t, 0, 0.8)) * (1 - smooth(span(t, ROAR, ROAR + 0.5)))
		local out = smooth(span(t, 6.3, LENGTH))
		local freeze = t >= BURST and t < ROAR
		grade.Saturation = if freeze then (if calm then -0.3 else -1) else mix(mix(0, -0.4, dim), 0.18, smooth(span(t, ROAR, 3.8)) * (1 - out))
		grade.Contrast = if freeze then (if calm then 0.1 else 0.6) else mix(0, 0.16, 1 - out)
		grade.Brightness = if freeze then 0 else -0.14 * dim
		grade.TintColor = WHITE:Lerp(theme.main:Lerp(WHITE, 0.95 - 0.17 * math.min(glow, 1)), (if t > ROAR then 1 - out else dim * 0.8))
		bloom.Intensity = math.max(0, mix(0.3, 0.9, power) + (if t > ROAR then 1.1 * (1 - span(t, ROAR, 4.1)) else 0) - 0.5 * out) * glow
		silhouette.FillColor = if freeze then WHITE else BLACK
		silhouette.FillTransparency = if freeze then (if calm then 0.6 else 0.05) else 1 - 0.72 * dim * (1 - 0.55 * smooth(span(t, 2.5, 2.75)))
		silhouette.OutlineTransparency = if freeze then 1 else 1 - 0.75 * power * (1 - smooth(span(t, 3.8, 5)))
		lens.NearIntensity, lens.FarIntensity = 0, if t > 2.6 and t < BURST then 0.55 else 0.12 * (1 - out)
		local shine = if t > ROAR then 1 - span(t, ROAR, ROAR + 0.22) else 0
		ui.flash.BackgroundTransparency = 1 - shine * (if calm then 0.15 else 0.5) * math.min(1, glow + 0.25)
		local letter = 0.11 * easeOut(span(t, 0, 0.5)) * (1 - out)
		ui.top.Size, ui.bottom.Size = UDim2.fromScale(1, letter), UDim2.fromScale(1, letter)
		if once("card", CARD) then
			trauma = math.min(1, trauma + 0.3)
			cue("boss_name")
		end
		local slam = span(t, CARD, CARD + 0.15)
		ui.card.Visible = slam > 0 and t < 6.95
		ui.card.GroupTransparency = 1 - slam * (1 - smooth(span(t, 6.65, 6.95)))
		ui.scale.Scale = mix(2.2, 1, slam ^ 2) + 0.05 * span(t, CARD + 0.15, LENGTH)

		-- Camera
		local at, look, view = shot(t)
		local eye = ground:PointToWorldSpace(at * height)
		local target = ground:PointToWorldSpace(look * height)
		eye = Vector3.new(eye.X, math.max(eye.Y, origin.Y + 1.2), eye.Z)
		local hit = Workspace:Raycast(target, eye - target, sight)
		if hit and (hit.Position - target).Magnitude > height * 0.55 and hit.Position.Y > origin.Y + 1 then
			eye = hit.Position + (target - eye).Unit * 1.5
		end
		if t >= nextLook then
			nextLook = t + 0.1
			clearView(eye, target)
		end
		-- Front light: follows the camera, so the face is never lost in the dark.
		lamp.CFrame = CFrame.new(eye:Lerp(target, 0.25) + Vector3.new(0, height * 0.3, 0))
		fill.Brightness = if freeze then 0 else theme.fill * mix(0.35, 1.3, smooth(span(t, 2.4, 3.6)))
		lens.FocusDistance = (target - eye).Magnitude
		trauma = math.max(0, trauma - dt * 0.75)
		if t > ROAR and t < 4.3 then
			trauma = math.max(trauma, 0.5)
		elseif t > 0.8 and t < 2.85 then
			trauma = math.max(trauma, 0.12 + 0.3 * power)
		elseif quiet then
			trauma = 0
		end
		kick = math.max(0, kick - dt * 4)
		local amount = if shaking then trauma * trauma else 0
		local function wobble(i: number): number
			return math.noise(seed + i * 9.7, t * 17) * 2 * amount
		end
		local frame = CFrame.lookAt(eye, target) * CFrame.Angles(math.rad(wobble(1) * 2.6), math.rad(wobble(2) * 2.6), math.rad(wobble(3) * 3)) * CFrame.new(wobble(4) * 0.4, wobble(5) * 0.4, 0)
		local back = smooth(span(t, 6.6, LENGTH))
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = if back > 0 then frame:Lerp(savedCFrame, back) else frame
		lens0 = frame
		camera.FieldOfView = mix(if calm then math.clamp(view, 50, 66) else view + kick * 5, savedView, back)
	end

	RunService:BindToRenderStep(STEP, Enum.RenderPriority.Camera.Value + 3, function(dt)
		local ok, problem = pcall(step, dt)
		if not ok then
			warn(`BossIntro: {problem}`)
			finish()
		end
	end)
	return finish
end

return BossIntro
