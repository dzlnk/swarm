--!strict
-- Miecze i zbroje wszystkich graczy oraz ruch cięcia. Wszystko powstaje tylko na tym
-- kliencie: części są przyspawane do postaci, a ręka i tułów poruszane po animacjach.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Items = require(Shared:WaitForChild("Items"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

local REFRESH_SECONDS = 0.2
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local FIRE = "rbxasset://textures/particles/fire_main.dds"

local BLEND_SECONDS = 0.055 -- z poprzedniej pozy do cięcia
local RETURN_SECONDS = 0.24
local HOLD_EXTRA = 0.14 -- tyle po czasie następnego ciosu ręka jeszcze czeka
local CARRY_WEIGHT = 0.7 -- ile z pozy trzymania miecza, reszta to zwykła animacja
local CARRY_BLADE = math.rad(15)

-- Kolejne cięcia. Kąty w stopniach: `from`/`to` w poziomie (+ = prawa strona),
-- `high`/`low` w pionie, `tilt` przechyla łuk światła.
type Slash = { from: number, to: number, high: number, low: number, tilt: number }
local SLASHES: { Slash } = {
	{ from = 68, to = -38, high = 32, low = -24, tilt = 20 },
	{ from = -42, to = 66, high = -18, low = 16, tilt = 13 },
	{ from = 72, to = -40, high = 4, low = -6, tilt = 3 },
	{ from = -40, to = 68, high = 34, low = -22, tilt = -19 },
}

-- Bogactwo efektu rośnie z rzadkością (Items.Rarities[].order).
type Tier = {
	width: number,
	glow: number, -- przezroczystość poświaty łuku
	arcs: number,
	trail: number,
	sparks: number, -- iskry z ostrza podczas cięcia, na sekundę
	ambient: number, -- iskry z ostrza cały czas, na sekundę
	light: number,
}
local TIERS: { Tier } = {
	{ width = 0.9, glow = 0.72, arcs = 1, trail = 0.1, sparks = 0, ambient = 0, light = 0 },
	{ width = 1.4, glow = 0.5, arcs = 1, trail = 0.13, sparks = 0, ambient = 0, light = 0 },
	{ width = 1.9, glow = 0.38, arcs = 2, trail = 0.16, sparks = 60, ambient = 2, light = 0 },
	{ width = 2.4, glow = 0.26, arcs = 2, trail = 0.19, sparks = 110, ambient = 7, light = 0.9 },
	{ width = 3, glow = 0.16, arcs = 2, trail = 0.23, sparks = 170, ambient = 12, light = 1.5 },
}

-- Kolory żywiołów; pozostałe przedmioty świecą kolorem swojej rzadkości.
local ELEMENTS: { [string]: { { number } } } = {
	wood = { { 235, 235, 240 }, { 205, 185, 150 } },
	iron = { { 240, 245, 255 }, { 170, 185, 205 } },
	steel = { { 245, 250, 255 }, { 150, 190, 235 } },
	butcher = { { 255, 150, 130 }, { 205, 40, 45 } },
	toxic = { { 215, 255, 120 }, { 80, 225, 50 } },
	plague = { { 200, 255, 140 }, { 150, 70, 230 } },
	frost = { { 230, 250, 255 }, { 90, 195, 255 } },
	glacier = { { 220, 245, 255 }, { 50, 140, 255 } },
	yeti = { { 255, 255, 255 }, { 130, 190, 255 } },
	aurora = { { 130, 255, 210 }, { 175, 95, 255 } },
	lava = { { 255, 225, 110 }, { 255, 95, 25 } },
	demon = { { 255, 120, 130 }, { 190, 20, 60 } },
	hellfire = { { 255, 240, 130 }, { 255, 70, 10 } },
	apocalypse = { { 255, 190, 120 }, { 255, 30, 80 } },
}
local FIERY = { lava = true, hellfire = true, apocalypse = true, demon = true, dragon = true, overlord = true }

-- R6: który kawałek długiej części odpowiada części R15 (środek i wysokość jako ułamki).
local R6: { [string]: { limb: string, middle: number, height: number } } = {
	Head = { limb = "Head", middle = 0, height = 1 },
	UpperTorso = { limb = "Torso", middle = 0.1, height = 0.8 },
	LowerTorso = { limb = "Torso", middle = -0.4, height = 0.2 },
	UpperArm = { limb = " Arm", middle = 0.27, height = 0.46 },
	LowerArm = { limb = " Arm", middle = -0.16, height = 0.4 },
	Hand = { limb = " Arm", middle = -0.43, height = 0.14 },
	UpperLeg = { limb = " Leg", middle = 0.27, height = 0.46 },
	LowerLeg = { limb = " Leg", middle = -0.16, height = 0.4 },
	Foot = { limb = " Leg", middle = -0.43, height = 0.14 },
}

-- Silniki R6/R15 to Motor6D, a w nowszych postaciach AnimationConstraint.
type Joint = {
	object: any,
	c0: CFrame, -- same obroty
	c1: CFrame,
	base: CFrame, -- co dała animacja
	written: CFrame?,
	from: CFrame, -- poza w chwili startu cięcia
	last: CFrame,
}
type Arc = { a0: Attachment, a1: Attachment, glow: Beam, core: Beam, delay: number, flip: number }
type View = {
	player: Player,
	character: Model,
	root: BasePart,
	humanoid: Humanoid,
	signature: string,
	limbs: { BasePart },
	model: Model,
	extras: { Instance }, -- to, co wisi na HumanoidRootPart
	joints: { [string]: Joint },
	r6: boolean,
	grip: Weld?,
	gripAt: Vector3,
	flip: CFrame, -- kosa ma ostrze po drugiej stronie niż tasak
	trail: Trail?,
	sparks: ParticleEmitter?,
	arcs: { Arc },
	tier: Tier,
	hidden: { [BasePart]: number },
	-- Cięcie
	age: number, -- sekundy od startu; math.huge = nic się nie dzieje
	index: number,
	slashSeconds: number,
	holdSeconds: number,
	reach: number,
	half: number, -- połowa kąta łuku, radiany
	blade: number, -- kąt ostrza w dłoni
	bladeFrom: number,
}

local GearView = {}

local started = false
local lite = false
local views: { [Player]: View } = {}

local function rgb(color: { number }): Color3
	return Color3.fromRGB(color[1], color[2], color[3])
end

local function rarityOf(id: string): any
	local item = Items.ById[id]
	return (Items.Rarities :: any)[if item then item.rarity else "common"]
end

local function colorsOf(id: string): (Color3, Color3)
	local own = ELEMENTS[id]
	if own then
		return rgb(own[1]), rgb(own[2])
	end
	local color = rgb(rarityOf(id).color)
	return color:Lerp(Color3.new(1, 1, 1), 0.55), color
end

-- Pozy ---------------------------------------------------------------------
-- Układ tułowia: X w prawo, Y w górę, -Z do przodu. Ręka zwisa wzdłuż swojego -Y.

local function armRotation(direction: Vector3, back: Vector3): CFrame
	local y = -direction.Unit
	local x = y:Cross(back).Unit
	return CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y))
