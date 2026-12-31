--!strict
-- Okno wyboru ulepszenia po zdobyciu poziomu.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Upgrades = require(Shared:WaitForChild("Upgrades"))

local MAX_CARDS = 3
local ANSWER_SECONDS = 2
-- Chroni przed przypadkowym wyborem, gdy okno wyskoczy w trakcie klikania.
local GUARD_SECONDS = 0.25

local GAP = 10
local HEADER = 46
local FOOTER = 16
local MIN_WIDTH = 340
-- Rozmiary karty: obok siebie (ekran poziomy) i jedna pod drugą (pionowy).
local COLUMN = Vector2.new(208, 206)
local ROW = Vector2.new(340, 98)

local GOLD = Color3.fromRGB(255, 205, 80)
local EDGE = Color3.fromRGB(95, 105, 135)
local CARD = Color3.fromRGB(38, 43, 60)
local WHITE = Color3.new(1, 1, 1)

local KEYS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.One] = 1,
	[Enum.KeyCode.Two] = 2,
	[Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.KeypadOne] = 1,
	[Enum.KeyCode.KeypadTwo] = 2,
	[Enum.KeyCode.KeypadThree] = 3,
}

type Card = {
	button: TextButton,
	stroke: UIStroke,
	shade: Frame,
	key: TextLabel,
	icon: TextLabel,
	name: TextLabel,
	text: TextLabel,
	level: TextLabel,
}

local UpgradeCards = {}

local function corner(parent: Instance, radius: number)
	local ui = Instance.new("UICorner")
	ui.CornerRadius = UDim.new(0, radius)
	ui.Parent = parent
end

local function label(parent: Instance, font: Enum.Font, size: number, color: Color3): TextLabel
	local ui = Instance.new("TextLabel")
	ui.BackgroundTransparency = 1
	ui.Font = font
	ui.TextSize = size
	ui.TextColor3 = color
	ui.TextWrapped = true
	ui.Text = ""
	ui.Parent = parent
	return ui
end

local function place(ui: GuiObject, x: number, y: number, width: number, height: number)
	ui.Position = UDim2.fromOffset(x, y)
	ui.Size = UDim2.fromOffset(width, height)
end

local function createCard(parent: Instance, index: number): Card
	local button = Instance.new("TextButton")
	button.Name = "Card" .. index
	button.Text = ""
	button.BackgroundColor3 = CARD
	button.BorderSizePixel = 0
	button.SelectionOrder = index
	corner(button, 12)

	local stroke = Instance.new("UIStroke")
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Thickness = 2
	stroke.Color = EDGE
	stroke.Parent = button

	local icon = label(button, Enum.Font.BuilderSansBold, 38, WHITE)
	local name = label(button, Enum.Font.BuilderSansBold, 19, WHITE)
	local text = label(button, Enum.Font.BuilderSans, 16, Color3.fromRGB(215, 220, 235))
	local level = label(button, Enum.Font.BuilderSansBold, 16, GOLD)

	local key = label(button, Enum.Font.BuilderSansBold, 16, WHITE)
	key.BackgroundTransparency = 0
	key.BackgroundColor3 = Color3.fromRGB(70, 78, 105)
	key.Text = tostring(index)
	place(key, 6, 6, 22, 22)
	corner(key, 6)

	local shade = Instance.new("Frame")
	shade.BackgroundColor3 = Color3.new()
	shade.BackgroundTransparency = 0.45
	shade.BorderSizePixel = 0
	shade.Size = UDim2.fromScale(1, 1)
	shade.ZIndex = 5
	shade.Visible = false
	corner(shade, 12)
	shade.Parent = button

	button.Parent = parent
	return {
		button = button,
		stroke = stroke,
		shade = shade,
		key = key,
		icon = icon,
		name = name,
		text = text,
		level = level,
	}
end

