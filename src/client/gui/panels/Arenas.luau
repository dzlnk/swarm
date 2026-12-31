--!strict
-- Wybór areny: trzy duże karty z obrazkiem, rekordem, bossami i przyciskiem PLAY.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local App = require("../App")
local Kit = require("../Kit")
local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local C = Kit.Color
local CENTER = Vector2.new(0.5, 0.5)
local LOOKS: { [string]: { color: Color3, difficulty: string, badge: Color3 } } = {
	City = { color = Color3.fromRGB(84, 170, 62), difficulty = "EASY", badge = C.green },
	Frost = { color = Color3.fromRGB(56, 150, 240), difficulty = "HARD", badge = C.orange },
	Inferno = { color = Color3.fromRGB(232, 72, 44), difficulty = "INSANE", badge = C.red },
}
local LOCKED = Color3.fromRGB(104, 108, 130)
local DARK = Color3.fromRGB(70, 72, 92)

local ORDER = {}
local PREVIOUS: { [string]: Config.Arena } = {}
for _, arena in Config.Arenas do
	table.insert(ORDER, arena)
	if arena.next then
		PREVIOUS[arena.next] = arena
	end
end
table.sort(ORDER, function(a, b)
	return a.order < b.order
end)

local function place(object: GuiObject, x: number, y: number, width: number, height: number)
	object.Position = UDim2.fromOffset(x, y)
	object.Size = UDim2.fromOffset(width, height)
end