end

-- progress 0..1 -> obrót ramienia, zgięcie łokcia, kąt ostrza w dłoni, skręt i pochylenie tułowia.
function GearView.slashPose(index: number, progress: number): (CFrame, number, number, number, number)
	local slash = SLASHES[index]
	local side = math.rad(slash.from + (slash.to - slash.from) * progress)
	local up = math.rad(slash.high + (slash.low - slash.high) * progress)
	local sign = if slash.to > slash.from then 1 else -1
	local direction = Vector3.new(math.sin(side) * math.cos(up), math.sin(up), -math.cos(side) * math.cos(up))
	-- Tył dłoni idzie w stronę ruchu, więc ostrze najpierw zostaje z tyłu, a potem wyprzedza rękę.
	local arm = armRotation(direction, Vector3.new(math.cos(side), 0, math.sin(side)) * sign)
	local middle = math.sin(progress * math.pi)
	local elbow = math.rad(34 - 26 * middle)
	local blade = math.rad(58 + 62 * progress)
	local twist = math.rad(-sign * (-20 + 46 * progress))
	return arm, elbow, blade, twist, math.rad(-4 - 9 * middle)
end

-- Miecz odchylony na zewnątrz: zza pleców musi być go widać.
local CARRY_ARM = armRotation(Vector3.new(0.3, -0.94, -0.1), Vector3.new(-0.68, 0, 0.73))
local CARRY_ELBOW = CFrame.Angles(math.rad(28), 0, 0)

-- Ustawienie rękojeści w dłoni: ostrze (+Y modelu) od przodu dłoni ku przedłużeniu ręki.
function GearView.gripRotation(blade: number): CFrame
	local s, c = math.sin(blade), math.cos(blade)
	return CFrame.fromMatrix(Vector3.zero, Vector3.new(0, -c, s), Vector3.new(0, -s, -c), Vector3.new(1, 0, 0))
end

local function easeOut(t: number): number
	return 1 - (1 - math.clamp(t, 0, 1)) ^ 2.4
end

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

local function read(joint: Joint): CFrame
	local current = joint.object.Transform
	-- Gdy animacja akurat nic nie zapisała, widzimy własny wynik z poprzedniej klatki.
	if current ~= joint.written then
		joint.base = current
	end
	return joint.base
