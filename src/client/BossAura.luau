--!strict
-- The lasting aura of a boss during the fight: ground rings, flames at the feet, accents, trails and light.
local RunService = game:GetService("RunService")

local BossFx = require(script.Parent:WaitForChild("BossFx"))

type Aura = { folder: Folder, rings: { any }, low: Part, body: Part, trails: { Trail }, light: PointLight, extras: { Instance }, link: RBXScriptConnection, born: number }

local auras: { [any]: Aura } = {}
local BossAura = {}

-- Two attachments across the longest side of a part.
function BossAura.trail(part: BasePart, theme: BossFx.Theme, seconds: number): (Trail, { Instance })
	local size = part.Size
	local axis = if size.Y >= size.X and size.Y >= size.Z then Vector3.yAxis elseif size.X >= size.Z then Vector3.xAxis else Vector3.zAxis
	local reach = axis * size / 2
	local a, b = BossFx.attachment(part, reach), BossFx.attachment(part, reach * -0.35)
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a, b
	trail.Color = ColorSequence.new(theme.hot, theme.main)
	trail.Transparency = BossFx.sequence({ { 0, 0.35 }, { 0.5, 0.7 }, { 1, 1 } })
	trail.LightEmission, trail.LightInfluence, trail.Brightness = 1, 0, 2
	trail.Lifetime, trail.MinLength, trail.FaceCamera = seconds, 0.2, false
	trail.Parent = part
	return trail, { a, b, trail }
end

