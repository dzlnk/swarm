--!strict
-- Stałe ulepszenia za pieniądze: pięć kart (na telefonie pionowo: wiersze z przewijaniem).
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local App = require("../App")
local Kit = require("../Kit")
local Perma = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Perma"))

local C = Kit.Color
local CENTER = Vector2.new(0.5, 0.5)
local GOLD = Color3.fromRGB(255, 190, 30)
local TOO_EXPENSIVE = Color3.fromRGB(255, 104, 104)
-- Serwer przyjmuje 8 akcji na sekundę; odstęp trzyma serię zakupów poniżej tej granicy.
local BUY_GAP = 0.14

local LOOKS: { [string]: { icon: string, color: Color3, gives: string } } = {
	money = { icon = "cash", color = Color3.fromRGB(62, 186, 48), gives = "cash" },
	exp = { icon = "star", color = C.blue, gives = "EXP" },
	luck = { icon = "luck", color = C.purple, gives = "boss loot" },
	power = { icon = "power", color = C.orange, gives = "damage" },
	health = { icon = "health", color = Color3.fromRGB(240, 74, 120), gives = "health" },
}
local BOOSTS = {
	{ key = "money2", name = "2x Money", color = C.green },
	{ key = "exp2", name = "2x EXP", color = C.blue },
	{ key = "luck2", name = "2x Luck", color = C.purple },
}
local MODES = { { text = "x1", count = 1 }, { text = "x10", count = 10 }, { text = "MAX", count = math.huge } }

local function times(value: number): string
	return "x" .. (string.gsub(string.format("%.2f", value), "%.?0+$", ""))
end
local function place(object: GuiObject, x: number, y: number, width: number, height: number)
	object.Position = UDim2.fromOffset(x, y)
	object.Size = UDim2.fromOffset(width, height)
end

