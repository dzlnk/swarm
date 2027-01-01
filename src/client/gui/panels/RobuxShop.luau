--!strict
-- Sklep za Robuxy: paczki, wzmocnienia, gotówka i tabela szans na łup z bossów.
-- Ceny i zawartość pochodzą z Products; ten plik wybiera tylko wygląd.
local GuiService = game:GetService("GuiService")
local MarketplaceService = game:GetService("MarketplaceService")
local PolicyService = game:GetService("PolicyService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local App = require("../App")
local Kit = require("../Kit")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))
local Products = require(Shared:WaitForChild("Products"))

local C = Kit.Color
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

type Product = Products.Product
type Look = { color: Color3, ribbon: Color3?, tier: string?, tierTop: Color3?, tierBottom: Color3?, rainbow: boolean? }
type Contents = { money: number, items: { Items.Item }, boosts: { { id: string, seconds: number } } }
type PriceButton = { button: Kit.Button, show: (kind: string, robux: number) -> (), busy: (on: boolean) -> (), rainbow: ((number) -> ())? }
type Card = {
	product: Product,
	section: string,
	root: any,
	hero: Frame,
	price: PriceButton,
	shape: (width: number, height: number, compact: boolean) -> (),
	refresh: (profile: any) -> (),
}

-- Wygląd -------------------------------------------------------------------------------

local LOOKS: { [string]: Look } = {
	starter = { color = rgb(38, 132, 255), tier = "BEGINNER", tierTop = rgb(120, 240, 255), tierBottom = rgb(30, 130, 255) },
	hunter = { color = rgb(140, 72, 245), ribbon = C.red, tier = "ADVANCED", tierTop = rgb(255, 130, 235), tierBottom = rgb(170, 50, 255) },
	legend = { color = rgb(238, 40, 62), ribbon = rgb(255, 176, 28), tier = "ELITE", tierTop = rgb(255, 226, 90), tierBottom = rgb(255, 120, 20), rainbow = true },
	money2 = { color = rgb(40, 180, 70) },
	exp2 = { color = rgb(38, 132, 255) },
	luck2 = { color = rgb(20, 178, 150) },
	moneyS = { color = rgb(38, 132, 255) },
	moneyM = { color = rgb(140, 72, 245), ribbon = C.red },
	moneyL = { color = rgb(255, 158, 24), ribbon = C.red },
}
local GOLD_EDGE = rgb(255, 206, 84)
local SOON = rgb(104, 114, 152)
local OWNED = rgb(46, 150, 92)
local SECTIONS = {
	{ id = "packs", title = "PACKS", tab = "Packs", icon = "gift", text = "Gear you keep forever" },
	{ id = "boosts", title = "BOOSTS", tab = "Boosts", icon = "exp2", text = "Counts down only in runs" },
	{ id = "money", title = "CASH", tab = "Cash", icon = "cash", text = "Added to your balance at once" },
}
local PAD, GAP, TITLE = 20, 16, 44
local PACK_LOWER, BOOST_HEIGHT, CASH_LOWER = 272, 208, 148
local SHORT_PACK = 302

local function commas(value: number): string
	local text = string.format("%d", value)
	local count = 1
	while count > 0 do
		text, count = string.gsub(text, "^(%d+)(%d%d%d)", "%1,%2")
	end
	return text
