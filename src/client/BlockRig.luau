--!strict
-- Zastępcze zombie i bossowie z klocków, z animacją kończyn. Ten sam interfejs co
-- EnemyRig (docs/KONTRAKT.md): new, play, pose, flash, reset, destroy.
-- Ruszają się tylko główne części stawów; ozdoby są do nich przyspawane.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

type Shape = "box" | "ball" | "tube" | "wedge"
type Piece = {
	joint: string,
	size: Vector3,
	at: Vector3, -- środek względem stawu
	turn: Vector3, -- stopnie
	color: Color3,
	shape: Shape,
	neon: boolean,
}
type Joint = { name: string, parent: string?, pivot: Vector3 }
type Design = { hips: number, top: number, joints: { Joint }, pieces: { Piece }, style: string, arms: number, lean: number }
type Bone = { name: string, parent: number, pivot: Vector3, offset: CFrame }
type Template = {
	model: Model,
	bones: { Bone },
	hips: number,
	scale: number,
	style: string,
	arms: number,
	lean: number,
	stride: number,
	speed: number,
}

export type Rig = {
	key: string,
	model: Model,
	pace: number, -- tempo kroków: prawdziwa prędkość / prędkość z Config
	play: (self: Rig, clip: string, lead: number?) -> (),
	pose: (self: Rig, root: CFrame, dt: number, parts: { BasePart }, cframes: { CFrame }) -> (),
	flash: (self: Rig, on: boolean) -> (),
	reset: (self: Rig) -> (),
	destroy: (self: Rig) -> (),
	_template: Template,
	_parts: { BasePart },
	_flashParts: { BasePart },
	_colors: { Color3 },
	_flashing: boolean,
	_base: string,
	_walk: number,
	_phase: number,
	_clip: string?,
	_time: number,
	_lead: number,
	_tilt: number,
}

local rgb = Color3.fromRGB
local v3 = Vector3.new
local BLACK = rgb(24, 22, 28)
local BONE = rgb(232, 222, 196)
local STEEL = rgb(178, 186, 198)
local WHITE = Color3.new(1, 1, 1)
local PARKED = CFrame.new(0, 10000, 0)

local function dark(color: Color3, amount: number): Color3
	return color:Lerp(Color3.new(), amount)
end
local function light(color: Color3, amount: number): Color3
	return color:Lerp(WHITE, amount)
end

-- Budowanie -----------------------------------------------------------------

type Build = {
	leg: number,
	legW: number,
	w: number,
	h: number,
	d: number,
	head: Vector3,
	arm: number,
	armW: number,
	skin: Color3,
	shirt: Color3,
	pants: Color3,
	style: string,
	arms: number?, -- jak wysoko trzyma ręce (radiany)
	lean: number?, -- pochylenie do przodu
	elbows: boolean?,
	neck: number?, -- głowa wysunięta do przodu
	drop: number?, -- głowa wciśnięta między ramiona
	sleeve: Color3?,
}

local function add(
	design: Design,
	joint: string,
	size: Vector3,
	at: Vector3,
	color: Color3,
	shape: Shape?,
	turn: Vector3?,
	neon: boolean?
)
	local piece: Piece = {
		joint = joint,
		size = size,
		at = at,
		turn = turn or Vector3.zero,
		color = color,
		shape = shape or "box",
		neon = neon == true,
	}
	table.insert(design.pieces, piece)
end

local function addJoint(design: Design, name: string, parent: string?, pivot: Vector3)
	table.insert(design.joints, { name = name, parent = parent, pivot = pivot })
end

local function human(o: Build): Design
	local design: Design = {
		hips = o.leg,
		top = o.leg + o.h + o.head.Y - (o.drop or 0),
		joints = {},
		pieces = {},
		style = o.style,
		arms = o.arms or 1.3,
		lean = o.lean or 0.08,
	}
	addJoint(design, "Body", nil, Vector3.zero)
	add(design, "Body", v3(o.w, o.h, o.d), v3(0, o.h / 2, 0), o.shirt)
	addJoint(design, "Head", "Body", v3(0, o.h - (o.drop or 0), -(o.neck or 0)))
	add(design, "Head", o.head, v3(0, o.head.Y / 2, 0), o.skin)
	for _, side in { -1, 1 } do
		local letter = if side < 0 then "L" else "R"
		local sleeve = o.sleeve or o.shirt
		addJoint(design, "Arm" .. letter, "Body", v3(side * (o.w + o.armW) / 2, o.h - o.armW * 0.5, 0))
		if o.elbows then
			local half = o.arm / 2
			add(design, "Arm" .. letter, v3(o.armW, half + o.armW * 0.4, o.armW), v3(0, -half / 2 + o.armW * 0.2, 0), sleeve)
			addJoint(design, "Fore" .. letter, "Arm" .. letter, v3(0, -half, 0))
			add(design, "Fore" .. letter, v3(o.armW * 1.12, half, o.armW * 1.12), v3(0, -half / 2, 0), o.skin)
		else
			add(design, "Arm" .. letter, v3(o.armW, o.arm, o.armW), v3(0, -o.arm / 2 + o.armW * 0.4, 0), o.skin)
			local cuff = o.arm * 0.42
			add(
				design,
				"Arm" .. letter,
				v3(o.armW * 1.14, cuff, o.armW * 1.14),
				v3(0, o.armW * 0.45 - cuff / 2, 0),
				sleeve
			)
		end
		addJoint(design, "Leg" .. letter, nil, v3(side * (o.w - o.legW) / 2 * 0.92, 0, 0))
		add(design, "Leg" .. letter, v3(o.legW, o.leg, o.legW), v3(0, -o.leg / 2, 0), o.pants)
	end
	return design
end

-- Oczy i zęby dają charakter, więc ma je każdy.
local function face(design: Design, head: Vector3, eye: Color3, size: number, gap: number, y: number, uneven: number?)
	local z = -head.Z / 2 - 0.02
	add(design, "Head", v3(size, size, 0.12), v3(-gap, head.Y * y, z), eye, "box", nil, true)
	local other = size * (uneven or 1)
	add(design, "Head", v3(other, other, 0.12), v3(gap, head.Y * y, z), eye, "box", nil, true)
end

local function mouth(design: Design, head: Vector3, width: number, y: number, teeth: number)
	local z = -head.Z / 2 - 0.02
	add(design, "Head", v3(width, head.Y * 0.2, 0.1), v3(0, head.Y * y, z), BLACK)
	for i = 1, teeth do
		local x = (i - (teeth + 1) / 2) * width / teeth
		add(design, "Head", v3(width / teeth * 0.55, head.Y * 0.1, 0.12), v3(x, head.Y * (y + 0.05), z - 0.02), BONE)
	end
end

local function horns(design: Design, head: Vector3, color: Color3, length: number, width: number, out: number)
	for _, side in { -1, 1 } do
		add(
			design,
			"Head",
			v3(width, length, width),
			v3(side * (head.X * 0.5 + length * math.sin(math.rad(out)) * 0.4), head.Y * 0.9 + length * 0.3, 0),
			color,
			"wedge",
			v3(0, 0, -side * out)
		)
	end
end

local function claws(design: Design, joint: string, length: number, y: number, width: number, color: Color3)
	for i = -1, 1 do
		add(design, joint, v3(width * 0.22, length, width * 0.3), v3(i * width * 0.36, y, -width * 0.25), color, "wedge", v3(180, 0, 0))
	end
end

local function walker(skin: Color3, eye: Color3): Design
	local head = v3(1.55, 1.45, 1.4)
	local design = human({
		leg = 1.75, legW = 0.8, w = 1.9, h = 1.9, d = 1.05, head = head, arm = 2, armW = 0.66,
		skin = skin, shirt = rgb(214, 118, 44), pants = rgb(52, 78, 132), style = "zombie",
	})
	face(design, head, eye, 0.4, 0.38, 0.62, 0.7)
	mouth(design, head, 0.85, 0.24, 3)
	add(design, "Head", v3(0.5, 0.45, 1), v3(0.35, 1.5, 0.1), rgb(158, 48, 62))
	return design
