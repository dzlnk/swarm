--!strict
-- HUD w lobby: duże przyciski okien, pieniądze i mnożniki, PLAY oraz droga do następnej areny.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require("./Kit")
local Notices = require("./Notices")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))
local Perma = require(Shared:WaitForChild("Perma"))

local C = Kit.Color
local DAILY_SECONDS = 20 * 3600
local CENTER = Vector2.new(0.5, 0.5)

local BUTTONS = {
	{ panel = "RobuxShop", text = "Shop", icon = "shop", color = C.green },
	{ panel = "Swords", text = "Swords", icon = "sword", color = C.blue },
	{ panel = "Armors", text = "Armor", icon = "armor", color = C.purple },
	{ panel = "Upgrades", text = "Upgrades", icon = "upgrades", color = C.orange },
}
local TILES = {
	{ name = "Inventory", text = "Bag", icon = "backpack", color = C.cyan },
	{ name = "Daily", text = "Gift", icon = "gift", color = C.pink },
	{ name = "Settings", text = "Settings", icon = "settings", color = C.grey },
}
local BOOSTS = {
	{ id = "money2", perma = "money", icon = "cash", color = C.money },
	{ id = "exp2", perma = "exp", icon = "star", color = C.exp },
	{ id = "luck2", perma = "luck", icon = "luck", color = C.luck },
}

-- Siła rzeczy jedną liczbą: miecz = obrażenia, zbroja = ile ciosów wytrzyma gracz.
local function strength(item: any): number
	return if item.kind == "sword" then item.damage else (Config.Player.hp + item.health) / (1 - item.defense)
end
-- Jest coś lepszego od założonej rzeczy, co gracz już ma albo na co go stać?
local function hasBetter(profile: any, list: { any }, owned: any, equipped: string): boolean
	local now = strength(Items.ById[equipped] or list[1])
	for _, item in list do
		if strength(item) > now and (owned[item.id] or (item.price and item.price <= profile.money)) then
			return true
		end
	end
	return false
end
local function canUpgrade(profile: any): boolean
	for _, perma in Perma.List do
		local price = Perma.price(perma.id, profile.perma[perma.id] or 0)
		local locked = perma.id == "luck" and Players.LocalPlayer:GetAttribute("NoPaidLuck") == true
		if price and price <= profile.money and not locked then
			return true
		end
	end
	return false
