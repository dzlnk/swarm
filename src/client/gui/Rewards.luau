--!strict
-- Łup z bossa (skrzynia) i ekran wyników po rundzie.
local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Kit = require("./Kit")
local Icons = require("./Icons")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))

type Loot = { itemId: string, isNew: boolean, money: number }
type Results = {
	arena: string, wave: number, best: number, isRecord: boolean, kills: number, level: number, money: number,
	loot: { string }, unlocked: string?,
}

local CENTER = Vector2.new(0.5, 0.5)
local MIDDLE = UDim2.fromScale(0.5, 0.5)
local NEW_SECONDS, DUPLICATE_SECONDS = 5, 3.2 -- karta łupu w trakcie gry
local CONFETTI = 24
local CONFETTI_COLORS = { Kit.Color.yellow, Kit.Color.pink, Kit.Color.cyan, Kit.Color.green, Kit.Color.orange, Kit.Color.purple }

local Rewards = {}

-- Wspólne ------------------------------------------------------------------------

-- Liczby pełne do 99 999, dalej skrót.
local function number(value: number): string
	if value >= 100000 then
		return Kit.short(value)
	end
	local text = tostring(math.floor(value))
	return if #text > 3 then `{string.sub(text, 1, #text - 3)},{string.sub(text, -3)}` else text
end

local function itemStat(item: any): (string, string)
	if item.kind == "sword" then
		return `{number(item.damage)} damage`, "sword"
	elseif (item.defense or 0) > 0 then
		return `+{number(item.health)} health, {Kit.percent(item.defense)} defense`, "armor"
	end
	return `+{number(item.health)} health`, "armor"
end

-- O ile lepsza od tego, co gracz ma na sobie; nil, gdy nie jest lepsza.
local function better(profile: any, item: any): string?
	local worn = profile and (Items.ById :: any)[profile[item.kind]]
	if not worn or worn.id == item.id then
		return nil
	end
	local key = if item.kind == "sword" then "damage" else "health"
	local gain = item[key] - worn[key]
	return if gain > 0 then `+{number(gain)} {key} better than yours!` else nil
end

-- Kręci promieniami, dopóki obiekt istnieje. Obracane mogą być tylko promienie poza ramką z ClipsDescendants.
local function spin(rays: ImageLabel)
	if GuiService.ReducedMotionEnabled then
		return
	end
	task.spawn(function()
		while rays:IsDescendantOf(game) do
			rays.Rotation = (rays.Rotation + task.wait() * 14) % 360
		end
	end)
end

-- Promienie i poświata za najważniejszym elementem ekranu.
local function burst(parent: Instance, color: Color3, size: number, position: UDim2): Frame
	local holder = Kit.new("Frame", { Name = "Burst", BackgroundTransparency = 1, AnchorPoint = CENTER, Position = position, Size = UDim2.fromOffset(size, size) })
	local rays = Kit.rays(holder, Kit.lighten(color, 0.25), 0.62)
	rays.Size = UDim2.fromScale(1, 1)
	local glow = Kit.new("ImageLabel", { Name = "Glow", AnchorPoint = CENTER, Position = MIDDLE, Size = UDim2.fromScale(0.62, 0.62), ImageColor3 = color, ImageTransparency = 0.25, ZIndex = 2, Parent = holder })
	glow.Visible = Icons.set(glow, "glow")
	holder.Parent = parent
	spin(rays)
	return holder
end

local function shake(object: GuiObject, seconds: number, alive: () -> boolean)
	local steps = if GuiService.ReducedMotionEnabled then 0 else math.floor(seconds / 0.06)
	for step = 1, steps do
		if not alive() then
			return
		end
		Kit.tween(object, 0.06, { Rotation = (if step % 2 == 0 then 1 else -1) * (3 + 9 * step / steps) })
		task.wait(0.06)
	end
	Kit.tween(object, 0.06, { Rotation = 0 }) -- zastępuje ostatni ruch, który mógł się jeszcze nie skończyć
end