end

local function recolor(design: Design, from: Color3, to: Color3)
	for _, piece in design.pieces do
		if piece.color == from then
			piece.color = to
		end
	end
end

local designs: { [string]: (skin: Color3) -> Design } = {}

function designs.Walker(skin)
	return walker(light(skin, 0.05), rgb(240, 240, 120))
end

function designs.Runner(skin)
	local head = v3(1.2, 1.3, 1.25)
	local design = human({
		leg = 2.2, legW = 0.55, w = 1.35, h = 1.7, d = 0.8, head = head, arm = 2.3, armW = 0.48,
		skin = light(skin, 0.15), shirt = rgb(190, 48, 48), pants = rgb(46, 46, 56), style = "runner", lean = 0.42, neck = 0.25,
	})
	face(design, head, rgb(255, 90, 40), 0.3, 0.3, 0.62)
	mouth(design, head, 0.75, 0.24, 4)
	add(design, "Head", v3(1.3, 0.24, 1.35), v3(0, 1.02, 0), rgb(240, 240, 235)) -- opaska biegacza
	return design
end

function designs.Brute(skin)
	local head = v3(1.35, 1.2, 1.25)
	local design = human({
		leg = 1.7, legW = 1.25, w = 3.7, h = 3, d = 2, head = head, arm = 3.7, armW = 1.25, elbows = true,
		skin = light(skin, 0.18), shirt = dark(skin, 0.35), pants = rgb(58, 50, 52), style = "brute", lean = 0.24, neck = 0.75, drop = 0.35,
	})
	face(design, head, rgb(255, 210, 60), 0.28, 0.32, 0.64)
	mouth(design, head, 0.95, 0.24, 3)
	add(design, "Body", v3(2.1, 0.9, 0.3), v3(0, 0.75, -1.05), light(skin, 0.32)) -- brzuch
	add(design, "ArmL", v3(1.75, 0.8, 1.75), v3(-0.05, 0.5, 0), STEEL)
	add(design, "ArmR", v3(1.5, 0.3, 1.5), v3(0, -0.5, 0), rgb(140, 46, 46))
	return design
end

function designs.Spitter(skin)
	local head = v3(1.7, 1.25, 1.6)
	local design = human({
		leg = 1.5, legW = 0.65, w = 1.6, h = 1.8, d = 1.2, head = head, arm = 1.8, armW = 0.5,
		skin = skin, shirt = dark(skin, 0.5), pants = rgb(66, 58, 44), style = "spitter", lean = 0.3, arms = 0.5, neck = 0.35,
	})
	face(design, head, rgb(250, 255, 190), 0.3, 0.5, 0.78)
	add(design, "Head", v3(1.35, 0.62, 0.7), v3(0, 0.3, -0.75), dark(skin, 0.25)) -- pysk
	add(design, "Head", v3(1, 0.34, 0.12), v3(0, 0.3, -1.12), rgb(200, 255, 80), "box", nil, true)
	add(design, "Body", v3(1.5, 1.5, 1.5), v3(0, 1.1, 0.75), rgb(190, 255, 70), "ball", nil, true) -- worek z jadem
	return design
end

function designs.Frozen(skin)
	local design = walker(skin, rgb(120, 235, 255))
	recolor(design, design.pieces[1].color, rgb(70, 104, 140))
	recolor(design, rgb(158, 48, 62), rgb(210, 245, 255))
	add(design, "Body", v3(0.4, 1.2, 0.4), v3(-0.75, 2.2, 0.2), rgb(190, 240, 255), "wedge", v3(0, 0, 18))
	add(design, "Body", v3(0.35, 0.9, 0.35), v3(0.7, 2.1, 0.1), rgb(190, 240, 255), "wedge", v3(0, 180, 22))
	return design
end

function designs.SnowRunner(skin)
	local design = designs.Runner(rgb(150, 190, 215))
	recolor(design, design.pieces[1].color, skin)
	add(design, "Head", v3(1.4, 0.7, 1.45), v3(0, 1.25, 0.05), rgb(60, 110, 170)) -- czapka
	add(design, "Head", v3(0.5, 0.5, 0.5), v3(0, 1.75, 0.1), WHITE, "ball")
	return design
end

function designs.FrostBrute(skin)
	local design = designs.Brute(skin)
	local ice = rgb(175, 235, 255)
	add(design, "Body", v3(0.7, 1.9, 0.7), v3(-1, 3.3, 0.6), ice, "wedge", v3(10, 0, 20))
	add(design, "Body", v3(0.8, 2.3, 0.8), v3(0.1, 3.4, 0.8), ice, "wedge", v3(16, 180, 0))
	add(design, "Body", v3(0.7, 1.7, 0.7), v3(1.1, 3.2, 0.6), ice, "wedge", v3(10, 180, -20))
	add(design, "ForeR", v3(1.7, 1.3, 1.7), v3(0, -1.35, 0), ice)
	return design
end

function designs.IceSpitter(skin)
	local design = designs.Spitter(skin)
	design.pieces[1].color = rgb(56, 84, 130)
	for _, piece in design.pieces do
		if piece.neon and piece.joint == "Body" or piece.size == v3(1, 0.34, 0.12) then
			piece.color = rgb(140, 235, 255)
		end
	end
	add(design, "Head", v3(0.4, 1.1, 0.5), v3(0, 1.55, 0.2), rgb(210, 245, 255), "wedge")
	return design
end

function designs.Burned(skin)
	local design = walker(skin, rgb(255, 170, 40))
	recolor(design, design.pieces[1].color, rgb(48, 40, 44))
	recolor(design, rgb(158, 48, 62), rgb(255, 120, 30))
	recolor(design, rgb(52, 78, 132), rgb(58, 48, 50))
	add(design, "Body", v3(0.25, 1.3, 0.1), v3(-0.3, 1, -0.53), rgb(255, 120, 30), "box", v3(0, 0, 24), true)
	add(design, "Body", v3(0.2, 0.9, 0.1), v3(0.45, 0.9, -0.53), rgb(255, 120, 30), "box", v3(0, 0, -30), true)
	return design
end

function designs.Imp(skin)
	local head = v3(1.6, 1.25, 1.4)
	local design = human({
		leg = 1.15, legW = 0.5, w = 1.2, h = 1.2, d = 0.8, head = head, arm = 1.7, armW = 0.42,
		skin = skin, shirt = dark(skin, 0.25), pants = dark(skin, 0.5), style = "runner", lean = 0.3, neck = 0.15,
	})
	face(design, head, rgb(255, 230, 80), 0.36, 0.42, 0.6)
	mouth(design, head, 1.1, 0.24, 5)
	horns(design, head, rgb(60, 36, 40), 0.9, 0.4, 24)
	addJoint(design, "Tail", "Body", v3(0, 0.2, 0.4))
	add(design, "Tail", v3(0.2, 0.2, 1.6), v3(0, 0, 0.8), dark(skin, 0.2))
	add(design, "Tail", v3(0.5, 0.5, 0.5), v3(0, 0, 1.7), rgb(255, 150, 40), "wedge", v3(90, 0, 0), true)
	return design
end

function designs.MagmaBrute(skin)
	local design = designs.Brute(rgb(74, 58, 60))
	local lava = light(skin, 0.05)
	add(design, "Body", v3(0.4, 2.3, 0.12), v3(-0.9, 1.7, -1.03), lava, "box", v3(0, 0, 22), true)
	add(design, "Body", v3(0.35, 1.8, 0.12), v3(0.8, 1.9, -1.03), lava, "box", v3(0, 0, -28), true)
	add(design, "ForeL", v3(1.65, 1.1, 1.65), v3(0, -1.4, 0), lava, "box", nil, true)
	add(design, "ForeR", v3(1.65, 1.1, 1.65), v3(0, -1.4, 0), lava, "box", nil, true)
	add(design, "Body", v3(1.6, 0.9, 1), v3(0, 3.1, 0.5), rgb(52, 42, 46))
	return design
end