end
local function hours(seconds: number): string
	if seconds >= 3600 then
		local h = seconds / 3600
		return if h == 1 then "1 hour" else string.format("%g hours", h)
	end
	return string.format("%d min", seconds // 60)
end

-- Dane -------------------------------------------------------------------------------

local function contents(product: Product): Contents
	local result: Contents = { money = 0, items = {}, boosts = {} }
	for _, part in product.rewards do
		result.money += part.money or 0
		if part.boost then
			table.insert(result.boosts, { id = part.boost, seconds = part.seconds or 0 })
		end
		for _, id in part.items or {} do
			table.insert(result.items, Items.ById[id])
		end
	end
	return result
end
local function owns(profile: any, item: Items.Item): boolean
	local list = profile and (if item.kind == "sword" then profile.swords else profile.armors)
	return list ~= nil and list[item.id] == true
end
local function givesLuck(product: Product): boolean
	for _, part in product.rewards do
		if part.boost == "luck2" then
			return true
		end
	end
	return false
end

-- Prawdziwa cena w Robuxach z Roblox (może się różnić od wpisanej w Products).
local prices: { [number]: number } = {}
local function askPrice(id: number): number?
	if prices[id] then
		return prices[id]
	end
	local service: any = MarketplaceService
	local ok, info = pcall(function()
		return service:GetProductInfoAsync(id, Enum.InfoType.Product)
	end)
	if not ok then
		ok, info = pcall(function()
			return service:GetProductInfo(id, Enum.InfoType.Product)
		end)
	end
	local price = if ok and type(info) == "table" then info.PriceInRobux else nil
	if type(price) == "number" then
		prices[id] = price
		return price
	end
	return nil
end

-- Szczęście zmienia losowanie łupu, więc płatne szczęście podlega zasadom Roblox o losowych
-- przedmiotach. Bez wyraźnej zgody (także po błędzie) nie pokazujemy go wcale.
local policyAllows: boolean? = nil
local function luckAllowed(player: Player): boolean
	if player:GetAttribute("NoPaidLuck") == true then
		return false
	end
	if policyAllows ~= nil then
		return policyAllows
	end
	local ok, info = pcall(function()
		return (PolicyService :: any):GetPolicyInfoForPlayerAsync(player)
	end)
	if ok and type(info) == "table" and type(info.ArePaidRandomItemsRestricted) == "boolean" then
		policyAllows = not info.ArePaidRandomItemsRestricted
	end
	return policyAllows == true
end

-- Klocki -------------------------------------------------------------------------------

local function rainbow(shift: number, light: number): ColorSequence
	local points = {}
	for i = 0, 6 do
		table.insert(points, ColorSequenceKeypoint.new(i / 6, Color3.fromHSV((i / 6 * 0.85 + shift) % 1, 0.78, light)))
	end
	return ColorSequence.new(points)
end

-- Obrócone obiekty nie są przycinane przez ScrollingFrame, więc wstążka musi być prosta.
local function ribbon(card: Instance, text: string, color: Color3, width: number)
	local holder = Kit.ribbon(card, text, color, width)
	holder.Rotation = 0
	holder.Size = UDim2.fromOffset(width, 32)
end

-- Tło z promieniami i duży obrazek z cieniem, który wystaje poza ramkę.
local function heroArt(parent: Instance, icon: string, color: Color3): (Frame, Frame)
	local art = Kit.art(parent, { color = color, size = UDim2.new() })
	local rays = art:FindFirstChild("Rays") :: ImageLabel?
	if rays then
		rays.Size = UDim2.fromScale(1, 1)
		rays.ImageTransparency = 0.5
		Kit.corner(rays, 9)
	end
	Kit.icon(art, "glow", { name = "Glow", size = UDim2.fromScale(1.1, 1.1), anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.5), z = 2 }).ImageTransparency = 0.45
	local holder = Kit.new("Frame", { Name = "HeroBox", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), ZIndex = 3, Parent = parent })
	local hero = Kit.new("Frame", { Name = "Hero", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Parent = holder })
	local picture = Kit.icon(hero, icon, { name = "Picture", z = 2 })
	if picture.Image ~= "" then
		local shadow = Kit.icon(hero, icon, { name = "Shadow", position = UDim2.fromOffset(5, 6), z = 1 })
		shadow.ImageColor3 = C.ink
		shadow.ImageTransparency = 0.5
	end
	return art, hero
end
local function placeHero(art: Frame, hero: Frame, position: UDim2, size: UDim2, icon: number)
	art.Position, art.Size = position, size
	local box = hero.Parent :: Frame
	box.Position, box.Size = position, size
	hero.Size = UDim2.fromOffset(icon, icon)
end

-- Szeroki przycisk z ceną. Rodzaje: "price", "soon", "owned".
local function priceButton(parent: Instance, options: Kit.Props): PriceButton
	local letters = options.letters or 38
	local button = Kit.button(parent, { name = options.name, size = options.size, position = options.position, anchor = options.anchor, color = C.green, radius = 12, onClick = options.onClick, hover = 1.03 })
	local face = button.root:FindFirstChild("Face") :: Frame
	local shade = face:FindFirstChildOfClass("UIGradient") :: UIGradient
	local icon = Kit.icon(face, "robux", { anchor = Vector2.new(0, 0.5), z = 3 })
	local label = Kit.text(face, { name = "Price", align = "Left", anchor = Vector2.new(0, 0.5), z = 3, stroke = 3 })
	-- Przy "Soon" cena stoi obok, w ciemnym polu.
	local tag = Kit.new("Frame", { Name = "Planned", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -8, 0.5, 0), Size = UDim2.fromOffset(options.tag or 92, 36), BackgroundColor3 = C.ink, BackgroundTransparency = 0.5, ZIndex = 3, Visible = false, Parent = face })
	Kit.corner(tag, 8)
	Kit.icon(tag, "robux", { size = UDim2.fromOffset(26, 26), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 5, 0.5, 0) })
	local tagText = Kit.text(tag, { align = "Center", size = UDim2.new(1, -38, 0, 25), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 33, 0.5, 0), stroke = 2 })
	local shown = "price"
	local function center(text: string, iconName: string, iconSize: number, height: number, shift: number)
		local wide = #text * height * 0.5
		local start = -(iconSize + 7 + wide) / 2 + shift
		Kit.setIcon(icon, iconName)
		icon.Size = UDim2.fromOffset(iconSize, iconSize)
		icon.Position = UDim2.new(0.5, start, 0.5, 0)
		label.Text = text
		label.Size = UDim2.fromOffset(wide + 40, height)
		label.Position = UDim2.new(0.5, start + iconSize + 7, 0.5, 0)
	end
	local function paint(shift: number)
		shade.Rotation = 0
		shade.Color = rainbow(shift, 1)
	end
	local result: PriceButton
	result = {
		button = button,
		show = function(kind, robux)
			shown = kind
			shade.Rotation = 90
			tag.Visible = kind == "soon"
			icon.Visible = true
			if kind == "soon" then
				button.set(nil, SOON)
				icon.Visible = not options.tight
				center("Soon", "lock", if options.tight then 0 else 36, letters - 5, -(options.tag or 92) / 2)
				tagText.Text = commas(robux)
			elseif kind == "owned" then
				button.set(nil, OWNED)
				center("Owned", "check", 36, letters - 4, 0)
			else
				button.set(nil, C.green)
				center(commas(robux), "robux", letters + 2, letters, 0)
				if options.rainbow then
					button.root.BackgroundColor3 = rgb(120, 40, 110)
					paint(0)
				end
			end
		end,
		busy = function(on)
			button.set(nil, nil, not on)
			face.BackgroundTransparency = if on then 0.35 else 0
		end,
		rainbow = if options.rainbow
			then function(shift: number)
				if shown == "price" then
					paint(shift)
				end
			end
			else nil,
	}
	return result
