--!strict
-- Wspólne klocki całego GUI: kolory, napisy, przyciski, okna, karty, paski.
-- Rozmiary podajemy w pikselach projektu; Kit.screen skaluje je do ekranu przez UIScale.
-- Napis jest tak duży, na ile pozwala wysokość jego ramki, i zmniejsza się, gdy brakuje szerokości.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Icons = require("./Icons")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Items = require(Shared:WaitForChild("Items"))
local Perma = require(Shared:WaitForChild("Perma"))

local Kit = {}

local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

Kit.Color = {
	ink = rgb(16, 16, 24), -- kontury
	white = rgb(255, 255, 255),
	muted = rgb(190, 196, 214),
	panel = rgb(45, 48, 62), -- tło okna
	panelLight = rgb(62, 66, 84),
	well = rgb(28, 30, 41), -- wgłębienia
	green = rgb(86, 214, 45),
	blue = rgb(52, 152, 255),
	pink = rgb(255, 92, 176),
	orange = rgb(255, 150, 40),
	red = rgb(240, 58, 62),
	purple = rgb(150, 84, 255),
	yellow = rgb(255, 208, 52),
	cyan = rgb(60, 214, 240),
	grey = rgb(122, 128, 148),
	money = rgb(122, 255, 110),
	exp = rgb(90, 205, 255),
	luck = rgb(110, 240, 120),
}

Kit.Fonts = {
	fun = Font.new("rbxasset://fonts/families/FredokaOne.json"),
	bold = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold),
	heavy = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy),
}

local sound: (string) -> () = function() end
function Kit.setSound(play: (string) -> ())
	sound = play
end
function Kit.sound(name: string)
	sound(name)
end

-- Podstawy --------------------------------------------------------------------

export type Props = { [string]: any }

-- Tworzy obiekt; Parent ustawia na końcu.
function Kit.new(class: string, props: Props, children: { Instance }?): any
	local object: any = Instance.new(class :: any)
	if object:IsA("GuiObject") then
		object.BorderSizePixel = 0
		if class == "ImageLabel" or class == "TextLabel" or class == "ViewportFrame" then
			object.BackgroundTransparency = 1
		end
		if object:IsA("GuiButton") then
			object.AutoButtonColor = false
		end
		if class == "TextButton" then
			object.Text = ""
		end
	end
	local parent = props.Parent
	for name, value in props do
		if name ~= "Parent" then
			object[name] = value
		end
	end
	for _, child in children or {} do
		child.Parent = object
	end
	object.Parent = parent
	return object
end

function Kit.lighten(color: Color3, amount: number): Color3
	return color:Lerp(Kit.Color.white, amount)
end
function Kit.darken(color: Color3, amount: number): Color3
	return color:Lerp(rgb(0, 0, 10), amount)
end
function Kit.rarity(id: string): (Color3, string)
	local rarity = (Items.Rarities :: any)[id]
	return rgb(rarity.color[1], rarity.color[2], rarity.color[3]), rarity.name
end

function Kit.corner(parent: Instance, radius: number)
	return Kit.new("UICorner", { CornerRadius = UDim.new(0, radius), Parent = parent })
end
-- Kontur ramki (nie napisu).
function Kit.outline(parent: Instance, thickness: number, color: Color3?): UIStroke
	return Kit.new("UIStroke", {
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		LineJoinMode = Enum.LineJoinMode.Round,
		Thickness = thickness,
		Color = color or Kit.Color.ink,
		Parent = parent,
	})
end
function Kit.gradient(parent: Instance, top: Color3, bottom: Color3, rotation: number?): UIGradient
	return Kit.new("UIGradient", { Color = ColorSequence.new(top, bottom), Rotation = rotation or 90, Parent = parent })