local function build(window: Kit.Window, ctx: App.Context, _panel: string)
	local Data = ctx.data
	local body = window.body
	local alive, busy = true, false
	local mode = 1
	local profile: any = nil
	local refresh: () -> ()

	-- Stan konta w pasku tytułu.
	local wallet = Kit.new("Frame", { Name = "Money", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -74, 0.5, 0), Size = UDim2.fromOffset(190, 42), BackgroundColor3 = C.well, ZIndex = 5, Parent = window.header })
	Kit.corner(wallet, 12)
	Kit.outline(wallet, 3)
	Kit.icon(wallet, "cash", { size = UDim2.fromOffset(54, 54), anchor = CENTER, position = UDim2.new(0, 16, 0.5, -1), rotation = -8, z = 2 })
	local moneyText = Kit.text(wallet, { name = "Amount", color = C.money, align = "Right", size = UDim2.new(1, -56, 0, 34), anchor = Vector2.new(1, 0.5), position = UDim2.new(1, -12, 0.5, 0) })
	local setMoney = Kit.counter(moneyText, Kit.money)
	local moneyKnown = false

	-- Górny pasek: aktywne wzmocnienia i liczba kupowanych poziomów.
	local boostRow = Kit.new("Frame", { Name = "Boosts", BackgroundTransparency = 1, Parent = body })
	local chips = {}
	for _, boost in BOOSTS do
		local chip = Kit.new("Frame", { Name = boost.key, BackgroundColor3 = C.white, Visible = false, Parent = boostRow })
		Kit.corner(chip, 10)
		Kit.outline(chip, 3)
		Kit.gradient(chip, Kit.lighten(boost.color, 0.1), Kit.darken(boost.color, 0.35))
		Kit.icon(chip, boost.key, { size = UDim2.fromOffset(52, 52), anchor = CENTER, position = UDim2.new(0, 23, 0.5, -2), z = 2 })
		local name = Kit.text(chip, { name = "Name", text = boost.name, align = "Left", size = UDim2.new(1, -56, 0, 21), position = UDim2.fromOffset(50, 2) })
		local left = Kit.text(chip, { name = "Left", align = "Left", color = C.yellow, size = UDim2.new(1, -56, 0, 20), position = UDim2.fromOffset(50, 22) })
		chips[boost.key] = { root = chip, name = name, left = left }
	end
	local getBoosts = Kit.button(boostRow, {
		name = "GetBoosts", text = "Get 2x boosts", icon = "money2", iconScale = 1.1, color = C.blue, size = UDim2.fromOffset(210, 44),
		onClick = function()
			ctx.open("RobuxShop")
		end,
	})

	local modeRow = Kit.new("Frame", { Name = "Modes", BackgroundColor3 = C.well, AnchorPoint = Vector2.new(1, 0), Parent = body })
	Kit.corner(modeRow, 12)
	Kit.outline(modeRow, 3)
	local buyWord = Kit.text(modeRow, { name = "Word", text = "Buy", color = C.muted, size = UDim2.fromOffset(52, 26), position = UDim2.fromOffset(6, 11) })
	local modeButtons = {}
	for i, spec in MODES do
		modeButtons[i] = Kit.button(modeRow, {
			name = "Mode" .. i, text = spec.text, color = C.grey, size = UDim2.fromOffset(68, 44), studs = false, radius = 9, outline = 2.5,
			onClick = function()
				mode = i
				refresh()
			end,
		})
	end

	-- Ile poziomów wejdzie przy wybranym trybie i ile to razem kosztuje.
	local function plan(id: string, level: number, money: number): (number, number)
		local count, total = 0, 0
		while count < MODES[mode].count do
			local price = Perma.price(id, level + count)
			if not price or total + price > money then
				break
			end
			total += price
			count += 1
		end
		return count, total
	end

	local scroll = Kit.scroll(body, { name = "Cards" })
	local cards = {}
	local function buy(id: string)
		if busy or not profile then
			return
		end
		local level = profile.perma[id] or 0
		local price = Perma.price(id, level)
		if not price then
			return
		end
		local count = plan(id, level, profile.money)
		if count == 0 then
			Kit.sound("ui_error")
			ctx.notice("bad", `You need {Kit.money(math.ceil(price - profile.money))} more`)
			return
		end
		busy = true
		refresh()
		local card = cards[id]
		local bought = 0
		for i = 1, count do
			local ok, reason = Data.action("perma", id)
			if not alive then
				return
			end
			if not ok then
				Kit.sound("ui_error")
				ctx.notice("bad", reason or "Something went wrong, try again")
				break
			end
			bought += 1
			Kit.sound("ui_buy")
			Kit.pop(card.icon, 0.78, 0.25)
			Kit.pop(card.values, 0.88, 0.22)
			if i < count then
				task.wait(BUY_GAP)
				if not alive then
					return
				end
			end
		end
		-- Nowy profil przychodzi chwilę po odpowiedzi; bez czekania wróciłby na moment stary poziom.
		local limit = os.clock() + 1
		while alive and (profile.perma[id] or 0) < level + bought and os.clock() < limit do
			task.wait()
		end
		busy = false
		if alive then
			refresh()
		end
	end

	for i, perma in Perma.List do
		local look = LOOKS[perma.id]
		local outer, inner = Kit.card(scroll, { name = perma.id, color = look.color, order = i })
		local art = Kit.art(inner, { color = look.color, size = UDim2.new() })
		-- Ikona poza przyciętym tłem, więc wystaje z obrazka.
		local icon = Kit.icon(inner, look.icon, { anchor = CENTER, z = 4 })
		local name = Kit.text(inner, { name = "Name", text = perma.name, z = 4, stroke = 3 })
		local text = Kit.text(inner, { name = "Info", text = `+{math.round(perma.step * 100)}% {look.gives} / level`, color = Kit.lighten(look.color, 0.75), z = 3, stroke = 2 })
		local values = Kit.new("Frame", { Name = "Values", BackgroundColor3 = C.ink, BackgroundTransparency = 0.5, ZIndex = 3, Parent = inner })
		Kit.corner(values, 9)
		local now = Kit.text(values, { name = "Now", size = UDim2.fromScale(0.4, 0.74), anchor = Vector2.new(0, 0.5), position = UDim2.fromScale(0.03, 0.5) })
		local arrow = Kit.text(values, { name = "Arrow", text = ">", color = C.muted, size = UDim2.fromScale(0.12, 0.62), anchor = CENTER, position = UDim2.fromScale(0.5, 0.5) })
		local after = Kit.text(values, { name = "Next", color = C.money, size = UDim2.fromScale(0.4, 0.74), anchor = Vector2.new(1, 0.5), position = UDim2.fromScale(0.97, 0.5) })
		local bar = Kit.bar(inner, { name = "Level", color = look.color, size = UDim2.new(), radius = 8, z = 3 })
		local button = Kit.button(inner, {
			name = "Buy", text = "...", icon = "cash", iconScale = 0.95, color = C.grey, size = UDim2.fromOffset(160, 52), z = 5,
			onClick = function()
				buy(perma.id)
			end,
		})
		local extra, extraText = Kit.pill(inner, { name = "Count", text = "+1", color = C.green, size = UDim2.fromOffset(54, 28), anchor = Vector2.new(1, 0), z = 6 })
		extra.Visible = false
		cards[perma.id] = {
			perma = perma, outer = outer, inner = inner, art = art, icon = icon, name = name, text = text, values = values,
			now = now, arrow = arrow, after = after, bar = bar, button = button, extra = extra, extraText = extraText, maxed = false,
		}
	end

	-- Do czego służy szczęście.
	local tip = Kit.new("Frame", { Name = "LuckTip", BackgroundColor3 = C.well, Parent = body })
	Kit.corner(tip, 10)
	Kit.outline(tip, 2.5)
	Kit.icon(tip, "luck", { size = UDim2.fromOffset(42, 42), anchor = CENTER, position = UDim2.new(0, 22, 0.5, -2), z = 2 })
	local tipText = Kit.text(tip, { name = "Line", text = "Luck raises the chance of boss loot", align = "Left", stroke = 2, size = UDim2.new(1, -56, 0, 24), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 48, 0.5, 0) })

	local portrait = false
	refresh = function()
		for i, button in modeButtons do
			button.set(nil, if i == mode then C.orange else C.grey)
		end
		if not profile then
			return
		end
		setMoney(profile.money, not moneyKnown)
		moneyKnown = true
		for id, card in cards do
			local level = profile.perma[id] or 0
			local price = Perma.price(id, level)
			local button = card.button
			local count, total = plan(id, level, profile.money)
			card.bar.set(level / card.perma.max, `Lv {level} / {card.perma.max}`)
			card.now.Text = times(Perma.multiplier(id, level))
			card.extra.Visible = count > 1 and not busy
			card.extraText.Text = "+" .. count
			if id == "luck" and ctx.player:GetAttribute("NoPaidLuck") == true then
				-- Kraj gracza nie pozwala na płatne losowanie; serwer i tak odmówi zakupu.
				card.extra.Visible = false
				button.set("Locked", C.grey, false)
				button.label.TextColor3 = C.white
				if button.icon then
					Kit.setIcon(button.icon, "lock")
				end
			elseif price then
				card.after.Text = times(Perma.multiplier(id, level + math.max(count, 1)))
				local rich = count > 0
				button.set(Kit.short(if rich then total else price), if not rich then Kit.darken(C.grey, 0.35) elseif busy then Kit.darken(C.green, 0.3) else C.green)
				button.label.TextColor3 = if rich then C.white else TOO_EXPENSIVE
				if button.icon then
					button.icon.ImageTransparency = if rich then 0 else 0.35
				end
			elseif not card.maxed then
				card.maxed = true
				card.arrow.Visible, card.after.Visible = false, false
				card.now.Size, card.now.Position = UDim2.fromScale(0.94, 0.86), UDim2.fromScale(0.03, 0.5)
				card.now.TextColor3 = C.yellow
				card.bar.color(GOLD)
				button.set("MAX", GOLD, false)
				button.label.TextColor3 = C.white
				button.label.Size, button.label.Position = UDim2.new(1, -16, 0.66, 0), UDim2.new(0, 8, 0.5, 0)
				if button.icon then
					button.icon.Visible = false
				end
			end
		end

		local x, active = 0, 0
		for _, boost in BOOSTS do
			local left = profile.boosts[boost.key] or 0
			local chip = chips[boost.key]
			chip.root.Visible = left > 0
			if left > 0 then
				local width = if portrait then 129 else 148
				place(chip.root, x, 0, width, 46)
				chip.left.Text = Kit.duration(left)
				x += width + 10
				active += 1
			end
		end
		getBoosts.root.Visible = active == 0
		local doubled = (profile.boosts.luck2 or 0) > 0
		local luck = Perma.multiplier("luck", profile.perma.luck or 0) * (if doubled then 2 else 1)
		tipText.Text = if portrait then `Luck raises boss loot chances: {times(luck)} now` else `Luck raises the chance that bosses drop their swords and armors. Your luck: {times(luck)}`
	end

	local function layoutCard(card: any, x: number, y: number, width: number, height: number)
		place(card.outer, x, y, width, height)
		local w, h = width - 10, height - 10
		if portrait then
			-- Wiersz: obrazek z lewej, reszta z prawej.
			local side = 104
			place(card.art, 6, 6, side, h - 12)
			card.extra.Position = UDim2.fromOffset(side + 2, 10)
			card.icon.Position, card.icon.Size = UDim2.fromOffset(6 + side / 2, h / 2 - 2), UDim2.fromOffset(104, 104)
			local left = side + 16
			local free = w - left - 8
			card.name.TextXAlignment, card.text.TextXAlignment = Enum.TextXAlignment.Left, Enum.TextXAlignment.Left
			place(card.name, left, 3, free, 30)
			place(card.text, left, 32, free, 21)
			local half = math.floor((free - 8) / 2)
			place(card.values, left, h - 88, free, 32)
			place(card.bar.root, left, h - 45, half, 30)
			place(card.button.root, left + half + 8, h - 52, half, 46)
			return
		end
		card.name.TextXAlignment, card.text.TextXAlignment = Enum.TextXAlignment.Center, Enum.TextXAlignment.Center
		local roomy = h > 330
		local gap = if roomy then 10 else 5
		local at = h - 6
		local function up(object: GuiObject, tall: number, inset: number)
			at -= tall
			place(object, inset, at, w - 2 * inset, tall)
			at -= gap
		end
		up(card.button.root, if roomy then 56 else 48, 7)
		up(card.bar.root, if roomy then 30 else 26, 8)
		up(card.values, if roomy then 44 else 33, 6)
		up(card.text, 20, 6)
		at += gap - 2
		up(card.name, if roomy then 34 else 28, 6)
		local artHeight = at - 6 + (if roomy then 4 else 3)
		place(card.art, 6, 6, w - 12, artHeight)
		local size = math.min(artHeight * 1.08, w * 0.88)
		card.extra.Position = UDim2.fromOffset(w - 10, 10)
		card.icon.Position, card.icon.Size = UDim2.fromOffset(w / 2, 6 + artHeight / 2 - 3), UDim2.fromOffset(size, size)
	end

	local function layout(space: Kit.Space)
		local width = window.width
		portrait = width < 700
		if portrait then
			-- Telefon pionowo: okno na prawie całą wysokość, żeby było mniej przewijania.
			local full = math.min(space.height - 40, 970)
			window.height += full - window.root.Size.Y.Offset
			window.root.Size = UDim2.fromOffset(width, full)
			window.title.Size = UDim2.fromOffset(116, 42)
		end
		local height = window.height
		local pad = if space.compact then 12 else 16
		wallet.Size = UDim2.fromOffset(if portrait then 128 else 190, 42)
		local inside = width - 2 * pad
		local top = pad
		place(boostRow, pad, top, inside, 46)
		local modeWidth = if portrait then inside else 276
		local each = 68
		if portrait then
			top += 58
			each = math.floor((inside - 58 - 12) / 3)
		end
		modeRow.Position, modeRow.Size = UDim2.fromOffset(width - pad, top - 2), UDim2.fromOffset(modeWidth, 50)
		buyWord.Position = UDim2.fromOffset(6, 12)
		for i, button in modeButtons do
			place(button.root, 60 + (i - 1) * (each + 3), 3, each, 44)
		end
		top += 60
		local tipHeight = if space.compact then 32 else 38
		place(tip, pad, height - pad - tipHeight, inside, tipHeight)
		local tall = height - pad - tipHeight - 10 - top
		-- Kontury i plakietki wystają poza karty, więc przewijana ramka jest trochę większa od nich.
		place(scroll, pad - 6, top - 6, inside + 12, tall + 10)
		if portrait then
			for i, perma in Perma.List do
				layoutCard(cards[perma.id], 6, 6 + (i - 1) * 164, inside - 14, 152)
			end
			scroll.CanvasSize = UDim2.fromOffset(0, 6 + #Perma.List * 164)
		else
			local gap = 12
			local cardWidth = (inside - gap * (#Perma.List - 1)) / #Perma.List
			for i, perma in Perma.List do
				layoutCard(cards[perma.id], 6 + (i - 1) * (cardWidth + gap), 6, cardWidth, tall - 4)
			end
			scroll.CanvasSize = UDim2.new()
		end
		scroll.ScrollingEnabled = portrait
		refresh()
	end

	local disconnect = Data.onProfile(function(new)
		profile = new
		refresh()
	end)
	return {
		layout = layout,
		close = function()
			alive = false
			disconnect()
		end,
	}
end

return { title = "Upgrades", icon = "upgrades", color = C.orange, width = 1000, height = 620, build = build } :: App.Panel