end

local function write(joint: Joint, value: CFrame)
	joint.last = value
	joint.object.Transform = value
	joint.written = joint.object.Transform
end

local function absolute(joint: Joint, rotation: CFrame): CFrame
	return joint.c0:Inverse() * rotation * joint.c1
end

local function pose(view: View, dt: number)
	view.age += dt
	if view.humanoid.Health <= 0 or not view.root.Parent then
		return
	end
	local joints = view.joints
	local age = view.age
	local holdEnd = view.holdSeconds
	local swinging = age < holdEnd + RETURN_SECONDS
	local blend = smooth(age / BLEND_SECONDS)
	local leave = smooth((age - holdEnd) / RETURN_SECONDS)

	local arm, elbow, blade, twist, lean = CARRY_ARM, 0, CARRY_BLADE, 0, 0
	if swinging then
		-- Po cięciu ręka jeszcze lekko dopływa, żeby nie zastygła.
		local after = math.max(0, age - view.slashSeconds)
		arm, elbow, blade, twist, lean =
			GearView.slashPose(view.index, easeOut(age / view.slashSeconds) + 0.08 * (1 - math.exp(-6 * after)))
	end

	local function finish(joint: Joint, rest: CFrame, target: CFrame)
		if not swinging then
			write(joint, rest)
			return
		end
		local value = if blend < 1 then joint.from:Lerp(target, blend) else target
		write(joint, if leave > 0 then value:Lerp(rest, leave) else value)
	end

	local shoulder = joints.RightShoulder
	if shoulder and view.grip then
		local rest = read(shoulder):Lerp(absolute(shoulder, CARRY_ARM), CARRY_WEIGHT)
		finish(shoulder, rest, absolute(shoulder, arm))
		local elbowJoint = joints.RightElbow
		if elbowJoint then
			local restElbow = read(elbowJoint):Lerp(absolute(elbowJoint, CARRY_ELBOW), CARRY_WEIGHT)
			finish(elbowJoint, restElbow, absolute(elbowJoint, CFrame.Angles(elbow, 0, 0)))
		end
		local wrist = joints.RightWrist
		if wrist then
			finish(wrist, read(wrist), CFrame.identity)
		end
		local angle = CARRY_BLADE
		if swinging then
			angle = view.bladeFrom + (blade - view.bladeFrom) * blend
			angle += (CARRY_BLADE - angle) * leave
		end
		if angle ~= view.blade then
			view.blade = angle
			view.grip.C0 = CFrame.new(view.gripAt) * GearView.gripRotation(angle) * view.flip
		end
	end

	-- Tułów, głowa i lewa ręka tylko dokładają się do animacji.
	local function add(joint: Joint?, extra: CFrame)
		if joint then
			local base = read(joint)
			if swinging then
				finish(joint, base, joint.c0:Inverse() * extra * joint.c0 * base)
			elseif joint.written and base ~= joint.object.Transform then
				write(joint, base)
			end
		end
	end
	if view.r6 then
		add(joints.Root, CFrame.Angles(lean * 0.6, twist * 0.7, 0))
		add(joints.Neck, CFrame.Angles(0, -twist * 0.6, 0))
	else
		add(joints.Waist, CFrame.Angles(lean, twist, 0))
		add(joints.Root, CFrame.Angles(0, twist * 0.25, 0))
		add(joints.Neck, CFrame.Angles(-lean * 0.6, -twist * 0.9, 0))
	end
	local left = joints.LeftShoulder
	if left then
		local base = read(left)
		if swinging then
			local swingBack = math.clamp(twist / math.rad(26), -1, 1)
			local direction = Vector3.new(-0.55, -0.75, 0.15 + 0.4 * swingBack)
			finish(left, base, base:Lerp(absolute(left, armRotation(direction, Vector3.new(0, 0, 1))), 0.65))
		elseif left.written and base ~= left.object.Transform then
			write(left, base)
		end
	end
end

-- Łuk światła ---------------------------------------------------------------