end
-- Powtarzalny wzór: "checker" albo "studs". Rodzic powinien mieć ClipsDescendants.
function Kit.pattern(parent: Instance, name: string, tile: number, transparency: number, color: Color3?): ImageLabel
	local image = Kit.new("ImageLabel", {
		Name = "Pattern",
		Size = UDim2.fromScale(1, 1),
		ScaleType = Enum.ScaleType.Tile,
		TileSize = UDim2.fromOffset(tile, tile),
		ImageTransparency = transparency,
		ImageColor3 = color or Kit.Color.white,
	})
	image.Visible = Icons.set(image, name)
	local corner = parent:FindFirstChildOfClass("UICorner")
	if corner then
		corner:Clone().Parent = image
	end
	image.Parent = parent
	return image
end
-- Promienie rozchodzące się od środka (tło obrazków).
function Kit.rays(parent: Instance, color: Color3, transparency: number): ImageLabel
	local image = Kit.new("ImageLabel", {
		Name = "Rays",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1.6, 1.6),
		ScaleType = Enum.ScaleType.Crop,
		ImageColor3 = color,
		ImageTransparency = transparency,
		Parent = parent,
	})
	image.Visible = Icons.set(image, "rays")
	return image
end

-- Napis: wysokość ramki = wielkość liter. options: text, size (UDim2), position, anchor, color, font,
-- align ("Left" | "Center" | "Right"), stroke (grubość konturu, 0 = brak), strokeColor, wrap (stała wielkość liter), z, name, order
function Kit.text(parent: Instance?, options: Props): TextLabel
	local label = Kit.new("TextLabel", {
		Name = options.name or "Text",
		Text = options.text or "",
		Size = options.size or UDim2.fromScale(1, 1),
		Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero,
		FontFace = options.font or Kit.Fonts.fun,
		TextColor3 = options.color or Kit.Color.white,
		TextXAlignment = (Enum.TextXAlignment :: any)[options.align or "Center"],
		TextYAlignment = if options.wrap and options.top then Enum.TextYAlignment.Top else Enum.TextYAlignment.Center,
		ZIndex = options.z or 1,
		LayoutOrder = options.order or 0,
		RichText = options.rich == true,
		TextWrapped = true,
		TextScaled = options.wrap == nil,
		TextSize = options.wrap or 14,
		Parent = parent,
	})
	local thickness = options.stroke or 2.5
	if thickness > 0 then
		Kit.new("UIStroke", {
			Name = "Stroke",
			ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual,
			LineJoinMode = Enum.LineJoinMode.Round,
			Thickness = thickness,
			Color = options.strokeColor or Kit.Color.ink,
			Parent = label,
		})
	end
	return label
end

-- Ikona z arkusza albo emoji. Zwraca ramkę; Kit.setIcon podmienia obrazek.
function Kit.icon(parent: Instance?, name: string, options: Props): ImageLabel
	local image = Kit.new("ImageLabel", {
		Name = options.name or "Icon",
		Size = options.size or UDim2.fromScale(1, 1),
		Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero,
		Rotation = options.rotation or 0,
		ZIndex = options.z or 1,
		LayoutOrder = options.order or 0,
		ScaleType = Enum.ScaleType.Fit,
		Parent = parent,
	})
	Kit.setIcon(image, name)
	return image
end
function Kit.setIcon(image: ImageLabel, name: string)
	local shown = Icons.set(image, name)
	local emoji = image:FindFirstChild("Emoji") :: TextLabel?
	if not shown and not emoji then
		emoji = Kit.text(image, { name = "Emoji", size = UDim2.fromScale(0.86, 0.86), anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), stroke = 0 })
	end
	if emoji then
		emoji.Visible = not shown
		emoji.Text = Icons.emoji(name)
	end
end

-- Liczby --------------------------------------------------------------------------

local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi" }
-- 950, 1.2K, 34.5K, 120K, 4M (zaokrąglone w dół, więc cena nigdy nie wygląda na niższą dla gracza niż stan konta)
function Kit.short(value: number): string
	local n = math.max(0, math.floor(value))
	local tier = 1
	local scaled = n
	while scaled >= 1000 and tier < #SUFFIXES do
		scaled /= 1000
		tier += 1
	end
	if tier == 1 then
		return tostring(n)
	end
	local digits = if scaled >= 100 then 0 else 1
	local shown = math.floor(scaled * 10 ^ digits + 1e-6) / 10 ^ digits
	return (if shown % 1 == 0 then string.format("%d", shown) else string.format("%.1f", shown)) .. SUFFIXES[tier]
