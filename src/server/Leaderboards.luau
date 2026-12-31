--!strict
-- Tablice rekordów w lobby: najdalsza fala i zabite zombie.
-- Bez DataStore pokazują graczy z tego serwera.
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserService = game:GetService("UserService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local Profiles = require(script.Parent:WaitForChild("Profiles"))

type Entry = { userId: number, value: number }
type Row = { frame: Frame, tint: UIGradient, badge: TextLabel, badgeColor: Frame, face: ImageLabel, name: TextLabel, value: TextLabel }
type View = { gui: SurfaceGui, empty: TextLabel, rows: { Row } }
type Board = {
	id: string,
	title: string,
	top: Color3,
	bottom: Color3,
	storeName: string,
	store: OrderedDataStore?,
	value: (Profiles.Profile) -> number,
	text: (number) -> string,
	saved: { Entry },
	sent: { [number]: number },
}

local Leaderboards = {}

local TOP = 10
local TICK_SECONDS = 15
local FETCH_SECONDS = 180
local SUBMIT_SECONDS = 150
-- Fala mieści się pod numerem areny: Frost, fala 12 = 2012.
local ARENA_STEP = 1000

local WIDTH = 620 -- piksele; wysokość wynika z proporcji części
local HEADER = 104
local ROW = 62
local GAP = 8
local PAD = 16
local FONT = Enum.Font.FredokaOne
local INK = Color3.fromRGB(24, 28, 48)
local MEDALS = { Color3.fromRGB(255, 200, 50), Color3.fromRGB(200, 212, 228), Color3.fromRGB(226, 140, 74) }
local PLAIN = Color3.fromRGB(74, 92, 150)

local names: { [number]: string } = {}
local views: { [Instance]: View } = {}
local pending = 0
local started = false

function Leaderboards.encodeWave(best: { [string]: number }): number
	local value = 0
	for id, arena in Config.Arenas do
		local wave = best[id] or 0
		if wave > 0 then
			value = math.max(value, arena.order * ARENA_STEP + math.min(wave, ARENA_STEP - 1))
		end
	end
	return value
end

function Leaderboards.waveText(value: number): string
	local order, wave = value // ARENA_STEP, value % ARENA_STEP
	for id, arena in Config.Arenas do
		if arena.order == order then
			return `{id} {wave}`
		end
	end
	return tostring(wave)
end

local function shortNumber(value: number): string
	for _, unit in { { 1e12, "T" }, { 1e9, "B" }, { 1e6, "M" }, { 1e4, "K" } } do
		local limit, name = unit[1] :: number, unit[2] :: string
		if value >= limit then
			local size = if name == "K" then 1e3 else limit
			return string.format("%.1f", math.floor(value / size * 10) / 10) .. name
		end
	end
	return tostring(math.floor(value))
end

local boards: { Board } = {
	{
		id = "Waves",
		title = "BEST WAVE",
		top = Color3.fromRGB(80, 200, 255),
		bottom = Color3.fromRGB(30, 110, 235),
		storeName = "TopWaves_v2",
		value = function(profile)
			return Leaderboards.encodeWave(profile.best)
		end,
		text = Leaderboards.waveText,
		saved = {},
		sent = {},
	},
	{
		id = "Kills",
		title = "TOP KILLS",
		top = Color3.fromRGB(255, 120, 100),
		bottom = Color3.fromRGB(215, 35, 70),
		storeName = "TopKills_v2",
		value = function(profile)
			return profile.kills
		end,
		text = shortNumber,
		saved = {},
		sent = {},
	},
}

-- Rysowanie -----------------------------------------------------------------

local function outline(parent: Instance, thickness: number, color: Color3?, border: boolean?)
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = thickness
	stroke.Color = color or INK
	stroke.ApplyStrokeMode = if border then Enum.ApplyStrokeMode.Border else Enum.ApplyStrokeMode.Contextual
	stroke.Parent = parent
end

local function round(parent: Instance, radius: number)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, radius)
	corner.Parent = parent
end

local function gradient(parent: Instance, top: Color3, bottom: Color3): UIGradient
	local result = Instance.new("UIGradient")
	result.Rotation = 90
	result.Color = ColorSequence.new(top, bottom)
	result.Parent = parent
	return result
end

local function box(parent: Instance, name: string, position: UDim2, size: UDim2): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.Position = position
	frame.Size = size
	frame.BorderSizePixel = 0
	frame.BackgroundColor3 = Color3.new(1, 1, 1)
	frame.Parent = parent
	return frame
end

local function label(parent: Instance, name: string, position: UDim2, size: UDim2, textSize: number): TextLabel
	local text = Instance.new("TextLabel")
	text.Name = name
	text.Position = position
	text.Size = size
	text.BackgroundTransparency = 1
	text.Font = FONT
	text.TextColor3 = Color3.new(1, 1, 1)
	text.TextSize = textSize
	text.Text = ""
	outline(text, math.max(textSize / 14, 2))
	text.Parent = parent
	return text