function BossAura.attach(rig: any)
	BossAura.detach(rig)
	local theme = BossFx.theme(rig.key)
	local quality = BossFx.quality()
	local glow = theme.glow
	local height: number = rig.height
	local wide = height * 0.62
	local folder = Instance.new("Folder")
	folder.Name = "BossAura"
	folder.Parent = rig.model.Parent or workspace

	local rings = {
		{ disc = BossFx.disc(folder, "rune", CFrame.identity, wide * 2, theme.main, 1.6 * glow), spin = 0.35, lift = 0.14 },
		{ disc = BossFx.disc(folder, "shock", CFrame.identity, wide * 2.5, theme.second, 1.1 * glow), spin = -0.6, lift = 0.1 },
	}
	rings[1].disc.image.ImageTransparency = 0.3
	rings[2].disc.image.ImageTransparency = 0.55

	local low = BossFx.part(folder, Vector3.new(wide * 1.5, 0.4, wide * 1.5), CFrame.identity)
	local body = BossFx.part(folder, Vector3.new(wide * 0.9, height * 0.75, wide * 0.7), CFrame.identity)
	local scale = height / 14
	local small = BossFx.sequence({ { 0, scale * 1.2 }, { 0.3, scale * 2.6, scale * 0.6 }, { 1, scale * 0.5 } })
	if theme.fuel == "shard" then
		BossFx.emitter(low, "shard", theme.hot, theme.main, { Rate = 26 * quality, Size = BossFx.sequence({ { 0, 0 }, { 0.3, scale * 1.1, 0.4 }, { 1, 0 } }), Lifetime = NumberRange.new(1, 1.8), Speed = NumberRange.new(5 * scale, 9 * scale) })
	else
		BossFx.emitter(low, theme.fuel, theme.main, theme.dark, { Rate = 30 * quality * theme.fuelRate, Size = small, Lifetime = NumberRange.new(0.7, 1.2), Speed = NumberRange.new(4, 8) })
	end
	BossFx.emitter(low, "smoke", theme.dark, Color3.new(), { Rate = 9 * quality, Size = BossFx.sequence({ { 0, scale * 2 }, { 1, scale * 5 } }), Lifetime = NumberRange.new(1.2, 2), Speed = NumberRange.new(2, 4), LightEmission = 0, ZOffset = -2, Transparency = BossFx.sequence({ { 0, 1 }, { 0.2, 0.65 }, { 1, 1 } }) })
	BossFx.emitter(body, "star", theme.hot, theme.main, { Rate = 16 * quality, Size = BossFx.sequence({ { 0, 0 }, { 0.2, scale * 0.8, 0.3 }, { 1, 0 } }), Lifetime = NumberRange.new(0.6, 1.4), Speed = NumberRange.new(2, 7), Acceleration = Vector3.new(0, 6, 0) })
	if theme.extra == "skull" then
		BossFx.emitter(body, "skull", theme.main, theme.dark, { Rate = 3 * quality, Size = BossFx.sequence({ { 0, scale * 0.6 }, { 1, scale * 2.2 } }), Lifetime = NumberRange.new(1, 1.6), Speed = NumberRange.new(4, 7), Transparency = BossFx.sequence({ { 0, 1 }, { 0.3, 0.45 }, { 1, 1 } }) })
	elseif theme.extra == "shard" then
		BossFx.emitter(body, "shard", theme.hot, theme.main, { Rate = 8 * quality, Size = BossFx.sequence({ { 0, 0 }, { 0.4, scale * 0.9, 0.3 }, { 1, 0 } }), Lifetime = NumberRange.new(1, 1.6), Speed = NumberRange.new(3, 6) })
	end

	local extras: { Instance }, trails = {}, {}
	for _, name in theme.weapon do
		local part = rig.byName and rig.byName[name]
		if part then
			local trail, made = BossAura.trail(part, theme, 0.22)
			table.insert(trails, trail)
			for _, item in made do
				table.insert(extras, item)
			end
		end
	end
	local light = BossFx.light(body, theme.main:Lerp(Color3.new(1, 1, 1), 0.7 * (1 - math.min(glow, 1))), height * 1.6, 2.2 * glow * theme.lamp)

	-- Lightning for the electric bosses: short beams that jump around the body.
	local bolts: { { a: Attachment, b: Attachment, beam: Beam, untilTime: number } } = {}
	if theme.extra == "bolt" then
		for _ = 1, if quality > 0.6 then 3 else 1 do
			local a, b = BossFx.attachment(body), BossFx.attachment(body)
			table.insert(bolts, { a = a, b = b, beam = BossFx.beam(a, b, "bolt", ColorSequence.new(theme.hot, theme.main), scale * 1.6, scale * 1.1, 0, height), untilTime = 0 })
		end
	end

	local aura: Aura
	aura = {
		folder = folder, rings = rings, low = low, body = body, trails = trails, light = light, extras = extras, born = os.clock(),
		link = RunService.PreRender:Connect(function()
			local root: CFrame = rig.root
			local age = os.clock() - aura.born
			local ground = CFrame.new(root.Position)
			local open = 1 - (1 - math.min(age / 0.6, 1)) ^ 3
			for i, ring in rings do
				local size = wide * (if i == 1 then 2 else 2.5) * open * (1 + 0.035 * math.sin(age * 3 + i))
				ring.disc.part.Size = Vector3.new(size, 0.05, size)
				ring.disc.part.CFrame = ground * CFrame.new(0, ring.lift, 0) * CFrame.Angles(0, age * ring.spin, 0)
			end
			low.CFrame = ground * CFrame.new(0, 0.3, 0)
			body.CFrame = ground * CFrame.new(0, height * 0.45, 0)
			light.Brightness = (2.2 + 0.6 * math.sin(age * 5)) * glow * theme.lamp
			for _, bolt in bolts do
				if age > bolt.untilTime then
					local up, turn = (math.random() - 0.5) * height * 0.8, math.random() * 6.28
					bolt.a.Position = Vector3.new(math.cos(turn) * wide * 0.7, up, math.sin(turn) * wide * 0.6)
					turn += 0.6 + math.random()
					bolt.b.Position = Vector3.new(math.cos(turn) * wide * 0.8, up + (math.random() - 0.5) * height * 0.5, math.sin(turn) * wide * 0.7)
					bolt.beam.Enabled = math.random() < 0.55
					bolt.untilTime = age + 0.12 + math.random() * 0.25
				end
			end
		end),
	}
	auras[rig] = aura
end

function BossAura.detach(rig: any)
	local aura = auras[rig]
	if not aura then
		return
	end
	auras[rig] = nil
	aura.link:Disconnect()
	for _, item in aura.extras do
		item:Destroy()
	end
	aura.folder:Destroy()
end

return BossAura