end
function Kit.money(value: number): string
	return "$" .. Kit.short(value)
end
function Kit.duration(seconds: number): string
	local s = math.max(0, math.ceil(seconds))
	if s >= 3600 then
		return string.format("%dh %02dm", s // 3600, s % 3600 // 60)
	end
	return string.format("%d:%02d", s // 60, s % 60)
end
function Kit.percent(fraction: number): string
	local value = fraction * 100
	return if value >= 99.95 then "100%" elseif value % 1 < 0.05 then string.format("%d%%", value) else string.format("%.1f%%", value)
end

-- Szansa na łup z bossa razem ze szczęściem gracza; te same zasady co Economy na serwerze.
function Kit.lootChance(profile: any, item: any): number
	if not item.boss then
		return 0
	end
	local boost = if profile and profile.boosts and (profile.boosts.luck2 or 0) > 0 then 2 else 1
	local luck = if profile then Perma.multiplier("luck", profile.perma.luck) else 1
	return math.min(item.boss.chance * luck * boost, 0.9)
end

-- Ruch -----------------------------------------------------------------------------

function Kit.tween(object: Instance, seconds: number, goals: Props, style: Enum.EasingStyle?, direction: Enum.EasingDirection?): Tween
	local time = if GuiService.ReducedMotionEnabled then 0.01 else seconds
	local tween = TweenService:Create(object, TweenInfo.new(time, style or Enum.EasingStyle.Quad, direction or Enum.EasingDirection.Out), goals)
	tween:Play()
	return tween
end
-- Wyskakuje z lekkim odbiciem. Obiekt dostaje własne UIScale o nazwie "Pop".
function Kit.pop(object: Instance, from: number?, seconds: number?)
	local scale: any = object:FindFirstChild("Pop") or Kit.new("UIScale", { Name = "Pop", Parent = object })
	scale.Scale = from or 0.7
	Kit.tween(scale, seconds or 0.3, { Scale = 1 }, Enum.EasingStyle.Back)
end
-- Liczba w napisie płynnie dochodzi do nowej wartości. Zwraca funkcję set(value, natychmiast?).
function Kit.counter(label: TextLabel, format: (number) -> string): (number, boolean?) -> ()
	local shown, run = 0, 0
	return function(value: number, instant: boolean?)
		run += 1
		local mine, start = run, shown
		if instant or value == start then
			shown = value
			label.Text = format(value)
			return
		end
		task.spawn(function()
			for step = 1, 12 do
				if run ~= mine then
					return
				end
				shown = start + (value - start) * (1 - (1 - step / 12) ^ 3)
				label.Text = format(shown)
				task.wait(0.035)
			end
			shown = value
			label.Text = format(value)
		end)
	end
end

-- Przyciski ---------------------------------------------------------------------------

export type Button = {
	root: TextButton,
	label: TextLabel,
	icon: ImageLabel?,
	set: (text: string?, color: Color3?, enabled: boolean?) -> (),
}

-- Najechanie, wciśnięcie i dźwięk dla dowolnego przycisku.
function Kit.press(button: GuiButton, onClick: () -> (), hover: number?)
	local scale = Kit.new("UIScale", { Name = "Press", Parent = button })
	local function to(value: number, seconds: number)
		Kit.tween(scale, seconds, { Scale = value }, Enum.EasingStyle.Back)
	end
	local big = hover or 1.05
	button.MouseEnter:Connect(function()
		to(big, 0.15)
	end)
	button.MouseLeave:Connect(function()
		to(1, 0.15)
	end)
	button.SelectionGained:Connect(function()
		to(big, 0.15)
	end)
	button.SelectionLost:Connect(function()
		to(1, 0.15)
	end)
	button.MouseButton1Down:Connect(function()
		to(0.94, 0.06)
	end)
	button.MouseButton1Up:Connect(function()
		to(1, 0.15)
	end)
	button.Activated:Connect(function()
		sound("ui_click")
		onClick()
	end)
end

-- Gruby kolorowy przycisk z ciemną dolną krawędzią.
-- options: text, icon, color, size, position, anchor, onClick, radius, outline, iconScale, textScale, align, z, order, name, studs (false = gładki)
function Kit.button(parent: Instance?, options: Props): Button
	local color: Color3 = options.color or Kit.Color.green
	local radius = options.radius or 10
	local root = Kit.new("TextButton", {
		Name = options.name or "Button",
		Size = options.size,
		Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero,
		ZIndex = options.z or 1,
		LayoutOrder = options.order or 0,
	})
	Kit.corner(root, radius)
	Kit.outline(root, options.outline or 3)
	-- Spód (cień przycisku) i jaśniejszy wierzch.
	local face = Kit.new("Frame", { Name = "Face", Size = UDim2.new(1, 0, 1, -5), BackgroundColor3 = Kit.Color.white, Parent = root })
	Kit.corner(face, radius)
	local shade = Kit.gradient(face, color, color)
	if options.studs ~= false then
		Kit.pattern(face, "studs", 14, 0.86)
	end
	local shine = Kit.new("Frame", {
		Name = "Shine", Position = UDim2.fromOffset(4, 3), Size = UDim2.new(1, -8, 0.38, 0),
		BackgroundColor3 = Kit.Color.white, BackgroundTransparency = 0.78, Parent = face,
	})
	Kit.corner(shine, math.max(3, radius - 4))
	local hasText = options.text ~= nil and options.text ~= ""
	local icon: ImageLabel? = nil
	if options.icon then
		local scale = options.iconScale or 0.8
		icon = Kit.icon(face, options.icon, {
			size = UDim2.fromScale(scale, scale), z = 3,
			anchor = Vector2.new(if hasText then 0 else 0.5, 0.5),
			position = if hasText then UDim2.new(0, 6, 0.5, 0) else UDim2.fromScale(0.5, 0.5),
		})
		Kit.new("UIAspectRatioConstraint", { AspectRatio = 1, DominantAxis = Enum.DominantAxis.Height, Parent = icon })
	end
	local height = options.size.Y.Offset
	local left = if icon and hasText then (if height > 0 then height * (options.iconScale or 0.8) + 8 else 44) else 8
	local label = Kit.text(face, {
		name = "Label", text = options.text or "", z = 3, align = options.align,
		size = UDim2.new(1, -left - 8, options.textScale or 0.62, 0), anchor = Vector2.new(0, 0.5),
		position = UDim2.new(0, left, 0.5, 0), stroke = options.stroke or 2.5,
	})
	local enabled = true
	local function set(text: string?, newColor: Color3?, on: boolean?)
		if text then
			label.Text = text
		end
		if newColor then
			root.BackgroundColor3 = Kit.darken(newColor, 0.42)
			shade.Color = ColorSequence.new(Kit.lighten(newColor, 0.12), Kit.darken(newColor, 0.1))
		end
		if on ~= nil then
			enabled = on
			root.Active = on
			root.Selectable = on
		end
	end
	set(nil, color)
	Kit.press(root, function()
		if enabled and options.onClick then
			options.onClick()
		end
	end, options.hover)
	root.Parent = parent
	return { root = root, label = label, icon = icon, set = set }
end

-- Drobne części -------------------------------------------------------------------------

-- Plakietka z napisem, np. rzadkość. color = tło.
function Kit.pill(parent: Instance?, options: Props): (Frame, TextLabel)
	local color: Color3 = options.color
	local pill = Kit.new("Frame", {
		Name = options.name or "Pill", Size = options.size, Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero, ZIndex = options.z or 2, LayoutOrder = options.order or 0,
		BackgroundColor3 = Kit.Color.white,
	})
	Kit.corner(pill, options.radius or 7)
	Kit.outline(pill, options.outline or 2.5)
	Kit.gradient(pill, Kit.lighten(color, 0.25), Kit.darken(color, 0.12))
	local label = Kit.text(pill, {
		text = options.text, size = UDim2.new(1, -12, 0.68, 0), anchor = Vector2.new(0.5, 0.5),
		position = UDim2.fromScale(0.5, 0.5), font = options.font or Kit.Fonts.heavy, stroke = 2,
	})
	pill.Parent = parent
	return pill, label
end

-- Czerwona wstążka "BEST VALUE!" przy prawym górnym rogu.
function Kit.ribbon(parent: Instance, text: string, color: Color3, width: number)
	local holder = Kit.new("Frame", {
		Name = "Ribbon", BackgroundTransparency = 1, AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 8, 0, 6),
		Size = UDim2.fromOffset(width, 30), ZIndex = 6, Parent = parent,
	})
	for side = 0, 1 do
		local tail = Kit.new("Frame", {
			AnchorPoint = Vector2.new(side, 0), Position = UDim2.new(side, if side == 0 then -8 else 8, 0, 6),
			Size = UDim2.fromOffset(24, 26), BackgroundColor3 = Kit.darken(color, 0.38), Parent = holder,
		})
		Kit.outline(tail, 2.5)
	end
	local band = Kit.new("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = Kit.Color.white, ZIndex = 2, Parent = holder })
	Kit.corner(band, 3)
	Kit.outline(band, 2.5)
	Kit.gradient(band, Kit.lighten(color, 0.15), Kit.darken(color, 0.08))
	Kit.text(band, { text = text, font = Kit.Fonts.heavy, size = UDim2.new(1, -10, 0.64, 0), anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), stroke = 2 })
	return holder
end

-- Czerwone kółko z "!" albo liczbą w prawym górnym rogu.
function Kit.badge(parent: Instance, text: string): (Frame, TextLabel)
	local badge = Kit.new("Frame", {
		Name = "Badge", Size = UDim2.fromOffset(26, 26), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -4, 0, 4),
		BackgroundColor3 = Kit.Color.red, ZIndex = 8, Parent = parent,
	})
	Kit.corner(badge, 13)
	Kit.outline(badge, 2.5)
	local label = Kit.text(badge, { text = text, size = UDim2.fromScale(0.9, 0.78), anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), stroke = 0 })
	return badge, label