end

local function newRow(parent: Instance, index: number): Row
	local y = HEADER + PAD + (index - 1) * (ROW + GAP)
	local frame = box(parent, "Row" .. index, UDim2.fromOffset(PAD, y), UDim2.new(1, -PAD * 2, 0, ROW))
	round(frame, 16)
	outline(frame, 3, INK, true)
	local tint = gradient(frame, PLAIN, PLAIN)

	local badgeColor = box(frame, "Badge", UDim2.fromOffset(8, 8), UDim2.fromOffset(ROW - 16, ROW - 16))
	badgeColor.BackgroundColor3 = MEDALS[index] or INK
	round(badgeColor, ROW)
	outline(badgeColor, 3, INK, true)
	local badge = label(badgeColor, "Place", UDim2.new(), UDim2.fromScale(1, 1), 28)
	badge.Text = tostring(index)

	local face = Instance.new("ImageLabel")
	face.Name = "Face"
	face.Position = UDim2.fromOffset(ROW + 2, 7)
	face.Size = UDim2.fromOffset(ROW - 14, ROW - 14)
	face.BackgroundColor3 = Color3.fromRGB(230, 238, 255)
	face.BorderSizePixel = 0
	round(face, 12)
	outline(face, 2, INK, true)
	face.Parent = frame

	local name = label(frame, "Player", UDim2.fromOffset(ROW * 2, 0), UDim2.new(1, -ROW * 2 - 190, 1, 0), 30)
	name.TextXAlignment = Enum.TextXAlignment.Left
	name.TextTruncate = Enum.TextTruncate.AtEnd
	local value = label(frame, "Value", UDim2.new(1, -186, 0, 0), UDim2.new(0, 170, 1, 0), 32)
	value.TextXAlignment = Enum.TextXAlignment.Right
	value.TextColor3 = Color3.fromRGB(255, 232, 110)
	return { frame = frame, tint = tint, badge = badge, badgeColor = badgeColor, face = face, name = name, value = value }
end

local function newView(part: BasePart, board: Board): View
	local density = WIDTH / part.Size.X
	local height = part.Size.Y * density
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Leaderboard"
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = density
	gui.LightInfluence = 0
	gui.MaxDistance = 220
	gui.ClipsDescendants = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	local back = box(gui, "Back", UDim2.new(), UDim2.fromScale(1, 1))
	gradient(back, Color3.fromRGB(58, 72, 128), Color3.fromRGB(30, 36, 74))
	local header = box(back, "Header", UDim2.new(), UDim2.new(1, 0, 0, HEADER))
	gradient(header, board.top, board.bottom)
	local edge = box(back, "Edge", UDim2.fromOffset(0, HEADER), UDim2.new(1, 0, 0, 5))
	edge.BackgroundColor3 = INK
	local title = label(header, "Title", UDim2.new(), UDim2.fromScale(1, 1), 66)
	title.Text = board.title

	local empty = label(back, "Empty", UDim2.fromOffset(PAD * 2, HEADER), UDim2.new(1, -PAD * 4, 1, -HEADER), 40)
	empty.TextWrapped = true
	empty.Text = "No heroes yet!\nBe the first on this board."

	local rows = {}
	local count = math.clamp(math.floor((height - HEADER - PAD * 2 + GAP) / (ROW + GAP)), 1, TOP)
	for index = 1, count do
		local row = newRow(back, index)
		row.frame.Visible = false
		table.insert(rows, row)
	end
	gui.Parent = part
	return { gui = gui, empty = empty, rows = rows }
end

local function draw(view: View, board: Board, entries: { Entry })
	view.empty.Visible = #entries == 0
	for index, row in view.rows do
		local entry = entries[index]
		row.frame.Visible = entry ~= nil
		if entry then
			local color = MEDALS[index] or PLAIN
			row.tint.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), 0.12), color:Lerp(INK, 0.3))
			row.name.Text = names[entry.userId] or "Player"
			row.value.Text = board.text(entry.value)
			row.face.Image = if entry.userId > 0 then `rbxthumb://type=AvatarHeadShot&id={entry.userId}&w=150&h=150` else ""
		end
	end
end

-- Dane ----------------------------------------------------------------------

local function hasBudget(kind: Enum.DataStoreRequestType): boolean
	local ok, budget = pcall(function(): number
		return DataStoreService:GetRequestBudgetForRequestType(kind)
	end)
	return not ok or budget > 2
end

local function submit(board: Board, userId: number, value: number)
	local store = board.store
	if not store or userId <= 0 or value <= 0 or board.sent[userId] == value or not hasBudget(Enum.DataStoreRequestType.SetIncrementSortedAsync) then
		return
	end
	pending += 1
	local ok, problem = pcall(function()
		-- Rekord tylko rośnie, nawet gdy spóźni się zapis z innego serwera.
		store:UpdateAsync(tostring(userId), function(old: number?): (number, { number }?, {}?)
			return math.max(old or 0, math.floor(value)), { userId }, nil
		end)
	end)
	pending -= 1
	if ok then
		board.sent[userId] = value
	else
		warn(`Leaderboards: {board.id} of {userId} not saved: {problem}`)
	end