end

local function chip(parent: Instance, name: string, position: UDim2, size: UDim2): Frame
	local frame = Kit.new("Frame", { Name = name, Position = position, Size = size, BackgroundColor3 = C.ink, BackgroundTransparency = 0.52, Parent = parent })
	Kit.corner(frame, 9)
	return frame
end

-- Szanse na łup -------------------------------------------------------------------------

type Odds = { show: () -> (), hide: () -> (), layout: (Kit.Space) -> (), refresh: (any) -> (), isOpen: () -> boolean }

local function percent(value: number): string
	return (string.gsub(Kit.percent(value), "%.0%%$", "%%"))
end

local function oddsView(window: Kit.Window, onHide: () -> ()): Odds
	local root = Kit.new("Frame", { Name = "Odds", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), Visible = false, ZIndex = 5, Parent = window.body })
	local head: Frame? = nil
	local scroll = Kit.scroll(root, { name = "OddsList" })
	local updates: { (any) -> () } = {}
	local latest: any = nil
	local open = false

	local function build()
		updates = {}
		if head then
			head:Destroy()
		end
		for _, child in scroll:GetChildren() do
			child:Destroy()
		end
		local narrow = window.width < 620
		local width = window.width - PAD * 2 - 6
		local column = if narrow then 66 else 128
		local headHeight = if narrow then 100 else 72
		local top = Kit.new("Frame", { Name = "Head", BackgroundTransparency = 1, Position = UDim2.fromOffset(PAD, 0), Size = UDim2.fromOffset(width, headHeight), Parent = root })
		head = top
		local back = Kit.button(top, { name = "Back", text = "Back", color = C.blue, size = UDim2.fromOffset(104, 48), position = UDim2.fromOffset(0, 11), onClick = onHide })
		Kit.text(top, { name = "Title", text = "BOSS LOOT ODDS", font = Kit.Fonts.heavy, align = "Left", size = UDim2.new(1, -120, 0, 34), position = UDim2.fromOffset(120, 10), stroke = 3 })
		local mine = Kit.text(top, { name = "Mine", align = "Left", color = C.luck, size = UDim2.new(1, -120, 0, 22), position = UDim2.fromOffset(120, 42), stroke = 2 })
		table.insert(updates, function(profile)
			local active = profile ~= nil and (profile.boosts.luck2 or 0) > 0
			mine.Text = if active then `2x Luck is active: {Kit.duration(profile.boosts.luck2)} left` else "Luck multiplies the base chance"
		end)
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			GuiService.SelectedObject = back.root
		end
		-- Nagłówki kolumn stoją dokładnie nad liczbami.
		for i, text in { "Base", "You now", "2x Luck" } do
			Kit.text(top, {
				text = text, color = ({ C.muted, C.luck, C.yellow })[i], size = UDim2.fromOffset(column - 6, if narrow then 21 else 24),
				anchor = Vector2.new(1, 1), position = UDim2.new(1, -8 - (3 - i) * column, 1, -4), stroke = 2,
			})
		end

		local LINE = 36
		local y = 4
		local arenas = {}
		for _, arena in Config.Arenas do
			table.insert(arenas, arena)
		end
		table.sort(arenas, function(a, b)
			return a.order < b.order
		end)
		for _, arena in arenas do
			Kit.text(scroll, { text = string.upper(arena.name), font = Kit.Fonts.heavy, align = "Left", color = C.yellow, size = UDim2.fromOffset(width, 28), position = UDim2.fromOffset(PAD, y), stroke = 2.5 })
			y += 36
			for wave = Config.BossEvery, 100, Config.BossEvery do
				local key = arena.bosses[wave]
				local boss = Config.Enemies[key]
				local drops = {}
				for _, list in { Items.Swords, Items.Armors } do
					for _, item in list do
						if item.boss and item.boss.arena == arena.id and item.boss.wave == wave then
							table.insert(drops, item)
						end
					end
				end
				local lines = #drops + 1
				local side = if narrow then 0 else 270
				local above = if narrow then 50 else 0
				local height = math.max(lines * LINE + 12, if narrow then 0 else 76) + above
				local row = Kit.new("Frame", { Name = "Boss_" .. key, Position = UDim2.fromOffset(PAD, y), Size = UDim2.fromOffset(width, height), BackgroundColor3 = C.well, Parent = scroll })
				Kit.corner(row, 10)
				Kit.outline(row, 2.5)
				local picture = if narrow then 46 else 68
				Kit.icon(row, "boss_" .. key, { size = UDim2.fromOffset(picture, picture), anchor = Vector2.new(0, 0.5), position = if narrow then UDim2.fromOffset(6, 28) else UDim2.new(0, 8, 0.5, 0), z = 2 })
				if narrow then
					Kit.text(row, { text = boss.name, align = "Left", size = UDim2.new(1, -160, 0, 26), position = UDim2.fromOffset(60, 14) })
					Kit.text(row, { text = `Wave {wave}`, align = "Right", color = C.muted, size = UDim2.fromOffset(90, 21), position = UDim2.new(1, -100, 0, 17), stroke = 2 })
				else
					Kit.text(row, { text = boss.name, align = "Left", size = UDim2.fromOffset(182, 27), position = UDim2.new(0, 84, 0.5, -27) })
					Kit.text(row, { text = `Wave {wave}`, align = "Left", color = C.muted, size = UDim2.fromOffset(182, 22), position = UDim2.new(0, 84, 0.5, 3), stroke = 2 })
				end
				local first = above + (height - above - lines * LINE) / 2
				local function line(index: number, name: string, color: Color3, chances: (any) -> { number })
					local at = first + (index - 1) * LINE
					if index > 1 then
						Kit.new("Frame", { Position = UDim2.fromOffset(side + 10, at - 1), Size = UDim2.new(1, -side - 20, 0, 2), BackgroundColor3 = C.panelLight, BackgroundTransparency = 0.4, Parent = row })
					end
					Kit.text(row, { text = name, align = "Left", color = color, size = UDim2.new(1, -side - 24 - 3 * column, 0, 24), position = UDim2.fromOffset(side + 14, at + 6), stroke = 2 })
					local labels = {}
					for i = 1, 3 do
						labels[i] = Kit.text(row, {
							color = if index == lines then C.muted else ({ C.white, C.luck, C.yellow })[i], size = UDim2.fromOffset(column - 6, 24),
							anchor = Vector2.new(1, 0), position = UDim2.new(1, -8 - (3 - i) * column, 0, at + 6), stroke = 2,
						})
					end
					table.insert(updates, function(profile)
						for i, value in chances(profile) do
							labels[i].Text = percent(value)
						end
					end)
				end
				local function chances(profile: any, item: any): { number }
					local boosted = if profile then table.clone(profile) else nil
					if boosted then
						boosted.boosts = { luck2 = 1 }
					end
					local double = if boosted then Kit.lootChance(boosted, item) else math.min(item.boss.chance * 2, 0.9)
					return { item.boss.chance, Kit.lootChance(profile, item), double }
				end
				for i, item in drops do
					line(i, item.name, (Kit.rarity(item.rarity)), function(profile)
						return chances(profile, item)
					end)
				end
				-- Rzeczy losują się osobno, więc "nic" = iloczyn porażek.
				line(lines, "No item", C.muted, function(profile)
					local none = { 1, 1, 1 }
					for _, item in drops do
						for i, value in chances(profile, item) do
							none[i] *= 1 - value
						end
					end
					return none
				end)
				y += height + 8
			end
			y += 8
		end
		local size = if narrow then 84 else 64
		Kit.text(scroll, {
			text = "Every item is rolled separately. No chance goes above 90%. An item you already own turns into cash. After wave 100 the bosses return with the same loot and odds.",
			wrap = 16, top = true, font = Kit.Fonts.bold, color = C.muted, stroke = 0, align = "Left", size = UDim2.fromOffset(width - 10, size), position = UDim2.fromOffset(PAD + 4, y),
		})
		scroll.Position = UDim2.fromOffset(0, headHeight)
		scroll.Size = UDim2.new(1, -4, 1, -headHeight - 6)
		scroll.CanvasSize = UDim2.fromOffset(0, y + size + 10)
		for _, update in updates do
			update(latest)
		end
	end

	return {
		isOpen = function()
			return open
		end,
		show = function()
			open = true
			build()
			scroll.CanvasPosition = Vector2.zero
			root.Visible = true
			Kit.pop(root, 0.94, 0.2)
		end,
		hide = function()
			open = false
			root.Visible = false
		end,
		layout = function()
			if open then
				build()
			end
		end,
		refresh = function(profile)
			latest = profile
			if open then
				for _, update in updates do
					update(profile)
				end
			end
		end,
	}