local function build(window: Kit.Window, ctx: App.Context, _panel: string)
	local Data = ctx.data
	local alive, busy = true, false
	local profile: any = nil
	local scroll = Kit.scroll(window.body, { name = "Cards" })
	local cards = {}
	local refresh: () -> ()

	local function play(id: string)
		if busy or not profile then
			return
		elseif not profile.unlocked[id] then
			local previous = PREVIOUS[id]
			Kit.sound("ui_error")
			ctx.notice("bad", if previous then `Reach wave {Config.UnlockWave} in {previous.name} first` else "This arena is locked")
			return
		end
		busy = true
		refresh()
		local ok, reason = Data.action("play", id)
		if not alive then
			return
		end
		busy = false
		if ok then
			ctx.close()
			return
		end
		refresh()
		Kit.sound("ui_error")
		ctx.notice("bad", reason or "Something went wrong, try again")
	end

	for i, arena in ORDER do
		local look = LOOKS[arena.id] or LOOKS.City
		local outer, inner = Kit.card(scroll, { name = arena.id, color = look.color, order = i })
		local shade = inner:FindFirstChildOfClass("UIGradient") :: UIGradient
		local hero = Kit.new("Frame", { Name = "Hero", BackgroundColor3 = C.white, ClipsDescendants = true, Parent = inner })
		Kit.corner(hero, 9)
		Kit.gradient(hero, Kit.lighten(look.color, 0.2), Kit.darken(look.color, 0.6))
		local picture = Kit.icon(hero, "arena_" .. arena.id, { name = "Picture" })
		picture.ScaleType = Enum.ScaleType.Crop
		Kit.corner(picture, 9)
		-- Cień u dołu obrazka, żeby nazwa była czytelna.
		local fade = Kit.new("Frame", { Name = "Fade", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), Size = UDim2.fromScale(1, 0.55), BackgroundColor3 = C.ink, ZIndex = 2, Parent = hero })
		Kit.corner(fade, 9)
		Kit.new("UIGradient", { Rotation = 90, Transparency = NumberSequence.new(1, 0.25), Parent = fade })
		Kit.pill(inner, { name = "Difficulty", text = look.difficulty, color = look.badge, size = UDim2.fromOffset(96, 28), position = UDim2.fromOffset(13, 13), z = 5 })
		local lock = Kit.icon(inner, "lock", { name = "Lock", anchor = CENTER, z = 5 })
		local name = Kit.text(inner, { name = "Name", text = arena.name, z = 5, stroke = 3.5 })
		local cash = Kit.text(inner, { name = "Cash", text = `x{arena.money} cash`, color = C.money, z = 5, stroke = 3 })
		local goal = Kit.text(inner, { name = "Goal", z = 3, stroke = 2 })
		local bar = Kit.bar(inner, { name = "Best", color = C.yellow, size = UDim2.new(), z = 3 })
		local trophy = Kit.icon(inner, "trophy", { name = "Trophy", anchor = CENTER, z = 5 }) -- bez obrotu: obróconych nie przycina ScrollingFrame

		local bosses = {}
		for step = 1, 4 do
			local wave = step * Config.BossEvery
			local tile = Kit.new("Frame", { Name = "Boss" .. wave, BackgroundColor3 = C.ink, BackgroundTransparency = 0.45, ZIndex = 3, Parent = inner })
			Kit.corner(tile, 9)
			local edge = Kit.outline(tile, 2.5)
			local face = Kit.icon(tile, "boss_" .. arena.bosses[wave], { name = "Face", anchor = Vector2.new(0.5, 1), position = UDim2.new(0.5, 0, 1, -17), z = 2 })
			Kit.text(tile, { name = "Wave", text = tostring(wave), size = UDim2.new(1, -4, 0, 21), anchor = Vector2.new(0.5, 1), position = UDim2.new(0.5, 0, 1, -1), z = 3 })
			local check = Kit.icon(tile, "check", { name = "Check", size = UDim2.fromOffset(28, 28), anchor = CENTER, position = UDim2.new(1, -7, 0, 7), z = 4 })
			bosses[step] = { wave = wave, tile = tile, edge = edge, face = face, check = check }
		end
		local button = Kit.button(inner, {
			name = "Play", text = "PLAY", icon = "play", iconScale = 0.86, color = C.green, size = UDim2.fromOffset(300, 64), radius = 12, z = 4,
			onClick = function()
				play(arena.id)
			end,
		})
		-- Napis dokładnie na środku przycisku, niezależnie od ikony.
		button.label.Size, button.label.Position = UDim2.new(1, -108, 0.72, 0), UDim2.new(0, 54, 0.5, 0)
		local new = Kit.ribbon(outer, "NEW!", C.red, 92)
		new.Visible = false
		cards[i] = {
			arena = arena, look = look, outer = outer, inner = inner, shade = shade, hero = hero, picture = picture, lock = lock, name = name,
			cash = cash, goal = goal, bar = bar, trophy = trophy, bosses = bosses, button = button, new = new,
		}
	end

	refresh = function()
		if not profile then
			return
		end
		for _, card in cards do
			local id = card.arena.id
			local open = profile.unlocked[id] == true
			local best = profile.best[id] or 0
			local color = if open then card.look.color else LOCKED
			card.outer.BackgroundColor3 = Kit.lighten(color, if open then 0.45 else 0.2)
			card.shade.Color = ColorSequence.new(Kit.darken(color, 0.12), Kit.darken(color, 0.5))
			card.picture.ImageColor3 = if open then C.white else DARK
			card.lock.Visible = not open
			card.name.TextColor3 = if open then C.white else C.muted
			card.new.Visible = open and best == 0 and PREVIOUS[id] ~= nil
			local previous = PREVIOUS[id]
			if open or not previous then
				local done = best >= Config.UnlockWave
				card.goal.Text = if done then "Arena cleared!" elseif card.arena.next then `Reach wave {Config.UnlockWave} to unlock {Config.Arenas[card.arena.next].name}` else `Beat all bosses up to wave {Config.UnlockWave}`
				card.goal.TextColor3 = if done then C.yellow else C.white
				card.bar.color(if done then C.yellow else C.orange)
				card.bar.set(best / Config.UnlockWave, if best == 0 then "Not played yet" elseif done then `Best wave {best}` else `Best wave {best} / {Config.UnlockWave}`)
				Kit.setIcon(card.trophy, "trophy")
			else
				local reached = math.min(profile.best[previous.id] or 0, Config.UnlockWave)
				card.goal.Text = `Reach wave {Config.UnlockWave} in {previous.name}`
				card.goal.TextColor3 = C.yellow
				card.bar.color(C.purple)
				card.bar.set(reached / Config.UnlockWave, `Wave {reached} / {Config.UnlockWave}`)
				Kit.setIcon(card.trophy, "portal")
			end
			for _, boss in card.bosses do
				local beaten = best >= boss.wave
				boss.check.Visible = beaten
				boss.edge.Color = if beaten then C.green else C.ink
				boss.face.ImageColor3 = if open then C.white else Color3.fromRGB(84, 88, 116)
			end
			if open then
				card.button.set(if busy then "..." else "PLAY", if busy then Kit.darken(C.green, 0.3) else C.green)
			else
				card.button.set("LOCKED", C.grey)
			end
			if card.button.icon then
				Kit.setIcon(card.button.icon, if open then "play" else "lock")
			end
		end
	end

	local function layoutCard(card: any, x: number, y: number, width: number, height: number)
		place(card.outer, x, y, width, height)
		local w, h = width - 10, height - 10
		local roomy = h > 420
		local gap = if roomy then 10 else 6
		local at = h - 7
		local function up(object: GuiObject, tall: number, left: number, right: number)
			at -= tall
			place(object, left, at, w - left - right, tall)
			at -= gap
		end
		up(card.button.root, if roomy then 64 else 50, 7, 7)
		local tileGap = 8
		local tileWidth = (w - 14 - 3 * tileGap) / 4
		local tileHeight = if roomy then 82 else 66
		at -= tileHeight
		for i, boss in card.bosses do
			place(boss.tile, 7 + (i - 1) * (tileWidth + tileGap), at, tileWidth, tileHeight)
			local size = math.min(tileHeight - 14, tileWidth + 4)
			boss.face.Size = UDim2.fromOffset(size, size)
		end
		at -= gap + 2
		up(card.bar.root, if roomy then 32 else 27, 26, 9)
		local bar = card.bar.root
		card.trophy.Position = UDim2.fromOffset(24, bar.Position.Y.Offset + bar.Size.Y.Offset / 2 - 2)
		card.trophy.Size = UDim2.fromOffset(if roomy then 50 else 42, if roomy then 50 else 42)
		up(card.goal, if roomy then 24 else 21, 8, 8)
		-- Zysk pod obrazkiem, nazwa zachodzi na jego dolną krawędź.
		at += gap - 3
		up(card.cash, if roomy then 32 else 26, 8, 8)
		local nameHeight = if roomy then 42 else 34
		local heroHeight = at + (if roomy then 6 else 3) - 6
		place(card.hero, 6, 6, w - 12, heroHeight)
		place(card.name, 10, 6 + heroHeight - nameHeight - 2, w - 20, nameHeight)
		local size = math.min(100, heroHeight - nameHeight + 6)
		card.lock.Position, card.lock.Size = UDim2.fromOffset(w / 2, 6 + (heroHeight - nameHeight) / 2 + 3), UDim2.fromOffset(size, size)
	end

	local function layout(space: Kit.Space)
		local width = window.width
		local portrait = width < 700
		if portrait then
			-- Telefon pionowo: okno na prawie całą wysokość, żeby było mniej przewijania.
			local full = math.min(space.height - 40, 1440)
			window.height += full - window.root.Size.Y.Offset
			window.root.Size = UDim2.fromOffset(width, full)
			window.title.Size = UDim2.fromOffset(width - 160, 42)
		end
		local height = window.height
		local pad = if space.compact then 10 else 16
		scroll.Size = UDim2.fromScale(1, 1)
		if portrait then
			for i, card in cards do
				layoutCard(card, pad, pad + (i - 1) * 452, width - 2 * pad - 10, 438)
			end
			scroll.CanvasSize = UDim2.fromOffset(0, pad + #cards * 452)
		else
			local gap = 14
			local cardWidth = (width - 2 * pad - gap * (#cards - 1)) / #cards
			for i, card in cards do
				layoutCard(card, pad + (i - 1) * (cardWidth + gap), pad, cardWidth, height - 2 * pad)
			end
			scroll.CanvasSize = UDim2.new()
		end
		scroll.ScrollingEnabled = portrait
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

return { title = "Choose Arena", icon = "portal", color = C.purple, width = 1080, height = 600, build = build } :: App.Panel