function UpgradeCards.start()
	local player = Players.LocalPlayer
	local state = ReplicatedStorage:WaitForChild("State")
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local offerRemote = remotes:WaitForChild("Offer") :: RemoteEvent
	local chooseRemote = remotes:WaitForChild("Choose") :: RemoteEvent

	local gui = Instance.new("ScreenGui")
	gui.Name = "UpgradeCards"
	gui.DisplayOrder = 10
	gui.ResetOnSpawn = false
	gui.ClipToDeviceSafeArea = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Enabled = false

	-- Większe niż ekran, żeby zakryć też pasek u góry i okolice wcięcia.
	local dim = Instance.new("Frame")
	dim.Name = "Dim"
	dim.Active = true
	dim.BackgroundColor3 = Color3.new()
	dim.BorderSizePixel = 0
	dim.AnchorPoint = Vector2.new(0.5, 0.5)
	dim.Position = UDim2.fromScale(0.5, 0.5)
	dim.Size = UDim2.new(1, 400, 1, 400)
	dim.Parent = gui

	local holder = Instance.new("Frame")
	holder.Name = "Holder"
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = UDim2.fromScale(0.5, 0.5)
	holder.Parent = gui
	local fitScale = Instance.new("UIScale")
	fitScale.Parent = holder

	local panel = Instance.new("Frame")
	panel.Name = "Panel"
	panel.BackgroundTransparency = 1
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.fromScale(0.5, 0.5)
	panel.Size = UDim2.fromScale(1, 1)
	panel.SelectionGroup = true
	panel.SelectionBehaviorUp = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorDown = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorLeft = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorRight = Enum.SelectionBehavior.Stop
	panel.Parent = holder
	local popScale = Instance.new("UIScale")
	popScale.Parent = panel

	local title = label(panel, Enum.Font.BuilderSansBold, 26, GOLD)
	title.Text = "Nowy poziom! Wybierz ulepszenie"
	title.TextScaled = true
	title.Size = UDim2.new(1, 0, 0, HEADER - 12)
	local titleLimit = Instance.new("UITextSizeConstraint")
	titleLimit.MaxTextSize = 28
	titleLimit.Parent = title

	local track = Instance.new("Frame")
	track.Name = "Timer"
	track.BackgroundColor3 = Color3.fromRGB(55, 60, 80)
	track.BorderSizePixel = 0
	track.AnchorPoint = Vector2.new(0, 1)
	track.Position = UDim2.fromScale(0, 1)
	track.Size = UDim2.new(1, 0, 0, 8)
	corner(track, 4)
	track.Parent = panel
	local bar = Instance.new("Frame")
	bar.BackgroundColor3 = GOLD
	bar.BorderSizePixel = 0
	bar.Size = UDim2.fromScale(1, 1)
	corner(bar, 4)
	bar.Parent = track

	local cards: { Card } = {}
	for index = 1, MAX_CARDS do
		table.insert(cards, createCard(panel, index))
	end

	local serial: number? = nil
	local offered: { string } = {}
	local locked = false
	local attempt = 0
	local readyAt = 0
	local barTween: Tween? = nil
	local pausedAt: number? = nil

	local function layout()
		local count = #offered
		local screen = gui.AbsoluteSize
		if count == 0 or screen.X <= 0 or screen.Y <= 0 then
			return
		end
		local wide = Vector2.new(
			math.max(MIN_WIDTH, count * COLUMN.X + (count - 1) * GAP),
			HEADER + COLUMN.Y + FOOTER
		)
		local tall = Vector2.new(MIN_WIDTH, HEADER + count * ROW.Y + (count - 1) * GAP + FOOTER)
		local function fit(size: Vector2): number
			return math.min((screen.X - 16) / size.X, (screen.Y - 12) / size.Y)
		end
		-- Wygrywa układ, który daje większe, czytelniejsze karty.
		local columns = fit(wide) >= fit(tall)
		local size = if columns then wide else tall
		holder.Size = UDim2.fromOffset(size.X, size.Y)
		fitScale.Scale = math.clamp(fit(size), 0.3, 1.5)

		local left = (size.X - (count * COLUMN.X + (count - 1) * GAP)) / 2
		for index, card in cards do
			local align = if columns then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left
			card.name.TextXAlignment = align
			card.text.TextXAlignment = align
			card.level.TextXAlignment = align
			if columns then
				place(card.button, left + (index - 1) * (COLUMN.X + GAP), HEADER, COLUMN.X, COLUMN.Y)
				place(card.icon, 30, 10, COLUMN.X - 60, 46)
				place(card.name, 8, 58, COLUMN.X - 16, 40)
				place(card.text, 10, 100, COLUMN.X - 20, 66)
				place(card.level, 8, 172, COLUMN.X - 16, 26)
			else
				place(card.button, 0, HEADER + (index - 1) * (ROW.Y + GAP), ROW.X, ROW.Y)
				place(card.icon, 22, 22, 54, 54)
				place(card.name, 86, 8, ROW.X - 94, 22)
				place(card.text, 86, 30, ROW.X - 94, 41)
				place(card.level, 86, 71, ROW.X - 94, 20)
			end
		end
	end

	local function refreshTexts()
		for index, card in cards do
			local id = offered[index]
			card.button.Visible = id ~= nil
			if id then
				local upgrade = Upgrades.ById[id]
				card.icon.Text = if upgrade then upgrade.icon else "❔"
				card.name.Text = if upgrade then upgrade.name else id
				card.text.Text = if upgrade then upgrade.text else ""
				if upgrade and id ~= "heal" then
					local value = player:GetAttribute("Lv_" .. id)
					local level = if type(value) == "number" then value else 0
					local nextLevel = math.min(level + 1, upgrade.max)
					card.level.Text = `Poziom {level} → {nextLevel} z {upgrade.max}`
				else
					card.level.Text = ""
				end
			end
		end
	end

	local function setLocked(value: boolean, chosen: number?)
		locked = value
		for index, card in cards do
			card.button.AutoButtonColor = not value
			card.shade.Visible = value and index ~= chosen
			card.stroke.Color = if value and index == chosen then GOLD else EDGE
			card.stroke.Thickness = if value and index == chosen then 4 else 2
		end
	end

	local function clearSelection()
		local selected = GuiService.SelectedObject
		if selected and selected:IsDescendantOf(gui) then
			GuiService.SelectedObject = nil
		end
	end

	local function updateInput()
		local preferred = UserInputService.PreferredInput
		for _, card in cards do
			card.key.Visible = preferred == Enum.PreferredInput.KeyboardAndMouse
		end
		if not gui.Enabled then
			return
		end
		if preferred == Enum.PreferredInput.Gamepad then
			local selected = GuiService.SelectedObject
			if not (selected and selected:IsDescendantOf(gui) and selected.Visible) then
				GuiService.SelectedObject = cards[1].button
			end
		else
			clearSelection()
		end
	end

	local function stopBar()
		if barTween then
			barTween:Cancel()
			barTween:Destroy()
			barTween = nil
		end
	end

	local function close()
		serial = nil
		offered = {}
		attempt += 1
		stopBar()
		clearSelection()
		gui.Enabled = false
		setLocked(false)
	end

	local function choose(index: number)
		local current = serial
		if not current or locked or not offered[index] or os.clock() < readyAt then
			return
		end
		setLocked(true, index)
		attempt += 1
		local sent = attempt
		chooseRemote:FireServer(current, index)
		task.delay(ANSWER_SECONDS, function()
			if attempt == sent then
				setLocked(false)
			end
		end)
	end

	local function open(newSerial: number, ids: { string })
		serial = newSerial
		offered = ids
		attempt += 1
		readyAt = os.clock() + GUARD_SECONDS
		setLocked(false)
		refreshTexts()

		stopBar()
		track.Visible = #Players:GetPlayers() > 1
		if track.Visible then
			-- Serwer liczy czas od początku pauzy, a nie od każdego kolejnego okna.
			local left = Config.CoopChoiceSeconds - (if pausedAt then os.clock() - pausedAt else 0)
			if left <= 0 then
				left = Config.CoopChoiceSeconds
			end
			bar.Size = UDim2.fromScale(left / Config.CoopChoiceSeconds, 1)
			local tween = TweenService:Create(
				bar,
				TweenInfo.new(left, Enum.EasingStyle.Linear),
				{ Size = UDim2.fromScale(0, 1) }
			)
			barTween = tween
			tween:Play()
		end

		if not gui.Enabled then
			dim.BackgroundTransparency = 1
			TweenService:Create(dim, TweenInfo.new(0.15), { BackgroundTransparency = 0.45 }):Play()
		end
		gui.Enabled = true
		layout()
		popScale.Scale = 0.8
		TweenService
			:Create(
				popScale,
				TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
				{ Scale = 1 }
			)
			:Play()

		clearSelection()
		updateInput()
	end

	for index, card in cards do
		card.button.Activated:Connect(function()
			choose(index)
		end)
	end
	UserInputService.InputBegan:Connect(function(input, processed)
		local index = KEYS[input.KeyCode]
		if index and not processed then
			choose(index)
		end
		-- Menu Robloxa i przycisk View zdejmują zaznaczenie; dowolny przycisk pada je przywraca.
		if gui.Enabled and input.UserInputType == Enum.UserInputType.Gamepad1 then
			updateInput()
		end
	end)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(updateInput)
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
	-- Poziomy mogą dotrzeć chwilę po samej ofercie.
	player.AttributeChanged:Connect(function(attribute)
		if serial and string.sub(attribute, 1, 3) == "Lv_" then
			refreshTexts()
		end
	end)
	state:GetAttributeChangedSignal("Paused"):Connect(function()
		pausedAt = if state:GetAttribute("Paused") == true then os.clock() else nil
	end)
	state:GetAttributeChangedSignal("Phase"):Connect(function()
		if state:GetAttribute("Phase") ~= "Playing" then
			close()
		end
	end)

	updateInput()
	gui.Parent = player:WaitForChild("PlayerGui")

	offerRemote.OnClientEvent:Connect(function(newSerial: number, ids: { string })
		if #ids == 0 or state:GetAttribute("Phase") ~= "Playing" then
			close()
		else
			open(newSerial, ids)
		end
	end)
end

return UpgradeCards