end

export type Bar = { root: Frame, fill: Frame, label: TextLabel, set: (ratio: number, text: string?, instant: boolean?) -> (), color: (Color3) -> () }

-- Pasek postępu. options: size, position, anchor, color, radius, text, z, order, textScale
function Kit.bar(parent: Instance?, options: Props): Bar
	local radius = options.radius or 9
	local root = Kit.new("Frame", {
		Name = options.name or "Bar", Size = options.size, Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero, BackgroundColor3 = Kit.Color.well, ZIndex = options.z or 1,
		LayoutOrder = options.order or 0,
	})
	Kit.corner(root, radius)
	Kit.outline(root, options.outline or 3)
	local fill = Kit.new("Frame", { Name = "Fill", Size = UDim2.fromScale(0, 1), BackgroundColor3 = Kit.Color.white, Visible = false, Parent = root })
	Kit.corner(fill, radius)
	local shade = Kit.gradient(fill, Kit.Color.white, Kit.Color.white)
	local shine = Kit.new("Frame", { Name = "Shine", Position = UDim2.new(0, 5, 0, 3), Size = UDim2.new(1, -10, 0.3, 0), BackgroundColor3 = Kit.Color.white, BackgroundTransparency = 0.65, Parent = fill })
	Kit.corner(shine, 4)
	local label = Kit.text(root, {
		name = "Label", text = options.text or "", z = 3, size = UDim2.new(1, -12, options.textScale or 0.74, 0),
		anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), stroke = 2.5,
	})
	local function color(value: Color3)
		shade.Color = ColorSequence.new(Kit.lighten(value, 0.2), Kit.darken(value, 0.12))
	end
	color(options.color or Kit.Color.green)
	local last = -1
	local moving: Tween? = nil
	root.Parent = parent
	return {
		root = root, fill = fill, label = label, color = color,
		set = function(ratio: number, text: string?, instant: boolean?)
			local value = math.clamp(ratio, 0, 1)
			if text then
				label.Text = text
			end
			if math.abs(value - last) < 0.001 then
				return
			end
			fill.Visible = value > 0.004
			local size = UDim2.fromScale(value, 1)
			-- Spadek do zera (nowa fala, nowy poziom) bez cofania paska.
			if instant or last < 0 or (last > 0.6 and value < 0.3) then
				-- Trwający ruch nadpisałby nową wielkość w następnej klatce.
				if moving then
					moving:Cancel()
				end
				fill.Size = size
			else
				moving = Kit.tween(fill, 0.25, { Size = size })
			end
			last = value
		end,
	}
