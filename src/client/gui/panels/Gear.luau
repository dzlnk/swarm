--!strict
-- Okna Swords, Armors i Inventory: duży podgląd wybranej rzeczy i siatka kafelków.
-- Kafelki powstają raz; zmiana profilu tylko je odświeża, więc przewinięcie zostaje.
local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require("../Kit")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))

local C = Kit.Color
local MIDDLE = Vector2.new(0.5, 0.5)
local SHADOW = Color3.fromRGB(20, 20, 30)
local TILE = Vector2.new(120, 194)
local GAP = 12
local TAB = 50

type Item = Items.Item
type Tile = {
	item: Item, root: any, refresh: () -> (),
}

local ARENAS: { any } = {}
for _, arena in Config.Arenas do
	table.insert(ARENAS, arena)
end
table.sort(ARENAS, function(a, b)
	return a.order < b.order
end)

-- Zasady -----------------------------------------------------------------------------

local function bossOf(item: Item): (string, string)
	local boss = item.boss :: any
	local kind = Config.bossFor(boss.arena, boss.wave)
	return kind, Config.Enemies[kind].name
end
-- Jedna liczba do porównywania: obrażenia albo zdrowie po uwzględnieniu ochrony.
local function strength(item: Item?): number
	if not item then
		return 0
	elseif item.kind == "sword" then
		return item.damage or 0
	end
	return (Config.Player.hp + (item.health or 0)) / (1 - (item.defense or 0))
end
local function whole(value: number): string
	return string.format("%d%%", math.round(value * 100))
end

type Stat = { icon: string, name: string, color: Color3, value: (Item) -> number, text: (number) -> string, full: (number) -> number }
local function logarithmic(max: number)
	return function(value: number): number
		return math.log(1 + value) / math.log(1 + max)
	end
end
local function best(list: { Item }, key: string): number
	local top = 0
	for _, item in list do
		top = math.max(top, (item :: any)[key])
	end
	return top
end
local STATS: { [string]: { Stat } } = {
	sword = {
		{ icon = "up_damage", name = "Damage", color = C.orange, text = Kit.short, full = logarithmic(best(Items.Swords, "damage")), value = function(item: Item)
			return item.damage or 0
		end },
	},
	armor = {
		{ icon = "health", name = "Health", color = C.red, text = Kit.short, full = logarithmic(best(Items.Armors, "health")), value = function(item: Item)
			return item.health or 0
		end },
		{ icon = "up_armor", name = "Defense", color = C.blue, text = whole, full = function(value: number)
			return value / best(Items.Armors, "defense")
		end, value = function(item: Item)
			return item.defense or 0
		end },
	},
}

-- Małe pomocniki ----------------------------------------------------------------------

local function recolor(object: Instance, top: Color3, bottom: Color3)
	(object:FindFirstChildOfClass("UIGradient") :: UIGradient).Color = ColorSequence.new(top, bottom)
end
local function place(object: any, x: number, y: number, width: number, height: number)
	object.Position = UDim2.fromOffset(x, y)
	object.Size = UDim2.fromOffset(width, height)
end
local function well(parent: Instance, name: string): Frame
	local frame = Kit.new("Frame", { Name = name, BackgroundColor3 = C.well, BackgroundTransparency = 0.25, Parent = parent })
	Kit.corner(frame, 9)
	Kit.outline(frame, 2)
	return frame
end

-- Okno ----------------------------------------------------------------------------------

