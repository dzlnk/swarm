--!strict
-- Krótkie komunikaty pod górną krawędzią (ctx.notice i zdarzenie Notice) oraz pływające "+$" dla HUD-ów.
local Kit = require("./Kit")

local MAX = 3
local SECONDS = 3
local GAP = 10

local STYLES: { [string]: { color: Color3, icon: string? } } = {
	info = { color = Kit.Color.blue, icon = "info" },
	good = { color = Kit.Color.green, icon = "check" },
	bad = { color = Kit.Color.red }, -- własne kółko z "!"
}

local Notices = {}

-- Napis, który odlatuje w górę i znika. position = lewy środek napisu.
function Notices.float(parent: Instance, text: string, color: Color3, position: UDim2, height: number)
	local label = Kit.text(parent, {
		name = "Float", text = text, color = color, align = "Left", size = UDim2.fromOffset(220, height),
		anchor = Vector2.new(0, 0.5), position = position, z = 5, stroke = 3,
	})
	Kit.pop(label, 0.5, 0.2)
	Kit.tween(label, 1.1, { Position = position - UDim2.fromOffset(0, 24) })
	task.delay(0.65, function()
		Kit.tween(label, 0.4, { TextTransparency = 1 })
		Kit.tween((label :: any).Stroke, 0.4, { Transparency = 1 })
		task.wait(0.45)
		label:Destroy()
	end)
end

-- Zbiera drobne zarobki przez chwilę i pokazuje jedno "+$", żeby rój zabitych nie zasypał ekranu.
function Notices.gains(show: (amount: number) -> ()): (amount: number) -> ()
	local sum, waiting = 0, false
	return function(amount)
		sum += amount
		if waiting then
			return
		end
		waiting = true
		task.delay(0.3, function()
			local total = sum
			sum, waiting = 0, false
			show(total)
		end)
	end
end

type Toast = { root: Frame, text: string, height: number, ends: number }

function Notices.start(ctx: any)
	local screen = Kit.screen("Notices", 40)
	local space = screen.space
	local toasts: { Toast } = {} -- najnowszy na górze

	local function place(instant: Toast?)
		local lobby = (ctx.player:GetAttribute("Phase") or "Lobby") == "Lobby"
		local y = if ctx.isOpen() then 8 elseif space.portrait then (if lobby then 480 else 176) elseif space.compact then 104 else 140
		for _, toast in toasts do
			local goal = UDim2.new(0.5, 0, 0, y)
			if toast == instant then
				toast.root.Position = goal - UDim2.fromOffset(0, 46)
			end
			Kit.tween(toast.root, 0.22, { Position = goal }, Enum.EasingStyle.Back)
			y += toast.height + GAP
		end
	end
	local function remove(toast: Toast)
		local at = table.find(toasts, toast)
		if not at then
			return
		end
		table.remove(toasts, at)
		place()
		local scale: any = toast.root:FindFirstChild("Pop")
		Kit.tween(scale, 0.16, { Scale = 0 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		task.delay(0.18, function()
			toast.root:Destroy()
		end)
	end
	local function expire(toast: Toast)
		task.spawn(function()
			while os.clock() < toast.ends do
				task.wait(math.max(0.05, toast.ends - os.clock()))
			end
			remove(toast)
		end)
	end

	local function show(kind: string, text: string)
		local style = STYLES[kind] or STYLES.info
		if kind == "bad" then
			Kit.sound("ui_error")
		end
		-- Ten sam komunikat jeszcze raz: tylko podskakuje i zostaje dłużej.
		for _, toast in toasts do
			if toast.text == text then
				toast.ends = os.clock() + SECONDS
				Kit.pop(toast.root, 0.88, 0.2)
				return
			end
		end
		local most = math.min(if space.compact then 410 else 600, space.width - 28)
		local wanted = #text * 10.8 + 92
		local long = wanted > most
		local width, height = math.clamp(wanted, 220, most), if long then 70 else 54
		local root = Kit.new("Frame", {
			Name = "Toast", AnchorPoint = Vector2.new(0.5, 0), Size = UDim2.fromOffset(width, height),
			BackgroundColor3 = Kit.darken(style.color, 0.42),
		})
		Kit.corner(root, 14)
		Kit.outline(root, 3.5)
		local face = Kit.new("Frame", { Name = "Face", Size = UDim2.new(1, 0, 1, -5), BackgroundColor3 = Kit.Color.white, Parent = root })
		Kit.corner(face, 14)
		Kit.gradient(face, Kit.lighten(style.color, 0.14), Kit.darken(style.color, 0.12))
		Kit.pattern(face, "studs", 14, 0.88)
		if style.icon then
			Kit.icon(face, style.icon, { size = UDim2.fromOffset(62, 62), anchor = Vector2.new(0.5, 0.5), position = UDim2.new(0, 30, 0.5, -2), rotation = -8, z = 3 })
		else
			local mark = Kit.new("Frame", {
				Name = "Mark", Size = UDim2.fromOffset(46, 46), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, 30, 0.5, -2),
				Rotation = -8, ZIndex = 3, BackgroundColor3 = Kit.Color.yellow, Parent = face,
			})
			Kit.corner(mark, 23)
			Kit.outline(mark, 3.5)
			Kit.text(mark, { text = "!", size = UDim2.fromScale(0.9, 0.86), anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), stroke = 3 })
		end
		Kit.text(face, {
			name = "Label", text = text, size = UDim2.new(1, -80, 0, if long then 50 else 28), anchor = Vector2.new(0, 0.5),
			position = UDim2.new(0, 66, 0.5, 0), z = 3, wrap = if long then 19 else nil,
		})
		local toast: Toast = { root = root, text = text, height = height, ends = os.clock() + SECONDS }
		table.insert(toasts, 1, toast)
		root.Parent = screen.root
		place(toast)
		Kit.pop(root, 0.6, 0.28)
		expire(toast)
		while #toasts > MAX do
			remove(toasts[#toasts])
		end
	end

	ctx.notice = show
	ctx.remotes:WaitForChild("Notice").OnClientEvent:Connect(show)
	screen.onLayout(function()
		place()
	end)
end

return Notices