end

-- Karta z kolorowym tłem, jasną ramką i czarnym konturem. Zwraca (ramka zewnętrzna, wnętrze).
-- Zawartość wkładaj do wnętrza; ma ten sam układ współrzędnych co karta minus 5 px z każdej strony.
function Kit.card(parent: Instance?, options: Props): (any, Frame)
	local color: Color3 = options.color
	local outer = Kit.new(if options.button then "TextButton" else "Frame", {
		Name = options.name or "Card", Size = options.size or UDim2.fromScale(1, 1), Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero, BackgroundColor3 = Kit.lighten(color, 0.45), ZIndex = options.z or 1,
		LayoutOrder = options.order or 0,
	})
	Kit.corner(outer, 14)
	Kit.outline(outer, 3)
	local inner = Kit.new("Frame", { Name = "Inner", Position = UDim2.fromOffset(5, 5), Size = UDim2.new(1, -10, 1, -10), BackgroundColor3 = Kit.Color.white, Parent = outer })
	Kit.corner(inner, 10)
	Kit.gradient(inner, Kit.darken(color, 0.12), Kit.darken(color, 0.5))
	Kit.pattern(inner, "studs", 30, 0.93)
	outer.Parent = parent
	return outer, inner
end

-- Obrazek z promieniami w tle (górna część karty). icon = nazwa ikony.
function Kit.art(parent: Instance, options: Props): Frame
	local color: Color3 = options.color
	local art = Kit.new("Frame", {
		Name = "Art", Size = options.size, Position = options.position or UDim2.new(), AnchorPoint = options.anchor or Vector2.zero,
		BackgroundColor3 = Kit.Color.white, ClipsDescendants = true, Parent = parent,
	})
	Kit.corner(art, options.radius or 9)
	Kit.gradient(art, Kit.lighten(color, 0.12), Kit.darken(color, 0.55))
	Kit.rays(art, Kit.lighten(color, 0.7), 0.62)
	if options.icon then
		Kit.icon(art, options.icon, { anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), size = UDim2.fromScale(0.92, 0.92), z = 3 })
	end
	return art