local function drawArcs(view: View)
	local age = view.age
	local slash = SLASHES[view.index]
	local sign = if slash.to > slash.from then 1 else -1
	local sweep = view.slashSeconds * 1.05
	for _, arc in view.arcs do
		local time = age - arc.delay
		local head = easeOut(time / sweep)
		local tail = smooth((time - sweep * 0.45) / (sweep + 0.1))
		local visible = time > 0 and tail < 0.98
		if arc.glow.Enabled ~= visible then
			arc.glow.Enabled = visible
			arc.core.Enabled = visible
		end
		if not visible then
			continue
		end
		local radius = view.reach * (0.9 + 0.08 * head)
		local span = 2 * view.half
		local first, last = tail * span - view.half, head * span - view.half
		first = math.max(first, last - math.rad(130))
		local tilt = CFrame.new(0, 0.2, 0) * CFrame.Angles(math.rad(-4), 0, math.rad(slash.tilt * arc.flip))
		local function place(attachment: Attachment, angle: number)
			local s, c = math.sin(angle * sign), math.cos(angle * sign)
			-- Oś X wskazuje kierunek cięcia: od niej zależy wygięcie Beam.
			local x = Vector3.new(c, 0, s) * sign
			attachment.CFrame = tilt
				* CFrame.fromMatrix(Vector3.new(s * radius, 0, -c * radius), x, Vector3.yAxis, x:Cross(Vector3.yAxis))
		end
		place(arc.a0, first)
		place(arc.a1, last)
		local curve = 4 / 3 * math.tan((last - first) / 4) * radius
		local width = view.tier.width * (1 - tail) * (if arc.delay > 0 then 0.6 else 1)
		for _, beam in { arc.glow, arc.core } do
			beam.CurveSize0 = curve
			beam.CurveSize1 = curve
		end
		arc.glow.Width1 = width
		arc.core.Width1 = width * 0.24
	end
	local cutting = age < view.slashSeconds + 0.03
	local trail = view.trail
	if trail and trail.Enabled ~= cutting then
		trail.Enabled = cutting
	end
	local sparks = view.sparks
	if sparks and sparks.Enabled ~= cutting then
		sparks.Enabled = cutting
	end
end

-- Budowanie -----------------------------------------------------------------

local function keep(item: Instance): boolean
	return item:IsA("DataModelMesh")
		or item:IsA("FaceInstance")
		or item:IsA("SurfaceAppearance")
		or item:IsA("ParticleEmitter")
		or item:IsA("Light")
		or item:IsA("Attachment")
		or item:IsA("Beam")
		or item:IsA("Trail")
end

local function clonePart(source: BasePart): BasePart
	local part = source:Clone()
	for _, child in part:GetChildren() do
		if not keep(child) then
			child:Destroy()
		end
	end
	part.Anchored = false
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = part.CastShadow and not lite
	return part
end

local function weld(limb: BasePart, part: BasePart, offset: CFrame, parent: Instance): Weld
	local joint = Instance.new("Weld")
	joint.Part0 = limb
	joint.Part1 = part
	joint.C0 = offset
	part.CFrame = limb.CFrame * offset
	joint.Parent = part
	part.Parent = parent
	return joint
end

local function scaleChildren(part: BasePart, scale: Vector3)
	for _, child in part:GetDescendants() do
		if child:IsA("Attachment") then
			child.Position *= scale
		elseif child:IsA("DataModelMesh") then
			child.Offset *= scale
			if child:IsA("FileMesh") and not (child:IsA("SpecialMesh") and child.MeshType ~= Enum.MeshType.FileMesh) then
				child.Scale *= scale
			end
		end
	end
end

-- Rozmiar obróconej części po rozciągnięciu układu ciała o `scale`.
local function stretched(size: Vector3, rotation: CFrame, scale: Vector3): Vector3
	return Vector3.new(
		size.X * (rotation.XVector * scale).Magnitude,
		size.Y * (rotation.YVector * scale).Magnitude,
		size.Z * (rotation.ZVector * scale).Magnitude
	)
end

local function fallbackSword(id: string): Model
	local bright, color = colorsOf(id)
	local model = Instance.new("Model")
	local function add(name: string, size: Vector3, y: number, tint: Color3, material: Enum.Material): Part
		local part = Instance.new("Part")
		part.Name = name
		part.Size = size
		part.CFrame = CFrame.new(0, y, 0)
		part.Color = tint
		part.Material = material
		part.Parent = model
		return part
	end
	local plastic, neon = Enum.Material.SmoothPlastic, Enum.Material.Neon
	local rich = rarityOf(id).order >= 2
	model.PrimaryPart = add("Handle", Vector3.new(0.28, 1.1, 0.28), 0, Color3.fromRGB(84, 58, 44), plastic)
	add("Pommel", Vector3.new(0.4, 0.3, 0.4), -0.65, color, plastic)
	add("Guard", Vector3.new(1.3, 0.26, 0.42), 0.6, color, plastic)
	add("Blade", Vector3.new(0.62, 3.4, 0.16), 2.4, bright, plastic)
	add("Core", Vector3.new(0.2, 3.1, 0.2), 2.3, color, if rich then neon else plastic)
	local tip = add("Tip", Vector3.new(0.44, 0.44, 0.15), 4.1, bright, plastic)
	tip.CFrame *= CFrame.Angles(0, 0, math.pi / 4)
	return model
