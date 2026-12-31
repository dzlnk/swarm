--!strict
-- Pasek XP, czas, zdrowie, drużyna, boss, lobby i ekran końca. Tylko wyświetla stan z serwera.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TextChatService = game:GetService("TextChatService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Snapshot = require(Shared:WaitForChild("Snapshot"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

local REFRESH_SECONDS = 0.1
local BANNER_SECONDS = 4
local GOAL_SECONDS = 8
local BOSS_KIND = Config.Enemies.Boss.id
local CHIP = 40
local GAP = 4

local DARK = Color3.fromRGB(18, 20, 28)
local WHITE = Color3.fromRGB(245, 245, 245)
local MUTED = Color3.fromRGB(196, 202, 214)
local BLUE = Color3.fromRGB(58, 130, 232)
local GREEN = Color3.fromRGB(62, 160, 84)
local RED = Color3.fromRGB(206, 56, 56)
local YELLOW = Color3.fromRGB(255, 208, 84)

local Hud = {}

local function rounded(parent: Instance, radius: number)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, radius)
	corner.Parent = parent
end

local function newFrame(parent: Instance, name: string, size: UDim2, transparency: number): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.Size = size
	frame.BackgroundColor3 = DARK
	frame.BackgroundTransparency = transparency
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

local function newLabel(parent: Instance, name: string, size: UDim2, textSize: number): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.Size = size
	label.BackgroundColor3 = DARK
	label.BackgroundTransparency = 1
	label.BorderSizePixel = 0
	label.Font = Enum.Font.GothamBold
	label.TextColor3 = WHITE
	label.TextSize = textSize
	label.TextStrokeColor3 = DARK
	label.TextStrokeTransparency = 0.5
	label.TextWrapped = true
	label.Text = ""
	label.Parent = parent
	return label
end

local function newBar(parent: Instance, name: string, size: UDim2, color: Color3, textSize: number)
	local back = newFrame(parent, name, size, 0.3)
	back.ClipsDescendants = true
	rounded(back, 6)
	local fill = newFrame(back, "Fill", UDim2.fromScale(0, 1), 0)
	fill.BackgroundColor3 = color
	rounded(fill, 6)
	local label = newLabel(back, "Label", UDim2.fromScale(1, 1), textSize)
	label.TextWrapped = false
	label.TextTruncate = Enum.TextTruncate.AtEnd
	return { back = back, fill = fill, label = label }
end

local function stack(parent: Instance, vertical: Enum.VerticalAlignment)
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.VerticalAlignment = vertical
	list.Padding = UDim.new(0, GAP)
	list.Parent = parent
end

