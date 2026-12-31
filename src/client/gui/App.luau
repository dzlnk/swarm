--!strict
-- Wejście do GUI: tworzy wszystkie ekrany i pilnuje, żeby otwarte było najwyżej jedno okno.
-- Części nie znają się nawzajem; dostają `ctx` (typ Context).
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require("./Kit")

export type Context = {
	player: Player,
	data: any, -- src/client/Data.luau
	audio: any, -- src/client/Audio.luau
	remotes: Instance,
	open: (panel: string) -> (),
	close: () -> (),
	isOpen: () -> string?,
	-- Zgłoś okno spoza App (karty, wyniki, potwierdzenie): blokuje kamerę, dopóki jest otwarte.
	hold: (name: string, on: boolean) -> (),
	onPhase: ((phase: string) -> ()) -> (), -- od razu i po każdej zmianie Phase
	notice: (kind: string, text: string) -> (), -- krótki komunikat na górze ekranu
}
-- Okno: build(window, ctx, panel) wypełnia window.body i zwraca obsługę.
export type Panel = {
	title: string, icon: string, color: Color3, width: number?, height: number?,
	build: (window: Kit.Window, ctx: Context, panel: string) -> { layout: ((Kit.Space) -> ())?, close: (() -> ())? }?,
}

local App = {}

local PANELS: { [string]: string } = {
	RobuxShop = "RobuxShop", Swords = "Gear", Armors = "Gear", Inventory = "Gear",
	Upgrades = "Upgrades", Arenas = "Arenas", Settings = "Settings",
}
local PARTS = { "Notices", "LobbyHud", "RunHud", "Cards", "Rewards" }

local openPanel: (string) -> () = function() end
local closePanel: () -> () = function() end

function App.start()
	local player = Players.LocalPlayer
	local client = script.Parent.Parent
	local data = (require :: any)(client:WaitForChild("Data"))
	local audio = (require :: any)(client:WaitForChild("Audio"))
	Kit.setSound(function(name)
		audio.play(name)
	end)
	for _, kind in { Enum.CoreGuiType.Health, Enum.CoreGuiType.Backpack } do
		StarterGui:SetCoreGuiEnabled(kind, false)
	end

	local held: { [string]: boolean } = {}
	local function hold(name: string, on: boolean)
		held[name] = if on then true else nil
		player:SetAttribute("UiOpen", next(held) ~= nil)
	end

	local screen = Kit.screen("Windows", 20)
	local dim = Kit.new("TextButton", {
		Name = "Dim", BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.5, Visible = false, Selectable = false, Active = true,
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, 600, 1, 600), Parent = screen.root,
	})
	local current: string? = nil
	local window: Kit.Window? = nil
	local handle: any = nil

	local ctx: Context
	local function phase(): string
		local value = player:GetAttribute("Phase")
		return if type(value) == "string" then value else "Lobby"
	end

	closePanel = function()
		if not current then
			return
		end
		local old = window :: Kit.Window
		if handle and handle.close then
			handle.close()
		end
		current, window, handle = nil, nil, nil
		dim.Visible = false
		-- Zaznaczenie może już należeć do kart albo wyników.
		local selected = GuiService.SelectedObject
		if selected and selected:IsDescendantOf(old.root) then
			GuiService.SelectedObject = nil
		end
		old.root:Destroy()
		hold("window", false)
		Kit.sound("ui_close")
	end
	openPanel = function(name: string)
		local moduleName = PANELS[name]
		if not moduleName then
			warn(`GUI: nie ma okna "{name}"`)
			return
		elseif current == name or phase() ~= "Lobby" then
			return
		end
		closePanel()
		local module: any = (require :: any)(script.Parent:WaitForChild("panels"):WaitForChild(moduleName))
		local spec: Panel = if module.panel then module.panel(name) else module
		current = name
		dim.Visible = true
		local made = Kit.window(screen.root, { name = name, title = spec.title, icon = spec.icon, color = spec.color, width = spec.width, height = spec.height, onClose = closePanel })
		window = made
		made.root.ZIndex = 2
		made.root.SelectionGroup = true
		for _, side in { "Up", "Down", "Left", "Right" } do
			(made.root :: any)["SelectionBehavior" .. side] = Enum.SelectionBehavior.Stop
		end
		made.resize(screen.space)
		handle = spec.build(made, ctx, name)
		if handle and handle.layout then
			handle.layout(screen.space)
		end
		hold("window", true)
		Kit.sound("ui_open")
		Kit.pop(made.root, 0.85, 0.28)
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			GuiService:Select(made.body)
		end
	end
	screen.onLayout(function(space)
		if window then
			window.resize(space)
			if handle and handle.layout then
				handle.layout(space)
			end
		end
	end)
	dim.Activated:Connect(function()
		closePanel()
	end)
	UserInputService.InputBegan:Connect(function(input)
		if current and input.KeyCode == Enum.KeyCode.ButtonB then
			closePanel()
		end
	end)

	ctx = {
		player = player, data = data, audio = audio, remotes = ReplicatedStorage:WaitForChild("Remotes"),
		open = openPanel, close = closePanel, hold = hold,
		isOpen = function()
			return current
		end,
		onPhase = function(listener)
			player:GetAttributeChangedSignal("Phase"):Connect(function()
				listener(phase())
			end)
			listener(phase())
		end,
		notice = function() end, -- ustawia Notices
	}
	for _, name in PARTS do
		task.spawn(function()
			(require :: any)(script.Parent:WaitForChild(name)).start(ctx)
		end)
	end
	ctx.onPhase(function(now)
		if now ~= "Lobby" then
			closePanel()
		end
	end)
end

function App.open(panel: string)
	openPanel(panel)
end

function App.close()
	closePanel()
end

return App