end

local function findGear(folderName: string, id: string): Model?
	local gear = ReplicatedStorage:FindFirstChild("Gear")
	local folder = gear and gear:FindFirstChild(folderName)
	local model = folder and folder:FindFirstChild(id)
	return if model and model:IsA("Model") then model else nil
end

local function newEmitter(name: string, texture: string, bright: Color3, color: Color3, size: number): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = name
	emitter.Texture = texture
	emitter.Color = ColorSequence.new(bright, color)
	emitter.LightEmission = 0.9
	emitter.LightInfluence = 0
	emitter.Shape = Enum.ParticleEmitterShape.Box
	emitter.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, size * 0.4),
		NumberSequenceKeypoint.new(0.25, size),
		NumberSequenceKeypoint.new(1, 0),
	})
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(0.7, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	return emitter
end

local function newArc(view: View, bright: Color3, color: Color3, second: boolean): Arc
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Name, a1.Name = "SlashTail", "SlashHead"
	a0.Parent, a1.Parent = view.root, view.root
	local function beam(tint: ColorSequence, clear: number, offset: number): Beam
		local new = Instance.new("Beam")
		new.Attachment0 = a0
		new.Attachment1 = a1
		new.FaceCamera = true
		new.Segments = if lite then 10 else 16
		new.LightEmission = 0.85
		new.LightInfluence = 0
		new.Color = tint
		new.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.35, 1 - (1 - clear) * 0.45),
			NumberSequenceKeypoint.new(0.9, clear),
			NumberSequenceKeypoint.new(1, 1),
		})
		new.Width0 = 0
		new.Width1 = 0
		new.ZOffset = offset
		new.Enabled = false
		new.Parent = view.model
		return new
	end
	table.insert(view.extras, a0)
	table.insert(view.extras, a1)
	return {
		a0 = a0,
		a1 = a1,
		glow = beam(ColorSequence.new(color, bright), view.tier.glow + (if second then 0.2 else 0), 0),
		core = beam(ColorSequence.new(bright, Color3.new(1, 1, 1)), math.max(view.tier.glow - 0.15, 0), 0.1),
		delay = if second then 0.05 else 0,
		flip = if second then -0.7 else 1,
	}
end

