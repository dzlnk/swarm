--!strict
-- Wybór ulepszenia po zdobyciu poziomu: 1 z 3 kart.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Kit = require("./Kit")
local Icons = require("./Icons")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

local ANSWER_SECONDS = 2
-- Chroni przed przypadkowym wyborem, gdy karty wyskoczą w trakcie klikania.
local GUARD_SECONDS = 0.4
-- Tyle widać wybraną kartę, zanim okno zniknie albo pokaże następne karty.
local PICKED_SECONDS = 0.28

local ATTACK = { name = "ATTACK", color = Color3.fromRGB(255, 98, 44) }
local MAGIC = { name = "MAGIC", color = Color3.fromRGB(160, 84, 255) }
local DEFENSE = { name = "DEFENSE", color = Color3.fromRGB(38, 186, 120) }
local UTILITY = { name = "UTILITY", color = Color3.fromRGB(255, 190, 36) }
local CATEGORY: { [string]: typeof(ATTACK) } = {
	damage = ATTACK, rate = ATTACK, reach = ATTACK, crit = ATTACK, might = ATTACK,
	bolts = MAGIC, pierce = MAGIC, blades = MAGIC, aura = MAGIC,
	hp = DEFENSE, regen = DEFENSE, lifesteal = DEFENSE, heal = DEFENSE,
	speed = UTILITY, pickup = UTILITY,
}

local KEYS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.KeypadOne] = 1, [Enum.KeyCode.KeypadTwo] = 2, [Enum.KeyCode.KeypadThree] = 3,
}

type Card = {
	slot: Frame, -- miejsce karty; animuje je UIScale "Pop"
	button: TextButton,
	shade: Frame,
	key: Frame,
	glow: UIStroke,
	refresh: () -> (), -- poziomy
}

local Cards = {}

local CENTER = Vector2.new(0.5, 0.5)