local function confetti(parent: Instance, space: Kit.Space)
	if GuiService.ReducedMotionEnabled then
		return
	end
	local holder = Kit.new("Frame", { Name = "Confetti", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 8, Parent = parent })
	local random = Random.new()
	for i = 1, CONFETTI do
		local x = (i - 0.5) / CONFETTI * space.width
		local piece = Kit.new("Frame", {
			Name = "Piece", AnchorPoint = CENTER, Position = UDim2.fromOffset(x, -30 - random:NextNumber(0, 220)),
			Size = UDim2.fromOffset(random:NextInteger(10, 15), random:NextInteger(16, 24)), Rotation = random:NextNumber(0, 360),
			BackgroundColor3 = CONFETTI_COLORS[i % #CONFETTI_COLORS + 1], Parent = holder,
		})
		Kit.corner(piece, 3)
		Kit.outline(piece, 2)
		Kit.tween(piece, random:NextNumber(2.4, 4), {
			Position = UDim2.fromOffset(x + random:NextNumber(-90, 90), space.height + 40),
			Rotation = piece.Rotation + random:NextNumber(-540, 540),
		}, Enum.EasingStyle.Linear)
	end
	task.delay(4.2, function()
		holder:Destroy()
	end)
end

function Rewards.start(ctx: any)
	local player: Player = ctx.player
	local lootRemote = ctx.remotes:WaitForChild("Loot") :: RemoteEvent
	local resultsRemote = ctx.remotes:WaitForChild("Results") :: RemoteEvent
	local screen = Kit.screen("Rewards", 35)
	local root = screen.root

	local phase = "Lobby"
	local function inRun(): boolean
		return phase == "Playing" or phase == "Dead"
	end
	local function gamepad(button: GuiButton)
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			GuiService.SelectedObject = button
		end
	end

	-- Ciemne tło na cały ekran, razem z zawartością w środku.
	local function overlay(name: string, z: number): (Frame, TextButton)
		local layer = Kit.new("Frame", { Name = name, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = z, SelectionGroup = true, Parent = root })
		for _, side in { "Up", "Down", "Left", "Right" } do
			(layer :: any)["SelectionBehavior" .. side] = Enum.SelectionBehavior.Stop
		end
		local dim = Kit.new("TextButton", {
			Name = "Dim", BackgroundColor3 = Color3.fromRGB(8, 6, 20), BackgroundTransparency = 1, Selectable = false, Active = true,
			AnchorPoint = CENTER, Position = MIDDLE, Size = UDim2.new(1, 600, 1, 600), Parent = layer,
		})
		Kit.tween(dim, 0.2, { BackgroundTransparency = 0.3 })
		return layer, dim
	end

	local function equip(button: Kit.Button, itemId: string): boolean
		button.set("...", nil, false)
		local ok, reason = ctx.data.action("equip", itemId)
		if not button.root.Parent then
			return ok
		elseif ok then
			Kit.sound("ui_equip")
			button.set("Equipped!", Kit.Color.blue, false)
			Kit.pop(button.label, 0.7, 0.2)
		else
			Kit.sound("ui_error")
			button.set("Equip", nil, true)
			ctx.notice("bad", reason or "Could not equip it")
		end
		return ok
	end

	-- Łup w trakcie gry: mała karta po prawej -------------------------------------------

	local toasts: { Loot } = {}
	local toast: Frame? = nil
	local toastRun = 0

	local function toastPlace(card: GuiObject, shown: boolean): UDim2
		local space, height = screen.space, card.Size.Y.Offset
		-- Na telefonie prawy dolny róg należy do skoku, a pionowo jest nad nim jeszcze pasek życia.
		local free = if space.portrait then 312 else 212
		local y = if space.touch or space.compact then space.height - free - height / 2 else space.height * 0.52
		return UDim2.fromOffset(if shown then space.width - 16 else space.width + card.Size.X.Offset + 60, y)
	end

	local function buildToast(loot: Loot): (Frame, () -> ())
		local item = (Items.ById :: any)[loot.itemId]
		local color, rarity = Kit.rarity(item.rarity)
		local card, inner = Kit.card(nil, { name = "LootToast", color = color, size = UDim2.fromOffset(328, 124), anchor = Vector2.new(1, 0.5) })
		local art = Kit.art(inner, { color = color, size = UDim2.fromOffset(102, 102), position = UDim2.fromOffset(6, 6) })
		local chest = Kit.icon(inner, "chest", { size = UDim2.fromOffset(104, 104), anchor = CENTER, position = UDim2.fromOffset(57, 55), z = 4 })
		local text = Kit.new("Frame", { Name = "Text", BackgroundTransparency = 1, Position = UDim2.fromOffset(118, 0), Size = UDim2.fromOffset(194, 114), ZIndex = 3, Parent = inner })
		local head = Kit.text(text, { name = "Head", text = "BOSS LOOT!", color = Kit.Color.yellow, align = "Left", size = UDim2.new(1, 0, 0, 34), position = UDim2.fromOffset(0, 40), stroke = 3 })
		return card, function()
			Kit.setIcon(chest, "chest_open")
			Kit.sound("loot")
			Kit.pop(chest, 0.7, 0.25)
			task.wait(0.4)
			if not card.Parent then
				return
			end
			chest:Destroy()
			local view = Kit.item(art, item.id, { size = UDim2.fromScale(0.94, 0.94), anchor = CENTER, position = MIDDLE, z = 3 })
			Kit.pop(view, 0.4, 0.3)
			head.Size, head.Position = UDim2.new(1, 0, 0, 24), UDim2.fromOffset(0, 5)
			head.Text = if loot.isNew then "NEW BOSS LOOT!" else "DUPLICATE"
			Kit.text(text, { name = "Title", text = item.name, align = "Left", size = UDim2.new(1, 0, 0, 30), position = UDim2.fromOffset(0, 29), stroke = 3 })
			Kit.pill(text, { text = string.upper(rarity), color = color, size = UDim2.fromOffset(112, 22), position = UDim2.fromOffset(2, 62) })
			Kit.text(text, {
				name = "Stat", text = if loot.isNew then (itemStat(item)) else "+" .. Kit.money(loot.money), color = Kit.Color.money, align = "Left",
				size = UDim2.new(1, 0, 0, if loot.isNew then 22 else 27), position = UDim2.fromOffset(0, if loot.isNew then 88 else 86),
			})
		end
	end

	local function runToasts()
		toastRun += 1
		local mine = toastRun
		local function alive(): boolean
			return toastRun == mine
		end
		-- Karty ulepszeń i wejście bossa mają pierwszeństwo.
		local function busy(): boolean
			return player:GetAttribute("UiOpen") == true or player:GetAttribute("Cinematic") == true
		end
		while alive() and #toasts > 0 do
			if busy() then
				task.wait(0.1)
				continue
			end
			local loot = table.remove(toasts, 1) :: Loot
			local card, reveal = buildToast(loot)
			toast = card
			card.Position = toastPlace(card, false)
			card.Parent = root
			Kit.tween(card, 0.35, { Position = toastPlace(card, true) }, Enum.EasingStyle.Back)
			task.wait(0.45)
			if not alive() then
				break
			end
			local chest = card:FindFirstChild("Icon", true) :: GuiObject?
			if chest then
				shake(chest, 0.4, alive)
			end
			if not alive() then
				break
			end
			task.spawn(reveal)
			local left = if loot.isNew then NEW_SECONDS else DUPLICATE_SECONDS
			while alive() and left > 0 do
				card.Visible = not busy()
				local passed = task.wait(0.1)
				if card.Visible then
					left -= passed
				end
			end
			if not alive() then
				break
			end
			Kit.tween(card, 0.25, { Position = toastPlace(card, false) }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
			task.wait(0.28)
			card:Destroy()
			if toast == card then
				toast = nil
			end
		end
	end
	local function clearToasts()
		toastRun += 1
		table.clear(toasts)
		if toast then
			toast:Destroy()
			toast = nil
		end
	end

	-- Łup w lobby i na wynikach: skrzynia na cały ekran ---------------------------------------

	local reveals: { Loot } = {}
	local loot: any = nil -- { layer, close, layout }

	local nextReveal: () -> ()
	local function openLoot(entry: Loot)
		local item = (Items.ById :: any)[entry.itemId]
		local color, rarity = Kit.rarity(item.rarity)
		local layer, dim = overlay("Loot", 10)
		local stage = Kit.new("Frame", { Name = "Stage", BackgroundTransparency = 1, AnchorPoint = CENTER, Position = MIDDLE, Size = UDim2.fromScale(1, 1), ZIndex = 2, Parent = layer })
		local handle: any = { layer = layer }
		loot = handle
		ctx.hold("loot", true)
		local shown, closed = false, false
		handle.close = function()
			if closed then
				return
			end
			closed = true
			loot = nil
			if GuiService.SelectedObject and GuiService.SelectedObject:IsDescendantOf(layer) then
				GuiService.SelectedObject = nil
			end
			layer:Destroy()
			ctx.hold("loot", false)
			nextReveal()
		end
		local function alive(): boolean
			return not closed and not shown
		end

		local title = Kit.text(stage, { name = "Title", text = "BOSS LOOT!", color = Kit.Color.yellow, size = UDim2.new(1, -40, 0, 64), anchor = CENTER, position = UDim2.new(0.5, 0, 0.5, -190), stroke = 5, z = 4 })
		local chest = Kit.icon(stage, "chest", { name = "Chest", size = UDim2.fromOffset(250, 250), anchor = CENTER, position = UDim2.new(0.5, 0, 0.5, 20), z = 3 })

		local function showItem()
			if not alive() then
				return
			end
			shown = true
			title:Destroy()
			chest:Destroy()
			if not stage:FindFirstChild("Burst") then
				burst(stage, color, 2000, MIDDLE)
			end
			local small = screen.space.compact
			local width, height, artHeight = 400, if small then 408 else 470, if small then 166 else 224
			local card, inner = Kit.card(stage, { name = "Item", color = color, size = UDim2.fromOffset(width, height), anchor = CENTER, position = MIDDLE, z = 4 })
			local art = Kit.art(inner, { color = color, size = UDim2.new(1, -12, 0, artHeight), position = UDim2.fromOffset(6, 6) })
			local view = Kit.item(art, item.id, { size = UDim2.fromOffset(artHeight - 14, artHeight - 14), anchor = CENTER, position = UDim2.new(0.5, 0, 0.5, -4), z = 3 })
			Kit.pill(inner, { text = string.upper(rarity), color = color, size = UDim2.fromOffset(168, 34), anchor = CENTER, position = UDim2.new(0.5, 0, 0, artHeight + 6), z = 4 })
			Kit.text(inner, { name = "Title", text = item.name, size = UDim2.new(1, -20, 0, 44), position = UDim2.fromOffset(10, artHeight + 28), stroke = 3.5 })
			if entry.isNew then
				local stat, icon = itemStat(item)
				local line = Kit.new("Frame", { Name = "Stat", BackgroundColor3 = Kit.Color.ink, BackgroundTransparency = 0.5, Size = UDim2.new(1, -36, 0, 40), Position = UDim2.fromOffset(18, artHeight + 78), Parent = inner })
				Kit.corner(line, 9)
				Kit.icon(line, icon, { size = UDim2.fromOffset(48, 48), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, -4, 0.5, 0) })
				Kit.text(line, { text = stat, size = UDim2.new(1, -60, 0, 28), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 50, 0.5, 0) })
				local gain = better(ctx.data.profile(), item)
				if gain then
					Kit.text(inner, { name = "Better", text = gain, color = Kit.Color.money, size = UDim2.new(1, -36, 0, 27), position = UDim2.fromOffset(18, artHeight + 123) })
				end
				Kit.ribbon(card, "NEW!", Kit.Color.red, 110)
				local profile = ctx.data.profile()
				local worn = profile ~= nil and profile[item.kind] == item.id
				local equipButton: Kit.Button
				equipButton = Kit.button(inner, {
					name = "Equip", text = if worn then "Equipped!" else "Equip", icon = "check", color = if worn then Kit.Color.blue else Kit.Color.green,
					size = UDim2.new(0.5, -15, 0, 60), position = UDim2.new(0, 10, 1, -70), iconScale = 0.95,
					onClick = function()
						if equip(equipButton, item.id) then
							task.wait(0.6)
							handle.close()
						end
					end,
				})
				if worn then
					equipButton.set(nil, nil, false)
				end
				Kit.button(inner, { name = "Nice", text = "Nice!", color = Kit.Color.yellow, size = UDim2.new(0.5, -15, 0, 60), position = UDim2.new(0.5, 5, 1, -70), onClick = handle.close })
				gamepad(if worn then inner:FindFirstChild("Nice") :: any else equipButton.root)
			else
				Kit.text(inner, { name = "Duplicate", text = "You already have this one", color = Kit.Color.muted, size = UDim2.new(1, -36, 0, 26), position = UDim2.fromOffset(18, artHeight + 74) })
				Kit.text(inner, { name = "Money", text = "+" .. Kit.money(entry.money), color = Kit.Color.money, size = UDim2.new(1, -36, 0, if small then 46 else 54), position = UDim2.fromOffset(18, artHeight + 102), stroke = 4 })
				local nice = Kit.button(inner, { name = "Nice", text = "Nice!", color = Kit.Color.yellow, size = UDim2.new(1, -20, 0, 60), position = UDim2.new(0, 10, 1, -70), onClick = handle.close })
				gamepad(nice.root)
				Kit.sound("money")
				task.delay(4, handle.close)
			end
			Kit.pop(card, 0.5, 0.35)
			Kit.pop(view, 0.3, 0.5)
		end
		dim.Activated:Connect(showItem) -- kliknięcie pomija skrzynię

		task.spawn(function()
			local quick = if entry.isNew then 1 else 0.45
			chest.Position = UDim2.new(0.5, 0, 0, -160)
			Kit.pop(title, 0.4)
			Kit.tween(chest, 0.45 * quick + 0.1, { Position = UDim2.new(0.5, 0, 0.5, 20) }, Enum.EasingStyle.Bounce)
			task.wait(0.5 * quick + 0.15)
			if not alive() then
				return
			end
			shake(chest, 0.9 * quick, alive)
			if not alive() then
				return
			end
			Kit.setIcon(chest, "chest_open")
			Kit.sound("loot")
			burst(stage, color, 2000, MIDDLE)
			Kit.pop(chest, 0.8, 0.3)
			task.wait(0.55 * quick)
			showItem()
		end)
	end
	nextReveal = function()
		if not loot and #reveals > 0 and not inRun() then
			openLoot(table.remove(reveals, 1) :: Loot)
		end
	end

	-- Wyniki --------------------------------------------------------------------------------

	local results: any = nil -- { layer, layout, close, leave }

	local function openResults(data: Results)
		if results then
			results.close()
		end
		local arena = Config.Arenas[data.arena] or Config.Arenas.City
		local gold = data.isRecord
		local layer = overlay("Results", 2)
		local handle: any = { layer = layer }
		results = handle
		ctx.hold("results", true)
		local content: Frame? = nil
		-- Zamyka i od razu wraca do lobby; bez tego gracz czekałby na koniec Config.ResultsSeconds.
		handle.leave = function()
			handle.close()
			if player:GetAttribute("Phase") == "Results" then
				task.spawn(ctx.data.action, "exit")
			end
		end
		handle.close = function()
			if results ~= handle then
				return
			end
			results = nil
			local selected = GuiService.SelectedObject
			if selected and selected:IsDescendantOf(layer) then
				GuiService.SelectedObject = nil
			end
			layer:Destroy()
			ctx.hold("results", false)
		end

		local function build(space: Kit.Space, first: boolean)
			if content then
				content:Destroy()
			end
			local stage = Kit.new("Frame", { Name = "Stage", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 2, Parent = layer })
			content = stage
			local portrait = space.portrait
			local small = space.compact and not portrait
			local gap = if small then 10 else 14
			local pad = gap + 2
			local width = math.min(if portrait then 436 else 880, space.width - 20)
			local inside = width - 2 * pad
			local titleHeight = if small then 62 elseif portrait then 72 else 92
			local stripHeight = if small then 64 elseif portrait then 126 else 124
			local statHeight = if small then 82 elseif portrait then 86 else 104
			local extraHeight = if small then 104 elseif portrait then 116 else 128
			local buttonHeight = if small then 54 else 66
			local both = data.unlocked ~= nil and #data.loot > 0
			local statRows = if portrait then 2 else 1
			local extraRows = if portrait and both then 2 else 1
			local height = 2 * pad + stripHeight + gap + statRows * (statHeight + gap) + extraRows * (extraHeight + gap) + buttonHeight
			-- Tytuł zachodzi na górną krawędź okna.
			local lap = titleHeight * (if small then 0.3 else 0.34)
			local top = math.max(2, (space.height - height - titleHeight + lap) / 2)

			burst(stage, if gold then Kit.Color.yellow else Color3.fromRGB(214, 62, 90), 2000, UDim2.new(0.5, 0, 0, top + titleHeight / 2))
			local panel = Kit.new("Frame", { Name = "Panel", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, top + titleHeight - lap), Size = UDim2.fromOffset(width, height), BackgroundColor3 = Kit.Color.panel, ZIndex = 3, Parent = stage })
			Kit.corner(panel, 18)
			Kit.outline(panel, 4)
			Kit.pattern(panel, "checker", 56, 0.965)
			local banner = Kit.new("Frame", { Name = "Banner", BackgroundTransparency = 1, AnchorPoint = CENTER, Position = UDim2.new(0.5, 0, 0, top + titleHeight / 2), Size = UDim2.fromOffset(width, titleHeight), ZIndex = 5, Parent = stage })
			local title = Kit.text(banner, {
				name = "Title", text = if gold then "NEW RECORD!" else "RUN OVER", color = if gold then Kit.Color.yellow else Kit.Color.white,
				size = UDim2.new(1, -150, 1, 0), anchor = CENTER, position = MIDDLE, stroke = 5.5, z = 2,
			})
			local reach = math.min(titleHeight * (if gold then 3.35 else 2.75), width / 2 - titleHeight * 0.36)
			for side = -1, 1, 2 do
				Kit.icon(banner, if gold then "crown" else "skull", { size = UDim2.fromOffset(titleHeight * 0.92, titleHeight * 0.92), anchor = CENTER, position = UDim2.new(0.5, side * reach, 0.5, 0), rotation = side * 12 })
			end

			-- Obraz areny z nazwą i rekordem.
			local y = pad
			local strip = Kit.new("Frame", { Name = "Strip", Position = UDim2.fromOffset(pad, y), Size = UDim2.fromOffset(inside, stripHeight), BackgroundColor3 = Kit.Color.panelLight, ClipsDescendants = true, Parent = panel })
			Kit.corner(strip, 12)
			Kit.outline(strip, 3)
			local picture = Kit.icon(strip, "arena_" .. arena.id, { name = "Picture" })
			picture.ScaleType = Enum.ScaleType.Crop
			Kit.corner(picture, 12)
			local fade = Kit.new("Frame", { Name = "Fade", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Kit.Color.ink, ZIndex = 2, Parent = strip })
			Kit.corner(fade, 12)
			local fadeGradient = Kit.gradient(fade, Kit.Color.white, Kit.Color.white, 90)
			fadeGradient.Transparency = NumberSequence.new(0.85, 0.2)
			local nameHeight = if small then 32 elseif portrait then 34 else 40
			Kit.text(strip, { name = "Arena", text = arena.name, align = "Left", size = UDim2.new(1, -230, 0, nameHeight), anchor = Vector2.new(0, 1), position = UDim2.new(0, 14, 1, -7), stroke = 3.5, z = 3 })
			Kit.text(strip, { name = "Best", text = `Best wave: {data.best}`, align = "Right", color = Kit.Color.yellow, size = UDim2.new(0, 196, 0, nameHeight - 6), anchor = Vector2.new(1, 1), position = UDim2.new(1, -14, 1, -9), stroke = 3, z = 3 })
			y += stripHeight + gap

			-- Statystyki.
			local stats = {
				{ "Wave", "trophy", Kit.Color.orange, data.wave, tostring },
				{ "Kills", "skull", Kit.Color.red, data.kills, number },
				{ "Level", "star", Kit.Color.blue, data.level, tostring },
				{ "Money", "cash", Kit.Color.green, data.money, function(value: number)
					return "+" .. Kit.money(value)
				end },
			} :: { { any } }
			local columns = if portrait then 2 else 4
			local cell = (inside - (columns - 1) * gap) / columns
			for i, stat in stats do
				local box, inner = Kit.card(panel, {
					name = stat[1], color = stat[3], size = UDim2.fromOffset(cell, statHeight),
					position = UDim2.fromOffset(pad + (i - 1) % columns * (cell + gap), y + (i - 1) // columns * (statHeight + gap)),
				})
				local iconSize = statHeight * 0.82
				Kit.icon(inner, stat[2], { size = UDim2.fromOffset(iconSize, iconSize), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 2, 0.5, 0), z = 3 })
				local left = iconSize + 8
				Kit.text(inner, { name = "Name", text = stat[1], align = "Left", color = Kit.lighten(stat[3], 0.65), size = UDim2.new(1, -left - 4, 0.32, 0), position = UDim2.new(0, left, 0.1, 0), z = 3 })
				local value = Kit.text(inner, { name = "Value", text = stat[5](if first then 0 else math.floor(stat[4])), align = "Left", size = UDim2.new(1, -left - 4, 0.5, 0), position = UDim2.new(0, left, 0.42, 0), stroke = 3, z = 3 })
				if first then
					task.delay(0.25 + i * 0.16, function()
						if box.Parent then
							Kit.counter(value, function(shown)
								return stat[5](math.floor(shown + 0.5))
							end)(stat[4])
							Kit.pop(box, 0.86, 0.25)
						end
					end)
				end
			end
			y += statRows * (statHeight + gap)

			-- Łupy i nowa arena; bez nich podpowiedź, który boss jest następny.
			local half = if both and not portrait then (inside - gap) / 2 else inside
			local x = pad
			if #data.loot > 0 or not data.unlocked then
				local well = Kit.new("Frame", { Name = "Loot", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(half, extraHeight), BackgroundColor3 = Kit.Color.well, Parent = panel })
				Kit.corner(well, 12)
				Kit.outline(well, 3)
				if #data.loot > 0 then
					local tile = extraHeight - 18
					local chestSize = tile * 0.92
					Kit.icon(well, "chest_open", { size = UDim2.fromOffset(chestSize, chestSize), anchor = CENTER, position = UDim2.fromOffset(10 + tile / 2, extraHeight / 2 - 11) })
					Kit.text(well, { name = "Head", text = "Boss loot", color = Kit.Color.yellow, size = UDim2.fromOffset(tile + 4, 24), anchor = CENTER, position = UDim2.fromOffset(12 + tile / 2, extraHeight - 18), z = 3 })
					-- Mało rzeczy: szerokie kafle z nazwą, dużo: wąskie, same obrazki.
					local start, tileGap = tile + 24, 12
					local free = half - start - 12
					local slots = math.max(1, math.min(#data.loot, (free + tileGap) // (64 + tileGap)))
					local tileWidth = math.min(170, (free - (slots - 1) * tileGap) / slots)
					local named = tileWidth >= 124
					for i, id in data.loot do
						local item = (Items.ById :: any)[id]
						if i > slots or not item then
							break
						end
						local color = Kit.rarity(item.rarity)
						local card, inner = Kit.card(well, { name = "Tile" .. i, color = color, size = UDim2.fromOffset(tileWidth, tile), position = UDim2.fromOffset(start + (i - 1) * (tileWidth + tileGap), 9) })
						if i == slots and #data.loot > slots then
							Kit.text(inner, { text = `+{#data.loot - slots + 1}`, size = UDim2.new(1, -8, 0, 36), anchor = CENTER, position = MIDDLE, stroke = 3 })
						else
							local rays = Kit.rays(inner, Kit.lighten(color, 0.6), 0.75)
							rays.Size = UDim2.fromScale(1, 1)
							local size = if named then tile * 0.68 else math.min(tileWidth, tile) - 14
							Kit.item(inner, id, { size = UDim2.fromOffset(size, size), anchor = CENTER, position = UDim2.new(0.5, 0, 0.5, if named then -11 else 0), z = 2 })
							if named then
								Kit.text(inner, { name = "Title", text = item.name, size = UDim2.new(1, -4, 0, 23), anchor = Vector2.new(0.5, 1), position = UDim2.new(0.5, 0, 1, -3), stroke = 2.5, z = 3 })
							end
						end
						if first then
							Kit.pop(card, 0.3, 0.4 + i * 0.1)
						end
					end
				else
					local wave = (data.wave // Config.BossEvery + 1) * Config.BossEvery
					local kind = Config.bossFor(arena.id, wave)
					local size = extraHeight - 14
					Kit.icon(well, "boss_" .. kind, { size = UDim2.fromOffset(size, size), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 12, 0.5, 0) })
					Kit.text(well, { name = "Head", text = `Next boss: {Config.Enemies[kind].name}`, color = Kit.Color.yellow, align = "Left", size = UDim2.new(1, -size - 36, 0, 32), position = UDim2.new(0, size + 24, 0.5, -34), stroke = 3 })
					Kit.text(well, { name = "Hint", text = `Reach wave {wave} for boss loot`, align = "Left", size = UDim2.new(1, -size - 36, 0, 25), position = UDim2.new(0, size + 24, 0.5, 3) })
				end
				if portrait and both then
					y += extraHeight + gap
				elseif both then
					x += half + gap
				end
			end
			if data.unlocked then
				local new = Config.Arenas[data.unlocked]
				local card = Kit.new("Frame", { Name = "Unlocked", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(half, extraHeight), BackgroundColor3 = Kit.Color.yellow, ZIndex = 2, Parent = panel })
				Kit.corner(card, 14)
				Kit.outline(card, 3)
				local image = Kit.icon(card, "arena_" .. data.unlocked, { name = "Picture", size = UDim2.new(1, -10, 1, -10), position = UDim2.fromOffset(5, 5) })
				image.ScaleType = Enum.ScaleType.Crop
				Kit.corner(image, 10)
				local shadow = Kit.new("Frame", { Name = "Fade", Size = UDim2.new(1, -10, 1, -10), Position = UDim2.fromOffset(5, 5), BackgroundColor3 = Kit.Color.ink, ZIndex = 2, Parent = card })
				Kit.corner(shadow, 10)
				Kit.gradient(shadow, Kit.Color.white, Kit.Color.white, 90).Transparency = NumberSequence.new(0.8, 0.25)
				Kit.text(card, { name = "Head", text = "ARENA UNLOCKED!", color = Kit.Color.yellow, size = UDim2.new(1, -30, 0, if small then 34 else 40), anchor = CENTER, position = UDim2.new(0.5, 0, 0.5, -18), stroke = 3.5, z = 3 })
				Kit.text(card, { name = "Arena", text = new.name, size = UDim2.new(1, -30, 0, if small then 28 else 32), anchor = CENTER, position = UDim2.new(0.5, 0, 0.5, 20), stroke = 3, z = 3 })
				if first then
					local pop = Kit.new("UIScale", { Name = "Pop", Scale = 0, Parent = card })
					task.delay(1.1, function()
						if card.Parent then
							Kit.sound("unlock")
							Kit.tween(pop, 0.45, { Scale = 1 }, Enum.EasingStyle.Back)
						end
					end)
				end
			end

			-- Przyciski.
			local wide = (inside - gap) / 2
			local play: Kit.Button
			play = Kit.button(panel, {
				name = "Play", text = "Play again", icon = "play", color = Kit.Color.green, size = UDim2.fromOffset(wide, buttonHeight), position = UDim2.fromOffset(pad, height - pad - buttonHeight),
				onClick = function()
					play.set("Loading...", nil, false)
					local ok, reason = ctx.data.action("play", arena.id)
					if ok then
						handle.close()
					elseif play.root.Parent then
						Kit.sound("ui_error")
						play.set("Play again", nil, true)
						ctx.notice("bad", reason or "Could not start")
					end
				end,
			})
			Kit.button(panel, {
				name = "Lobby", text = "Lobby", icon = "portal", color = Kit.Color.blue, size = UDim2.fromOffset(wide, buttonHeight),
				position = UDim2.fromOffset(pad + wide + gap, height - pad - buttonHeight), onClick = handle.leave,
			})
			if not loot then
				gamepad(play.root)
			end
			if first then
				Kit.pop(panel, 0.8, 0.3)
				Kit.pop(banner, 0.4, 0.4)
				Kit.pop(title, 1.15, 0.6)
			end
		end
		handle.layout = function(space: Kit.Space)
			build(space, false)
		end
		build(screen.space, true)
		if gold or data.unlocked then
			confetti(layer, screen.space)
		end
	end

	-- Zdarzenia -------------------------------------------------------------------------------

	screen.onLayout(function(space)
		if results then
			results.layout(space)
		end
		if toast then
			toast.Position = toastPlace(toast, true)
		end
	end)
	UserInputService.InputBegan:Connect(function(input)
		if input.KeyCode == Enum.KeyCode.ButtonB then
			if loot then
				loot.close()
			elseif results then
				results.leave()
			end
		end
	end)
	ctx.onPhase(function(now)
		phase = now
		if inRun() then
			if results then
				results.close()
			end
			-- Reszta łupu pokaże się małymi kartami.
			local rest = table.clone(reveals)
			table.clear(reveals)
			if loot then
				loot.close()
			end
			if #rest > 0 then
				table.move(rest, 1, #rest, #toasts + 1, toasts)
				task.spawn(runToasts)
			end
		else
			clearToasts() -- wyniki pokazują cały łup z rundy
		end
	end)
	lootRemote.OnClientEvent:Connect(function(entry: Loot)
		if not (Items.ById :: any)[entry.itemId] then
			return
		elseif inRun() then
			table.insert(toasts, entry)
			if #toasts == 1 and not toast then
				task.spawn(runToasts)
			end
		else
			table.insert(reveals, entry)
			nextReveal()
		end
	end)
	resultsRemote.OnClientEvent:Connect(openResults)
end

return Rewards