local function clock(seconds: number): string
	local whole = math.max(0, math.floor(seconds))
	return string.format("%02d:%02d", whole // 60, whole % 60)
end

local function number(source: Instance, name: string, default: number): number
	local value = source:GetAttribute(name)
	return if type(value) == "number" then value else default
end

local function ratio(value: number, max: number): UDim2
	return UDim2.fromScale(if max > 0 then math.clamp(value / max, 0, 1) else 0, 1)
end

local function controlsText(): string
	local input = UserInputService.PreferredInput
	if input == Enum.PreferredInput.Touch then
		return "Ruch: przesuwaj palcem po lewej stronie ekranu."
	elseif input == Enum.PreferredInput.Gamepad then
		return "Ruch: lewa gałka."
	end
	return "Ruch: klawisze W, A, S, D."
end

function Hud.start()
	local player = Players.LocalPlayer
	local state = ReplicatedStorage:WaitForChild("State")
	local remotes = ReplicatedStorage:WaitForChild("Remotes")

	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Health, false)
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)

	local gui = Instance.new("ScreenGui")
	gui.Name = "Hud"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 1
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets

	-- Każdy blok ma własne UIScale: skala na całym ScreenGui powiększałaby też
	-- rozmiary podane w procentach ekranu.
	local scales: { UIScale } = {}
	local function newBlock(name: string, anchorX: number, anchorY: number): Frame
		local block = newFrame(gui, name, UDim2.new(), 1)
		block.AnchorPoint = Vector2.new(anchorX, anchorY)
		block.Visible = false
		local scale = Instance.new("UIScale")
		scale.Parent = block
		table.insert(scales, scale)
		return block
	end

	-- Góra -----------------------------------------------------------------
	local xpBlock = newBlock("Xp", 0.5, 0)
	local xpBar = newBar(xpBlock, "Bar", UDim2.fromScale(1, 1), BLUE, 17)

	local top = newBlock("Top", 0.5, 0)
	stack(top, Enum.VerticalAlignment.Top)
	local timerRow = newFrame(top, "TimerRow", UDim2.new(1, 0, 0, 38), 1)
	timerRow.LayoutOrder = 1
	local timer = newLabel(timerRow, "Timer", UDim2.fromScale(1, 1), 34)
	local kills = newLabel(timerRow, "Kills", UDim2.new(0.5, -62, 1, 0), 19)
	kills.Position = UDim2.new(0.5, 62, 0, 0)
	kills.TextXAlignment = Enum.TextXAlignment.Left
	kills.TextWrapped = false

	local bossBar = newBar(top, "BossBar", UDim2.new(0.9, 0, 0, 26), RED, 17)
	bossBar.back.LayoutOrder = 2
	local banner = newLabel(top, "BossBanner", UDim2.new(1, 0, 0, 42), 25)
	banner.LayoutOrder = 3
	banner.BackgroundColor3 = RED
	banner.BackgroundTransparency = 0.1
	banner.Text = "⚠️ Uwaga, nadchodzi boss!"
	rounded(banner, 8)
	local notice = newLabel(top, "Notice", UDim2.new(1, 0, 0, 52), 19)
	notice.LayoutOrder = 4
	notice.BackgroundTransparency = 0.25
	rounded(notice, 8)

	-- Dół ------------------------------------------------------------------
	local bottom = newBlock("Bottom", 0.5, 1)
	stack(bottom, Enum.VerticalAlignment.Bottom)
	local chipRow = newFrame(bottom, "Upgrades", UDim2.new(), 1)
	chipRow.LayoutOrder = 1
	local chipGrid = Instance.new("UIGridLayout")
	chipGrid.CellSize = UDim2.fromOffset(CHIP, CHIP)
	chipGrid.CellPadding = UDim2.fromOffset(GAP, GAP)
	chipGrid.HorizontalAlignment = Enum.HorizontalAlignment.Center
	chipGrid.SortOrder = Enum.SortOrder.LayoutOrder
	chipGrid.Parent = chipRow

	local chips: { { id: string, frame: Frame, level: TextLabel } } = {}
	for i, upgrade in Upgrades.List do
		local chip = newFrame(chipRow, upgrade.id, UDim2.new(), 0.3)
		chip.LayoutOrder = i
		chip.Visible = false
		rounded(chip, 6)
		local icon = newLabel(chip, "Icon", UDim2.new(1, -8, 1, -8), 22)
		icon.Text = upgrade.icon
		icon.TextStrokeTransparency = 1
		local level = newLabel(chip, "Level", UDim2.fromOffset(18, 18), 17)
		level.AnchorPoint = Vector2.new(1, 1)
		level.Position = UDim2.new(1, -1, 1, 0)
		level.TextColor3 = YELLOW
		level.TextStrokeTransparency = 0
		table.insert(chips, { id = upgrade.id, frame = chip, level = level })
	end

	local hpBar = newBar(bottom, "Hp", UDim2.new(1, 0, 0, 28), GREEN, 19)
	hpBar.back.LayoutOrder = 2

	-- Drużyna --------------------------------------------------------------
	local team = newBlock("Team", 0, 0)
	stack(team, Enum.VerticalAlignment.Top)
	local mates = {}
	for i = 1, Config.MaxPlayers - 1 do
		local bar = newBar(team, "Mate" .. i, UDim2.new(1, 0, 0, 26), GREEN, 17)
		bar.back.LayoutOrder = i
		bar.back.Visible = false
		table.insert(mates, bar)
	end

	-- Lobby i koniec rundy ---------------------------------------------------
	local lobby = newBlock("Lobby", 0.5, 0)
	lobby.BackgroundTransparency = 0.25
	rounded(lobby, 12)
	local lobbyTitle = newLabel(lobby, "Title", UDim2.new(1, -24, 0, 34), 25)
	lobbyTitle.Position = UDim2.fromOffset(12, 8)
	lobbyTitle.TextColor3 = YELLOW
	local lobbyText = newLabel(lobby, "Text", UDim2.new(1, -24, 1, -50), 18)
	lobbyText.Position = UDim2.fromOffset(12, 44)

	local result = newBlock("Result", 0.5, 0.5)
	result.BackgroundTransparency = 0.1
	rounded(result, 14)
	local resultTitle = newLabel(result, "Title", UDim2.new(1, -24, 0, 50), 40)
	resultTitle.Position = UDim2.fromOffset(12, 14)
	local resultText = newLabel(result, "Text", UDim2.new(1, -24, 0, 30), 19)
	resultText.Position = UDim2.fromOffset(12, 66)
	resultText.TextColor3 = MUTED
	local resultStats = newLabel(result, "Stats", UDim2.new(1, -24, 0, 96), 23)
	resultStats.Position = UDim2.fromOffset(12, 104)
	local resultBack = newLabel(result, "Back", UDim2.new(1, -24, 0, 28), 18)
	resultBack.Position = UDim2.fromOffset(12, 208)
	resultBack.TextColor3 = MUTED

	-- Układ ----------------------------------------------------------------
	local chipsPerRow = 1
	local function layout()
		local screen = gui.AbsoluteSize
		if screen.X < 1 or screen.Y < 1 then
			return
		end
		local scale = math.clamp(math.min(screen.X / 1000, screen.Y / 600), 0.72, 1.3)
		for _, item in scales do
			item.Scale = scale
		end
		-- Nie TouchEnabled: laptop z ekranem dotykowym nie ma joysticka na ekranie.
		local touch = UserInputService.PreferredInput == Enum.PreferredInput.Touch
		local width = screen.X / scale
		-- Wąski ekran (telefon pionowo): dół musi być nad joystickiem i skokiem.
		local narrow = width < 700
		local bottomGap = if touch and narrow then 120 else 8

		xpBlock.Size = UDim2.fromOffset(width - 16, 22)
		xpBlock.Position = UDim2.new(0.5, 0, 0, 4)
		top.Size = UDim2.fromOffset(math.min(440, width - 16), 220)
		top.Position = UDim2.new(0.5, 0, 0, 30 * scale)
		lobby.Size = UDim2.fromOffset(math.min(520, width - 16), if narrow then 176 else 144)
		lobby.Position = UDim2.new(0.5, 0, 0, 8)
		result.Size = UDim2.fromOffset(math.min(440, width - 16), 246)
		result.Position = UDim2.fromScale(0.5, 0.5)

		local bottomWidth = math.min(#chips * (CHIP + GAP), width - 16)
		bottom.Size = UDim2.fromOffset(math.min(bottomWidth, 500), 130)
		bottom.Position = UDim2.new(0.5, 0, 1, -bottomGap)
		chipsPerRow = math.max(1, (bottomWidth + GAP) // (CHIP + GAP))

		-- Na PC czat jest po lewej na środku (u góry zasłaniałby pasek XP),
		-- na telefonie lewy dolny róg zajmuje joystick.
		local chat = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
		if chat then
			chat.VerticalAlignment = if touch then Enum.VerticalAlignment.Top else Enum.VerticalAlignment.Center
		end
		team.Size = UDim2.fromOffset(180, #mates * (26 + GAP))
		if touch then
			team.AnchorPoint = Vector2.zero
			team.Position = UDim2.fromOffset(8, (if narrow then 252 else 32) * scale)
		else
			team.AnchorPoint = Vector2.new(0, 1)
			team.Position = UDim2.new(0, 8, 1, -8)
		end
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(layout)
	local playerGui = player:WaitForChild("PlayerGui")
	gui.Parent = playerGui
	layout()

	-- Zdarzenia ------------------------------------------------------------
	local bannerUntil = 0
	local goalUntil = 0
	local lastPhase: any = nil
	local bossCount, bossHealth = 0, 0
	local nextDecode = 0

	-- Hud nie słucha Offer: zdarzenia z kolejki dostaje tylko pierwszy podłączony
	-- odbiorca, a musi nim być UpgradeCards.
	local function isChoosing(): boolean
		local cards = playerGui:FindFirstChild("UpgradeCards")
		return cards ~= nil and cards:IsA("ScreenGui") and cards.Enabled
	end

	local fx = remotes:WaitForChild("Fx") :: RemoteEvent
	fx.OnClientEvent:Connect(function(data: { boss: boolean? })
		if data.boss then
			bannerUntil = os.clock() + BANNER_SECONDS
		end
	end)

	local enemies = remotes:WaitForChild("Enemies") :: UnreliableRemoteEvent
	enemies.OnClientEvent:Connect(function(data: buffer)
		-- Paskowi bossa wystarczy kilka odczytów na sekundę.
		local now = os.clock()
		if now < nextDecode then
			return
		end
		nextDecode = now + 0.2
		local _, entries = Snapshot.read(data)
		local count, health = 0, 0
		for _, entry in entries do
			if entry.kind == BOSS_KIND then
				count += 1
				health += entry.health
			end
		end
		bossCount = count
		bossHealth = if count > 0 then health / count else 0
	end)

	-- Odświeżanie ------------------------------------------------------------
	local function refreshPlaying()
		local level = number(player, "Level", 1)
		local xp, need = number(player, "Xp", 0), number(player, "XpNeed", Config.xpForLevel(level))
		xpBar.fill.Size = ratio(xp, need)
		xpBar.label.Text = `Poziom {level}`

		timer.Text = clock(Config.RoundSeconds - number(state, "Time", 0))
		kills.Text = `💀 {number(player, "Kills", 0)}`

		local hp, maxHp = number(player, "Hp", 0), number(player, "MaxHp", Config.Player.hp)
		hpBar.fill.Size = ratio(hp, maxHp)
		hpBar.fill.BackgroundColor3 = if hp <= maxHp * 0.3 then RED else GREEN
		hpBar.label.Text = `Zdrowie {math.max(0, math.ceil(hp))} / {math.ceil(maxHp)}`

		local owned = 0
		for _, chip in chips do
			local value = number(player, "Lv_" .. chip.id, 0)
			chip.frame.Visible = value > 0
			chip.level.Text = tostring(value)
			if value > 0 then
				owned += 1
			end
		end
		local rows = math.ceil(owned / chipsPerRow)
		chipRow.Visible = rows > 0
		chipRow.Size = UDim2.new(1, 0, 0, rows * (CHIP + GAP))

		bossBar.back.Visible = bossCount > 0
		bossBar.fill.Size = ratio(bossHealth, 1)
		bossBar.label.Text = if bossCount > 1 then `Bossowie: {bossCount}` else "Boss"
		banner.Visible = os.clock() < bannerUntil

		local respawnIn = number(player, "RespawnIn", 0)
		local text = ""
		if state:GetAttribute("Paused") == true then
			if not isChoosing() and #Players:GetPlayers() > 1 then
				text = "Pauza. Czekamy, aż drużyna wybierze ulepszenia."
			end
		elseif respawnIn > 0 and player:GetAttribute("Alive") ~= true then
			text = `Wracasz do gry za {math.ceil(respawnIn)} s. Drużyna musi przetrwać!`
		elseif os.clock() < goalUntil then
			-- Kto dołączył w trakcie rundy, nie widział opisu z lobby.
			text = "Przetrwaj, aż zegar dojdzie do 00:00! Uciekaj i zbieraj kryształy."
		end
		notice.Visible = text ~= ""
		notice.Text = text
	end

	local function refreshTeam()
		local used = 0
		for _, other in Players:GetPlayers() do
			local bar = mates[used + 1]
			if other ~= player and bar then
				used += 1
				local hp, respawnIn = number(other, "Hp", 0), number(other, "RespawnIn", 0)
				local down = other:GetAttribute("Alive") ~= true
				bar.back.Visible = true
				bar.fill.Size = if down then UDim2.fromScale(0, 1) else ratio(hp, number(other, "MaxHp", Config.Player.hp))
				bar.label.Text = if down and respawnIn > 0
					then `💀 {math.ceil(respawnIn)} s  {other.DisplayName}`
					else other.DisplayName
			end
		end
		for i = used + 1, #mates do
			mates[i].back.Visible = false
		end
		team.Visible = used > 0
	end

	local function refresh()
		local phase = state:GetAttribute("Phase")
		local playing = phase == "Playing"
		local finished = phase == "Won" or phase == "Lost"
		local countdown = math.max(0, math.ceil(number(state, "Countdown", 0)))

		if phase ~= lastPhase then
			lastPhase = phase
			-- Lista graczy zasłaniałaby koniec paska XP; drużynę pokazuje wtedy Hud.
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, not playing)
			goalUntil = if playing then os.clock() + GOAL_SECONDS else 0
		end

		xpBlock.Visible = playing
		top.Visible = playing
		bottom.Visible = playing
		lobby.Visible = phase == "Lobby"
		result.Visible = finished

		if playing then
			refreshPlaying()
			refreshTeam()
			return
		end
		team.Visible = false
		bannerUntil = 0
		bossCount = 0

		if finished then
			local won = phase == "Won"
			resultTitle.Text = if won then "Wygrana!" else "Przegrana"
			resultTitle.TextColor3 = if won then YELLOW else RED
			resultText.Text = if won then "Miasto przetrwało atak zombie." else "Tym razem zombie były silniejsze."
			resultStats.Text = `Czas: {clock(number(state, "Time", 0))}\nPoziom: {number(player, "Level", 1)}\nPokonane zombie: {number(
				player,
				"Kills",
				0
			)}`
			resultBack.Text = `Powrót do lobby za {countdown} s`
		elseif phase == "Lobby" then
			lobbyTitle.Text = if countdown > 0 then `Start za {countdown} s` else "Zaraz zaczynamy"
			lobbyText.Text =
				`Przetrwaj {Config.RoundSeconds // 60} minut: broń strzela sama, a ty uciekaj, zbieraj kryształy i wybieraj ulepszenia.\n{controlsText()}`
		end
	end

	task.spawn(function()
		while true do
			refresh()
			task.wait(REFRESH_SECONDS)
		end
	end)
end

return Hud