local function buildSword(view: View, id: string, hand: BasePart, size: number)
	local found = findGear("Swords", id)
	local source = found or fallbackSword(id)
	local handle = source.PrimaryPart or source:FindFirstChild("Handle", true) or source:FindFirstChildWhichIsA("BasePart", true)
	if not handle or not handle:IsA("BasePart") then
		return
	end
	local attachment = hand:FindFirstChild("RightGripAttachment")
	view.gripAt = if attachment and attachment:IsA("Attachment")
		then attachment.Position
		else Vector3.new(0, if view.r6 then -hand.Size.Y / 2 else -hand.Size.Y * 0.3, 0)

	local grip = clonePart(handle)
	grip.Name = "SwordHandle"
	grip.Size *= size
	scaleChildren(grip, Vector3.one * size)
	local tip: number = 1
	local left: number = 0
	local right: number = 0
	for _, item in source:GetDescendants() do
		if not item:IsA("BasePart") then
			continue
		end
		local offset = handle.CFrame:ToObjectSpace(item.CFrame)
		local half = item.Size / 2
		tip = math.max(
			tip,
			offset.Y + math.abs(offset.XVector.Y) * half.X + math.abs(offset.YVector.Y) * half.Y + math.abs(offset.ZVector.Y) * half.Z
		)
		local wide = math.abs(offset.XVector.X) * half.X + math.abs(offset.YVector.X) * half.Y + math.abs(offset.ZVector.X) * half.Z
		left = math.max(left, wide - offset.X)
		right = math.max(right, wide + offset.X)
		if item ~= handle then
			local part = clonePart(item)
			part.Size *= size
			scaleChildren(part, Vector3.one * size)
			weld(grip, part, CFrame.new(offset.Position * size) * offset.Rotation, view.model)
		end
	end
	tip *= size
	-- Dłuższa strona ostrza ma prowadzić cięcie.
	view.flip = if left - right > 0.4 then CFrame.Angles(0, math.pi, 0) else CFrame.identity
	view.blade = CARRY_BLADE
	view.grip = weld(hand, grip, CFrame.new(view.gripAt) * GearView.gripRotation(CARRY_BLADE) * view.flip, view.model)

	local tier = view.tier
	local bright, color = colorsOf(id)
	local low, high = Instance.new("Attachment"), Instance.new("Attachment")
	low.Position = Vector3.new(0, tip * 0.4, 0)
	high.Position = Vector3.new(0, tip * 0.99, 0)
	low.Parent, high.Parent = grip, grip
	local trail = Instance.new("Trail")
	trail.Attachment0 = high
	trail.Attachment1 = low
	trail.Color = ColorSequence.new(bright, color)
	trail.Transparency = NumberSequence.new(tier.glow * 0.8 + 0.12, 1)
	trail.Lifetime = tier.trail
	trail.LightEmission = 0.7
	trail.LightInfluence = 0
	trail.MinLength = 0.05
	trail.Enabled = false
	trail.Parent = grip
	view.trail = trail

	for i = 1, if lite then 1 else tier.arcs do
		table.insert(view.arcs, newArc(view, bright, color, i > 1))
	end

	if tier.ambient > 0 then
		-- Niewidoczna część wzdłuż ostrza: z niej lecą iskry i świeci światło.
		local edge = Instance.new("Part")
		edge.Name = "SwordEdge"
		edge.Size = Vector3.new(0.35, tip * 0.7, 0.35)
		edge.Transparency = 1
		edge.CanCollide = false
		edge.CanQuery = false
		edge.CanTouch = false
		edge.Massless = true
		edge.CastShadow = false
		weld(grip, edge, CFrame.new(0, tip * 0.62, 0), view.model)

		local texture = if FIERY[id] then FIRE else SPARKLE
		local ambient = newEmitter("Ambient", texture, bright, color, if FIERY[id] then 0.55 else 0.35)
		ambient.Rate = tier.ambient * (if lite then 0.4 else 1)
		ambient.Lifetime = NumberRange.new(0.4, 0.9)
		ambient.Speed = NumberRange.new(0.2, 1)
		ambient.SpreadAngle = Vector2.new(180, 180)
		ambient.Acceleration = Vector3.new(0, if FIERY[id] then 3 else 1, 0)
		ambient.Parent = edge

		local sparks = newEmitter("Sparks", SPARKLE, bright, color, 0.45)
		sparks.Rate = tier.sparks * (if lite then 0.4 else 1)
		sparks.Lifetime = NumberRange.new(0.2, 0.45)
		sparks.Speed = NumberRange.new(2, 7)
		sparks.SpreadAngle = Vector2.new(180, 180)
		sparks.Drag = 3
		sparks.Enabled = false
		sparks.Parent = edge
		view.sparks = sparks

		if tier.light > 0 and not lite then
			local light = Instance.new("PointLight")
			light.Color = color
			light.Range = 9
			light.Brightness = tier.light
			light.Shadows = false
			light.Parent = edge
		end
	end
	if not found then
		source:Destroy()
	end
end