end

-- Karty -------------------------------------------------------------------------------

type Actions = { buy: (Card) -> (), odds: () -> () }

local function shell(parent: Instance, product: Product, look: Look): (any, Frame)
	local root, inner = Kit.card(parent, { name = "Product_" .. product.key, color = look.color, size = UDim2.fromOffset(320, 200) })
	-- Mocniejszy kolor niż w zwykłej karcie; najdroższa paczka ma złotą ramkę.
	local shade = inner:FindFirstChildOfClass("UIGradient")
	if shade then
		shade.Color = ColorSequence.new(look.color, Kit.darken(look.color, 0.42))
	end
	if look.rainbow then
		root.BackgroundColor3 = GOLD_EDGE
	end
	return root, inner
end

local function packCard(parent: Instance, product: Product, actions: Actions): Card
	local look = LOOKS[product.key] or { color = C.blue }
	local inside = contents(product)
	local root, inner = shell(parent, product, look)
	local art, hero = heroArt(inner, product.key, look.color)
	local lower = Kit.new("Frame", { Name = "Lower", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 6, 1, -6), Size = UDim2.new(1, -12, 0, PACK_LOWER), ZIndex = 4, Parent = inner })
	local pill: Frame? = nil
	if look.tier then
		pill = Kit.pill(lower, { name = "Tier", text = look.tier, color = look.color, size = UDim2.fromOffset(148, 34), anchor = Vector2.new(0.5, 0.5), position = UDim2.new(0.5, 0, 0, 0), radius = 8, outline = 3 })
		local shade = (pill :: Frame):FindFirstChildOfClass("UIGradient")
		if shade then
			shade.Color = ColorSequence.new(look.tierTop or look.color, look.tierBottom or look.color)
		end
	end
	local title = Kit.text(lower, { name = "Title", text = product.name, size = UDim2.new(1, 0, 0, 38), position = UDim2.fromOffset(0, 20), stroke = 3.5 })
	-- Wartość w pieniądzach z gry, policzona z prawdziwych cen w Items.
	local worth = inside.money
	for _, item in inside.items do
		worth += item.price or 0
	end
	local value = Kit.text(lower, { name = "Value", size = UDim2.new(1, 0, 0, 28), position = UDim2.fromOffset(0, 58), color = C.money, stroke = 3 })
	local worthText = `{Kit.money(worth)} value` .. (if #inside.boosts > 0 then " + boosts" else "")

	-- Na telefonie poziomo obrazek stoi obok nazwy, żeby cała karta z ceną mieściła się na ekranie.
	local short, owned, pay = false, 0, ""
	local function head()
		local left = if short then 100 else 0
		local note = owned > 0
		value.Text = if not note
			then worthText
			elseif owned == #inside.items then (if short then "All gear owned" else "You have all the gear in this pack")
			elseif short then `{pay}`
			else `You own {pay}`
		value.TextColor3 = if note then C.yellow else C.money
		value.Size = UDim2.new(1, -left, 0, if note and not short then 23 else 27)
		value.Position = UDim2.fromOffset(left, if short then 58 elseif note then 61 else 58)
		title.Size = UDim2.new(1, -left, 0, if short then 34 else 38)
		title.Position = UDim2.fromOffset(left, if short then 25 else 20)
		if pill then
			pill.Visible = not short or product.badge == nil
			pill.Position = if short then UDim2.new(0.5, 50, 0, 9) else UDim2.fromScale(0.5, 0)
			pill.Size = UDim2.fromOffset(if short then 126 else 148, if short then 30 else 34)
		end
	end

	local marks: { [string]: (boolean) -> () } = {}
	local count = #inside.items
	for i, item in inside.items do
		local box = chip(lower, "Item_" .. item.id, UDim2.new((i - 1) / count, if i > 1 then 4 else 0, 0, 94), UDim2.new(1 / count, -4, 0, 56))
		Kit.item(box, item.id, { size = UDim2.fromOffset(48, 48), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 1, 0.5, 0), z = 2 })
		Kit.text(box, { text = item.name, align = "Left", size = UDim2.new(1, -54, 0, 22), position = UDim2.fromOffset(50, 6), stroke = 2.5 })
		local stat = if item.kind == "sword" then `{Kit.short(item.damage or 0)} damage` else `+{Kit.short(item.health or 0)} health`
		local statLabel = Kit.text(box, { text = stat, align = "Left", color = if item.kind == "sword" then C.yellow else C.exp, size = UDim2.new(1, -54, 0, 20), position = UDim2.fromOffset(50, 29), stroke = 2 })
		local check = Kit.icon(box, "check", { name = "Check", size = UDim2.fromOffset(24, 24), anchor = Vector2.new(0.5, 0.5), position = UDim2.fromOffset(36, 43), z = 3 })
		marks[item.id] = function(owned)
			check.Visible = owned
			statLabel.Text = if owned then "Owned" else stat
		end
	end
	local extras: { { icon: string, top: string, bottom: string? } } = {}
	if inside.money > 0 then
		table.insert(extras, { icon = "cash", top = "+$" .. commas(inside.money) })
	end
	for _, boost in inside.boosts do
		table.insert(extras, { icon = boost.id, top = Products.List[boost.id].name, bottom = hours(boost.seconds) })
	end
	local small: { () -> () } = {}
	for i, extra in extras do
		local box = chip(lower, "Extra" .. i, UDim2.new((i - 1) / #extras, if i > 1 then 4 else 0, 0, 156), UDim2.new(1 / #extras, if #extras == 1 then 0 else -4, 0, 46))
		if extra.bottom then
			local picture = Kit.icon(box, extra.icon, { anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 1, 0.5, 0), z = 2 })
			local first = Kit.text(box, { text = extra.top, align = "Left", stroke = 2 })
			local second = Kit.text(box, { text = extra.bottom, align = "Left", color = C.money, stroke = 2 })
			table.insert(small, function()
				local side = if short then 27 else 36
				picture.Size = UDim2.fromOffset(side, side)
				first.Size, first.Position = UDim2.new(1, -side - 3, 0, 19), UDim2.fromOffset(side + 2, 4)
				second.Size, second.Position = first.Size, UDim2.fromOffset(side + 2, 23)
			end)
		else
			local wide = #extra.top * 14
			Kit.icon(box, extra.icon, { size = UDim2.fromOffset(46, 46), anchor = Vector2.new(0, 0.5), position = UDim2.new(0.5, -(52 + wide) / 2, 0.5, 0), z = 2 })
			Kit.text(box, { text = extra.top, align = "Left", color = C.money, size = UDim2.fromOffset(wide + 30, 30), anchor = Vector2.new(0, 0.5), position = UDim2.new(0.5, -(52 + wide) / 2 + 52, 0.5, 0), stroke = 3 })
		end
	end
	if product.badge then
		ribbon(root, product.badge, look.ribbon or C.red, 134)
	end
	local card: Card
	local price = priceButton(lower, {
		name = "Buy_" .. product.key, size = UDim2.new(1, -4, 0, 60), position = UDim2.new(0, 2, 1, -61), rainbow = look.rainbow,
		onClick = function()
			actions.buy(card)
		end,
	})
	card = {
		product = product, section = "packs", root = root, hero = hero, price = price,
		shape = function(_width, height, compact)
			short = compact
			if short then
				placeHero(art, hero, UDim2.fromOffset(6, 6), UDim2.fromOffset(96, 96), 100)
			else
				placeHero(art, hero, UDim2.fromOffset(6, 6), UDim2.new(1, -12, 0, height - 22 - PACK_LOWER), 158)
			end
			head()
			for _, change in small do
				change()
			end
		end,
		refresh = function(profile)
			owned = 0
			for _, item in inside.items do
				local has = owns(profile, item)
				marks[item.id](has)
				if has then
					owned += 1
					pay = `{item.name}: +{Kit.money(item.price or 0)} instead`
				end
			end
			head()
		end,
	}
	return card
end

local function boostCard(parent: Instance, product: Product, actions: Actions): Card
	local look = LOOKS[product.key] or { color = C.blue }
	local root, inner = shell(parent, product, look)
	local art, hero = heroArt(inner, product.key, look.color)
	Kit.text(inner, { name = "Title", text = product.name, align = "Left", size = UDim2.new(1, -136, 0, 34), position = UDim2.fromOffset(128, 6), stroke = 3.5 })
	Kit.text(inner, { name = "About", text = product.text, wrap = 17, top = true, align = "Left", size = UDim2.new(1, -134, 0, 62), position = UDim2.fromOffset(128, 40), stroke = 2 })
	local active = Kit.pill(inner, { name = "Active", text = "", color = C.green, size = UDim2.new(1, -136, 0, 28), position = UDim2.fromOffset(126, 94), z = 5 })
	local activeText = active:FindFirstChild("Text") :: TextLabel
	local luck = givesLuck(product)
	local card: Card
	local price = priceButton(inner, {
		name = "Buy_" .. product.key, size = UDim2.new(if luck then 0.62 else 1, if luck then -12 else -16, 0, 56), position = UDim2.new(0, 8, 1, -62),
		letters = 35, tag = if luck then 76 else 84, tight = luck,
		onClick = function()
			actions.buy(card)
		end,
	})
	if luck then
		Kit.button(inner, { name = "ViewOdds", text = "View odds", color = C.blue, size = UDim2.new(0.38, -8, 0, 56), position = UDim2.new(0.62, 2, 1, -62), radius = 12, textScale = 0.5, onClick = actions.odds })
	end
	card = {
		product = product, section = "boosts", root = root, hero = hero, price = price,
		shape = function()
			placeHero(art, hero, UDim2.fromOffset(6, 6), UDim2.fromOffset(112, 118), 116)
		end,
		refresh = function(profile)
			local part = product.rewards[1]
			local left = if profile and part.boost then profile.boosts[part.boost] or 0 else 0
			active.Visible = left > 0
			activeText.Text = `ACTIVE  {Kit.duration(left)}`
		end,
	}
	return card
end

local function cashCard(parent: Instance, product: Product, actions: Actions): Card
	local look = LOOKS[product.key] or { color = C.blue }
	local root, inner = shell(parent, product, look)
	local art, hero = heroArt(inner, product.key, look.color)
	local lower = Kit.new("Frame", { Name = "Lower", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 6, 1, -6), Size = UDim2.new(1, -12, 0, CASH_LOWER), ZIndex = 4, Parent = inner })
	Kit.text(lower, { name = "Value", text = product.text, color = C.money, size = UDim2.new(1, 0, 0, 48), position = UDim2.fromOffset(0, -10), stroke = 4 })
	Kit.text(lower, { name = "Title", text = product.name, size = UDim2.new(1, 0, 0, 28), position = UDim2.fromOffset(0, 42), stroke = 3 })
	if product.badge then
		ribbon(root, product.badge, look.ribbon or C.red, if #product.badge > 8 then 142 else 118)
	end
	local card: Card
	local price = priceButton(lower, {
		name = "Buy_" .. product.key, size = UDim2.new(1, -4, 0, 60), position = UDim2.new(0, 2, 1, -61),
		onClick = function()
			actions.buy(card)
		end,
	})
	card = {
		product = product, section = "money", root = root, hero = hero, price = price,
		shape = function(_width, height, compact)
			placeHero(art, hero, UDim2.fromOffset(6, 6), UDim2.new(1, -12, 0, height - 10 - 12 - CASH_LOWER), if compact then 112 else 146)
		end,
		refresh = function() end,
	}
	return card
end

-- Okno ---------------------------------------------------------------------------------

local function build(window: Kit.Window, ctx: App.Context)
	local alive = true
	local connections: { RBXScriptConnection } = {}
	local profile: any = nil
	local space: Kit.Space? = nil
	local luckOk = policyAllows == true
	local scroll = Kit.scroll(window.body, { name = "ShopScroll", position = UDim2.fromOffset(0, 0), size = UDim2.new(1, -4, 1, -6) })
	local cards: { Card } = {}
	local tops: { [string]: number } = {}
	local titles: { [string]: Frame } = {}

	local odds: Odds
	local function closeOdds()
		odds.hide()
		scroll.Visible = true
	end
	odds = oddsView(window, closeOdds)
	local function openOdds()
		scroll.Visible = false
		odds.show()
	end

	-- Stan przycisku i dopiski jednej karty.
	local function refresh(card: Card)
		card.refresh(profile)
		local inside = contents(card.product)
		local all = #inside.items > 0
		for _, item in inside.items do
			all = all and owns(profile, item)
		end
		local id = card.product.id
		card.price.show(if all then "owned" elseif id == 0 then "soon" else "price", prices[id] or card.product.robux)
		card.price.button.root:SetAttribute("State", if all then "owned" elseif id == 0 then "soon" else "price")
	end

	local function buy(card: Card)
		local state = card.price.button.root:GetAttribute("State")
		if state == "soon" then
			ctx.notice("info", `{card.product.name} is coming soon!`)
			return
		elseif state == "owned" then
			ctx.notice("info", "You already own everything in this pack")
			return
		end
		card.price.busy(true)
		task.spawn(function()
			local called, ok, reason = pcall(ctx.data.action, "robux", card.product.key)
			if not alive then
				return
			end
			card.price.busy(false)
			if called and ok then
				-- Otworzyło się okno zakupu Roblox; dźwięk zakupu dopiero, gdy gracz zapłaci.
				Kit.pop(card.root, 0.96, 0.25)
			else
				Kit.sound("ui_error")
				ctx.notice("bad", if called and type(reason) == "string" then reason else "The shop is unavailable, try again later")
			end
		end)
	end
	pcall(function()
		table.insert(connections, (MarketplaceService :: any).PromptProductPurchaseFinished:Connect(function(userId: number, productId: number, bought: boolean)
			if bought and userId == ctx.player.UserId then
				for _, card in cards do
					if card.product.id == productId then
						Kit.sound("ui_buy")
						Kit.pop(card.root, 0.88, 0.4)
					end
				end
			end
		end))
	end)

	for _, section in SECTIONS do
		local title = Kit.new("Frame", { Name = "Title_" .. section.id, BackgroundTransparency = 1, Parent = scroll })
		titles[section.id] = title
		Kit.text(title, { name = "Name", text = section.title, font = Kit.Fonts.heavy, align = "Left", size = UDim2.fromOffset(190, 40), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 2, 0.5, 0), stroke = 3.5 })
		Kit.text(title, { name = "Hint", text = section.text, align = "Right", color = C.yellow, size = UDim2.new(1, -200, 0, 24), anchor = Vector2.new(1, 0.5), position = UDim2.new(1, -4, 0.5, 2), stroke = 2.5 })
	end
	-- Paczka z podwójnym szczęściem też wymaga pokazania szans, jak w sekcji wzmocnień.
	local packOdds = Kit.button(titles.packs, { name = "PackOdds", text = "View odds", icon = "luck", iconScale = 1.15, color = C.blue, size = UDim2.fromOffset(176, 46), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 148, 0.5, 0), onClick = openOdds })

	local make = { packs = packCard, boosts = boostCard, money = cashCard }
	for _, product in Products.Order do
		table.insert(cards, make[product.group](scroll, product, { buy = buy, odds = openOdds }))
	end
	local footer = Kit.text(scroll, { name = "Footer", text = "You always get exactly what is shown. Boost time adds up if you buy more.", wrap = 17, color = C.muted, font = Kit.Fonts.bold, stroke = 0 })

	-- Zakładki w pasku tytułu.
	local tabs: { [string]: Kit.Button } = {}
	local current = ""
	local ON, OFF = C.yellow, rgb(44, 140, 36)
	local function mark()
		-- CanvasPosition jest w pikselach ekranu, a reszta w pikselach projektu.
		local at, view = scroll.CanvasPosition.Y / (if space then space.scale else 1), window.height - 6
		local now = "packs"
		for _, section in SECTIONS do
			if tops[section.id] and at + view * 0.3 >= tops[section.id] then
				now = section.id
			end
		end
		if at > 4 and at + view >= scroll.CanvasSize.Y.Offset - 4 then
			now = "money"
		end
		if now ~= current then
			current = now
			for id, tab in tabs do
				tab.set(nil, if id == now then ON else OFF)
			end
		end
	end
	table.insert(connections, scroll:GetPropertyChangedSignal("CanvasPosition"):Connect(mark))
	local function buildTabs(small: boolean)
		for _, tab in tabs do
			tab.root:Destroy()
		end
		table.clear(tabs)
		current = ""
		local wide, gap = if small then 54 else 142, if small then 6 else 10
		for i, section in SECTIONS do
			tabs[section.id] = Kit.button(window.header, {
				name = "Tab_" .. section.id, text = if small then nil else section.tab, icon = section.icon, iconScale = if small then 0.95 else 1.05, color = OFF, studs = false,
				size = UDim2.fromOffset(wide, 46), anchor = Vector2.new(1, 0.5), position = UDim2.new(1, -74 - (3 - i) * (wide + gap), 0.5, 0), z = 5, radius = 11,
				onClick = function()
					if odds.isOpen() then
						closeOdds()
					end
					local goal = math.clamp((tops[section.id] or 0) - 10, 0, math.max(0, scroll.CanvasSize.Y.Offset - window.height + 6))
					Kit.tween(scroll, 0.35, { CanvasPosition = Vector2.new(0, goal * (if space then space.scale else 1)) }, Enum.EasingStyle.Cubic)
				end,
			})
		end
	end
	local tabsSmall: boolean? = nil

	local function layout(now: Kit.Space)
		space = now
		local small = window.width < 720
		if small ~= tabsSmall then
			tabsSmall = small
			buildTabs(small)
		end
		local width = window.width - PAD * 2 - 8
		local short = now.compact and not now.portrait
		local y = 10
		for _, section in SECTIONS do
			local shown: { Card } = {}
			for _, card in cards do
				if card.section == section.id then
					local visible = luckOk or not givesLuck(card.product)
					card.root.Visible = visible
					if visible then
						table.insert(shown, card)
					end
				end
			end
			tops[section.id] = y
			local title = titles[section.id]
			title.Visible = #shown > 0
			title.Position = UDim2.fromOffset(PAD, y)
			title.Size = UDim2.fromOffset(width, TITLE)
			y += TITLE + 12
			local columns = if width < 600 then 1 else math.min(3, #shown)
			local wide = math.floor((width - (columns - 1) * GAP) / columns)
			local height = if section.id == "packs" then (if short then SHORT_PACK else PACK_LOWER + 172) elseif section.id == "boosts" then BOOST_HEIGHT else CASH_LOWER + (if short then 126 else 160)
			for i, card in shown do
				local column, row = (i - 1) % columns, (i - 1) // columns
				card.root.Position = UDim2.fromOffset(PAD + column * (wide + GAP), y + row * (height + GAP))
				card.root.Size = UDim2.fromOffset(wide, height)
				card.shape(wide, height, short)
			end
			y += math.ceil(#shown / columns) * (height + GAP) + 6
		end
		local hint = titles.packs:FindFirstChild("Hint") :: TextLabel
		packOdds.root.Visible = luckOk
		hint.Visible = not (luckOk and small) -- wąski ekran: brak miejsca obok przycisku
		for id, title in titles do
			local label = title:FindFirstChild("Hint") :: TextLabel
			label.Size = UDim2.new(1, if id == "packs" and luckOk then -340 else -180, 0, 24)
		end
		footer.Position = UDim2.fromOffset(PAD, y)
		footer.Size = UDim2.fromOffset(width, if small then 46 else 26)
		scroll.CanvasSize = UDim2.fromOffset(0, y + (if small then 46 else 26) + 12)
		odds.layout(now)
		mark()
	end

	local stopProfile = ctx.data.onProfile(function(value)
		profile = value
		odds.refresh(value)
		for _, card in cards do
			refresh(card)
		end
	end)
	if not profile then
		for _, card in cards do
			refresh(card)
		end
	end

	if not luckOk then
		task.spawn(function()
			luckOk = luckAllowed(ctx.player)
			if alive and luckOk and space then
				layout(space)
			end
		end)
	end
	for _, card in cards do
		if card.product.id ~= 0 and not prices[card.product.id] then
			task.spawn(function()
				if askPrice(card.product.id) and alive then
					refresh(card)
				end
			end)
		end
	end

	-- Obrazki lekko się unoszą, a tęczowy przycisk płynie.
	if not GuiService.ReducedMotionEnabled then
		task.spawn(function()
			local time = 0
			while alive do
				if scroll.Visible then
					for i, card in cards do
						if card.root.Visible then
							card.hero.Position = UDim2.new(0.5, 0, 0.5, math.sin(time * 2 + i * 1.3) * 3 - 3)
							if card.price.rainbow then
								card.price.rainbow(time * 0.12)
							end
						end
					end
				end
				time += task.wait(1 / 30)
			end
		end)
	end

	return {
		layout = layout,
		close = function()
			alive = false
			stopProfile()
			for _, connection in connections do
				connection:Disconnect()
			end
		end,
	}
end

return { title = "Shop", icon = "shop", color = C.green, width = 1080, height = 640, build = build }