function Cards.start(ctx: any)
	local player: Player = ctx.player
	local offerRemote = ctx.remotes:WaitForChild("Offer") :: RemoteEvent
	local chooseRemote = ctx.remotes:WaitForChild("Choose") :: RemoteEvent

	local screen = Kit.screen("Cards", 30)
	screen.gui.Enabled = false
	local dim = Kit.new("TextButton", {
		Name = "Dim", BackgroundColor3 = Color3.fromRGB(8, 6, 20), BackgroundTransparency = 1, Selectable = false, Active = true,
		AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, 600, 1, 600), Parent = screen.root,
	})
	-- Nagłówek: promienie i napis.
	local head = Kit.new("Frame", { Name = "Head", BackgroundTransparency = 1, AnchorPoint = CENTER, Size = UDim2.fromOffset(440, 120), ZIndex = 2, Parent = screen.root })
	local rays = Kit.rays(head, Kit.Color.yellow, 0.72)
	rays.Size = UDim2.fromOffset(2000, 2000)
	local glow = Kit.new("ImageLabel", { Name = "Glow", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(760, 380), ImageColor3 = Kit.Color.orange, ImageTransparency = 0.35, ZIndex = 2, Parent = head })
	glow.Visible = Icons.set(glow, "glow")
	local banner = Kit.new("Frame", { Name = "Banner", BackgroundTransparency = 1, AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), ZIndex = 3, Parent = head })
	local title = Kit.text(banner, { name = "Title", text = "LEVEL UP!", color = Kit.Color.yellow, anchor = CENTER, stroke = 5, z = 3 })
	local stars = {}
	for side = -1, 1, 2 do
		table.insert(stars, Kit.icon(banner, "star", { anchor = CENTER, rotation = side * 16, z = 2 }))
	end
	local subtitle = Kit.text(banner, { name = "Subtitle", text = "Choose an upgrade", anchor = Vector2.new(0.5, 1), position = UDim2.fromScale(0.5, 1), stroke = 3, z = 3 })

	local deck = Kit.new("Frame", { Name = "Deck", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 3, SelectionGroup = true, Parent = screen.root })
	for _, side in { "Up", "Down", "Left", "Right" } do
		(deck :: any)["SelectionBehavior" .. side] = Enum.SelectionBehavior.Stop
	end
	local timer = Kit.bar(screen.root, { name = "Timer", color = Kit.Color.yellow, size = UDim2.fromOffset(380, 24), anchor = Vector2.new(0.5, 1), z = 4 })

	local serial: number? = nil
	local offered: { string } = {}
	local cards: { Card } = {}
	local locked = false
	local attempt = 0
	local run = 0 -- zmienia się przy każdym otwarciu i zamknięciu; kończy stare animacje
	local readyAt = 0
	local pickedAt = -math.huge
	local pausedAt: number? = nil

	local function levelOf(id: string): number
		local value = player:GetAttribute("Lv_" .. id)
		return if type(value) == "number" then value else 0
	end

	-- Karty ----------------------------------------------------------------------

	local choose: (number) -> ()

	local function createCard(index: number, id: string, width: number, height: number, row: boolean): Card
		local upgrade = (Upgrades.ById :: any)[id]
		local category = CATEGORY[id] or ATTACK
		local color = category.color
		local slot = Kit.new("Frame", { Name = "Slot" .. index, BackgroundTransparency = 1, AnchorPoint = CENTER, Size = UDim2.fromOffset(width, height) })
		local button, inner = Kit.card(slot, { button = true, name = "Card", color = color })
		button.AnchorPoint, button.Position = CENTER, UDim2.fromScale(0.5, 0.5)
		button.SelectionOrder = index
		local glowStroke = button:FindFirstChildOfClass("UIStroke") :: UIStroke
		glowStroke.Thickness = 4

		-- W kolumnie obrazek jest u góry, w wierszu po lewej.
		local innerWidth, innerHeight = width - 10, height - 10
		local artWidth = if row then 124 else innerWidth - 12
		local artHeight = if row then innerHeight - 12 else innerHeight - 180
		Kit.art(inner, { color = color, size = UDim2.fromOffset(artWidth, artHeight), position = UDim2.fromOffset(6, 6) })
		-- Bohater karty wystaje poza obrazek, więc nie jest jego dzieckiem.
		local iconSize = if row then 112 else math.min(artWidth, artHeight * 1.12)
		local icon = Kit.icon(inner, if id == "might" then "crown" else "up_" .. id, {
			size = UDim2.fromOffset(iconSize, iconSize), anchor = CENTER, z = 3,
			position = UDim2.fromOffset(6 + artWidth / 2, 6 + artHeight / 2 - (if row then 10 else 8)),
		})
		local emoji = icon:FindFirstChild("Emoji") :: TextLabel?
		if emoji and emoji.Text == "" and upgrade then
			emoji.Text = upgrade.icon
		end
		Kit.pill(inner, {
			name = "Category", text = category.name, color = color, z = 4, anchor = CENTER,
			size = UDim2.fromOffset(if row then 100 else 122, if row then 24 else 28),
			position = if row then UDim2.fromOffset(6 + artWidth / 2, innerHeight - 20) else UDim2.fromOffset(innerWidth / 2, 6 + artHeight),
		})

		local left = if row then artWidth + 18 else 8
		local textWidth = innerWidth - left - 8
		local align = if row then "Left" else "Center"
		local top = if row then 8 else artHeight + 24
		Kit.text(inner, { name = "Title", text = if upgrade then upgrade.name else id, align = align, size = UDim2.fromOffset(textWidth, 34), position = UDim2.fromOffset(left, top), stroke = 3, z = 3 })
		Kit.text(inner, {
			name = "Description", text = if upgrade then upgrade.text else "", align = align, font = Kit.Fonts.bold, wrap = if row then 19 else math.min(20, math.floor(width / 13.6)), stroke = 2,
			size = UDim2.fromOffset(textWidth, 74), position = UDim2.fromOffset(left, top + 36), z = 3,
		})

		-- Kropki poziomów: zdobyte żółte, ta, którą daje karta, zielona.
		local max = if upgrade then upgrade.max else 0
		local levels = Kit.new("Frame", {
			Name = "Levels", BackgroundTransparency = 1, Size = UDim2.fromOffset(textWidth, 24),
			Position = UDim2.fromOffset(left, innerHeight - (if row then 28 else 34)), ZIndex = 3, Parent = inner,
		})
		local pips: { any } = {}
		local note: TextLabel? = nil
		if max < 20 and max > 0 then
			local gap = 5
			local pip = math.min(if row then 24 else 26, (textWidth - (max - 1) * gap) / max)
			local start = if row then 2 else (textWidth - max * pip - (max - 1) * gap) / 2
			for i = 1, max do
				local dot = Kit.new("Frame", { Name = "Pip" .. i, AnchorPoint = CENTER, Position = UDim2.new(0, start + (i - 1) * (pip + gap) + pip / 2, 0.5, 0), Size = UDim2.fromOffset(pip, 14), Parent = levels })
				Kit.corner(dot, 5)
				Kit.outline(dot, 2.5)
				table.insert(pips, dot)
			end
		else
			note = Kit.text(levels, { name = "Note", align = align, color = Kit.Color.yellow, stroke = 2.5 })
		end
		local fresh = Kit.ribbon(button, "NEW!", Kit.Color.red, 82)
		fresh.ZIndex = 6

		-- Klawisz na środku dolnej krawędzi.
		local key = Kit.new("Frame", {
			Name = "Key", AnchorPoint = CENTER, Position = if row then UDim2.new(1, -24, 1, -4) else UDim2.new(0.5, 0, 1, 4), Size = UDim2.fromOffset(40, 38),
			BackgroundColor3 = Kit.Color.white, ZIndex = 7, Parent = button,
		})
		Kit.corner(key, 9)
		Kit.outline(key, 3)
		Kit.gradient(key, Color3.fromRGB(255, 255, 255), Color3.fromRGB(176, 184, 206))
		Kit.text(key, { text = tostring(index), color = Kit.Color.ink, stroke = 0, size = UDim2.fromScale(0.9, 0.78), anchor = CENTER, position = UDim2.fromScale(0.5, 0.46) })

		local shade = Kit.new("Frame", { Name = "Shade", BackgroundColor3 = Kit.Color.ink, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 9, Visible = false, Parent = button })
		Kit.corner(shade, 14)

		Kit.press(button, function()
			choose(index)
		end, 1.06)
		local function lift(offset: number)
			if not locked then
				Kit.tween(button, 0.15, { Position = UDim2.new(0.5, 0, 0.5, offset) })
			end
		end
		for event, offset in { MouseEnter = -8, SelectionGained = -8, MouseLeave = 0, SelectionLost = 0 } do
			(button :: any)[event]:Connect(function()
				lift(if row then 0 else offset)
				if offset < 0 then
					Kit.sound("ui_hover")
				end
			end)
		end

		local function refresh()
			local level = levelOf(id)
			fresh.Visible = level == 0 and #pips > 0
			for i, dot in pips do
				local gain = i == level + 1
				dot.BackgroundColor3 = if i <= level then Kit.Color.yellow elseif gain then Color3.fromRGB(120, 255, 90) else Kit.darken(color, 0.72)
				local scale = dot:FindFirstChild("Gain") or Kit.new("UIScale", { Name = "Gain", Parent = dot })
				scale.Scale = if gain then 1.18 else 1
			end
			if note then
				note.Text = if id == "might" then `Level {level} > {level + 1}` else "Works right now!"
			end
		end
		refresh()
		slot.Parent = deck
		return { slot = slot, button = button, shade = shade, key = key, glow = glowStroke, refresh = refresh }
	end

	local function build()
		for _, card in cards do
			card.slot:Destroy()
		end
		cards = {}
		local space = screen.space
		local count = #offered
		if count == 0 then
			return
		end
		local coop = #Players:GetPlayers() > 1
		local row = space.portrait
		local small = space.compact and not row
		local headHeight = if small then 84 else 136
		local footer = if not coop then 0 elseif space.compact then 40 else 56
		local gap = if small then 22 elseif row then 20 else 30
		local width = if row then math.min(430, space.width - 40) else math.min(286, (space.width - 48 - 2 * gap) / 3)
		local height = if row then 164 else math.min(404, space.height - headHeight - footer - (if small then 34 else 60))
		local total = headHeight + 12 + (if row then count * height + (count - 1) * gap else height) + footer
		local top = math.max(if small then 4 else 12, (space.height - total) / 2 - (if small then 0 else 14))

		head.Size = UDim2.fromOffset(math.min(space.width, 620), headHeight)
		head.Position = UDim2.new(0.5, 0, 0, top + headHeight / 2)
		local big = if small then 58 elseif row then 78 else 96
		title.Size = UDim2.fromOffset(math.min(space.width - 120, 520), big)
		title.Position = UDim2.new(0.5, 0, 0, big / 2)
		subtitle.Size = UDim2.new(1, 0, 0, if small then 28 else 34)
		local reach = big * 2.6
		for i, star in stars do
			star.Size = UDim2.fromOffset(big * 0.92, big * 0.92)
			star.Position = UDim2.new(0.5, (if i == 1 then -1 else 1) * math.min(reach, space.width / 2 - big * 0.4), 0, big / 2 - 2)
		end

		local y = top + headHeight + 12
		for index, id in offered do
			local card = createCard(index, id, width, height, row)
			card.slot.Position = if row
				then UDim2.new(0.5, 0, 0, y + (index - 1) * (height + gap) + height / 2)
				else UDim2.new(0.5, (index - (count + 1) / 2) * (width + gap), 0, y + height / 2)
			table.insert(cards, card)
		end
		timer.root.Visible = coop
		timer.root.Position = UDim2.new(0.5, 0, 0, y + total - headHeight - 12)
	end

	-- Stan ------------------------------------------------------------------------

	local function setLocked(value: boolean, chosen: number?)
		locked = value
		for index, card in cards do
			local picked = value and index == chosen
			local fade = value and not picked
			card.glow.Color = if picked then Kit.Color.yellow else Kit.Color.ink
			card.glow.Thickness = if picked then 7 else 4
			card.shade.Visible = fade
			Kit.tween(card.shade, 0.18, { BackgroundTransparency = if fade then 0.35 else 1 })
			card.slot.ZIndex = if picked then 3 else 1
			local pop = card.slot:FindFirstChild("Pop")
			if pop then
				Kit.tween(pop, 0.2, { Scale = if picked then (if screen.space.compact then 1.035 else 1.1) elseif fade then 0.86 else 1 }, if picked then Enum.EasingStyle.Back else nil)
			end
		end
	end

	local function clearSelection()
		local selected = GuiService.SelectedObject
		if selected and selected:IsDescendantOf(screen.gui) then
			GuiService.SelectedObject = nil
		end
	end

	local function updateInput()
		local preferred = UserInputService.PreferredInput
		for _, card in cards do
			card.key.Visible = preferred == Enum.PreferredInput.KeyboardAndMouse
		end
		if not serial then
			return
		elseif preferred == Enum.PreferredInput.Gamepad then
			local selected = GuiService.SelectedObject
			if cards[1] and not (selected and selected:IsDescendantOf(screen.gui)) then
				GuiService.SelectedObject = cards[1].button
			end
		else
			clearSelection()
		end
	end

	local function close()
		serial = nil
		attempt += 1
		run += 1
		local mine = run
		clearSelection()
		ctx.hold("cards", false)
		if not screen.gui.Enabled then
			return
		end
		dim.Active = false
		locked = true
		task.spawn(function()
			local wait = PICKED_SECONDS - (os.clock() - pickedAt)
			if wait > 0 then
				task.wait(wait)
			end
			if run ~= mine then
				return
			end
			Kit.tween(dim, 0.15, { BackgroundTransparency = 1 })
			for _, card in cards do
				local pop = card.slot:FindFirstChild("Pop")
				if pop then
					Kit.tween(pop, 0.15, { Scale = 0 }, Enum.EasingStyle.Back, Enum.EasingDirection.In)
				end
			end
			head.Visible = false
			timer.root.Visible = false
			task.wait(0.16)
			if run == mine then
				screen.gui.Enabled = false
				offered = {}
				build()
			end
		end)
	end

	choose = function(index: number)
		local current = serial
		if not current or locked or not cards[index] or os.clock() < readyAt then
			return
		end
		pickedAt = os.clock()
		setLocked(true, index)
		attempt += 1
		local sent = attempt
		chooseRemote:FireServer(current, index)
		Kit.sound("card_pick")
		-- Serwer milczy: pozwól wybrać jeszcze raz.
		task.delay(ANSWER_SECONDS, function()
			if attempt == sent then
				setLocked(false)
			end
		end)
	end

	local function countdown(mine: number)
		-- Serwer liczy czas od początku pauzy, a nie od każdego kolejnego okna.
		local total = Config.CoopChoiceSeconds
		local started = pausedAt or os.clock()
		if os.clock() - started >= total then
			started = os.clock()
		end
		local first = true
		while run == mine do
			local left = math.max(0, total - (os.clock() - started))
			timer.set(left / total, `Auto pick in {math.ceil(left)}s`, first)
			first = false
			task.wait(0.2)
		end
	end

	-- Karta wpada rewersem do góry i po chwili odwraca się na właściwą stronę.
	local function reveal(card: Card, index: number, mine: number)
		local pop = Kit.new("UIScale", { Name = "Pop", Scale = 0, Parent = card.slot })
		if GuiService.ReducedMotionEnabled then
			pop.Scale = 1
			return
		end
		card.button.Visible = false
		local size = card.slot.Size
		local back = Kit.new("Frame", { Name = "Back", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundColor3 = Kit.Color.white, ClipsDescendants = true, Parent = card.slot })
		Kit.corner(back, 14)
		Kit.outline(back, 4)
		Kit.gradient(back, Color3.fromRGB(94, 78, 190), Color3.fromRGB(44, 34, 100))
		Kit.pattern(back, "studs", 30, 0.9)
		local mark = Kit.icon(back, "star", { anchor = CENTER, position = UDim2.fromScale(0.5, 0.5), size = UDim2.fromOffset(110, 110), z = 3 })
		mark.ScaleType = Enum.ScaleType.Stretch
		task.wait((index - 1) * 0.08)
		if run ~= mine then
			return
		end
		Kit.tween(pop, 0.14, { Scale = 0.92 })
		task.wait(0.14)
		Kit.tween(back, 0.08, { Size = UDim2.new(0, 6, 1, 0) }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		Kit.tween(mark, 0.08, { Size = UDim2.fromOffset(2, 110) }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		task.wait(0.08)
		back:Destroy()
		if run ~= mine then
			return
		end
		card.button.Visible = true
		card.slot.Size = size
		pop.Scale = 0.8
		Kit.tween(pop, 0.24, { Scale = 1 }, Enum.EasingStyle.Back)
	end

	local function open(newSerial: number, ids: { string })
		local again = screen.gui.Enabled
		serial = newSerial
		attempt += 1
		run += 1
		local mine = run
		locked = true
		ctx.hold("cards", true)
		dim.Active = true
		-- Kilka poziomów naraz: najpierw widać, co zostało wybrane.
		local wait = PICKED_SECONDS - (os.clock() - pickedAt)
		if again and wait > 0 then
			task.wait(wait)
			if run ~= mine then
				return
			end
		end
		offered = table.move(ids, 1, math.min(#ids, 3), 1, {} :: { string })
		readyAt = os.clock() + GUARD_SECONDS
		clearSelection()
		build()
		head.Visible = true
		screen.gui.Enabled = true
		setLocked(false)
		Kit.sound("level_up")
		Kit.tween(dim, 0.15, { BackgroundTransparency = 0.2 })
		Kit.pop(banner, 0.4, 0.32)
		updateInput()
		for index, card in cards do
			task.spawn(reveal, card, index, mine)
		end
		if timer.root.Visible then
			task.spawn(countdown, mine)
		end
		if not GuiService.ReducedMotionEnabled then
			task.spawn(function()
				while run == mine do
					rays.Rotation = (rays.Rotation + task.wait() * 14) % 360
				end
			end)
		end
	end

	-- Zdarzenia ---------------------------------------------------------------------

	screen.onLayout(function()
		if serial and #cards > 0 then
			clearSelection()
			-- Wybór już wysłany zostaje zablokowany; odblokuje go choose albo następna oferta.
			local waiting = locked
			build()
			setLocked(waiting)
			for _, card in cards do
				Kit.new("UIScale", { Name = "Pop", Parent = card.slot })
			end
			updateInput()
		end
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		local index = KEYS[input.KeyCode]
		if index and not processed then
			choose(index)
		end
		-- Menu Robloxa i przycisk View zdejmują zaznaczenie; dowolny przycisk pada je przywraca.
		if serial and input.UserInputType == Enum.UserInputType.Gamepad1 then
			updateInput()
		end
	end)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(updateInput)
	-- Poziomy mogą dotrzeć chwilę po samej ofercie.
	player.AttributeChanged:Connect(function(attribute)
		if serial and string.sub(attribute, 1, 3) == "Lv_" then
			for _, card in cards do
				card.refresh()
			end
		end
	end)
	local function markPause()
		pausedAt = if player:GetAttribute("Paused") == true then os.clock() else nil
	end
	player:GetAttributeChangedSignal("Paused"):Connect(markPause)
	-- Wejście bossa też jest pauzą, ale czas na wybór biegnie dopiero po nim.
	player:GetAttributeChangedSignal("Cinematic"):Connect(markPause)
	local function inRun(): boolean
		local phase = player:GetAttribute("Phase")
		return phase == "Playing" or phase == "Dead"
	end
	player:GetAttributeChangedSignal("Phase"):Connect(function()
		if serial and not inRun() then
			close()
		end
	end)

	offerRemote.OnClientEvent:Connect(function(newSerial: number, ids: { string })
		if #ids == 0 or not inRun() then
			close()
		else
			open(newSerial, ids)
		end
	end)
end

return Cards