-- Część ciała, środek w jej układzie i skala względem zwykłej postaci R15.
local function limbFor(view: View, name: string, body: Vector3): (BasePart?, Vector3, Vector3)
	local side = if string.sub(name, 1, 4) == "Left" then "Left" elseif string.sub(name, 1, 5) == "Right" then "Right" else ""
	local short = string.sub(name, #side + 1)
	local middle, height, limbName = 0, 1, name
	if view.r6 then
		local map = R6[short]
		if not map then
			return nil, Vector3.zero, Vector3.one
		end
		limbName = side .. map.limb
		middle, height = map.middle, map.height
	end
	local limb = view.character:FindFirstChild(limbName)
	if not limb or not limb:IsA("BasePart") then
		return nil, Vector3.zero, Vector3.one
	end
	local size = limb.Size
	if short == "Head" and size.X > size.Y * 1.6 then
		size = Vector3.one * size.Y * 1.2 -- klasyczna głowa: część 2x1x1 z siatką w środku
	end
	size = Vector3.new(size.X, size.Y * height, size.Z)
	local scale = size / body
	scale = Vector3.new(math.clamp(scale.X, 0.5, 2), math.clamp(scale.Y, 0.5, 2), math.clamp(scale.Z, 0.5, 2))
	return limb, Vector3.new(0, limb.Size.Y * middle, 0), scale
end

local function buildArmor(view: View, id: string)
	local source = findGear("Armors", id)
	if not source then
		return
	end
	local bodies: { [string]: BasePart } = {}
	for _, item in source:GetDescendants() do
		if item:IsA("BasePart") and string.sub(item.Name, 1, 5) == "Body_" then
			bodies[string.sub(item.Name, 6)] = item
		end
	end
	for _, item in source:GetDescendants() do
		local on = item:GetAttribute("On")
		if not item:IsA("BasePart") or type(on) ~= "string" then
			continue
		end
		local body = bodies[on]
		if not body then
			continue
		end
		local limb, center, scale = limbFor(view, on, body.Size)
		if limb then
			local offset = body.CFrame:ToObjectSpace(item.CFrame)
			local part = clonePart(item)
			part.Size = stretched(item.Size, offset.Rotation, scale)
			scaleChildren(part, scale)
			weld(limb, part, CFrame.new(center + offset.Position * scale) * offset.Rotation, view.model)
		end
	end
	-- Hełm, który nie mieści się na włosach, może je na ten czas schować.
	if source:GetAttribute("HideHair") == true then
		for _, item in view.character:GetChildren() do
			local handle = item:IsA("Accessory") and item:FindFirstChild("Handle")
			if handle and handle:IsA("BasePart") then
				if handle:FindFirstChild("HairAttachment") or handle:FindFirstChild("HatAttachment") then
					view.hidden[handle] = handle.Transparency
					handle.Transparency = 1
				end
			end
		end
	end
	local tier = rarityOf(id).order
	local torso = view.character:FindFirstChild(if view.r6 then "Torso" else "UpperTorso")
	if tier >= 4 and torso then
		local _, color = colorsOf(id)
		local bright = color:Lerp(Color3.new(1, 1, 1), 0.5)
		-- Własna postać jest tuż przed kamerą, dlatego iskry są małe i rzadkie.
		local aura = newEmitter("ArmorSparks", if FIERY[id] then FIRE else SPARKLE, bright, color, 0.3)
		aura.Rate = (if tier >= 5 then 10 else 5) * (if lite then 0.4 else 1)
		aura.Lifetime = NumberRange.new(0.6, 1.2)
		aura.Speed = NumberRange.new(0.5, 1.5)
		aura.SpreadAngle = Vector2.new(30, 30)
		aura.Acceleration = Vector3.new(0, 1.5, 0)
		aura.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
		aura.Parent = torso
		table.insert(view.extras, aura)
	end
end

-- Nazwy stawów R15 -> R6; ich obroty spoczynkowe są różne, stąd c0 i c1.
local JOINT_NAMES = {
	RightShoulder = "RightShoulder",
	["Right Shoulder"] = "RightShoulder",
	RightElbow = "RightElbow",
	RightWrist = "RightWrist",
	LeftShoulder = "LeftShoulder",
	["Left Shoulder"] = "LeftShoulder",
	Waist = "Waist",
	Neck = "Neck",
	Root = "Root",
	RootJoint = "Root",
}

local function findJoints(character: Model): { [string]: Joint }
	local joints: { [string]: Joint } = {}
	for _, item in character:GetDescendants() do
		local name = JOINT_NAMES[item.Name]
		if not name then
			continue
		end
		local c0, c1
		if item:IsA("Motor6D") then
			c0, c1 = item.C0, item.C1
		elseif item:IsA("AnimationConstraint") and item.Attachment0 and item.Attachment1 then
			c0, c1 = (item.Attachment0 :: Attachment).CFrame, (item.Attachment1 :: Attachment).CFrame
		else
			continue
		end
		joints[name] = {
			object = item,
			c0 = c0.Rotation,
			c1 = c1.Rotation,
			base = CFrame.identity,
			written = nil,
			from = CFrame.identity,
			last = CFrame.identity,
		}
	end
	return joints
end

local function remove(player: Player)
	local view = views[player]
	if not view then
		return
	end
	views[player] = nil
	for handle, transparency in view.hidden do
		handle.Transparency = transparency
	end
	for _, item in view.extras do
		item:Destroy()
	end
	view.model:Destroy()
end

local function stamp(size: Vector3): string
	return string.format("%.2f,%.2f,%.2f", size.X, size.Y, size.Z)
end

local LIMB_NAMES = { "Head", "UpperTorso", "Torso", "RightHand", "Right Arm", "RightUpperArm", "LeftFoot" }

local function refresh(player: Player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local hand = character and (character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm"))
	if
		not character
		or not character.Parent
		or not root
		or not root:IsA("BasePart")
		or not humanoid
		or not hand
		or not hand:IsA("BasePart")
	then
		remove(player)
		return
	end
	local sword, armor = player:GetAttribute("Sword"), player:GetAttribute("Armor")
	local swordId = if type(sword) == "string" then sword else ""
	local armorId = if type(armor) == "string" then armor else ""
	local reach = player:GetAttribute("Lv_reach")
	local reachLevel = if type(reach) == "number" then reach else 0

	local limbs: { BasePart } = {}
	local signature = `{swordId}|{armorId}|{reachLevel}|{findGear("Swords", swordId) ~= nil}|{findGear("Armors", armorId) ~= nil}`
	for _, name in LIMB_NAMES do
		local limb = character:FindFirstChild(name)
		if limb and limb:IsA("BasePart") then
			table.insert(limbs, limb)
			signature ..= "|" .. stamp(limb.Size)
		end
	end
	local old = views[player]
	if old and old.character == character and old.signature == signature and old.root == root and #old.limbs == #limbs then
		local same = true
		for i, limb in limbs do
			same = same and old.limbs[i] == limb
		end
		if same then
			return
		end
	end
	local changed = old ~= nil and old.character == character
	remove(player)

	local model = Instance.new("Model")
	model.Name = "GearView"
	local view: View = {
		player = player,
		character = character,
		root = root,
		humanoid = humanoid,
		signature = signature,
		limbs = limbs,
		model = model,
		extras = {},
		joints = findJoints(character),
		r6 = hand.Name == "Right Arm",
		grip = nil,
		gripAt = Vector3.zero,
		flip = CFrame.identity,
		trail = nil,
		sparks = nil,
		arcs = {},
		tier = TIERS[rarityOf(swordId).order],
		hidden = {},
		age = math.huge,
		index = #SLASHES,
		slashSeconds = 0.18,
		holdSeconds = 0,
		reach = 9,
		half = math.rad(75),
		blade = CARRY_BLADE,
		bladeFrom = CARRY_BLADE,
	}
	-- Zapisujemy przed budową: błąd w modelu nie może powtarzać się co 0,2 s.
	views[player] = view
	if armorId ~= "" then
		buildArmor(view, armorId)
	end
	if swordId ~= "" then
		-- "Giant Blade" naprawdę powiększa miecz.
		local size = math.clamp(root.Size.Y / 2, 0.75, 1.5) * (1 + 0.06 * reachLevel)
		buildSword(view, swordId, hand, size)
	end
	model.Parent = character
	if changed and view.sparks then
		view.sparks:Emit(if lite then 8 else 20)
	end
end

local function number(player: Player, name: string): number
	local value = player:GetAttribute(name)
	return if type(value) == "number" then value else 0
end

local function swing(userId: number)
	local player = Players:GetPlayerByUserId(userId)
	local view = player and views[player]
	if not player or not view or not view.grip then
		return
	end
	local stats = Upgrades.stats({ rate = number(player, "Lv_rate"), reach = number(player, "Lv_reach") })
	view.slashSeconds = math.clamp(stats.swordSeconds * 0.38, 0.1, 0.19)
	view.holdSeconds = stats.swordSeconds + HOLD_EXTRA
	view.reach = stats.swordReach
	view.half = math.min(math.rad(stats.swordArc) / 2, math.rad(110))
	-- Po przerwie zaczynamy od pierwszego cięcia.
	view.index = if view.age > stats.swordSeconds + HOLD_EXTRA + RETURN_SECONDS then 1 else view.index % #SLASHES + 1
	view.age = 0
	view.bladeFrom = view.blade
	for _, joint in view.joints do
		joint.from = joint.last
		if not joint.written then
			joint.from = joint.object.Transform
		end
	end
end

function GearView.start()
	if started then
		return
	end
	started = true
	lite = UserInputService.TouchEnabled and not UserInputService.MouseEnabled

	local connections: { [Player]: { RBXScriptConnection } } = {}
	local function join(player: Player)
		if connections[player] then
			return
		end
		local function update()
			refresh(player)
		end
		connections[player] = {
			player:GetAttributeChangedSignal("Sword"):Connect(update),
			player:GetAttributeChangedSignal("Armor"):Connect(update),
			player.CharacterRemoving:Connect(function()
				remove(player)
			end),
		}
	end
	Players.PlayerAdded:Connect(join)
	Players.PlayerRemoving:Connect(function(player)
		for _, connection in connections[player] or {} do
			connection:Disconnect()
		end
		connections[player] = nil
		remove(player)
	end)
	for _, player in Players:GetPlayers() do
		join(player)
	end

	-- Postać dostaje części i rozmiary po kawałku, więc zamiast wielu sygnałów
	-- co chwilę sprawdzamy, czy coś się zmieniło.
	local wait = REFRESH_SECONDS
	RunService.PreRender:Connect(function(dt: number)
		wait += dt
		if wait >= REFRESH_SECONDS then
			wait = 0
			for _, player in Players:GetPlayers() do
				refresh(player)
			end
		end
		for _, view in views do
			drawArcs(view)
		end
	end)
	-- PreSimulation jest już po animacjach, a jeszcze przed ułożeniem części.
	RunService.PreSimulation:Connect(function(dt: number)
		for _, view in views do
			pose(view, dt)
		end
	end)

	local fx = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Fx") :: RemoteEvent
	fx.OnClientEvent:Connect(function(message: any)
		for _, item in message.swings or {} do
			swing(item.userId)
		end
	end)
end

return GearView