end
-- Najdalsza odblokowana arena i to, do czego gracz teraz dąży.
local function goalOf(profile: any): (string, string, number, string)
	local arena: any = Config.Arenas.City
	while arena.next and profile.unlocked[arena.next] do
		arena = Config.Arenas[arena.next]
	end
	local best = profile.best[arena.id] or 0
	if arena.next then
		return "portal", `Next arena: {Config.Arenas[arena.next].name}`, best / Config.UnlockWave, `Best wave {best} / {Config.UnlockWave}`
	end
	local goal = (best // Config.BossEvery + 1) * Config.BossEvery
	return "trophy", `Next goal: beat wave {goal}`, best / goal, `Best wave {best} / {goal}`
end

local LobbyHud = {}

function LobbyHud.start(ctx: any)
	local screen = Kit.screen("LobbyHud", 2)
	local root = screen.root
	root.Visible = false
	local profile: any = nil
	local badges: { [string]: Frame } = {}

	-- Lewa strona: przyciski okien ------------------------------------------------
	local buttons = {}
	for i, spec in BUTTONS do
		local button = Kit.button(root, {
			name = spec.panel, text = spec.text, icon = spec.icon, color = spec.color, size = UDim2.fromOffset(200, 68), radius = 13,
			outline = 4, stroke = 3.5, onClick = function()
				ctx.open(spec.panel)
			end,
		})
		badges[spec.panel] = Kit.badge(button.root, "!")
		badges[spec.panel].Visible = false
		buttons[i] = button
	end

	-- Prawa strona: kwadraty --------------------------------------------------------
	local busy = false
	local function dailyLeft(): number
		return if profile then (profile.dailyAt or 0) + DAILY_SECONDS - workspace:GetServerTimeNow() else 1
	end
	local function claim()
		if busy or not profile then
			return
		elseif dailyLeft() > 0 then
			ctx.notice("info", `Next free gift in {Kit.duration(dailyLeft())}`)
			return
		end
		busy = true
		local before = profile.dailyAt
		local ok, reason = ctx.data.action("daily")
		-- Nowy profil przychodzi chwilę po odpowiedzi; do tego czasu prezent wygląda na gotowy.
		local limit = os.clock() + 1
		while ok and profile.dailyAt == before and os.clock() < limit do
			task.wait()
		end
		busy = false
		if ok then
			Kit.sound("ui_buy")
		else
			Kit.sound("ui_error")
			ctx.notice("bad", reason or "Try again in a moment")
		end
	end
	local tiles: { [string]: any } = {}
	for _, spec in TILES do
		local tile = Kit.button(root, {
			name = spec.name, icon = spec.icon, color = spec.color, size = UDim2.fromOffset(80, 80), radius = 14, outline = 4, iconScale = 0.96, hover = 1.08,
			onClick = function()
				if spec.name == "Daily" then
					claim()
				else
					ctx.open(spec.name)
				end
			end,
		})
		local icon = tile.icon :: ImageLabel
		icon.Position = UDim2.new(0.5, 0, 0.5, -7)
		local caption = Kit.text(tile.root, { name = "Caption", text = spec.text, size = UDim2.new(1, 14, 0, 24), anchor = CENTER, position = UDim2.new(0.5, 0, 1, -9), z = 6, stroke = 3 })
		tiles[spec.name] = { button = tile, icon = icon, caption = caption }
	end
	badges.Daily = Kit.badge(tiles.Daily.button.root, "!")
	badges.Daily.Visible = false

	-- Pieniądze, mnożniki, czas wzmocnień -----------------------------------------------
	local wallet = Kit.new("Frame", { Name = "Wallet", BackgroundTransparency = 1, Parent = root })
	local cash = Kit.icon(wallet, "cash", { size = UDim2.fromOffset(74, 74), anchor = CENTER, rotation = -8 })
	local money = Kit.text(wallet, { name = "Money", text = "$0", color = C.money, align = "Left", stroke = 4 })
	local setMoney = Kit.counter(money, Kit.money)
	local moneyY, moneyHeight, shownMoney = 0, 60, 0
	local gained = Notices.gains(function(amount)
		if root.Visible then
			local after = moneyHeight * (1.22 + 0.5 * #Kit.money(shownMoney)) + 14
			Notices.float(wallet, "+" .. Kit.money(amount), C.yellow, UDim2.fromOffset(after, moneyY), moneyHeight * 0.62)
			Kit.pop(cash, 1.3, 0.3)
		end
	end)
	local rates, boosts, boostY = {}, {}, 0
	for i, spec in BOOSTS do
		local rate = Kit.new("Frame", { Name = "Rate_" .. spec.perma, BackgroundTransparency = 1, Size = UDim2.fromOffset(84, 28), Parent = wallet })
		Kit.icon(rate, spec.icon, { size = UDim2.fromOffset(30, 30), anchor = Vector2.new(0, 0.5), position = UDim2.fromScale(0, 0.5) })
		local label = Kit.text(rate, { text = "x1", color = spec.color, align = "Left", size = UDim2.new(1, -34, 0, 26), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 33, 0.5, 0), stroke = 3 })
		rates[i] = { root = rate, label = label }
		local pill = Kit.new("Frame", { Name = "Boost_" .. spec.id, Size = UDim2.fromOffset(100, 32), BackgroundColor3 = C.well, Visible = false, Parent = wallet })
		Kit.corner(pill, 11)
		Kit.outline(pill, 3, spec.color)
		Kit.icon(pill, spec.id, { size = UDim2.fromOffset(44, 44), anchor = CENTER, position = UDim2.new(0, 14, 0.5, -1), z = 2 })
		local time = Kit.text(pill, { text = "", size = UDim2.new(1, -42, 0, 22), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 36, 0.5, 0), z = 2 })
		boosts[i] = { root = pill, label = time }
	end

	-- PLAY i cel u góry ----------------------------------------------------------------------
	local play = Kit.button(root, {
		name = "Play", text = "PLAY", icon = "play", color = C.green, size = UDim2.fromOffset(320, 98), anchor = Vector2.new(0.5, 1), radius = 20,
		outline = 5, stroke = 5, iconScale = 1.05, textScale = 0.74, hover = 1.06, onClick = function()
			ctx.open("Arenas")
		end,
	})
	local goal = Kit.new("Frame", { Name = "Goal", AnchorPoint = Vector2.new(0.5, 0), BackgroundColor3 = C.panel, Parent = root })
	Kit.corner(goal, 16)
	Kit.outline(goal, 4)
	Kit.pattern(goal, "checker", 40, 0.95)
	local goalIcon = Kit.icon(goal, "portal", { size = UDim2.fromOffset(86, 86), anchor = CENTER, position = UDim2.new(0, 28, 0.5, 0), z = 3 })
	local goalText = Kit.text(goal, { name = "Title", align = "Left", z = 3, stroke = 3 })
	local goalBar = Kit.bar(goal, { color = C.yellow, size = UDim2.fromOffset(10, 10), z = 2, textScale = 0.8 })

	screen.onLayout(function(space)
		local compact, portrait = space.compact, space.portrait
		-- Cel
		local wide, tall = if portrait then space.width - 60 elseif compact then 340 else 430, if compact then 64 else 74
		goal.Size = UDim2.fromOffset(wide, tall)
		goal.Position = UDim2.new(0.5, if portrait then 14 else 0, 0, if compact then 9 else 14)
		goalIcon.Size = UDim2.fromOffset(tall + 14, tall + 14)
		goalText.Size, goalText.Position = UDim2.new(1, -86, 0, if compact then 24 else 28), UDim2.fromOffset(72, 6)
		goalBar.root.Size = UDim2.new(1, -86, 0, if compact then 21 else 24)
		goalBar.root.Position = UDim2.new(0, 72, 1, if compact then -29 else -34)
		-- Portfel: na telefonie u góry, bo lewy dolny róg to gałka ruchu.
		moneyHeight = if compact then 46 else 62
		local top = if portrait then 88 elseif compact then 6 else 0
		wallet.Size = UDim2.fromOffset(330, if compact then 110 else 158)
		wallet.AnchorPoint = Vector2.new(0, if compact then 0 else 1)
		wallet.Position = if compact then UDim2.fromOffset(12, top) else UDim2.new(0, 16, 1, -14)
		local ratesY, boostsY
		if compact then
			moneyY, ratesY, boostsY = 24, 47, 80
		else
			boostsY, moneyY, ratesY = 6, 88, 126
		end
		cash.Size = UDim2.fromOffset(moneyHeight * 1.2, moneyHeight * 1.2)
		cash.Position = UDim2.fromOffset(moneyHeight * 0.58, moneyY)
		money.AnchorPoint = Vector2.new(0, 0.5)
		money.Size, money.Position = UDim2.fromOffset(240, moneyHeight), UDim2.fromOffset(moneyHeight * 1.22, moneyY)
		for i, rate in rates do
			rate.root.Position = UDim2.fromOffset(4 + (i - 1) * 90, ratesY)
		end
		boostY = boostsY
		-- Przyciski: kolumna, a na niskim telefonie 2 x 2 nad gałką.
		local columns = if compact and not portrait then 2 else 1
		local w, h, gap = if columns == 2 then 130 elseif compact then 178 else 204, if compact then 52 else 70, if compact then 12 else 18
		local x0 = if compact then 30 else 40
		local y0 = if portrait then 224 elseif compact then 129 else (space.height - 158 - 4 * h - 3 * gap) / 2 + 12
		for i, button in buttons do
			local column, row = (i - 1) % columns, (i - 1) // columns
			button.root.Size = UDim2.fromOffset(w, h)
			button.root.Position = UDim2.fromOffset(x0 + column * (w + 32), y0 + row * (h + gap))
			local size, over = h * 1.28, if compact then 20 else 28
			local icon = button.icon :: ImageLabel
			icon.Size, icon.Position = UDim2.fromOffset(size, size), UDim2.new(0, -over, 0.5, -2)
			local left = size - over + 2
			button.label.Size = UDim2.new(1, -left - 10, 0.6, 0)
			button.label.Position = UDim2.new(0, left, 0.5, 0)
		end
		-- Kwadraty
		local side, between = if compact then 64 else 82, if compact then 16 else 22
		local ty = if portrait then 224 elseif compact then 14 else (space.height - 3 * side - 2 * between) / 2 - 20
		for i, spec in TILES do
			tiles[spec.name].button.root.Size = UDim2.fromOffset(side, side)
			tiles[spec.name].button.root.Position = UDim2.fromOffset(space.width - side - (if compact then 18 else 24), ty + (i - 1) * (side + between))
			tiles[spec.name].caption.Size = UDim2.new(1, 14, 0, if compact then 21 else 24)
		end
		play.root.Size = UDim2.fromOffset(if compact then 250 else 330, if compact then 78 else 100)
		play.root.Position = UDim2.new(0.5, 0, 1, if portrait then -240 elseif compact then -16 else -26)
		local playSize = if compact then 88 else 112
		local playIcon = play.icon :: ImageLabel
		playIcon.Size, playIcon.Position = UDim2.fromOffset(playSize, playSize), UDim2.new(0, -14, 0.5, -3)
		play.label.Size, play.label.Position = UDim2.new(1, -playSize - 4, 0.74, 0), UDim2.new(0, playSize - 14, 0.5, 0)
	end)

	-- Dane -----------------------------------------------------------------------------------
	local function refreshDaily()
		local left = dailyLeft()
		local ready = profile ~= nil and left <= 0
		badges.Daily.Visible = ready
		tiles.Daily.caption.Text = if ready then "Gift" elseif profile then Kit.duration(left) else "Gift"
		tiles.Daily.caption.TextColor3 = if ready then C.yellow else C.white
		tiles.Daily.icon.ImageTransparency = if ready then 0 else 0.35
		return ready
	end
	local function layoutBoosts()
		local x = 6
		for i, spec in BOOSTS do
			local left = profile and profile.boosts[spec.id] or 0
			local pill = boosts[i]
			pill.root.Visible = left > 0
			if left > 0 then
				pill.label.Text = Kit.duration(left)
				pill.root.Position = UDim2.fromOffset(x, boostY)
				x += 112
			end
		end
	end
	screen.onLayout(layoutBoosts)
	ctx.data.onProfile(function(new)
		local first = profile == nil
		profile = new
		if not new then
			return
		end
		if not first and new.money > shownMoney then
			gained(new.money - shownMoney)
		end
		shownMoney = new.money
		setMoney(new.money, first or not root.Visible)
		for i, spec in BOOSTS do
			local double = (new.boosts[spec.id] or 0) > 0
			local value = Perma.multiplier(spec.perma, new.perma[spec.perma] or 0) * (if double then 2 else 1)
			rates[i].label.Text = "x" .. (string.gsub(string.gsub(string.format("%.2f", value), "0+$", ""), "%.$", ""))
		end
		layoutBoosts()
		badges.Swords.Visible = hasBetter(new, Items.Swords, new.swords, new.sword)
		badges.Armors.Visible = hasBetter(new, Items.Armors, new.armors, new.armor)
		badges.Upgrades.Visible = canUpgrade(new)
		local icon, title, ratio, progress = goalOf(new)
		Kit.setIcon(goalIcon, icon)
		goalText.Text = title
		goalBar.set(ratio, progress, not root.Visible)
		refreshDaily()
	end)

	-- Zegar prezentu i ruch ikon działają tylko w lobby.
	local run = 0
	ctx.onPhase(function(phase)
		run += 1
		local mine = run
		root.Visible = phase == "Lobby"
		if not root.Visible then
			return
		end
		Kit.pop(play.label, 0.6, 0.4)
		task.spawn(function()
			local step = 0
			while run == mine do
				local ready = refreshDaily()
				step += 1
				if ready then
					for _, angle in { -12, 10, -6, 0 } do
						Kit.tween(tiles.Daily.icon, 0.11, { Rotation = angle })
						task.wait(0.11)
					end
				end
				if step % 2 == 0 and play.icon then
					Kit.pop(play.icon, 1.16, 0.4)
				end
				task.wait(1)
			end
		end)
	end)
end

return LobbyHud