local function build(window: any, ctx: any, panel: string)
	local inventory = panel == "Inventory"
	local alive, busy = true, false
	local profile: any = nil
	local selected: Item? = nil
	local space: any = nil
	local tab = panel -- "Swords" | "Armors" | "Loot"
	if inventory then
		tab = "Swords"
	end
	local body = window.body

	local function owns(item: Item): boolean
		local list = profile and (if item.kind == "sword" then profile.swords else profile.armors)
		return list ~= nil and list[item.id] == true
	end
	local function equippedOf(kind: string): Item?
		return if profile then Items.ById[profile[kind]] else nil
	end
	local function equipped(item: Item): boolean
		return equippedOf(item.kind) == item
	end

	-- Pieniądze w pasku tytułu
	local purse = Kit.new("Frame", { Name = "Money", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -74, 0.5, 0), Size = UDim2.fromOffset(170, 42), BackgroundColor3 = C.well, BackgroundTransparency = 0.15, ZIndex = 4, Parent = window.header })
	Kit.corner(purse, 11)
	Kit.outline(purse, 3)
	Kit.icon(purse, "cash", { size = UDim2.fromOffset(50, 50), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, -8, 0.5, -2), z = 2 })
	local moneyLabel = Kit.text(purse, { name = "Amount", text = "$0", color = C.money, size = UDim2.new(1, -56, 0, 30), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 46, 0.5, 0), stroke = 3 })
	local setMoney = Kit.counter(moneyLabel, Kit.money)

	-- Podgląd --------------------------------------------------------------------------

	local card, inside = Kit.card(body, { name = "Preview", color = C.grey, size = UDim2.fromOffset(100, 100) })
	local art = Kit.art(inside, { color = C.grey, size = UDim2.fromOffset(100, 100) })
	local rays = art:FindFirstChild("Rays") :: ImageLabel
	local stage = Kit.new("Frame", { Name = "Stage", BackgroundTransparency = 1, AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromScale(0.94, 0.94), ZIndex = 3, Parent = art })
	local views: { [string]: any } = {}
	local shownView: any = nil
	local padlock = Kit.icon(inside, "lock", { name = "Lock", size = UDim2.fromOffset(60, 60), z = 5 })
	local priceTag, priceLabel = Kit.pill(inside, { name = "Price", text = "$0", color = C.green, font = Kit.Fonts.fun, size = UDim2.fromOffset(92, 32), z = 5 })
	local rarityPill, rarityLabel = Kit.pill(inside, { name = "Rarity", text = "COMMON", color = C.grey, size = UDim2.fromOffset(136, 30), anchor = MIDDLE, z = 5 })
	local nameLabel = Kit.text(inside, { name = "ItemName", stroke = 3, z = 2 })

	type Row = { root: Frame, icon: ImageLabel, name: TextLabel, value: TextLabel, delta: Frame, deltaLabel: TextLabel, bar: any, mark: Frame, space: number, wide: boolean }
	local rows: { Row } = {}
	for i = 1, 2 do
		local root = well(inside, "Stat" .. i)
		local delta, deltaLabel = Kit.pill(root, { name = "Delta", text = "+0", color = C.green, font = Kit.Fonts.fun, size = UDim2.fromOffset(62, 22), outline = 2 })
		local bar = Kit.bar(root, { size = UDim2.fromOffset(10, 10), radius = 5, outline = 2 })
		-- Kreska: gdzie na tym pasku jest założona rzecz.
		local mark = Kit.new("Frame", { Name = "Mark", AnchorPoint = MIDDLE, Size = UDim2.new(0, 4, 1, 6), BackgroundColor3 = C.white, ZIndex = 4, Parent = bar.root })
		Kit.outline(mark, 1.5)
		rows[i] = {
			root = root, icon = Kit.icon(root, "health", { z = 3 }), name = Kit.text(root, { name = "Name", align = "Left", color = C.white }),
			value = Kit.text(root, { name = "Value", align = "Right" }), delta = delta, deltaLabel = deltaLabel, bar = bar, mark = mark, space = 0, wide = false,
		}
	end

	local source = well(inside, "Source") -- skąd wypada łup z bossa
	local sourceIcon = Kit.icon(source, "skull", { z = 3 })
	local sourceName = Kit.text(source, { name = "Boss", align = "Left" })
	local sourcePlace = Kit.text(source, { name = "Place", align = "Left", color = C.muted, stroke = 2 })
	local sourceChance = Kit.text(source, { name = "Chance", color = C.yellow, stroke = 3 })
	local sourceWord = Kit.text(source, { name = "ChanceWord", text = "chance", color = C.yellow, stroke = 2 })

	local tiles: { Tile } = {}
	local refresh: () -> ()
	local relayout: () -> () = function() end

	local function act()
		local item = selected
		if not item or busy or not profile or equipped(item) then
			return
		end
		local buying = not owns(item)
		if buying and (not item.price or profile.money < item.price) then
			return
		end
		busy = true
		refresh()
		task.spawn(function()
			local ok, reason = ctx.data.action(if buying then "buy" else "equip", item.id)
			-- Nowy profil przychodzi chwilę po odpowiedzi; bez czekania znowu mignęłoby "Buy".
			local limit = os.clock() + 1
			while ok and alive and os.clock() < limit and not (if buying then owns(item) else equipped(item)) do
				task.wait()
			end
			busy = false
			if ok then
				Kit.sound(if buying then "ui_buy" else "ui_equip")
			else
				Kit.sound("ui_error")
				ctx.notice("bad", reason or "Something went wrong")
			end
			if not alive then
				return
			end
			refresh()
			if ok then
				Kit.pop(stage, 0.7, 0.35)
			end
		end)
	end
	local main = Kit.button(inside, { name = "Main", text = "Equip", icon = "check", color = C.green, size = UDim2.fromOffset(100, 60), radius = 12, iconScale = 0.74, hover = 1.03, onClick = act })

	local function paintPreview()
		local item = selected
		if not item then
			return
		end
		local color, rarity = Kit.rarity(item.rarity)
		local owned = owns(item)
		card.BackgroundColor3 = Kit.lighten(color, 0.45)
		recolor(inside, Kit.darken(color, 0.12), Kit.darken(color, 0.5))
		recolor(art, Kit.lighten(color, 0.12), Kit.darken(color, 0.55))
		rays.ImageColor3 = Kit.lighten(color, 0.7)
		recolor(rarityPill, Kit.lighten(color, 0.25), Kit.darken(color, 0.12))
		rarityLabel.Text = string.upper(rarity)
		nameLabel.Text = item.name

		local view = views[item.id]
		if not view then
			view = Kit.item(stage, item.id, { anchor = MIDDLE, position = UDim2.fromScale(0.5, 0.5) })
			views[item.id] = view
		end
		if shownView ~= view then
			if shownView then
				shownView.Visible = false
			end
			shownView = view
		end
		view.Visible = true
		local hidden = not owned and item.boss ~= nil
		view.ImageColor3 = if hidden then SHADOW else C.white
		padlock.Visible = hidden

		local now = equippedOf(item.kind)
		local stats = STATS[item.kind]
		for i, row in rows do
			local stat = stats[i]
			row.root.Visible = stat ~= nil
			if stat then
				local value = stat.value(item)
				local other = if now then stat.value(now) else value
				Kit.setIcon(row.icon, stat.icon)
				row.name.Text = stat.name
				row.value.Text = (if stat.icon == "health" then "+" else "") .. stat.text(value)
				local change = value - other
				row.delta.Visible = math.abs(change) > 1e-6
				-- Bez porównania liczba i pasek zajmują też jego miejsce.
				if row.wide == row.delta.Visible then
					row.wide = not row.wide
					local extra = UDim2.fromOffset(if row.wide then row.space else -row.space, 0)
					row.value.Size += extra
					row.bar.root.Size += extra
				end
				if row.delta.Visible then
					local tint = if change > 0 then C.green else C.red
					recolor(row.delta, Kit.lighten(tint, 0.1), Kit.darken(tint, 0.2))
					row.deltaLabel.Text = (if change > 0 then "+" else "-") .. stat.text(math.abs(change))
				end
				row.bar.color(stat.color)
				row.bar.set(stat.full(value))
				row.mark.Visible = row.delta.Visible
				row.mark.Position = UDim2.fromScale(math.clamp(stat.full(other), 0.01, 0.99), 0.5)
			end
		end

		source.Visible = hidden
		main.root.Visible = not hidden
		priceTag.Visible = not owned and item.price ~= nil
		if hidden then
			local boss = item.boss :: any
			local kind, name = bossOf(item)
			Kit.setIcon(sourceIcon, "boss_" .. kind)
			sourceName.Text = "Drops from " .. name
			sourcePlace.Text = `{boss.arena}, wave {boss.wave}`
			sourceChance.Text = Kit.percent(Kit.lootChance(profile, item))
			return
		end
		local function button(text: string, icon: string, tint: Color3, on: boolean)
			main.set(text, tint, on)
			Kit.setIcon(main.icon :: ImageLabel, icon)
		end
		local price = item.price or 0
		priceLabel.Text = Kit.money(price)
		if busy then
			button("...", "clock", C.grey, false)
		elseif owned and equipped(item) then
			button("Equipped", "check", C.grey, false)
		elseif owned then
			button("Equip", if item.kind == "sword" then "sword" else "armor", C.blue, true)
		elseif profile and profile.money >= price then
			button("Buy " .. Kit.money(price), "cash", C.green, true)
		else
			local missing = price - (if profile then profile.money else 0)
			button(`Need {Kit.money(missing)} more`, "lock", Kit.darken(C.red:Lerp(C.grey, 0.45), 0.12), false)
		end
	end

	local function select(item: Item)
		if selected == item then
			return
		end
		local before = selected
		selected = item
		if before and before.kind ~= item.kind and space then
			relayout() -- inna liczba wierszy ze statystykami
		end
		refresh()
		Kit.pop(stage, 0.75, 0.3)
	end

	-- Kafelek ---------------------------------------------------------------------------

	local function makeTile(parent: Instance, item: Item, order: number): Tile
		local color = Kit.rarity(item.rarity)
		local root, inner = Kit.card(parent, { name = "Item_" .. item.id, color = color, button = true, order = order, size = UDim2.fromOffset(TILE.X, TILE.Y) })
		local stroke = root:FindFirstChildOfClass("UIStroke")
		local picture = Kit.art(inner, { color = color, position = UDim2.fromOffset(4, 4), size = UDim2.new(1, -8, 0, 80), radius = 8 })
		local view: any = Kit.item(picture, item.id, { anchor = MIDDLE, position = UDim2.fromScale(0.5, 0.5), size = UDim2.fromScale(0.94, 0.94), z = 3 })
		local lock = Kit.icon(inner, "lock", { name = "Lock", size = UDim2.fromOffset(32, 32), anchor = Vector2.new(1, 1), position = UDim2.new(1, -5, 0, 84), z = 4 })
		local new = Kit.pill(inner, { name = "New", text = "NEW", color = C.red, size = UDim2.fromOffset(50, 24), position = UDim2.fromOffset(-3, -3), z = 5 })
		Kit.text(inner, { name = "ItemName", text = item.name, wrap = 17, size = UDim2.new(1, -4, 0, 42), position = UDim2.fromOffset(2, 84) })
		Kit.text(inner, {
			name = "Stats", stroke = 2, color = C.yellow, size = UDim2.new(1, -10, 0, 20), position = UDim2.fromOffset(5, 126),
			text = if item.kind == "sword" then Kit.short(item.damage or 0) .. " damage" else `+{Kit.short(item.health or 0)} HP  {whole(item.defense or 0)}`,
		})
		local strip = Kit.new("Frame", { Name = "State", Position = UDim2.new(0, 4, 0, 150), Size = UDim2.new(1, -8, 0, 30), BackgroundColor3 = C.well, Parent = inner })
		Kit.corner(strip, 8)
		Kit.outline(strip, 2)
		local mark = Kit.icon(strip, "cash", { anchor = Vector2.new(0, 0.5), z = 2 })
		local state = Kit.text(strip, { name = "Label", anchor = Vector2.new(0, 0.5) })
		Kit.press(root, function()
			select(item)
		end, 1.03)

		local function refreshTile()
			local owned, on = owns(item), equipped(item)
			local chosen = selected == item
			stroke.Thickness = if chosen then 5 else 3
			stroke.Color = if chosen then C.white else C.ink
			root.BackgroundColor3 = if on then C.green elseif chosen then C.ink else Kit.lighten(color, 0.45)
			local loot = item.boss ~= nil and not owned
			view.ImageColor3 = if loot then SHADOW else C.white
			lock.Visible = loot
			local rich = profile ~= nil and item.price ~= nil and profile.money >= item.price
			new.Visible = not owned and rich and strength(item) > strength(equippedOf(item.kind))
			strip.BackgroundColor3 = if on then Kit.darken(C.green, 0.35) else C.well
			strip.BackgroundTransparency = if on then 0 else 0.25
			local text, icon, tint, size = "Owned", "check", C.white, 24
			if on then
				text = "Equipped"
			elseif loot then
				text, icon, tint, size = Kit.percent(Kit.lootChance(profile, item)), "boss_" .. bossOf(item), C.yellow, 40
			elseif not owned then
				text, icon, tint, size = Kit.money(item.price or 0), "cash", if rich then C.money else Color3.fromRGB(255, 130, 130), 32
			end
			state.Text, state.TextColor3 = text, tint
			Kit.setIcon(mark, icon)
			mark.Size = UDim2.fromOffset(size, size)
			mark.Position = UDim2.new(0, if size == 40 then -2 else 3, 0.5, if size == 40 then -4 else 0)
			state.Position = UDim2.new(0, size + 3, 0.5, 0)
			state.Size = UDim2.new(1, -size - 8, 0, if size == 24 then 19 else 22)
		end
		refreshTile()
		return { item = item, root = root, refresh = refreshTile }
	end

	-- Strony: siatka mieczy albo zbroi, książka łupów -------------------------------------

	type Page = { root: ScrollingFrame, refresh: () -> (), fit: (number) -> (), show: ((Item) -> ())? }
	local pages: { [string]: Page } = {}

	local function gridPage(name: string): Page
		local list = (Items :: any)[name] :: { Item }
		local grid = Kit.grid(body, { name = name .. "Grid", cell = TILE, gap = GAP, padding = 8 })
		if inventory then
			grid.layout.HorizontalAlignment = Enum.HorizontalAlignment.Left
		end
		local byId: { [string]: Tile } = {}
		local width, count = 0, -1
		-- W ekwipunku ostatni kafelek prowadzi do sklepu.
		local more: any = nil
		if inventory then
			local inner
			more, inner = Kit.card(grid.root, { name = "More", color = C.green, button = true, order = 1000 })
			Kit.icon(inner, "shop", { size = UDim2.new(1, -20, 0, 92), position = UDim2.fromOffset(10, 6), z = 2 })
			Kit.text(inner, { text = if name == "Swords" then "Get more swords" else "Get more armor", wrap = 18, size = UDim2.new(1, -8, 0, 42), position = UDim2.fromOffset(4, 100) })
			Kit.pill(inner, { name = "Go", text = "Shop", color = C.green, font = Kit.Fonts.fun, size = UDim2.new(1, -16, 0, 32), position = UDim2.fromOffset(8, 147), radius = 8 })
			Kit.press(more, function()
				ctx.open(name)
			end, 1.03)
		end
		local function update()
			local shown = 0
			for i, item in list do
				local visible = not inventory or owns(item)
				local tile = byId[item.id]
				if visible and not tile then
					tile = makeTile(grid.root, item, i)
					byId[item.id] = tile
					table.insert(tiles, tile)
				end
				if tile then
					tile.root.Visible = visible
				end
				shown += if visible then 1 else 0
			end
			if more then
				shown += 1
			end
			if shown ~= count and width > 0 then
				count = shown
				grid.fit(count, width)
			end
		end
		return {
			root = grid.root, refresh = update,
			fit = function(newWidth: number)
				width, count = newWidth, -1
				update()
			end,
			-- Przewija tak, żeby rzecz była widoczna.
			show = function(item: Item)
				local columns, at = grid.layout.FillDirectionMaxCells, 0
				for _, other in list do
					local tile = byId[other.id]
					if tile and tile.root.Visible then
						if other == item then
							break
						end
						at += 1
					end
				end
				local top = at // math.max(1, columns) * (TILE.Y + GAP)
				local limit = grid.root.CanvasSize.Y.Offset - grid.root.Size.Y.Offset
				-- CanvasPosition jest w pikselach ekranu, a reszta w pikselach projektu.
				grid.root.CanvasPosition = Vector2.new(0, math.clamp(top - 40, 0, math.max(0, limit)) * (if space then space.scale else 1))
			end,
		}
	end

	local function lootPage(): Page
		local root = Kit.scroll(body, { name = "LootBook" })
		local progress = Kit.bar(root, { name = "Progress", size = UDim2.fromOffset(10, 36), color = C.orange, radius = 11 })
		local tip = Kit.text(root, { name = "Tip", text = "A boss comes every 25 waves. Beat it for a chance at its loot!", wrap = 17, color = C.muted })
		local total = 0
		local sections = {}
		for _, arena in ARENAS do
			local color = if arena.id == "City" then C.orange elseif arena.id == "Frost" then C.cyan else C.red
			local band = Kit.new("Frame", { Name = "Arena_" .. arena.id, BackgroundColor3 = C.white, Parent = root })
			Kit.corner(band, 11)
			Kit.outline(band, 3)
			Kit.gradient(band, Kit.darken(color, 0.12), Kit.darken(color, 0.62), 0)
			Kit.icon(band, "arena_" .. arena.id, { size = UDim2.fromOffset(52, 52), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 4, 0.5, -3), z = 2 })
			Kit.text(band, { name = "ArenaName", text = arena.name, align = "Left", size = UDim2.new(1, -170, 0, 28), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 64, 0.5, 0), stroke = 3 })
			local lock = Kit.icon(band, "lock", { name = "Lock", size = UDim2.fromOffset(36, 36), anchor = Vector2.new(1, 0.5), position = UDim2.new(1, -66, 0.5, 0) })
			local counter = Kit.text(band, { name = "Count", align = "Right", size = UDim2.fromOffset(54, 26), anchor = Vector2.new(1, 0.5), position = UDim2.new(1, -12, 0.5, 0) })
			local drops: { Item } = {}
			for _, item in Items.ById do
				if item.boss and (item.boss :: any).arena == arena.id then
					table.insert(drops, item)
				end
			end
			table.sort(drops, function(a, b)
				local x, y = (a.boss :: any).wave, (b.boss :: any).wave
				return if x == y then a.kind > b.kind else x < y
			end)
			total += #drops
			local mine: { Tile } = {}
			for i, item in drops do
				local tile = makeTile(root, item, i)
				tile.root.AnchorPoint = MIDDLE
				table.insert(tiles, tile)
				table.insert(mine, tile)
			end
			table.insert(sections, { arena = arena, band = band, lock = lock, counter = counter, tiles = mine })
		end
		return {
			root = root,
			refresh = function()
				local found = 0
				for _, section in sections do
					local here = 0
					for _, tile in section.tiles do
						here += if owns(tile.item) then 1 else 0
					end
					found += here
					section.counter.Text = `{here}/{#section.tiles}`
					section.counter.TextColor3 = if here == #section.tiles then C.money else C.white
					section.lock.Visible = not (profile and profile.unlocked[section.arena.id])
				end
				progress.set(found / total, `Found {found}/{total}`)
				tip.Text = if found == 0 then "No boss loot yet. Beat a boss (every 25 waves) for a chance!"
					elseif found == total then "You found every boss drop. Legendary!"
					else "A boss comes every 25 waves. Beat it for a chance at its loot!"
			end,
			fit = function(width: number)
				local free = width - 16 - 12
				place(progress.root, 8, 6, free, 36)
				local tipHeight = if free < 560 then 42 else 24
				place(tip, 8, 48, free, tipHeight)
				local y = 48 + tipHeight + 10
				local columns = if free >= 4 * 116 + 3 * GAP then 4 else 2
				local wide = math.floor((free - (columns - 1) * GAP) / columns)
				for _, section in sections do
					place(section.band, 8, y, free, 44)
					y += 44 + GAP
					for i, tile in section.tiles do
						local column, row = (i - 1) % columns, (i - 1) // columns
						place(tile.root, 8 + column * (wide + GAP) + wide / 2, y + row * (TILE.Y + GAP) + TILE.Y / 2, wide, TILE.Y)
					end
					y += math.ceil(#section.tiles / columns) * (TILE.Y + GAP) + 8
				end
				root.CanvasSize = UDim2.fromOffset(0, y)
			end,
		}
	end

	refresh = function()
		local page = pages[tab]
		if page then
			page.refresh()
		end
		for _, tile in tiles do
			tile.refresh()
		end
		paintPreview()
	end

	-- Układ --------------------------------------------------------------------------------

	local tabButtons: { [string]: any } = {}

	-- Podgląd pionowy (z boku siatki) albo poziomy (telefon pionowo, nad siatką).
	local previewAt: { any } = {}
	local function layoutPreview(x: number, y: number, width: number, height: number, flat: boolean)
		previewAt = { x, y, width, height, flat }
		place(card, x, y, width, height)
		local w, h = width - 10, height - 10
		local small = height < 420 and not flat
		local two = selected ~= nil and #STATS[selected.kind] == 2
		local action = if flat then 64 elseif small then 56 else 68
		local left, right, artHeight = 8, w - 8, 0
		local rowHeight = if flat then (if two then 44 else 52) elseif small then (if two then 38 else 48) else 54
		local rowGap = if small or flat then 5 else 10
		local y0
		if flat then
			local artWidth = math.floor(w * 0.37)
			artHeight = h - 12
			place(art, 6, 6, artWidth, artHeight)
			left = artWidth + 16
			place(nameLabel, left, 6, right - left, 30)
			y0 = if two then 40 else 36 + (h - action - 6 - 36 - rowHeight) // 2
		else
			local count = if two then 2 else 1
			local rest = count * (rowHeight + rowGap) + action + 8
			local nameHeight = if small then 28 else 38
			artHeight = h - rest - nameHeight - 6 - (if small then 21 else 26)
			place(art, 6, 6, w - 12, artHeight)
			place(nameLabel, 8, artHeight + 24, w - 16, nameHeight)
			y0 = artHeight + 24 + nameHeight + 4
		end
		local artWidth = art.Size.X.Offset
		rarityPill.Position = UDim2.fromOffset(6 + artWidth / 2, if flat then artHeight - 14 else 6 + artHeight)
		stage.Position = UDim2.fromScale(0.5, if flat then 0.45 else 0.48)
		padlock.AnchorPoint = Vector2.new(1, 1)
		padlock.Position = UDim2.fromOffset(6 + artWidth - 4, if flat then artHeight - 34 else artHeight)
		priceTag.AnchorPoint = Vector2.new(1, 0)
		priceTag.Position = UDim2.fromOffset(6 + artWidth - 6, 12)
		for i, row in rows do
			local rw = right - left
			place(row.root, left, y0 + (i - 1) * (rowHeight + rowGap), rw, rowHeight)
			local textHeight = rowHeight - 18
			local size = if small and two then 32 elseif flat then 34 else rowHeight - 10
			place(row.icon, 5, (rowHeight - size) / 2, size, size)
			local start = size + 12
			local deltaWidth = if flat then 54 else 66
			place(row.name, start, 3, (if flat then 54 else 116), textHeight - 2)
			local deltaHeight = math.min(28, rowHeight - 12)
			place(row.delta, rw - deltaWidth - 7, (rowHeight - deltaHeight) / 2, deltaWidth, deltaHeight)
			local valueLeft = start + (if flat then 54 else 116)
			place(row.value, valueLeft, 2, rw - deltaWidth - 16 - valueLeft, textHeight)
			row.space, row.wide = deltaWidth + 8, false
			place(row.bar.root, start, rowHeight - 14, rw - start - deltaWidth - 16, 8)
		end
		local bottom = h - action - 6
		place(main.root, left, bottom, right - left, action)
		place(source, left, bottom, right - left, action)
		local face = if flat then 48 else action + 8
		place(sourceIcon, if flat then -1 else 0, action - face - 1, face, face)
		local chance = if flat then 50 else 74
		local textLeft = face + 4
		local textWidth = right - left - face - chance - 12
		local line = if flat then 34 elseif small then 28 else 34
		place(sourceName, textLeft, 4, textWidth, line)
		place(sourcePlace, textLeft, line + 4, textWidth, action - line - 8)
		place(sourceChance, right - left - chance - 5, 6, chance, action - 30)
		place(sourceWord, right - left - chance - 5, action - 25, chance, 18)
	end

	relayout = function()
		layoutPreview(table.unpack(previewAt))
	end

	local function layout(newSpace: any)
		space = newSpace
		if space.portrait then
			-- Pion: okno może być wyższe niż na komputerze.
			local tall = math.min(space.height - 40, 900)
			window.root.Size = UDim2.fromOffset(window.width, tall)
			window.height = tall - 65
		end
		local W, H = window.width, window.height
		local narrow = W < 700
		purse.Size = UDim2.fromOffset(if narrow then 126 else 170, 42)
		local pad = if space.compact then 12 else 18
		local x, y, width = pad, pad, W - pad * 2
		local top
		if narrow then
			top = pad + (if inventory then TAB + 10 else 0)
			local height = 232
			layoutPreview(x, top, width, height, true)
			top += height + 8
			x, width = 6, W - 12
		else
			local side = if space.compact then 340 else 384
			layoutPreview(x, y, side, H - pad * 2, false)
			x = pad + side + 8
			width = W - x - 8
			top = if inventory then pad + TAB + 4 else 8
		end
		if inventory then
			local from = if narrow then pad else x + 8
			local each = (W - pad - from - 2 * 10) / 3
			for i, name in { "Swords", "Armors", "Loot" } do
				place(tabButtons[name].root, from + (i - 1) * (each + 10), pad, each, TAB)
			end
		end
		for name, page in pages do
			page.root.Visible = name == tab
		end
		local page = pages[tab]
		place(page.root, x, top, width, H - top - 6)
		page.fit(width)
		paintPreview()
	end

	local function openTab(name: string)
		tab = name
		if not pages[name] then
			pages[name] = if name == "Loot" then lootPage() else gridPage(name)
		end
		for id, button in tabButtons do
			button.set(nil, if id == name then C.orange else C.grey)
		end
		-- Na start: założona rzecz albo pierwszy znaleziony łup (gdy brak, pierwszy z listy).
		local first: Item?
		if name == "Loot" then
			for _, tile in tiles do
				if tile.item.boss and (not first or (owns(tile.item) and not owns(first))) then
					first = tile.item
				end
			end
		else
			first = equippedOf(if name == "Swords" then "sword" else "armor") or (Items :: any)[name][1]
		end
		selected = first
		if space then
			layout(space)
		end
		refresh()
		Kit.pop(stage, 0.75, 0.3)
	end

	if inventory then
		for _, spec in { { "Swords", "Swords", "sword" }, { "Armors", "Armors", "armor" }, { "Loot", "Boss loot", "chest" } } do
			local name = spec[1]
			tabButtons[name] = Kit.button(body, {
				name = "Tab" .. name, text = spec[2], icon = spec[3], color = C.grey, size = UDim2.fromOffset(120, TAB), iconScale = 0.94, textScale = 0.52, hover = 1.03,
				onClick = function()
					if tab ~= name then
						openTab(name)
					end
				end,
			})
		end
	end

	profile = ctx.data.profile()
	openTab(tab)
	local scrolled = false
	local first = true
	local disconnect = ctx.data.onProfile(function(new: any)
		local late = profile == nil
		profile = new
		setMoney(new.money, first)
		first = false
		if late then
			openTab(tab)
		else
			refresh()
		end
	end)

	-- Podgląd kołysze się: model 3D obraca się, ikona unosi.
	task.spawn(function()
		local start = os.clock()
		local rest: { [any]: any } = {}
		while alive do
			local view = shownView
			if view and not GuiService.ReducedMotionEnabled then
				local t = os.clock() - start
				local model = view:FindFirstChildOfClass("Model")
				if model then
					local base = rest[model]
					if not base then
						base = { pivot = model:GetPivot(), center = CFrame.new(model:GetBoundingBox().Position) }
						rest[model] = base
					end
					model:PivotTo(base.center * CFrame.Angles(0, math.sin(t * 1.1) * 0.55, 0) * base.center:Inverse() * base.pivot)
				end
				view.Position = UDim2.new(0.5, 0, 0.5, math.sin(t * 2) * 4)
			end
			task.wait(1 / 40)
		end
	end)

	return {
		layout = function(newSpace: any)
			layout(newSpace)
			if not scrolled then
				scrolled = true
				local page = pages[tab]
				if page.show and selected then
					page.show(selected)
				end
			end
		end,
		close = function()
			alive = false
			disconnect()
		end,
	}
end

local SPECS: { [string]: { title: string, icon: string, color: Color3 } } = {
	Swords = { title = "Swords", icon = "sword", color = C.blue },
	Armors = { title = "Armors", icon = "armor", color = C.purple },
	Inventory = { title = "Inventory", icon = "backpack", color = C.orange },
}

return {
	panel = function(name: string)
		local spec = SPECS[name] or SPECS.Swords
		return { title = spec.title, icon = spec.icon, color = spec.color, width = 1080, height = 640, build = build }
	end,
}