end

-- Miecz albo zbroja: ikona z arkusza, bez niej model 3D z ReplicatedStorage.Gear, na końcu ogólna ikona.
function Kit.item(parent: Instance, itemId: string, options: Props): GuiObject
	local item = (Items.ById :: any)[itemId]
	local sword = item ~= nil and item.kind == "sword"
	if Icons.ready("item_" .. itemId) then
		return Kit.icon(parent, "item_" .. itemId, options)
	end
	local gear = ReplicatedStorage:FindFirstChild("Gear")
	local folder = gear and gear:FindFirstChild(if sword then "Swords" else "Armors")
	local model = folder and folder:FindFirstChild(itemId)
	if not model or not model:IsA("Model") then
		return Kit.icon(parent, if sword then "sword" else "armor", options)
	end
	local view = Kit.new("ViewportFrame", {
		Name = "Item", Size = options.size or UDim2.fromScale(1, 1), Position = options.position or UDim2.new(),
		AnchorPoint = options.anchor or Vector2.zero, ZIndex = options.z or 1,
		Ambient = rgb(170, 170, 185), LightColor = rgb(255, 250, 235), LightDirection = Vector3.new(-1, -1.5, -1),
		ImageColor3 = if options.dark then rgb(20, 20, 30) else Kit.Color.white,
	})
	local copy = model:Clone()
	copy.Parent = view
	local box, size = copy:GetBoundingBox()
	local camera = Kit.new("Camera", { FieldOfView = 30, Parent = view })
	local radius = size.Magnitude / 2
	local distance = radius / math.sin(math.rad(15)) * 0.86
	-- Przód modelu to -Z, więc kamera stoi z przodu, lekko z boku i z góry.
	local target = box.Position
	local direction = (model:GetPivot().Rotation * Vector3.new(0.35, 0.18, -1)).Unit
	camera.CFrame = CFrame.lookAt(target + direction * distance, target)
	if sword then
		camera.CFrame *= CFrame.Angles(0, 0, math.rad(-35))
	end
	view.CurrentCamera = camera
	view.Parent = parent
	return view
