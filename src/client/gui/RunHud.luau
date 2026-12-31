--!strict
-- HUD w rundzie: fala i droga do bossa, pasek bossa, pieniądze, drużyna, życie i XP, wyjście, banery.
-- Wszystko czyta z atrybutów gracza (docs/KONTRAKT.md). Środek ekranu zostaje pusty.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local Kit = require("./Kit")
local Icons = require("./Icons")
local Notices = require("./Notices")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

local C = Kit.Color
local CENTER = Vector2.new(0.5, 0.5)
local EVERY = Config.BossEvery
local LOW_HP = 0.3
local MATES = Config.MaxPlayers - 1
-- W rundzie kursor jest zablokowany, więc EXIT ma też klawisz.
local EXIT_KEY, EXIT_PAD = Enum.KeyCode.X, Enum.KeyCode.DPadDown

local RunHud = {}

function RunHud.start(ctx: any)
	local player: Player = ctx.player
	local shade = Kit.screen("RunShade", 1, true)
	local screen = Kit.screen("RunHud", 3)
	local dialog = Kit.screen("ExitDialog", 36)
	local root, space = screen.root, screen.space
	root.Visible, shade.root.Visible = false, false

	local function number(name: string, default: number): number
		local value = player:GetAttribute(name)
		return if type(value) == "number" then value else default
	end
	local function word(name: string): string
		local value = player:GetAttribute(name)
		return if type(value) == "string" then value else ""
	end
	local function inRun(): boolean
		local phase = word("Phase")
		return phase == "Playing" or phase == "Dead"
	end
	-- Woła refresh teraz i po każdej zmianie któregoś atrybutu.
	local function watch(names: { string }, refresh: () -> ())
		for _, name in names do
			player:GetAttributeChangedSignal(name):Connect(refresh)
		end
		refresh()
	end

	-- Fala i droga do bossa ----------------------------------------------------------------
	local waveBox = Kit.new("Frame", { Name = "Wave", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0), Parent = root })
	local waveTitle = Kit.text(waveBox, { name = "Title", text = "WAVE 1", align = "Left", stroke = 4 })
	local waveNext = Kit.text(waveBox, { name = "Next", color = C.yellow, align = "Right", anchor = Vector2.new(1, 1), stroke = 3 })
	local waveBar = Kit.bar(waveBox, { color = C.orange, size = UDim2.fromOffset(10, 10), radius = 11, outline = 4 })
	local track = Kit.new("Frame", { Name = "Track", BackgroundColor3 = C.ink, Parent = waveBox })
	Kit.corner(track, 6)
	Kit.outline(track, 3)
	local ticks = {}
	for i = 1, EVERY do
		local tick = Kit.new("Frame", {
			Name = "Tick", Position = UDim2.new((i - 1) / EVERY, 1, 0, 1), Size = UDim2.new(1 / EVERY, -2, 1, -2), BackgroundColor3 = C.panelLight, Parent = track,
		})
		Kit.corner(tick, 3)
		ticks[i] = tick
	end
	-- Okrągły portret bossa na końcu drogi.
	local function portrait(parent: Instance): (Frame, ImageLabel)
		local ring = Kit.new("Frame", { Name = "Portrait", AnchorPoint = CENTER, BackgroundColor3 = C.white, ZIndex = 4, Parent = parent })
		Kit.new("UICorner", { CornerRadius = UDim.new(0.5, 0), Parent = ring })
		Kit.outline(ring, 4)
		Kit.gradient(ring, Kit.lighten(C.red, 0.15), Kit.darken(C.red, 0.55))
		return ring, Kit.icon(ring, "skull", { size = UDim2.fromScale(1.16, 1.16), anchor = CENTER, position = UDim2.fromScale(0.5, 0.44), z = 5 })
	end
	local nextRing, nextIcon = portrait(waveBox)

	-- Pasek bossa ------------------------------------------------------------------------------
	local bossBox = Kit.new("Frame", { Name = "Boss", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0), Visible = false, Parent = root })
	local bossRing, bossIcon = portrait(bossBox)
	local bossName = Kit.text(bossBox, { name = "Title", align = "Left", stroke = 4 })
	local bossWave = Kit.text(bossBox, { name = "Wave", color = C.yellow, align = "Right", anchor = Vector2.new(1, 1), stroke = 3 })
	local bossBar = Kit.bar(bossBox, { color = C.red, size = UDim2.fromOffset(10, 10), radius = 12, outline = 4, textScale = 0.66 })
	bossBar.fill.ZIndex = 2
	local trail = Kit.new("Frame", { Name = "Trail", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Kit.lighten(C.red, 0.85), Parent = bossBar.root })
	Kit.corner(trail, 12)
	local bossHp, trailing, shownBoss = 1, false, ""

	-- Lewy górny róg: pieniądze, zabici, drużyna -------------------------------------------------
	local cash = Kit.icon(root, "cash", { name = "CashIcon", anchor = CENTER, rotation = -8 })
	local money = Kit.text(root, { name = "Money", text = "$0", color = C.money, align = "Left", anchor = Vector2.new(0, 0.5), stroke = 4 })
	local setMoney = Kit.counter(money, Kit.money)
	local skull = Kit.icon(root, "skull", { name = "KillsIcon", anchor = CENTER })
	local kills = Kit.text(root, { name = "Kills", text = "0", align = "Left", anchor = Vector2.new(0, 0.5), stroke = 3 })
	local runMoney, moneyX, moneyY, moneyHeight = 0, 0, 0, 40
	local gained = Notices.gains(function(amount)
		if root.Visible then
			local after = moneyX + moneyHeight * 0.5 * #Kit.money(runMoney) + 12
			Notices.float(root, "+" .. Kit.money(amount), C.yellow, UDim2.fromOffset(after, moneyY), moneyHeight * 0.62)
			Kit.pop(cash, 1.25, 0.25)
		end
	end)
	local mates = {}
	for i = 1, MATES do
		local bar = Kit.bar(root, { name = "Mate" .. i, color = C.green, size = UDim2.fromOffset(10, 10), radius = 8, textScale = 0.78 })
		bar.root.Visible = false
		mates[i] = bar
	end

	-- EXIT ------------------------------------------------------------------------------------------
	local askExit: () -> ()
	local exit = Kit.button(root, {
		name = "Exit", text = "EXIT", icon = "exit", color = C.red, size = UDim2.fromOffset(150, 58), anchor = Vector2.new(1, 0),
		radius = 13, outline = 4, stroke = 3.5, iconScale = 1.1, onClick = function()
			askExit()
		end,
	})
	local keycap = Kit.new("Frame", { Name = "Key", AnchorPoint = CENTER, Position = UDim2.new(0.5, 0, 1, 4), BackgroundColor3 = C.white, ZIndex = 6, Parent = exit.root })
	Kit.corner(keycap, 6)
	Kit.outline(keycap, 3)
	local keyText = Kit.text(keycap, { text = "X", color = C.ink, stroke = 0, size = UDim2.fromScale(0.9, 0.84), anchor = CENTER, position = UDim2.fromScale(0.5, 0.5) })

	-- Dół: poziom, XP, życie, ulepszenia ---------------------------------------------------------------
	local vitals = Kit.new("Frame", { Name = "Vitals", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 1), Parent = root })
	local hpBar = Kit.bar(vitals, { name = "Hp", color = C.green, size = UDim2.fromOffset(10, 10), radius = 13, outline = 4, textScale = 0.7 })
	local xpBar = Kit.bar(vitals, { name = "Xp", color = C.exp, size = UDim2.fromOffset(10, 10), radius = 7, outline = 3 })
	local heart = Kit.icon(vitals, "health", { name = "Heart", anchor = CENTER, z = 4 })
	local badge = Kit.new("Frame", { Name = "Level", BackgroundColor3 = C.white, ZIndex = 3, Rotation = 45, AnchorPoint = CENTER, Parent = vitals })
	Kit.corner(badge, 12)
	Kit.outline(badge, 4)
	Kit.gradient(badge, Kit.lighten(C.blue, 0.25), Kit.darken(C.blue, 0.25), 45)
	local levelBox = Kit.new("Frame", { Name = "LevelText", BackgroundTransparency = 1, AnchorPoint = CENTER, ZIndex = 5, Parent = vitals })
	Kit.text(levelBox, { name = "Lv", text = "LV", size = UDim2.fromScale(1, 0.28), position = UDim2.fromScale(0, 0.1), stroke = 2.5, color = C.yellow })
	local level = Kit.text(levelBox, { name = "Number", text = "1", size = UDim2.fromScale(0.86, 0.52), position = UDim2.fromScale(0.07, 0.36), stroke = 3.5 })
	local chips: { [string]: { root: Frame, label: TextLabel } } = {}
	local owned = Kit.new("Frame", { Name = "Owned", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 1), Parent = root })

	-- Czekanie na innych i śmierć -----------------------------------------------------------------------
	local waiting = Kit.new("Frame", { Name = "Waiting", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(290, 44), BackgroundColor3 = C.panel, Visible = false, Parent = root })
	Kit.corner(waiting, 13)
	Kit.outline(waiting, 3.5)
	Kit.icon(waiting, "clock", { size = UDim2.fromOffset(50, 50), anchor = CENTER, position = UDim2.new(0, 18, 0.5, -2), z = 2 })
	Kit.text(waiting, { text = "Waiting for teammates", size = UDim2.new(1, -60, 0, 26), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 48, 0.5, 0) })
	local dark = Kit.new("Frame", { Name = "Dark", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(12, 6, 14), BackgroundTransparency = 0.4, Visible = false, Parent = shade.root })
	local down = Kit.new("Frame", { Name = "Down", BackgroundTransparency = 1, AnchorPoint = CENTER, Visible = false, Parent = root })
	Kit.icon(down, "skull", { size = UDim2.fromOffset(110, 110), anchor = Vector2.new(0.5, 0), position = UDim2.fromScale(0.5, 0) })
	Kit.text(down, { name = "Title", text = "You are down!", color = C.red, size = UDim2.new(1, 0, 0, 66), position = UDim2.fromOffset(0, 112), stroke = 5 })
	local back = Kit.text(down, { name = "Back", size = UDim2.new(1, 0, 0, 40), position = UDim2.fromOffset(0, 184), stroke = 4 })

	-- Czerwone brzegi przy małym życiu
	local edges = {}
	for i, spec in {
		{ UDim2.new(0.2, 0, 1, 0), Vector2.new(0, 0), 0 }, { UDim2.new(0.2, 0, 1, 0), Vector2.new(1, 0), 180 },
		{ UDim2.new(1, 0, 0.26, 0), Vector2.new(0, 0), 90 }, { UDim2.new(1, 0, 0.26, 0), Vector2.new(0, 1), 270 },
	} :: { any } do
		local edge = Kit.new("Frame", {
			Name = "Edge", Size = spec[1], AnchorPoint = spec[2], Position = UDim2.fromScale(spec[2].X, spec[2].Y), BackgroundColor3 = C.red,
			BackgroundTransparency = 1, Visible = false, Parent = shade.root,
		})
		Kit.new("UIGradient", { Rotation = spec[3], Transparency = NumberSequence.new(0.4, 1), Parent = edge })
		edges[i] = edge
	end

	-- Układ ------------------------------------------------------------------------------------------------
	local waveWidth, bottomWidth = 0, 0
	local function layoutOwned()
		local list = {}
		for _, upgrade in Upgrades.List do
			local lv = number("Lv_" .. upgrade.id, 0)
			local chip = chips[upgrade.id]
			if lv > 0 and not chip then
				local frame = Kit.new("Frame", { Name = upgrade.id, BackgroundColor3 = C.well, BackgroundTransparency = 0.15, Parent = owned })
				Kit.corner(frame, 9)
				Kit.outline(frame, 2.5)
				if Icons.has("up_" .. upgrade.id) then
					Kit.icon(frame, "up_" .. upgrade.id, { size = UDim2.fromScale(1, 1), anchor = CENTER, position = UDim2.fromScale(0.5, 0.45) })
				else
					Kit.text(frame, { name = "Icon", text = upgrade.icon, size = UDim2.fromScale(0.86, 0.86), anchor = CENTER, position = UDim2.fromScale(0.5, 0.48), stroke = 0 })
				end
				chip = { root = frame, label = Kit.text(frame, { name = "Level", align = "Right", size = UDim2.new(1, 0, 0, 19), anchor = Vector2.new(1, 1), position = UDim2.new(1, 2, 1, 4), z = 4 }) }
				chips[upgrade.id] = chip
			end
			if chip then
				chip.root.Visible = lv > 0
				if lv > 0 then
					local text = if lv >= upgrade.max then "MAX" else tostring(lv)
					if chip.label.Text ~= text then
						chip.label.Text = text
						chip.label.TextColor3 = if lv >= upgrade.max then C.yellow else C.white
						Kit.pop(chip.root, 1.35, 0.3)
					end
					table.insert(list, chip.root)
				end
			end
		end
		local size, gap = if space.compact then 34 else 42, 8
		local perRow = math.max(1, (bottomWidth + gap) // (size + gap))
		local rows = math.max(1, math.ceil(#list / perRow))
		for i, frame in list do
			local row, column = (i - 1) // perRow, (i - 1) % perRow
			local inRow = math.min(perRow, #list - row * perRow)
			frame.Size = UDim2.fromOffset(size, size)
			frame.Position = UDim2.new(0.5, (column - inRow / 2) * (size + gap) + gap / 2, 0, row * (size + gap))
		end
		local tall = if #list > 0 then rows * (size + gap) else 0
		owned.Size = UDim2.fromOffset(bottomWidth, tall)
		waiting.Position = owned.Position - UDim2.fromOffset(0, tall + 12)
	end
	local function layoutKey()
		local input = UserInputService.PreferredInput
		keycap.Visible = input ~= Enum.PreferredInput.Touch
		keyText.Text = if input == Enum.PreferredInput.Gamepad then "D-PAD DOWN" else "X"
		keycap.Size = UDim2.fromOffset(if input == Enum.PreferredInput.Gamepad then 104 else 26, 24)
	end
	screen.onLayout(function()
		local compact, tallScreen = space.compact, space.portrait
		local top = if tallScreen then 70 elseif compact then 4 else 8
		-- Fala: obok niej zawsze zostaje miejsce na pieniądze i EXIT.
		waveWidth = if tallScreen then space.width - 28 elseif compact then 470 else 560
		local ring = if compact then 58 else 72
		local titleHeight, barHeight, trackHeight = if compact then 36 else 46, if compact then 24 else 30, if compact then 12 else 14
		local barWidth = waveWidth - ring + 8
		waveBox.Size, waveBox.Position = UDim2.fromOffset(waveWidth, titleHeight + barHeight + trackHeight + 6), UDim2.new(0.5, 0, 0, top)
		waveTitle.Size = UDim2.fromOffset(barWidth * 0.5, titleHeight)
		waveNext.Size, waveNext.Position = UDim2.fromOffset(barWidth * 0.48, if compact then 22 else 26), UDim2.fromOffset(barWidth - 14, titleHeight - 3)
		waveBar.root.Size, waveBar.root.Position = UDim2.fromOffset(barWidth, barHeight), UDim2.fromOffset(0, titleHeight)
		track.Size, track.Position = UDim2.fromOffset(barWidth - 6, trackHeight), UDim2.fromOffset(0, titleHeight + barHeight + 8)
		nextRing.Size, nextRing.Position = UDim2.fromOffset(ring, ring), UDim2.fromOffset(waveWidth - ring / 2, titleHeight + barHeight / 2 + 6)
		-- Boss
		local bossWidth = if tallScreen then space.width - 28 elseif compact then 500 else 660
		local bossRingSize, bossHeight = if compact then 78 else 104, if compact then 32 else 42
		bossBox.Size, bossBox.Position = UDim2.fromOffset(bossWidth, titleHeight + bossHeight), UDim2.new(0.5, 0, 0, top)
		bossRing.Size, bossRing.Position = UDim2.fromOffset(bossRingSize, bossRingSize), UDim2.fromOffset(bossRingSize / 2, bossRingSize / 2 + 6)
		local left = bossRingSize - 12
		bossName.Size, bossName.Position = UDim2.fromOffset((bossWidth - left) * 0.66, titleHeight), UDim2.fromOffset(left + 20, 0)
		bossWave.Size, bossWave.Position = UDim2.fromOffset((bossWidth - left) * 0.26, if compact then 22 else 26), UDim2.fromOffset(bossWidth - 6, titleHeight - 3)
		bossBar.root.Size, bossBar.root.Position = UDim2.fromOffset(bossWidth - left, bossHeight), UDim2.fromOffset(left, titleHeight)
		-- Lewy górny róg
		moneyHeight = if compact then 42 else 54
		moneyX, moneyY = moneyHeight * 1.3 + 6, if compact then 28 else 38
		cash.Size, cash.Position = UDim2.fromOffset(moneyHeight * 1.2, moneyHeight * 1.2), UDim2.fromOffset(moneyHeight * 0.66 + 4, moneyY)
		money.Size, money.Position = UDim2.fromOffset(170, moneyHeight), UDim2.fromOffset(moneyX, moneyY)
		local killsHeight = if compact then 26 else 32
		local killsX, killsY = if tallScreen then 236 else moneyHeight * 0.66 + 4, if tallScreen then moneyY + 2 else moneyY + moneyHeight * 0.5 + killsHeight * 0.62
		skull.Size, skull.Position = UDim2.fromOffset(killsHeight * 1.25, killsHeight * 1.25), UDim2.fromOffset(killsX, killsY)
		kills.Size, kills.Position = UDim2.fromOffset(110, killsHeight), UDim2.fromOffset(killsX + killsHeight * 0.62 + 6, killsY)
		for i, mate in mates do
			local tall = if compact then 24 else 30
			mate.root.Size = UDim2.fromOffset(if compact then 168 else 216, tall)
			mate.root.Position = UDim2.fromOffset(16, (if tallScreen then 172 else killsY + killsHeight * 0.5 + 14) + (i - 1) * (tall + 11))
		end
		-- EXIT
		local w, h = if compact then 118 else 150, if compact then 50 else 60
		exit.root.Size, exit.root.Position = UDim2.fromOffset(w, h), UDim2.new(1, if compact then -12 else -20, 0, if compact then 8 else 16)
		local exitIcon = exit.icon :: ImageLabel
		exitIcon.Size, exitIcon.Position = UDim2.fromOffset(h * 1.06, h * 1.06), UDim2.new(0, -8, 0.5, -1)
		exit.label.Size, exit.label.Position = UDim2.new(1, -h * 1.06 - 2, 0.58, 0), UDim2.new(0, h * 1.06 - 8, 0.5, 0)
		-- Dół: na telefonie między gałką a skokiem, pionowo nad nimi.
		local bottom = if tallScreen then -234 elseif compact then -10 else -20
		bottomWidth = if tallScreen then space.width - 28 elseif space.touch then math.min(space.width - 450, 560) else 660
		local width = if tallScreen then space.width - 40 elseif compact then math.min(bottomWidth, 440) else 480
		local hpHeight, xpHeight = if compact then 32 else 42, if compact then 14 else 16
		local badgeSize = if compact then 46 else 58
		vitals.Size, vitals.Position = UDim2.fromOffset(width, hpHeight + xpHeight + 9), UDim2.new(0.5, 0, 1, bottom)
		local x = badgeSize * 1.06
		xpBar.root.Size, xpBar.root.Position = UDim2.fromOffset(width - x, xpHeight), UDim2.fromOffset(x, 0)
		hpBar.root.Size, hpBar.root.Position = UDim2.fromOffset(width - x, hpHeight), UDim2.fromOffset(x, xpHeight + 9)
		local middle = (hpHeight + xpHeight + 9) / 2
		badge.Size, badge.Position = UDim2.fromOffset(badgeSize * 0.84, badgeSize * 0.84), UDim2.fromOffset(badgeSize * 0.5, middle)
		levelBox.Size, levelBox.Position = UDim2.fromOffset(badgeSize, badgeSize), UDim2.fromOffset(badgeSize * 0.5, middle - 2)
		heart.Size, heart.Position = UDim2.fromOffset(hpHeight * 1.2, hpHeight * 1.2), UDim2.fromOffset(x + hpHeight * 0.86, xpHeight + 8 + hpHeight / 2)
		owned.Position = UDim2.new(0.5, 0, 1, bottom - hpHeight - xpHeight - 9 - 8)
		down.Size = UDim2.fromOffset(math.min(520, space.width - 30), 230)
		down.Position = UDim2.fromScale(0.5, if compact and not tallScreen then 0.52 else 0.44)
		layoutKey()
		layoutOwned()
	end)

	-- Odświeżanie ------------------------------------------------------------------------------------------
	local function bossKind(wave: number): string
		local arena = word("Arena")
		return if Config.Arenas[arena] then Config.bossFor(arena, wave) else ""
	end
	watch({ "Wave", "Arena" }, function()
		local wave = math.max(1, number("Wave", 1))
		local step = (wave - 1) % EVERY + 1
		local left = EVERY - step
		waveTitle.Text = `WAVE {wave}`
		waveNext.Text = if left == 0 then "Boss wave!" elseif left == 1 then "Boss in 1 wave" else `Boss in {left} waves`
		waveNext.TextColor3 = if left <= 1 then Kit.lighten(C.red, 0.5) else C.yellow
		bossWave.Text = `Wave {wave}`
		for i, tick in ticks do
			tick.BackgroundColor3 = if i < step then C.yellow elseif i == step then C.white elseif i == EVERY then C.red else C.panelLight
		end
		local kind = bossKind(wave + left)
		Kit.setIcon(nextIcon, if Icons.has("boss_" .. kind) then "boss_" .. kind else "skull")
	end)
	watch({ "WaveKills", "WaveNeed" }, function()
		local done, need = number("WaveKills", 0), math.max(1, number("WaveNeed", 1))
		waveBar.set(done / need, `{math.min(done, need)} / {need}`)
	end)
	watch({ "Boss", "BossHp" }, function()
		local kind, hp = word("Boss"), number("BossHp", 0)
		local on = kind ~= ""
		waveBox.Visible, bossBox.Visible = not on, on
		if not on then
			shownBoss = ""
			return
		end
		if kind ~= shownBoss then
			shownBoss = kind
			local enemy = Config.Enemies[kind]
			bossName.Text = string.upper(if enemy then enemy.name else kind)
			Kit.setIcon(bossIcon, if Icons.has("boss_" .. kind) then "boss_" .. kind else "skull")
			bossBar.set(hp, nil, true)
			trail.Visible, trail.Size = true, UDim2.fromScale(hp, 1)
			Kit.pop(bossRing, 0.3, 0.45)
		end
		bossHp = hp
		bossBar.set(hp, `{math.ceil(hp * 100)}%`)
		-- Biały ślad dogania pasek z opóźnieniem, także przy ciągłych trafieniach.
		if not trailing and trail.Size.X.Scale > hp then
			trailing = true
			task.delay(0.45, function()
				trailing = false
				trail.Visible = bossHp > 0.004
				Kit.tween(trail, 0.35, { Size = UDim2.fromScale(bossHp, 1) })
			end)
		elseif not trailing and trail.Size.X.Scale < hp then
			trail.Visible, trail.Size = true, UDim2.fromScale(hp, 1)
		end
	end)
	watch({ "RunMoney" }, function()
		local value = number("RunMoney", 0)
		if value > runMoney then
			gained(value - runMoney)
		end
		local smaller = value < runMoney
		runMoney = value
		setMoney(value, smaller)
	end)
	watch({ "Kills" }, function()
		kills.Text = Kit.short(number("Kills", 0))
	end)
	local shownLevel = 1
	watch({ "Level" }, function()
		local value = number("Level", 1)
		level.Text = tostring(value)
		if value > shownLevel and root.Visible then
			Kit.pop(levelBox, 1.6, 0.4)
			Kit.pop(badge, 1.4, 0.4)
		end
		shownLevel = value
	end)
	watch({ "Xp", "XpNeed" }, function()
		xpBar.set(number("Xp", 0) / math.max(1, number("XpNeed", 1)))
	end)
	player.AttributeChanged:Connect(function(name)
		if string.sub(name, 1, 3) == "Lv_" then
			layoutOwned()
		end
	end)

	local pulse = 0
	local low = false
	local function setLow(on: boolean)
		if on == low then
			return
		end
		low = on
		pulse += 1
		local mine = pulse
		for _, edge in edges do
			edge.Visible = on
			edge.BackgroundTransparency = if on and GuiService.ReducedMotionEnabled then 0.45 else 1
		end
		Kit.tween(heart, 0.15, { Rotation = 0 }) -- zastępuje trwające kołysanie
		if not on or GuiService.ReducedMotionEnabled then
			return
		end
		task.spawn(function()
			while pulse == mine do
				for _, goal in { 0.25, 0.65 } do
					for _, edge in edges do
						Kit.tween(edge, 0.6, { BackgroundTransparency = goal }, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
					end
					Kit.tween(heart, 0.6, { Rotation = if goal == 0.25 then -8 else 8 }, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
					task.wait(0.6)
					if pulse ~= mine then
						return
					end
				end
			end
		end)
	end
	local function hpColor(ratio: number): Color3
		return if ratio > 0.5 then C.yellow:Lerp(C.green, (ratio - 0.5) * 2) else C.red:Lerp(C.yellow, math.max(0, (ratio - 0.2) / 0.3))
	end
	local function comma(value: number): string
		return if value < 1e5 then (string.gsub(string.format("%d", value), "(%d)(%d%d%d)$", "%1,%2")) else Kit.short(value)
	end
	local function refreshHp()
		local hp, most = number("Hp", 100), math.max(1, number("MaxHp", 100))
		local ratio = hp / most
		hpBar.color(hpColor(math.clamp(ratio, 0, 1)))
		hpBar.set(ratio, `{comma(hp)} / {comma(most)}`)
		setLow(word("Phase") == "Playing" and root.Visible and ratio < LOW_HP)
	end
	watch({ "Hp", "MaxHp" }, refreshHp)
	watch({ "RespawnIn" }, function()
		back.Text = `Back in {math.max(1, math.ceil(number("RespawnIn", 1)))}`
	end)

	-- Drużyna i czekanie na wybór innych -----------------------------------------------------------------------
	local hasOffer = false
	local closeExit: (() -> ())? = nil
	ctx.remotes:WaitForChild("Offer").OnClientEvent:Connect(function(_serial, list)
		hasOffer = type(list) == "table" and #list > 0
		-- Dwa okna naraz odbierałyby sobie zaznaczenie pada i klawisze 1-3.
		if hasOffer and closeExit then
			closeExit()
		end
	end)
	local introUntil = 0
	ctx.remotes:WaitForChild("BossIntro").OnClientEvent:Connect(function(intro)
		introUntil = os.clock() + (if type(intro) == "table" and intro.seconds then intro.seconds else Config.BossIntroSeconds) + 0.5
	end)
	local pausedFor = 0
	local function refreshTeam(dt: number)
		local arena, count = word("Arena"), 0
		for _, other in Players:GetPlayers() do
			local phase = other:GetAttribute("Phase")
			if other ~= player and arena ~= "" and other:GetAttribute("Arena") == arena and (phase == "Playing" or phase == "Dead") and count < MATES then
				count += 1
				local bar = mates[count]
				local hp, most = other:GetAttribute("Hp") or 0, math.max(1, other:GetAttribute("MaxHp") or 1)
				local dead = phase == "Dead"
				bar.root.Visible = true
				bar.color(if dead then C.grey else hpColor(math.clamp(hp / most, 0, 1)))
				bar.set(if dead then 1 else hp / most, if dead then `{other.DisplayName} - back in {other:GetAttribute("RespawnIn") or 0}` else other.DisplayName)
			end
		end
		for i = count + 1, MATES do
			mates[i].root.Visible = false
		end
		pausedFor = if player:GetAttribute("Paused") == true and not hasOffer and count > 0 and os.clock() > introUntil then pausedFor + dt else 0
		waiting.Visible = pausedFor > 0.4 and word("Phase") == "Playing"
	end

	-- Potwierdzenie wyjścia ---------------------------------------------------------------------------------------
	local exitWindow: Kit.Window? = nil
	dialog.onLayout(function(now)
		if exitWindow then
			exitWindow.resize(now)
		end
	end)
	askExit = function()
		if closeExit or not inRun() then
			return
		end
		local dim = Kit.new("TextButton", {
			Name = "Dim", BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.5, Selectable = false, AnchorPoint = CENTER,
			Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, 600, 1, 600), Parent = dialog.root,
		})
		local window = Kit.window(dialog.root, { name = "Confirm", title = "Leave the run?", icon = "exit", color = C.red, width = 480, height = 262, onClose = function()
			if closeExit then
				closeExit()
			end
		end })
		window.root.ZIndex = 2
		window.root.SelectionGroup = true
		window.title.Size = UDim2.new(1, -160, 0, 38)
		window.resize(dialog.space)
		exitWindow = window
		local body = window.body
		Kit.text(body, { name = "Info", text = "You keep the money you earned.", size = UDim2.new(1, -30, 0, 27), position = UDim2.fromOffset(15, 14) })
		Kit.text(body, { name = "Earned", text = "+" .. Kit.money(runMoney), color = C.money, size = UDim2.new(1, -30, 0, 48), position = UDim2.fromOffset(15, 44), stroke = 4 })
		local stay, leave
		stay = Kit.button(body, { name = "Stay", text = "Keep fighting", color = C.green, size = UDim2.new(0.5, -24, 0, 62), position = UDim2.new(0, 16, 1, -82), radius = 13, outline = 4, textScale = 0.52, onClick = function()
			if closeExit then
				closeExit()
			end
		end })
		leave = Kit.button(body, { name = "Leave", text = "Leave", color = C.red, size = UDim2.new(0.5, -24, 0, 62), position = UDim2.new(0.5, 8, 1, -82), radius = 13, outline = 4, textScale = 0.52, onClick = function()
			leave.set("Leaving...", C.grey, false)
			stay.set(nil, C.grey, false)
			local ok, reason = ctx.data.action("exit")
			if not ok then
				Kit.sound("ui_error")
				ctx.notice("bad", reason or "Try again in a moment")
			end
			if closeExit then
				closeExit()
			end
		end })
		closeExit = function()
			closeExit, exitWindow = nil, nil
			local selected = GuiService.SelectedObject
			if selected and selected:IsDescendantOf(window.root) then
				GuiService.SelectedObject = nil
			end
			dim:Destroy()
			window.root:Destroy()
			ctx.hold("exit", false)
			Kit.sound("ui_close")
		end
		dim.Activated:Connect(function()
			if closeExit then
				closeExit()
			end
		end)
		ctx.hold("exit", true)
		Kit.sound("ui_open")
		Kit.pop(window.root, 0.8, 0.26)
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			GuiService.SelectedObject = stay.root
		end
	end
	UserInputService.InputBegan:Connect(function(input, processed)
		if closeExit and (input.KeyCode == Enum.KeyCode.ButtonB or (input.KeyCode == EXIT_KEY and not processed)) then
			closeExit()
		elseif not processed and (input.KeyCode == EXIT_KEY or input.KeyCode == EXIT_PAD) and root.Visible and player:GetAttribute("UiOpen") ~= true then
			askExit()
		end
	end)

	-- Baner fali ------------------------------------------------------------------------------------------------------
	local bestBefore, praised = 0, false
	local banner: Frame? = nil
	local function showBanner(title: string, note: string, color: Color3, noteColor: Color3)
		if banner then
			banner:Destroy()
		end
		local compact = space.compact
		local width, tall = math.min(space.width, 760), if compact then 74 else 104
		local box: Frame = Kit.new("Frame", {
			Name = "Banner", BackgroundTransparency = 1, AnchorPoint = CENTER, Size = UDim2.fromOffset(width, tall + 34),
			Position = UDim2.fromScale(0.5, if space.portrait then 0.3 elseif compact then 0.36 else 0.3), ZIndex = 8, Parent = root,
		})
		banner = box
		-- Smuga za napisem znika ku bokom.
		local band = Kit.new("Frame", { Name = "Band", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(0, tall), BackgroundColor3 = Kit.darken(color, 0.72), Parent = box })
		Kit.new("UIGradient", { Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.3, 0.3), NumberSequenceKeypoint.new(0.7, 0.3), NumberSequenceKeypoint.new(1, 1) }), Parent = band })
		Kit.tween(band, 0.25, { Size = UDim2.fromOffset(width, tall) })
		local label = Kit.text(box, { name = "Title", text = title, color = Kit.lighten(color, 0.15), size = UDim2.new(1, -20, 0, tall * 0.88), anchor = CENTER, position = UDim2.new(0.5, 0, 0, tall * 0.5), z = 2, stroke = 6 })
		local under = Kit.text(box, { name = "Note", text = note, color = noteColor, size = UDim2.new(1, -20, 0, if compact then 28 else 34), position = UDim2.fromOffset(10, tall - 2), z = 2, stroke = 3.5 })
		Kit.pop(label, 1.9, 0.32)
		task.delay(1.6, function()
			if banner ~= box then
				return
			end
			for _, text in { label, under } do
				Kit.tween(text, 0.3, { TextTransparency = 1 })
				Kit.tween((text :: any).Stroke, 0.3, { Transparency = 1 })
			end
			Kit.tween(band, 0.3, { Size = UDim2.fromOffset(width, 0), Position = UDim2.fromOffset(width / 2, tall / 2) })
			task.wait(0.35)
			box:Destroy()
			if banner == box then
				banner = nil
			end
		end)
	end
	ctx.remotes:WaitForChild("Fx").OnClientEvent:Connect(function(fx)
		local wave = if type(fx) == "table" then fx.wave else nil
		if type(wave) ~= "number" or not inRun() then
			return
		end
		local isRecord = not praised and bestBefore > 0 and wave > bestBefore + 1
		praised = praised or isRecord
		if Config.isBossWave(wave) then
			local enemy = Config.Enemies[bossKind(wave)]
			showBanner("BOSS WAVE!", if enemy then enemy.name else "", C.red, C.yellow)
		else
			local note = if isRecord then "NEW BEST!" elseif Config.isBossWave(wave + 1) then "Boss next wave" else ""
			showBanner(`WAVE {wave}`, note, if isRecord then C.yellow else C.white, if isRecord then C.green else Kit.lighten(C.red, 0.3))
		end
	end)

	-- Widoczność --------------------------------------------------------------------------------------------------------
	local loop, wasInRun = 0, false
	local function refreshVisible()
		local running = inRun()
		local shown = running and player:GetAttribute("Cinematic") ~= true
		if running and not wasInRun then
			local profile = ctx.data.profile()
			bestBefore, praised = profile and profile.best and profile.best[word("Arena")] or 0, false
			hasOffer, introUntil = false, 0
		end
		if running ~= wasInRun then
			wasInRun = running
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, not running)
		end
		if not running and closeExit then
			closeExit()
		end
		local dead = word("Phase") == "Dead"
		if dead and not down.Visible then
			Kit.pop(down, 0.5, 0.35)
		end
		down.Visible, dark.Visible, vitals.Visible, owned.Visible = dead, dead, not dead, not dead
		if shown ~= root.Visible then
			root.Visible, shade.root.Visible = shown, shown
			loop += 1
			local mine = loop
			if shown then
				task.spawn(function()
					while loop == mine do
						refreshTeam(0.2)
						task.wait(0.2)
					end
				end)
			end
		end
		refreshHp()
	end
	watch({ "Phase", "Cinematic" }, refreshVisible)
end

return RunHud