end

local function fetch(board: Board)
	local store = board.store
	if not store or not hasBudget(Enum.DataStoreRequestType.GetSortedAsync) then
		return
	end
	local ok, result = pcall(function(): { any }
		return store:GetSortedAsync(false, TOP):GetCurrentPage()
	end)
	if not ok then
		warn(`Leaderboards: {board.id} not loaded: {result}`)
		return
	end
	local list = {}
	for _, item in result do
		local userId = tonumber(item.key)
		if userId and type(item.value) == "number" and item.value > 0 then
			table.insert(list, { userId = userId, value = item.value })
		end
	end
	board.saved = list
end

-- Zapisana lista z najświeższymi wynikami graczy, którzy są tu teraz.
local function ranking(board: Board): { Entry }
	local best: { [number]: number } = {}
	for _, entry in board.saved do
		best[entry.userId] = entry.value
	end
	for _, player in Players:GetPlayers() do
		local profile = Profiles.get(player)
		if profile then
			best[player.UserId] = math.max(best[player.UserId] or 0, board.value(profile))
		end
	end
	local list: { Entry } = {}
	for userId, value in best do
		if value > 0 then
			table.insert(list, { userId = userId, value = value })
		end
	end
	table.sort(list, function(a: Entry, b: Entry): boolean
		return if a.value == b.value then a.userId < b.userId else a.value > b.value
	end)
	for index = #list, TOP + 1, -1 do
		list[index] = nil
	end
	return list
end

local function findNames(entries: { Entry })
	for _, player in Players:GetPlayers() do
		names[player.UserId] = player.DisplayName
	end
	local missing: { number } = {}
	for _, entry in entries do
		if not names[entry.userId] and entry.userId > 0 then
			table.insert(missing, entry.userId)
		end
	end
	if #missing > 0 then
		local ok, infos = pcall(function(): { any }
			return UserService:GetUserInfosByUserIdsAsync(missing)
		end)
		if ok then
			for _, info in infos do
				names[info.Id] = info.DisplayName
			end
		end
	end
end

local function refresh()
	local lobby = Workspace:FindFirstChild("Lobby")
	for part, view in views do
		if not part:IsDescendantOf(Workspace) then
			view.gui:Destroy()
			views[part] = nil
		end
	end
	if not lobby then
		return
	end
	local parts = lobby:GetDescendants()
	for _, board in boards do
		local entries = ranking(board)
		findNames(entries)
		for _, part in parts do
			if part:IsA("BasePart") and part:GetAttribute("Board") == board.id then
				local view = views[part]
				if not view then
					view = newView(part, board)
					views[part] = view
				end
				draw(view, board, entries)
			end
		end
	end
end

function Leaderboards.start()
	if started then
		return
	end
	started = true
	for _, board in boards do
		local ok, result = pcall(function(): OrderedDataStore
			return DataStoreService:GetOrderedDataStore(board.storeName)
		end)
		if ok then
			board.store = result
		end
	end

	-- Ostatnie znane wyniki: przy wyjściu profil może być już zwolniony.
	local latest: { [Player]: { [string]: number } } = {}
	local function remember(player: Player)
		local profile = Profiles.get(player)
		if profile and profile.saved then
			local values = {}
			for _, board in boards do
				values[board.id] = board.value(profile)
			end
			latest[player] = values
		end
	end
	local function submitAll(player: Player)
		local values = latest[player]
		if values then
			for _, board in boards do
				submit(board, player.UserId, values[board.id])
			end
		end
	end

	Players.PlayerRemoving:Connect(function(player)
		remember(player)
		submitAll(player)
		latest[player] = nil
		for _, board in boards do
			board.sent[player.UserId] = nil
		end
	end)
	game:BindToClose(function()
		task.wait()
		local deadline = os.clock() + 10
		while pending > 0 and os.clock() < deadline do
			task.wait(0.1)
		end
	end)

	task.spawn(function()
		local nextFetch, nextSubmit = 0, os.clock() + SUBMIT_SECONDS
		while true do
			for _, player in Players:GetPlayers() do
				remember(player)
			end
			if os.clock() >= nextSubmit then
				nextSubmit = os.clock() + SUBMIT_SECONDS
				for player in table.clone(latest) do
					submitAll(player)
				end
			end
			if os.clock() >= nextFetch then
				nextFetch = os.clock() + FETCH_SECONDS
				for _, board in boards do
					fetch(board)
				end
			end
			local ok, problem = pcall(refresh)
			if not ok then
				warn(`Leaderboards: {problem}`)
			end
			task.wait(TICK_SECONDS)
		end
	end)
end

return Leaderboards