end

-- Przewijana siatka --------------------------------------------------------------------------

export type Grid = { root: ScrollingFrame, layout: UIGridLayout, fit: (count: number, width: number) -> () }

-- options: size, position, cell (Vector2), gap, padding. Po zmianie liczby kart albo szerokości wywołaj fit(ile, szerokość).
function Kit.grid(parent: Instance, options: Props): Grid
	local gap, padding = options.gap or 14, options.padding or 8
	local cell: Vector2 = options.cell
	local root = Kit.scroll(parent, options)
	Kit.new("UIPadding", { PaddingTop = UDim.new(0, padding), PaddingLeft = UDim.new(0, padding), PaddingRight = UDim.new(0, padding), PaddingBottom = UDim.new(0, padding), Parent = root })
	local layout = Kit.new("UIGridLayout", {
		SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center,
		CellSize = UDim2.fromOffset(cell.X, cell.Y), CellPadding = UDim2.fromOffset(gap, gap), Parent = root,
	})
	return {
		root = root, layout = layout,
		fit = function(count: number, width: number)
			-- Karty rozciągają się, żeby wypełnić cały wiersz.
			local free = width - 2 * padding - 12
			local columns = math.max(1, (free + gap) // (cell.X + gap))
			local wide = math.min(cell.X * 1.35, (free - (columns - 1) * gap) / columns)
			layout.CellSize = UDim2.fromOffset(math.floor(wide), cell.Y)
			layout.FillDirectionMaxCells = columns
			local rows = math.ceil(count / columns)
			root.CanvasSize = UDim2.fromOffset(0, rows * (cell.Y + gap) - gap + 2 * padding + 6)
		end,
	}
end
function Kit.scroll(parent: Instance, options: Props): ScrollingFrame
	return Kit.new("ScrollingFrame", {
		Name = options.name or "Scroll", Size = options.size or UDim2.fromScale(1, 1), Position = options.position or UDim2.new(),
		BackgroundTransparency = 1, ScrollBarThickness = 10, ScrollBarImageColor3 = Kit.Color.muted,
		ScrollingDirection = Enum.ScrollingDirection.Y, VerticalScrollBarInset = Enum.ScrollBarInset.None,
		ElasticBehavior = Enum.ElasticBehavior.WhenScrollable, CanvasSize = UDim2.new(), Selectable = false, Parent = parent,
	})
end

-- Ekran i okno -------------------------------------------------------------------------------

export type Space = { width: number, height: number, scale: number, touch: boolean, compact: boolean, portrait: boolean }
export type Screen = { gui: ScreenGui, root: Frame, space: Space, onLayout: ((Space) -> ()) -> () }

-- ScreenGui z ramką `root`, w której 1 px = 1 px projektu. Komputer: co najmniej 1280x720,
-- telefon poziomo: co najmniej ok. 800x460 (space.compact), pionowo: 460 szerokości (space.portrait).
function Kit.screen(name: string, order: number, fullscreen: boolean?): Screen
	local gui = Kit.new("ScreenGui", {
		Name = name, ResetOnSpawn = false, DisplayOrder = order, ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		ScreenInsets = if fullscreen then Enum.ScreenInsets.DeviceSafeInsets else Enum.ScreenInsets.CoreUISafeInsets,
	})
	local root = Kit.new("Frame", { Name = "Root", BackgroundTransparency = 1, Parent = gui })
	local scale = Kit.new("UIScale", { Parent = root })
	local space: Space = { width = 1280, height = 720, scale = 1, touch = false, compact = false, portrait = false }
	local listeners: { (Space) -> () } = {}
	local function layout()
		local size = gui.AbsoluteSize
		if size.X < 1 or size.Y < 1 then
			return
		end
		local short, long = math.min(size.X, size.Y), math.max(size.X, size.Y)
		space.compact = short < 600
		space.scale = if space.compact then math.max(0.5, short / 460) else math.min(short / 720, long / 1180)
		space.width, space.height = size.X / space.scale, size.Y / space.scale
		space.portrait = size.X < size.Y
		space.touch = UserInputService.PreferredInput == Enum.PreferredInput.Touch
		scale.Scale = space.scale
		root.Size = UDim2.fromOffset(space.width, space.height)
		for _, listener in listeners do
			listener(space)
		end
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(layout)
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	layout()
	return {
		gui = gui, root = root, space = space,
		onLayout = function(listener)
			table.insert(listeners, listener)
			listener(space)
		end,
	}
end

export type Window = {
	root: Frame,
	header: Frame, -- pasek tytułu; wolne miejsce po prawej do 70 px od krawędzi
	body: Frame, -- wnętrze okna
	title: TextLabel,
	width: number, -- rozmiar body w px projektu
	height: number,
	resize: (Space) -> (),
}

local HEADER = 62
-- Okno: ciemne tło w kratkę, kolorowy pasek tytułu, czerwony X.
-- options: title, icon, color, width, height, onClose
function Kit.window(parent: Instance, options: Props): Window
	local color: Color3 = options.color
	local root = Kit.new("Frame", { Name = options.name or "Window", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = Kit.Color.panel, Active = true })
	Kit.corner(root, 16)
	Kit.outline(root, 4)
	Kit.pattern(root, "checker", 56, 0.965)
	local header = Kit.new("Frame", { Name = "Header", Size = UDim2.new(1, 0, 0, HEADER), BackgroundColor3 = Kit.Color.white, ZIndex = 2, Parent = root })
	Kit.corner(header, 16)
	Kit.gradient(header, Kit.lighten(color, 0.18), Kit.darken(color, 0.08))
	Kit.pattern(header, "checker", 40, 0.9)
	-- Prostuje dolne rogi paska i oddziela go od wnętrza.
	Kit.new("Frame", { Name = "Edge", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, 3), Size = UDim2.new(1, 0, 0, 4), BackgroundColor3 = Kit.Color.ink, ZIndex = 2, Parent = header })
	if options.icon then
		Kit.icon(header, options.icon, { size = UDim2.fromOffset(76, 76), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 6, 0.5, -6), rotation = -6, z = 4 })
	end
	local left = if options.icon then 88 else 18
	local title = Kit.text(header, { name = "Title", text = options.title, align = "Left", size = UDim2.new(0.5, -left, 0, 42), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, left, 0.5, -1), z = 4, stroke = 3.5 })
	Kit.button(header, {
		name = "Close", text = "X", color = Kit.Color.red, size = UDim2.fromOffset(56, 54), anchor = Vector2.new(1, 0.5),
		position = UDim2.new(1, -4, 0.5, 0), radius = 12, z = 5, studs = false, onClick = options.onClose,
	})
	local body = Kit.new("Frame", { Name = "Body", BackgroundTransparency = 1, Position = UDim2.fromOffset(0, HEADER + 3), Size = UDim2.new(1, 0, 1, -HEADER - 3), Parent = root })
	root.Parent = parent
	local window: Window
	window = {
		root = root, header = header, body = body, title = title, width = 0, height = 0,
		resize = function(space: Space)
			local width = math.min(options.width or 1000, space.width - 28)
			local height = math.min(options.height or 620, space.height - (if space.compact then 14 else 60))
			root.Size = UDim2.fromOffset(width, height)
			window.width, window.height = width, height - HEADER - 3
		end,
	}
	return window
end

return Kit