function designs.Bomber(skin)
	local head = v3(1.2, 0.95, 1.1)
	local flesh = rgb(150, 110, 84)
	local design = human({
		leg = 1.2, legW = 0.75, w = 2.3, h = 2.2, d = 2.1, head = head, arm = 1.6, armW = 0.6,
		skin = flesh, shirt = rgb(70, 54, 50), pants = rgb(52, 46, 48), style = "bomber", arms = 0.7,
	})
	face(design, head, rgb(255, 250, 170), 0.26, 0.28, 0.6)
	add(design, "Body", v3(2.7, 2.4, 2.6), v3(0, 1, -0.2), skin, "ball", nil, true) -- brzuch jak bomba
	add(design, "Body", v3(2.5, 0.35, 2.6), v3(0, 1.75, -0.1), rgb(46, 40, 44))
	add(design, "Body", v3(2.5, 0.35, 2.6), v3(0, 0.45, -0.1), rgb(46, 40, 44))
	add(design, "Head", v3(0.2, 0.8, 0.2), v3(0, 1.2, 0), rgb(230, 220, 200)) -- lont
	add(design, "Head", v3(0.45, 0.45, 0.45), v3(0, 1.65, 0), rgb(255, 230, 90), "ball", nil, true)
	return design
end

-- Bossowie ------------------------------------------------------------------

local function shoulders(design: Design, size: Vector3, color: Color3, spike: Color3?)
	for _, side in { -1, 1 } do
		local joint = if side < 0 then "ArmL" else "ArmR"
		add(design, joint, size, v3(side * size.X * 0.08, size.Y * 0.45, 0), color)
		if spike then
			add(
				design,
				joint,
				v3(size.X * 0.4, size.Y * 1.3, size.Z * 0.4),
				v3(side * size.X * 0.25, size.Y * 1.3, 0),
				spike,
				"wedge",
				v3(0, if side < 0 then 90 else -90, 0)
			)
		end
	end
end

local function robe(design: Design, w: number, leg: number, d: number, color: Color3)
	add(design, "Body", v3(w * 1.12, leg * 0.62, d * 1.15), v3(0, -leg * 0.25, 0), color)
	add(design, "Body", v3(w * 1.34, leg * 0.42, d * 1.4), v3(0, -leg * 0.7, 0), dark(color, 0.15))
end

function designs.Butcher(skin)
	local head = v3(1.5, 1.5, 1.45)
	local flesh = rgb(214, 150, 128)
	local design = human({
		leg = 1.8, legW = 1.2, w = 3.5, h = 3.2, d = 2.4, head = head, arm = 3.6, armW = 1.15, elbows = true,
		skin = flesh, shirt = skin, pants = rgb(54, 50, 62), style = "brute", lean = 0.12, neck = 0.3, drop = 0.2,
	})
	face(design, head, rgb(255, 70, 50), 0.32, 0.36, 0.62, 0.7)
	mouth(design, head, 1, 0.24, 4)
	add(design, "Body", v3(2.7, 3.6, 0.2), v3(0, 0.9, -1.25), rgb(234, 226, 210)) -- fartuch
	add(design, "Body", v3(1.1, 1, 0.1), v3(0.45, 1.2, -1.38), rgb(150, 24, 30))
	add(design, "Body", v3(0.6, 0.7, 0.1), v3(-0.7, 0.1, -1.38), rgb(150, 24, 30))
	add(design, "Head", v3(1.6, 0.5, 1.6), v3(0, 1.45, 0), rgb(240, 236, 228))
	add(design, "Head", v3(1.9, 0.75, 1.85), v3(0, 1.95, 0), rgb(248, 244, 236))
	add(design, "ForeR", v3(0.35, 0.4, 1.9), v3(0, -1.75, -0.7), rgb(92, 60, 40)) -- tasak
	add(design, "ForeR", v3(0.22, 1.9, 2.9), v3(0, -1.45, -2.9), STEEL)
	add(design, "ForeR", v3(0.26, 0.4, 2.9), v3(0, -2.4, -2.9), rgb(170, 34, 38))
	add(design, "ForeL", v3(0.2, 1.4, 0.2), v3(0, -2.4, -0.2), STEEL) -- hak
	add(design, "ForeL", v3(0.2, 0.25, 0.9), v3(0, -3, -0.5), STEEL)
	return design
end

function designs.Mutant(skin)
	local head = v3(1.3, 1.2, 1.4)
	local design = human({
		leg = 2, legW = 1.05, w = 3, h = 3.1, d = 1.9, head = head, arm = 3.2, armW = 0.95, elbows = true,
		skin = skin, shirt = dark(skin, 0.25), pants = rgb(78, 62, 92), style = "brute", lean = 0.28, neck = 0.6, drop = 0.3,
	})
	face(design, head, rgb(255, 240, 80), 0.36, 0.34, 0.66, 0.55)
	mouth(design, head, 1.05, 0.26, 4)
	local glow = rgb(190, 255, 80)
	add(design, "ArmR", v3(2, 2, 2), v3(0.4, 0.2, 0), light(skin, 0.12), "ball") -- przerośnięta ręka
	add(design, "ForeR", v3(2, 2.5, 2), v3(0.4, -1.1, 0), light(skin, 0.08))
	claws(design, "ForeR", 1.1, -2.8, 2, BONE)
	claws(design, "ForeL", 0.8, -2.2, 1.1, BONE)
	add(design, "Body", v3(1.1, 1.1, 1.1), v3(-0.8, 2.4, 0.9), glow, "ball", nil, true)
	add(design, "Body", v3(0.8, 0.8, 0.8), v3(0.3, 1.5, 1), glow, "ball", nil, true)
	add(design, "ArmR", v3(0.8, 0.8, 0.8), v3(1.2, 0.7, -0.4), glow, "ball", nil, true)
	for i = 0, 2 do
		add(design, "Body", v3(0.5, 1.5 - i * 0.25, 0.7), v3(0.2, 3.3 - i * 0.9, 1.2), BONE, "wedge", v3(50, 180, 0))
	end
	return design
end

function designs.Plague(skin)
	local head = v3(1.3, 1.35, 1.3)
	local cloth = dark(skin, 0.45)
	local design = human({
		leg = 2.4, legW = 0.8, w = 2.3, h = 2.8, d = 1.5, head = head, arm = 3, armW = 0.8, elbows = true,
		skin = rgb(54, 44, 60), shirt = cloth, pants = BLACK, style = "caster", lean = 0.1, neck = 0.2,
	})
	robe(design, 2.3, 2.4, 1.5, cloth)
	face(design, head, rgb(150, 255, 90), 0.42, 0.34, 0.66)
	add(design, "Head", v3(0.75, 0.75, 1.1), v3(0, 0.55, -1.1), rgb(222, 210, 178)) -- dziób
	add(design, "Head", v3(0.5, 0.45, 1.1), v3(0, 0.38, -2), rgb(200, 186, 150), "box", v3(-14, 0, 0))
	add(design, "Head", v3(2.7, 0.22, 2.7), v3(0, 1.4, 0), BLACK)
	add(design, "Head", v3(1.35, 1.2, 1.35), v3(0, 2, 0), BLACK)
	add(design, "Head", v3(1.42, 0.3, 1.42), v3(0, 1.65, 0), skin)
	add(design, "Body", v3(2.9, 0.8, 2.1), v3(0, 2.5, 0), dark(skin, 0.2))
	add(design, "ForeR", v3(0.25, 0.25, 6.4), v3(0, -1.5, -0.8), rgb(96, 70, 48)) -- laska z latarnią
	add(design, "ForeR", v3(1, 1.2, 1), v3(0, -1.5, -4.3), rgb(150, 255, 90), "ball", nil, true)
	add(design, "Body", v3(0.5, 0.7, 0.4), v3(-0.9, 0.3, -0.95), rgb(150, 255, 90), "box", nil, true)
	add(design, "Body", v3(0.45, 0.6, 0.4), v3(-0.25, 0.3, -0.95), rgb(255, 120, 190), "box", nil, true)
	return design
end

function designs.Titan(skin)
	local head = v3(1.6, 1.4, 1.5)
	local design = human({
		leg = 2.3, legW = 1.5, w = 4.2, h = 3.6, d = 2.4, head = head, arm = 4.4, armW = 1.35, elbows = true,
		skin = light(skin, 0.22), shirt = skin, pants = dark(skin, 0.3), style = "brute", lean = 0.12, neck = 0.4, drop = 0.4,
	})
	local glow = rgb(255, 190, 40)
	face(design, head, glow, 0.36, 0.38, 0.6)
	add(design, "Head", v3(1.8, 0.45, 1.7), v3(0, 1.3, 0), rgb(232, 176, 36))
	shoulders(design, v3(2.3, 1.3, 2.3), rgb(150, 148, 146), rgb(120, 64, 44))
	add(design, "Body", v3(1.4, 1.4, 0.4), v3(0, 2.3, -1.2), glow, "ball", nil, true) -- rdzeń
	add(design, "Body", v3(2.4, 0.4, 0.3), v3(0, 3.2, -1.2), rgb(232, 176, 36))
	add(design, "Body", v3(3, 0.35, 0.3), v3(0, 1.1, -1.2), rgb(232, 176, 36), "box", v3(0, 0, 8))
	add(design, "ForeL", v3(2.1, 1.7, 2.1), v3(0, -1.7, 0), rgb(150, 148, 146)) -- pięści z gruzu
	add(design, "ForeR", v3(2.1, 1.7, 2.1), v3(0, -1.7, 0), rgb(150, 148, 146))
	add(design, "Body", v3(1.2, 2.6, 0.9), v3(-1.1, 3.8, 1.2), rgb(168, 92, 70), "box", v3(12, 0, 10)) -- blok na plecach
	add(design, "Body", v3(1.3, 3.4, 0.9), v3(0.6, 4, 1.2), rgb(110, 116, 128), "box", v3(12, 0, -6))
	add(design, "Body", v3(0.8, 0.5, 0.1), v3(0.6, 4.6, 0.85), glow, "box", v3(12, 0, -6), true)
	return design
end

function designs.Yeti(skin)
	local head = v3(1.8, 1.6, 1.6)
	local blue = rgb(96, 140, 190)
	local design = human({
		leg = 1.7, legW = 1.25, w = 3.3, h = 3, d = 2.2, head = head, arm = 3.4, armW = 1.25, elbows = true,
		skin = skin, shirt = skin, pants = dark(skin, 0.1), style = "brute", lean = 0.24, neck = 0.6, drop = 0.4,
	})
	add(design, "Head", v3(1.35, 1.05, 0.2), v3(0, 0.75, -0.8), blue)
	face(design, head, rgb(255, 240, 120), 0.32, 0.36, 0.64)
	design.pieces[#design.pieces].at -= v3(0, 0, 0.12)
	design.pieces[#design.pieces - 1].at -= v3(0, 0, 0.12)
	add(design, "Head", v3(0.95, 0.34, 0.14), v3(0, 0.42, -0.94), BLACK)
	for _, side in { -1, 1 } do
		add(design, "Head", v3(0.24, 0.5, 0.2), v3(side * 0.34, 0.58, -1), WHITE, "wedge")
	end
	horns(design, head, rgb(92, 82, 88), 1.3, 0.55, 48)
	add(design, "Body", v3(1.9, 1.7, 0.2), v3(0, 1.7, -1.1), blue)
	add(design, "Body", v3(3.7, 1, 2.6), v3(0, 2.7, 0.1), WHITE)
	add(design, "ForeL", v3(1.65, 0.8, 1.65), v3(0, -0.4, 0), WHITE)
	add(design, "ForeR", v3(1.65, 0.8, 1.65), v3(0, -0.4, 0), WHITE)
	claws(design, "ForeL", 0.8, -2.3, 1.4, rgb(60, 66, 84))
	claws(design, "ForeR", 0.8, -2.3, 1.4, rgb(60, 66, 84))
	return design
end

function designs.Wendigo(skin)
	local head = v3(1.05, 1.15, 1.2)
	local design = human({
		leg = 3, legW = 0.6, w = 1.9, h = 2.7, d = 1.1, head = head, arm = 4.4, armW = 0.55, elbows = true,
		skin = skin, shirt = dark(skin, 0.3), pants = dark(skin, 0.4), style = "beast2", lean = 0.4, neck = 0.6, arms = 0.4,
	})
	design.pieces[2].color = BONE
	add(design, "Head", v3(0.75, 0.6, 1.2), v3(0, 0.38, -1), BONE) -- czaszka jelenia
	add(design, "Head", v3(0.6, 0.16, 1.1), v3(0, 0.02, -0.95), dark(BONE, 0.35))
	face(design, head, rgb(255, 50, 40), 0.3, 0.32, 0.68)
	for _, side in { -1, 1 } do -- poroże
		add(design, "Head", v3(0.24, 1.9, 0.24), v3(side * 0.95, 1.8, 0.1), rgb(150, 120, 88), "box", v3(0, 0, -side * 35))
		add(design, "Head", v3(0.2, 1.3, 0.2), v3(side * 1.55, 2.7, 0.1), rgb(150, 120, 88), "box", v3(0, 0, side * 8))
		add(design, "Head", v3(0.2, 1, 0.2), v3(side * 0.75, 2.2, -0.2), rgb(150, 120, 88), "box", v3(-25, 0, side * 12))
	end
	for i = 0, 2 do -- żebra
		add(design, "Body", v3(1.5 - i * 0.15, 0.2, 0.2), v3(0, 2.1 - i * 0.45, -0.58), BONE)
	end
	add(design, "Body", v3(2.4, 0.9, 1.6), v3(0, 2.5, 0.2), rgb(70, 58, 52))
	claws(design, "ForeL", 1.3, -2.7, 0.8, BLACK)
	claws(design, "ForeR", 1.3, -2.7, 0.8, BLACK)
	return design
end

local function crown(design: Design, head: Vector3, color: Color3, tall: number, neon: boolean)
	add(design, "Head", v3(head.X * 1.12, 0.4, head.Z * 1.12), v3(0, head.Y, 0), dark(color, 0.2))
	for i = -1, 1 do
		add(
			design,
			"Head",
			v3(head.X * 0.3, tall * (if i == 0 then 1.35 else 1), 0.35),
			v3(i * head.X * 0.38, head.Y + tall * 0.5, -head.Z * 0.42),
			color,
			"wedge",
			v3(0, if i < 0 then 90 else -90, 0),
			neon
		)
	end
end

function designs.IceWitch(skin)
	local head = v3(1.2, 1.25, 1.15)
	local cloth = rgb(56, 92, 168)
	local ice = rgb(170, 240, 255)
	local design = human({
		leg = 2.6, legW = 0.6, w = 1.8, h = 2.4, d = 1.1, head = head, arm = 2.9, armW = 0.6, elbows = true,
		skin = rgb(196, 220, 240), shirt = cloth, pants = cloth, style = "caster", lean = 0.02,
	})
	robe(design, 1.8, 2.6, 1.1, cloth)
	face(design, head, rgb(90, 235, 255), 0.28, 0.3, 0.6)
	add(design, "Head", v3(1.45, 2.4, 0.5), v3(0, 0.2, 0.65), rgb(236, 246, 255)) -- włosy
	add(design, "Head", v3(1.35, 0.35, 1.3), v3(0, 1.25, 0.05), rgb(236, 246, 255))
	crown(design, head, ice, 1.2, true)
	shoulders(design, v3(1, 0.6, 1.2), skin, ice)
	add(design, "ForeR", v3(0.24, 0.24, 6.4), v3(0, -1.4, -0.6), rgb(210, 226, 240)) -- kostur
	add(design, "ForeR", v3(0.9, 0.9, 1.9), v3(0, -1.4, -4.4), ice, "box", v3(0, 0, 45), true)
	add(design, "Body", v3(2.9, 0.4, 2), v3(0, -2.4, 0), ice)
	return design
end

function designs.IceKing(skin)
	local head = v3(1.4, 1.4, 1.35)
	local ice = rgb(150, 230, 255)
	local design = human({
		leg = 2.3, legW = 1.25, w = 3.3, h = 3.2, d = 1.9, head = head, arm = 3.8, armW = 1.1, elbows = true,
		skin = rgb(170, 200, 230), shirt = skin, pants = dark(skin, 0.45), style = "brute", lean = 0.04, sleeve = dark(skin, 0.2),
	})
	face(design, head, rgb(120, 245, 255), 0.32, 0.34, 0.62)
	add(design, "Head", v3(1.3, 1.5, 0.4), v3(0, -0.2, -0.7), rgb(235, 246, 255)) -- broda
	crown(design, head, ice, 1.7, true)
	shoulders(design, v3(2, 1.2, 2.1), rgb(220, 232, 246), ice)
	add(design, "Body", v3(1.3, 1.3, 0.3), v3(0, 2, -0.95), ice, "box", v3(0, 0, 45), true)
	add(design, "Body", v3(3.4, 0.5, 2), v3(0, 0.3, 0), rgb(232, 190, 80))
	add(design, "Body", v3(3.5, 5, 0.25), v3(0, 0.6, 1.2), rgb(180, 40, 60), "box", v3(8, 0, 0)) -- peleryna
	add(design, "Body", v3(3.6, 0.7, 0.9), v3(0, 3.1, 0.8), WHITE)
	add(design, "ForeR", v3(0.35, 0.35, 1.8), v3(0, -1.8, -0.4), rgb(70, 60, 80)) -- miecz
	add(design, "ForeR", v3(0.4, 1.9, 0.4), v3(0, -1.8, -1.4), rgb(232, 190, 80))
	add(design, "ForeR", v3(0.3, 1.3, 5.2), v3(0, -1.8, -4.1), ice, "box", nil, true)
	add(design, "ForeR", v3(0.3, 1.3, 1.1), v3(0, -1.8, -7.2), ice, "wedge", nil, true)
	return design
end

function designs.Hellhound(skin)
	local hide = rgb(62, 40, 44)
	local lava = light(skin, 0.05)
	local design: Design = { hips = 2.6, top = 5.4, joints = {}, pieces = {}, style = "hound", arms = 0, lean = 0 }
	addJoint(design, "Body", nil, Vector3.zero)
	add(design, "Body", v3(2.3, 2, 5), v3(0, 0.5, 0), hide)
	addJoint(design, "Head", "Body", v3(0, 1.1, -2.4))
	add(design, "Head", v3(1.8, 1.6, 1.7), v3(0, 0.6, -0.6), dark(hide, 0.1))
	add(design, "Head", v3(1.15, 0.7, 1.4), v3(0, 0.5, -2), hide)
	add(design, "Head", v3(0.42, 0.3, 0.14), v3(-0.5, 1, -1.48), rgb(255, 230, 80), "box", v3(0, 0, -16), true)
	add(design, "Head", v3(0.42, 0.3, 0.14), v3(0.5, 1, -1.48), rgb(255, 230, 80), "box", v3(0, 0, 16), true)
	for _, side in { -1, 1 } do
		add(design, "Head", v3(0.5, 1.3, 0.6), v3(side * 0.7, 1.9, -0.1), BLACK, "wedge", v3(-18, 0, -side * 14))
		add(design, "Head", v3(0.2, 0.55, 0.2), v3(side * 0.4, 0.05, -2.5), BONE, "wedge", v3(180, 0, 0))
	end
	addJoint(design, "Jaw", "Head", v3(0, 0.05, -1.2))
	add(design, "Jaw", v3(1, 0.35, 1.5), v3(0, -0.12, -0.6), dark(hide, 0.2))
	add(design, "Jaw", v3(0.7, 0.12, 1.2), v3(0, 0.08, -0.6), lava, "box", nil, true)
	for i = 0, 3 do -- grzywa z ognia
		add(design, "Body", v3(0.5, 1.7 - i * 0.22, 0.9), v3(0, 2.1 - i * 0.12, -1.7 + i * 1.1), lava, "wedge", v3(24, 0, 0), true)
	end
	for _, side in { -1, 1 } do
		add(design, "Body", v3(0.1, 1.2, 0.3), v3(side * 1.16, 0.6, -0.9), lava, "box", v3(28, 0, 0), true)
		add(design, "Body", v3(0.1, 1, 0.3), v3(side * 1.16, 0.4, 0.9), lava, "box", v3(-24, 0, 0), true)
		local letter = if side < 0 then "L" else "R"
		addJoint(design, "Arm" .. letter, nil, v3(side * 0.95, 0.3, -1.8))
		add(design, "Arm" .. letter, v3(0.85, 2.9, 0.95), v3(side * 0.15, -1.45, 0), dark(hide, 0.12))
		add(design, "Arm" .. letter, v3(1, 0.5, 1.4), v3(side * 0.15, -2.65, -0.25), BLACK)
		addJoint(design, "Leg" .. letter, nil, v3(side * 0.95, 0.3, 1.8))
		add(design, "Leg" .. letter, v3(0.95, 2.9, 1.15), v3(side * 0.15, -1.45, 0), dark(hide, 0.12))
		add(design, "Leg" .. letter, v3(1, 0.5, 1.4), v3(side * 0.15, -2.65, -0.2), BLACK)
	end
	addJoint(design, "Tail", "Body", v3(0, 1, 2.4))
	add(design, "Tail", v3(0.4, 0.4, 2.2), v3(0, 0.3, 1), hide, "box", v3(-14, 0, 0))
	add(design, "Tail", v3(0.9, 0.9, 1.5), v3(0, 0.65, 2.3), lava, "ball", nil, true)
	return design
end

function designs.Reaper(skin)
	local head = v3(1.2, 1.25, 1.15)
	local glow = rgb(170, 90, 255)
	local design = human({
		leg = 2.7, legW = 0.6, w = 2.1, h = 2.7, d = 1.2, head = head, arm = 3.3, armW = 0.62, elbows = true,
		skin = BONE, shirt = skin, pants = BLACK, style = "float", lean = 0.16, neck = 0.25, arms = 0.7,
	})
	robe(design, 2.1, 2.7, 1.2, skin)
	face(design, head, glow, 0.36, 0.28, 0.6)
	mouth(design, head, 0.7, 0.2, 4)
	add(design, "Head", v3(1.65, 1.75, 0.5), v3(0, 0.75, 0.6), dark(skin, 0.3)) -- kaptur
	add(design, "Head", v3(1.65, 0.4, 1.6), v3(0, 1.45, 0.05), dark(skin, 0.3))
	add(design, "Head", v3(0.3, 1.5, 1.5), v3(-0.75, 0.7, 0.1), dark(skin, 0.3))
	add(design, "Head", v3(0.3, 1.5, 1.5), v3(0.75, 0.7, 0.1), dark(skin, 0.3))
	add(design, "Body", v3(2.8, 0.8, 1.7), v3(0, 2.4, 0.1), dark(skin, 0.15))
	add(design, "Body", v3(2.2, 0.24, 1.3), v3(0, 0.5, 0), glow, "box", nil, true)
	add(design, "ForeR", v3(0.26, 0.26, 8), v3(0, -1.6, -0.6), rgb(84, 62, 52)) -- kosa
	add(design, "ForeR", v3(0.2, 2.6, 1), v3(0, -2.7, -4.3), STEEL)
	add(design, "ForeR", v3(0.2, 1.7, 1), v3(0, -4.85, -4.3), STEEL, "wedge", v3(180, 0, 0))
	add(design, "ForeR", v3(0.26, 2.7, 0.22), v3(0, -2.7, -3.85), glow, "box", nil, true)
	return design
end

function designs.LavaGolem(skin)
	local head = v3(1.5, 1.1, 1.4)
	local rock = rgb(66, 54, 58)
	local design = human({
		leg = 1.8, legW = 1.6, w = 4, h = 3.3, d = 2.7, head = head, arm = 3.5, armW = 1.5, elbows = true,
		skin = rock, shirt = rock, pants = dark(rock, 0.15), style = "brute", lean = 0.2, neck = 0.9, drop = 0.5, sleeve = dark(rock, 0.1),
	})
	face(design, head, rgb(255, 225, 90), 0.36, 0.36, 0.6)
	add(design, "Head", v3(0.9, 0.24, 0.12), v3(0, 0.28, -0.72), skin, "box", nil, true)
	for _, item in { { -1.2, 1.9, 24 }, { 0.2, 1.4, -18 }, { 1.3, 2.1, 30 }, { -0.3, 2.6, 78 } } do
		add(design, "Body", v3(0.36, 1.7, 0.14), v3(item[1], item[2], -1.38), skin, "box", v3(0, 0, item[3]), true)
	end
	add(design, "Body", v3(1.9, 1.4, 1.6), v3(-0.9, 3.4, 0.5), dark(rock, 0.2), "box", v3(12, 20, 14))
	add(design, "Body", v3(1.7, 1.2, 1.5), v3(1, 3.3, 0.6), dark(rock, 0.1), "box", v3(-8, -14, -12))
	add(design, "Body", v3(1.1, 0.7, 1.1), v3(0.1, 3.7, 0.6), rgb(255, 190, 60), "ball", nil, true)
	add(design, "ForeL", v3(2.2, 1.6, 2.2), v3(0, -1.6, 0), rock, "box", v3(0, 14, 0))
	add(design, "ForeR", v3(2.2, 1.6, 2.2), v3(0, -1.6, 0), rock, "box", v3(0, -14, 0))
	add(design, "ForeL", v3(1.75, 0.35, 1.75), v3(0, -0.6, 0), skin, "box", nil, true)
	add(design, "ForeR", v3(1.75, 0.35, 1.75), v3(0, -0.6, 0), skin, "box", nil, true)
	return design
end

function designs.Overlord(skin)
	local head = v3(1.4, 1.4, 1.35)
	local armor = rgb(50, 38, 48)
	local fire = rgb(255, 130, 30)
	local design = human({
		leg = 2.5, legW = 1.15, w = 3.2, h = 3.2, d = 1.8, head = head, arm = 3.8, armW = 1.05, elbows = true,
		skin = skin, shirt = armor, pants = dark(armor, 0.3), style = "brute", lean = 0.06, sleeve = armor,
	})
	face(design, head, rgb(255, 235, 90), 0.34, 0.34, 0.62)
	mouth(design, head, 1, 0.22, 5)
	for _, side in { -1, 1 } do -- rogi zagięte do góry
		add(design, "Head", v3(1.1, 0.6, 0.6), v3(side * 1.05, 1.15, 0), rgb(44, 34, 40), "box", v3(0, 0, side * 24))
		add(design, "Head", v3(0.5, 1.6, 0.5), v3(side * 1.6, 2, 0), rgb(44, 34, 40), "wedge", v3(0, 0, side * 6))
		local letter = if side < 0 then "L" else "R"
		addJoint(design, "Wing" .. letter, "Body", v3(side * 0.7, 2.6, 1))
		add(design, "Wing" .. letter, v3(3.4, 0.4, 0.3), v3(side * 1.6, 0.6, 0), dark(skin, 0.6), "box", v3(0, 0, side * 22))
		add(design, "Wing" .. letter, v3(2.9, 2.6, 0.14), v3(side * 1.7, -0.6, 0.05), dark(skin, 0.3), "box", v3(0, 0, side * 14))
		add(design, "Wing" .. letter, v3(0.3, 1.2, 0.3), v3(side * 3.1, 1.6, 0), BONE, "wedge")
	end
	shoulders(design, v3(1.9, 1.1, 2), dark(skin, 0.35), fire)
	add(design, "Body", v3(1.1, 1.1, 0.3), v3(0, 2.1, -0.9), fire, "box", v3(0, 0, 45), true)
	add(design, "Body", v3(3.3, 0.45, 1.9), v3(0, 0.3, 0), rgb(214, 160, 50))
	add(design, "Head", v3(0.7, 0.9, 0.6), v3(0, 1.75, 0), fire, "ball", nil, true)
	add(design, "ForeR", v3(0.35, 0.35, 1.9), v3(0, -1.8, -0.4), rgb(60, 44, 40)) -- płonący miecz
	add(design, "ForeR", v3(0.5, 2, 0.5), v3(0, -1.8, -1.4), rgb(214, 160, 50))
	add(design, "ForeR", v3(0.24, 1.5, 5.6), v3(0, -1.8, -4.3), rgb(70, 40, 44))
	add(design, "ForeR", v3(0.32, 0.7, 5.8), v3(0, -1.8, -4.5), fire, "box", nil, true)
	add(design, "ForeR", v3(0.24, 1.5, 1.3), v3(0, -1.8, -7.7), fire, "wedge", nil, true)
	return design
end

-- Szablony ------------------------------------------------------------------

local templates: { [string]: Template } = {}

local function buildTemplate(key: string): Template
	local def = Config.Enemies[key]
	assert(def, `nieznany wróg {key}`)
	local skin = Color3.fromRGB(def.color[1], def.color[2], def.color[3])
	local make = designs[key] or (if def.style == "boss" then designs.Titan else designs.Walker)
	local design = make(skin)
	local scale = def.height / design.top
	local boss = def.style == "boss"

	local model = Instance.new("Model")
	model.Name = key
	local roots: { [string]: Part } = {}
	local rootOffsets: { [string]: CFrame } = {}
	for _, piece in design.pieces do
		local part: Part = if piece.shape == "wedge"
			then (Instance.new("WedgePart") :: any) :: Part
			else Instance.new("Part")
		if piece.shape == "ball" then
			-- Kula z siatką może być spłaszczona, sam Part.Shape = Ball nie.
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		elseif piece.shape == "tube" then
			part.Shape = Enum.PartType.Cylinder
		end
		part.Size = piece.size * scale
		part.Color = piece.color
		part.Material = if piece.neon then Enum.Material.Neon else Enum.Material.SmoothPlastic
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = boss and not piece.neon
		local turn = piece.turn
		local offset = CFrame.new(piece.at * scale)
			* CFrame.Angles(math.rad(turn.X), math.rad(turn.Y), math.rad(turn.Z))
		local root = roots[piece.joint]
		if root then
			part.Name = "Detail"
			part.Anchored = false
			part.Massless = true
			local weld = Instance.new("Weld")
			weld.Part0 = root
			weld.Part1 = part
			weld.C0 = rootOffsets[piece.joint]:Inverse() * offset
			part.CFrame = root.CFrame * weld.C0
			weld.Parent = part
		else
			part.Name = piece.joint
			part.Anchored = true
			part.CFrame = PARKED
			roots[piece.joint] = part
			rootOffsets[piece.joint] = offset
		end
		part.Parent = model
	end

	local bones: { Bone } = {}
	local index: { [string]: number } = {}
	for i, joint in design.joints do
		index[joint.name] = i
		bones[i] = {
			name = joint.name,
			parent = if joint.parent then index[joint.parent] else 0,
			pivot = joint.pivot * scale,
			offset = rootOffsets[joint.name],
		}
	end
	model.PrimaryPart = roots.Body
	return {
		model = model,
		bones = bones,
		hips = design.hips * scale,
		scale = scale,
		style = design.style,
		arms = design.arms,
		lean = design.lean,
		-- Radiany kroku na stud: stopy mniej więcej trzymają się ziemi.
		stride = 1.5 / (design.hips * scale),
		speed = def.speed,
	}
end

-- Animacja ------------------------------------------------------------------

-- Kąty stawów liczonej właśnie pozy. Dodatni X: ręka i noga do przodu, tułów do tyłu.
local X: { [string]: number } = {}
local Y: { [string]: number } = {}
local Z: { [string]: number } = {}
local lift, tiltX, tiltZ, spinY = 0, 0, 0, 0

-- Klipy: zamach trwa `lead` sekund (u: 0..1), dokończenie `follow` (u: 1..2).
local LEADS: { [string]: number } = {
	attack = 0.25, hit = 0.05, spawn = 0.45, roar = 0.4, slam = 1.2, charge = 1.05, rain = 0.8, summon = 1.1, intro = 1.1, death = 0.45,
}
local FOLLOWS: { [string]: number } = {
	attack = 0.3, hit = 0.17, spawn = 0.35, roar = 1.2, slam = 0.55, charge = 0.6, rain = 0.55, summon = 0.45, intro = 1.6, death = 0.6,
}

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

-- Wartość przechodzi 0 -> a (u = ua) -> b (u = ub) -> 0 (u = 2).
local function swing(u: number, ua: number, a: number, ub: number, b: number): number
	if u < ua then
		return a * smooth(u / ua)
	elseif u < ub then
		local t = (u - ua) / (ub - ua)
		return a + (b - a) * t * t
	end
	return b * (1 - smooth((u - ub) / (2 - ub)))
end

local function both(axis: { [string]: number }, name: string, value: number)
	axis[name .. "L"] += value
	axis[name .. "R"] += value
end

local function spread(axis: { [string]: number }, name: string, value: number)
	axis[name .. "L"] -= value
	axis[name .. "R"] += value
end

local function basePose(style: string, arms: number, lean: number, walk: number, p: number, time: number, scale: number)
	local s, c = math.sin(p), math.cos(p)
	local breath = math.sin(time * 2.2)
	local still = 1 - walk
	X.Body -= lean
	X.Head += lean * 0.8

	if style == "hound" then
		-- Galop: przód i tył na zmianę, grzbiet faluje.
		X.ArmL += (s * 0.75) * walk
		X.ArmR += (math.sin(p + 0.7) * 0.75) * walk
		X.LegL -= (math.sin(p + 0.3) * 0.8) * walk
		X.LegR -= (math.sin(p + 1) * 0.8) * walk
		X.Body += c * 0.09 * walk
		X.Head += -c * 0.12 * walk + breath * 0.04 * still
		X.Jaw -= 0.15 + 0.12 * math.abs(s) * walk + (0.08 + breath * 0.06) * still
		Y.Tail += math.sin(time * 5) * 0.35
		X.Tail -= 0.35
		lift += math.abs(c) * 0.45 * scale * walk
		return
	end
	if style == "float" then
		-- Żniwiarz sunie nad ziemią.
		lift += (0.35 + 0.2 * math.sin(time * 2)) * scale
		X.Body -= 0.14 * walk
		X.ArmL += arms * 0.6 + breath * 0.06
		X.ArmR += arms + breath * 0.05
		X.ForeR += 0.5
		both(X, "Leg", -0.25)
		Z.Body += math.sin(time * 1.6) * 0.05
		return
	end

	local step = if style == "runner" then 0.95 elseif style == "beast2" then 0.75 else 0.55
	X.LegL += s * step * walk
	X.LegR -= s * step * walk
	lift += (math.abs(c) - 0.5) * (if style == "runner" then 0.34 else 0.16) * scale * walk
	Y.Body += s * 0.12 * walk
	X.Body += breath * 0.025 * still

	if style == "runner" then
		X.ArmL -= s * 1.15 * walk - 0.25
		X.ArmR += s * 1.15 * walk + 0.25
		spread(Z, "Arm", 0.12)
		Z.Head += math.sin(p * 0.5) * 0.12
		X.Tail += 0.3
		Y.Tail += math.sin(time * 7) * 0.5
	elseif style == "brute" then
		-- Ciężki, kołyszący się krok; pięści przy ziemi.
		Z.Body += s * 0.12 * walk
		Z.Head -= s * 0.1 * walk
		X.ArmL += -s * 0.5 * walk + 0.12
		X.ArmR += s * 0.5 * walk + 0.12
		spread(Z, "Arm", 0.16 + breath * 0.02)
		both(X, "Fore", 0.45)
		Y.WingL -= 0.35 + 0.18 * math.sin(time * 2.4)
		Y.WingR += 0.35 + 0.18 * math.sin(time * 2.4)
	elseif style == "beast2" then
		X.ArmL += arms - s * 0.7 * walk
		X.ArmR += arms + s * 0.7 * walk
		both(X, "Fore", 0.6)
		spread(Z, "Arm", 0.2)
		Y.Head += math.sin(time * 1.3) * 0.2 * still
	elseif style == "caster" then
		X.ArmL += 0.35 - s * 0.25 * walk + breath * 0.05
		X.ArmR += 0.5 + breath * 0.04
		both(X, "Fore", 0.7)
		spread(Z, "Arm", 0.12)
		Z.Body += s * 0.05 * walk
	else
		-- Klasyczne zombie: wyciągnięte ręce, każda trochę inaczej, i kołysanie.
		X.ArmL += arms + s * 0.14 * walk + breath * 0.05
		X.ArmR += arms * 0.9 - s * 0.14 * walk - breath * 0.05
		Y.ArmL -= 0.08
		Y.ArmR += 0.08
		Z.Body += s * 0.1 * walk
		Z.Head -= s * 0.16 * walk + math.sin(time * 1.1) * 0.05
	end
end

local function clipPose(clip: string, u: number, style: string, time: number, scale: number, tilt: number, height: number)
	if clip == "hit" then
		X.Body += swing(u, 0.9, 0.3, 1.1, 0.26)
		X.Head += swing(u, 0.9, 0.35, 1.1, 0.3)
		Y.Body += swing(u, 0.9, 0.2, 1.1, 0.15) * tilt
	elseif clip == "attack" then
		if style == "spitter" then
			X.Body += swing(u, 0.6, 0.45, 1.05, -0.45)
			X.Head += swing(u, 0.6, 0.6, 1.05, -0.5)
			both(X, "Arm", swing(u, 0.6, -0.6, 1.05, 0.5))
		elseif style == "bomber" then
			local shake = math.min(u, 1) * 0.16
			Z.Body += math.sin(time * 46) * shake
			X.Body += math.cos(time * 39) * shake * 0.6
			both(X, "Arm", 1.6 * smooth(u * 2) * (if u < 1 then 1 else 2 - u))
			lift += math.abs(math.sin(time * 30)) * 0.2 * scale * math.min(u, 1)
		elseif style == "hound" then
			X.Head += swing(u, 0.7, 0.45, 1.05, -0.35)
			X.Jaw -= swing(u, 0.7, 0.75, 1.1, 0)
			X.Body += swing(u, 0.7, 0.14, 1.05, -0.12)
		else
			X.Body += swing(u, 0.7, 0.22, 1.1, -0.4)
			X.ArmL += swing(u, 0.7, 1.3, 1.1, -0.7)
			X.ArmR += swing(u, 0.8, 1.5, 1.15, -0.8)
			Y.Body += swing(u, 0.7, 0.3, 1.1, -0.35) * tilt
			X.Head += swing(u, 0.7, -0.1, 1.1, 0.3)
		end
	elseif clip == "slam" then
		if style == "hound" then
			tiltX += swing(u, 0.75, 0.75, 1.04, -0.1)
			both(X, "Arm", swing(u, 0.75, 1, 1.04, 0.1))
			X.Jaw -= swing(u, 0.75, 0.6, 1.1, 0.4)
		else
			-- Długi zamach nad głową, potem błyskawiczne uderzenie w ziemię.
			X.Body += swing(u, 0.8, 0.35, 1.03, -0.75)
			both(X, "Arm", swing(u, 0.8, 2.75, 1.03, 0.75))
			both(X, "Fore", swing(u, 0.8, 0.35, 1.03, -0.3))
			X.Head += swing(u, 0.8, 0.3, 1.03, 0.35)
			both(X, "Leg", swing(u, 0.8, -0.1, 1.03, 0.35))
			lift += swing(u, 0.9, 0.5, 1.03, -0.45) * scale
			if u > 0.6 and u < 1 then
				Z.Body += math.sin(time * 50) * 0.02
			end
		end
		both(Y, "Wing", 0)
		Y.WingL += swing(u, 0.8, -0.7, 1.05, 0.7)
		Y.WingR -= swing(u, 0.8, -0.7, 1.05, 0.7)
	elseif clip == "charge" then
		-- Kuca i grzebie nogą, potem pędzi pochylony.
		local crouch = smooth(math.min(u, 1) * 2)
		local fade = if u < 1.7 then 1 else (2 - u) / 0.3
		if u < 1 then
			lift -= 0.4 * scale * crouch
			X.Body -= 0.35 * crouch
			X.Head += 0.45 * crouch
			X.LegR -= (0.35 + 0.45 * math.sin(time * 14)) * crouch
			X.LegL += 0.35 * crouch
			both(X, "Arm", -0.7 * crouch)
			Z.Body += math.sin(time * 44) * 0.025 * crouch
		else
			local run = math.sin(time * 26)
			X.Body -= 0.6 * fade
			X.Head += 0.5 * fade
			X.LegL += run * fade
			X.LegR -= run * fade
			both(X, "Arm", -0.9 * fade)
			X.Jaw -= 0.5 * fade
		end
	elseif clip == "rain" or clip == "summon" then
		local up = if u < 1 then smooth(u * 1.8) else 1 - smooth((u - 1) * 1.3)
		local high = if clip == "rain" then 2.5 else 1.5
		both(X, "Arm", high * up)
		spread(Z, "Arm", (if clip == "rain" then 0.35 else 0.8) * up)
		both(X, "Fore", -0.35 * up)
		X.Body += 0.22 * up
		X.Head += 0.45 * up
		Z.Body += math.sin(time * 9) * 0.05 * up
		lift += (if style == "caster" or style == "float" then 1.1 else 0.15) * up * scale
		spread(Y, "Wing", 0.4 * up)
	elseif clip == "roar" or clip == "intro" then
		local up
		if clip == "intro" then
			-- Wstaje z przyklęku, prostuje się i ryczy.
			local down = 1 - smooth(u / 0.8)
			lift -= height * 0.16 * down
			X.Body -= 0.75 * down
			X.Head -= 0.35 * down
			X.LegL += 0.95 * down
			X.LegR -= 0.7 * down
			up = smooth((u - 0.75) * 3)
		else
			local down = math.sin(math.clamp(u, 0, 1) * math.pi)
			X.Body -= 0.35 * down
			up = smooth((u - 0.6) * 3)
		end
		up *= 1 - smooth((u - 1.65) / 0.35)
		local shiver = math.sin(time * 52) * 0.035 * up
		X.Body += 0.3 * up + shiver
		X.Head += 0.5 * up - shiver * 2
		X.Jaw -= 0.8 * up
		both(X, "Arm", 0.35 * up)
		spread(Z, "Arm", 1.05 * up)
		both(X, "Fore", 0.5 * up)
		if style == "hound" then
			X.Body -= 0.25 * up
		end
		Y.WingL -= -0.75 * up
		Y.WingR += -0.75 * up
	elseif clip == "spawn" then
		-- Wygrzebuje się spod ziemi z wyciągniętymi rękami.
		local out = u / 2
		local back = 1.4
		local t = out - 1
		local rise = 1 + (back + 1) * t * t * t + back * t * t
		lift -= height * 1.05 * (1 - rise)
		both(X, "Arm", 1.6 * (1 - out))
		X.Body += math.sin(time * 24) * 0.14 * (1 - out)
		Z.Body += math.sin(time * 19) * 0.16 * (1 - out)
		spinY += 1.2 * (1 - out) * (1 - out) * tilt
	elseif clip == "death" then
		-- Pada na plecy lub na bok, odbija się i zapada w ziemię.
		local fall = math.min(u, 1)
		local angle = fall * fall * 1.5
		if u > 1 and u < 1.35 then
			angle -= math.sin((u - 1) / 0.35 * math.pi) * 0.14
		end
		tiltX += angle * (1 - math.abs(tilt) * 0.45)
		tiltZ += angle * tilt * 0.5
		both(X, "Arm", 1.1 * fall)
		spread(Z, "Arm", 0.9 * fall)
		X.LegL += 0.35 * fall
		X.LegR -= 0.2 * fall
		X.Head += 0.4 * fall
		X.Jaw -= 0.5 * fall
		lift += math.sin(math.min(fall * 1.3, 1) * math.pi) * 0.1 * height
		if u > 1.35 then
			lift -= smooth((u - 1.35) / 0.65) * height * 0.3
		end
	end
end

local JOINTS = { "Body", "Head", "Jaw", "ArmL", "ArmR", "ForeL", "ForeR", "LegL", "LegR", "Tail", "WingL", "WingR" }
local worlds: { CFrame } = {}

local BlockRig = {}
local Rig = {}
Rig.__index = Rig

function BlockRig.new(key: string, parent: Instance?): Rig
	local template = templates[key]
	if not template then
		template = buildTemplate(key)
		templates[key] = template
	end
	local model = template.model:Clone()
	local parts: { BasePart } = {}
	for i, bone in template.bones do
		parts[i] = model:FindFirstChild(bone.name) :: BasePart
	end
	local flashParts: { BasePart } = {}
	local colors: { Color3 } = {}
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") and part.Material ~= Enum.Material.Neon then
			table.insert(flashParts, part)
			table.insert(colors, part.Color)
		end
	end
	local rig = setmetatable({
		key = key,
		model = model,
		pace = 1,
		_template = template,
		_parts = parts,
		_flashParts = flashParts,
		_colors = colors,
		_flashing = false,
		_base = "idle",
		_walk = 0,
		_phase = math.random() * 2 * math.pi,
		_clip = nil,
		_time = 0,
		_lead = 1,
		_tilt = 0,
	}, Rig) :: any
	model.Parent = parent
	return rig
end

-- `lead`: za ile sekund ma paść cios (klip dopasuje zamach).
function Rig.play(self: Rig, clip: string, lead: number?)
	if clip == "idle" or clip == "walk" then
		self._base = clip
		return
	end
	local usual = LEADS[clip]
	if not usual or self._clip == "death" then
		return
	end
	self._clip = clip
	self._time = 0
	self._lead = math.max(lead or usual, 0.05)
	self._tilt = math.random() * 2 - 1
end

function Rig.pose(self: Rig, root: CFrame, dt: number, parts: { BasePart }, cframes: { CFrame })
	local template = self._template
	for _, name in JOINTS do
		X[name], Y[name], Z[name] = 0, 0, 0
	end
	lift, tiltX, tiltZ, spinY = 0, 0, 0, 0

	local goal = if self._base == "walk" then 1 else 0
	self._walk += (goal - self._walk) * (1 - math.exp(-10 * dt))
	self._phase = (self._phase + dt * template.speed * self.pace * template.stride) % (4 * math.pi)
	local time = os.clock() + self._phase * 0.02
	basePose(template.style, template.arms, template.lean, self._walk, self._phase, time, template.scale)

	local clip = self._clip
	if clip then
		self._time += dt
		local after = self._time - self._lead
		local u = if after < 0 then self._time / self._lead else 1 + after / FOLLOWS[clip]
		if u >= 2 and clip ~= "death" then
			self._clip = nil
		else
			clipPose(clip, math.min(u, 2), template.style, time, template.scale, self._tilt, template.hips * 2.6)
		end
	end

	local hips = root
		* CFrame.fromOrientation(tiltX, spinY, tiltZ)
		* CFrame.new(0, template.hips + lift, 0)
	for i, bone in template.bones do
		local name = bone.name
		local parent = if bone.parent == 0 then hips else worlds[bone.parent]
		local world = parent * (CFrame.fromOrientation(X[name], Y[name], Z[name]) + bone.pivot)
		worlds[i] = world
		table.insert(parts, self._parts[i])
		table.insert(cframes, world * bone.offset)
	end
end

function Rig.flash(self: Rig, on: boolean)
	if self._flashing == on then
		return
	end
	self._flashing = on
	for i, part in self._flashParts do
		part.Color = if on then WHITE else self._colors[i]
	end
end

function Rig.reset(self: Rig)
	self:flash(false)
	self.pace = 1
	self._base = "idle"
	self._walk = 0
	self._clip = nil
	self._time = 0
	self._phase = math.random() * 2 * math.pi
end

function Rig.destroy(self: Rig)
	self.model:Destroy()
end

return BlockRig
