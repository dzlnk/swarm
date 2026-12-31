--!strict
-- Ustawienia: głośność, wstrząsy kamery i krótkie statystyki.
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")

local App = require("../App")
local Kit = require("../Kit")

local C = Kit.Color
local CENTER = Vector2.new(0.5, 0.5)
local COLOR = Color3.fromRGB(104, 126, 168)
local KNOB = 38

type Slider = { root: Frame, refresh: () -> (), flush: () -> () }

local function build(window: Kit.Window, ctx: App.Context, _panel: string)
	local Data = ctx.data
	local body = window.body
	local alive = true
	local profile: any = nil
	local connections: { RBXScriptConnection } = {}

	local function save(key: string, value: any): boolean
		local ok, reason = Data.action("setting", { key = key, value = value })
		if alive and not ok then
			Kit.sound("ui_error")
			ctx.notice("bad", reason or "Could not save this setting")
		end
		return ok
	end

	local function row(name: string, text: string): Frame
		local frame = Kit.new("Frame", { Name = name, BackgroundColor3 = C.panelLight, Parent = body })
		Kit.corner(frame, 12)
		Kit.outline(frame, 3)
		Kit.text(frame, { name = "Label", text = text, align = "Left", size = UDim2.new(0.34, -14, 0, 28), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 16, 0.5, 0) })
		return frame
	end

	local function slider(key: string, text: string, color: Color3): Slider
		local root = row(key, text)
		-- Cały pas o wysokości wiersza reaguje na dotyk; oś suwaka jest cieńsza.
		local hit = Kit.new("TextButton", { Name = "Slide", BackgroundTransparency = 1, AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -74, 0.5, 0), Size = UDim2.new(0.66, -84, 1, 0), Parent = root })
		local bar = Kit.bar(hit, { name = "Track", color = color, size = UDim2.new(1, 0, 0, 22), anchor = CENTER, position = UDim2.fromScale(0.5, 0.5), radius = 11 })
		-- Gałka chodzi w obrębie osi, więc nigdy nie wystaje.
		local rail = Kit.new("Frame", { Name = "Rail", BackgroundTransparency = 1, AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -KNOB, 1, 0), ZIndex = 3, Parent = hit })
		local knob = Kit.new("Frame", { Name = "Knob", AnchorPoint = CENTER, Size = UDim2.fromOffset(KNOB, KNOB), BackgroundColor3 = C.white, Parent = rail })
		Kit.corner(knob, KNOB // 2)
		local edge = Kit.outline(knob, 3)
		Kit.gradient(knob, C.white, Color3.fromRGB(196, 204, 224))
		local percent = Kit.text(root, { name = "Percent", size = UDim2.fromOffset(58, 26), anchor = Vector2.new(1, 0.5), position = UDim2.new(1, -8, 0.5, 0) })

		local value = 1
		local dragging: InputObject? = nil
		local dirty, version = false, 0
		local function show(new: number)
			value = math.clamp(math.round(new * 100) / 100, 0, 1)
			knob.Position = UDim2.fromScale(value, 0.5)
			-- Wypełnienie kończy się pod środkiem gałki.
			bar.fill.Size = UDim2.new(value, KNOB * (0.5 - value), 1, 0)
			bar.fill.Visible = value > 0
			percent.Text = if value <= 0 then "Off" else `{math.round(value * 100)}%`
			percent.TextColor3 = if value <= 0 then C.muted else C.white
		end
		local function refresh()
			if profile and not dragging and not dirty then
				show(profile.settings[key])
			end
		end
		local function flush()
			if not dirty then
				return
			end
			version += 1
			local mine = version
			local ok = save(key, value)
			if version ~= mine or dragging then
				return
			end
			dirty = false
			if alive then
				refresh()
				if ok then
					Kit.sound("ui_click") -- słychać od razu nową głośność
				end
			end
		end
		local function follow(input: InputObject)
			local wide = rail.AbsoluteSize.X
			if wide > 0 then
				dirty = true
				show((input.Position.X - rail.AbsolutePosition.X) / wide)
			end
		end
		hit.InputBegan:Connect(function(input)
			local kind = input.UserInputType
			if not dragging and (kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch) then
				dragging = input
				Kit.tween(knob, 0.1, { Size = UDim2.fromOffset(KNOB + 6, KNOB + 6) })
				follow(input)
			end
		end)
		table.insert(connections, UserInputService.InputChanged:Connect(function(input)
			local held = dragging
			if held and (input == held or (held.UserInputType == Enum.UserInputType.MouseButton1 and input.UserInputType == Enum.UserInputType.MouseMovement)) then
				follow(input)
			end
		end))
		table.insert(connections, UserInputService.InputEnded:Connect(function(input)
			local held = dragging
			if held and (input == held or (held.UserInputType == Enum.UserInputType.MouseButton1 and input.UserInputType == Enum.UserInputType.MouseButton1)) then
				dragging = nil
				Kit.tween(knob, 0.15, { Size = UDim2.fromOffset(KNOB, KNOB) })
				flush()
			end
		end))

		-- Pad i klawiatura: lewo/prawo zmienia o 10%, zapis chwilę po ostatnim kroku.
		hit.NextSelectionLeft, hit.NextSelectionRight = hit, hit
		hit.SelectionGained:Connect(function()
			edge.Color = C.yellow
		end)
		hit.SelectionLost:Connect(function()
			edge.Color = C.ink
		end)
		local steps = 0
		table.insert(connections, UserInputService.InputBegan:Connect(function(input)
			local code = input.KeyCode
			local direction = if code == Enum.KeyCode.DPadLeft or code == Enum.KeyCode.Left then -1 elseif code == Enum.KeyCode.DPadRight or code == Enum.KeyCode.Right then 1 else 0
			if direction == 0 or GuiService.SelectedObject ~= hit then
				return
			end
			dirty = true
			show(value + direction * 0.1)
			steps += 1
			local mine = steps
			task.delay(0.35, function()
				if alive and steps == mine and not dragging then
					flush()
				end
			end)
		end))
		show(1)
		return { root = root, refresh = refresh, flush = flush }
	end

	local music = slider("music", "Music", C.pink)
	local sfx = slider("sfx", "Sound effects", C.blue)

	-- Przełącznik wstrząsów kamery.
	local shakeRow = row("shake", "Camera shake")
	local shakeBusy = false
	local toggle = Kit.new("TextButton", { Name = "Toggle", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -12, 0.5, 0), Size = UDim2.fromOffset(104, 44), BackgroundColor3 = C.white, Parent = shakeRow })
	Kit.corner(toggle, 22)
	Kit.outline(toggle, 3)
	local toggleShade = Kit.gradient(toggle, C.grey, C.grey)
	local toggleText = Kit.text(toggle, { name = "State", size = UDim2.fromOffset(46, 26), anchor = CENTER })
	local dot = Kit.new("Frame", { Name = "Dot", AnchorPoint = CENTER, Size = UDim2.fromOffset(36, 36), BackgroundColor3 = C.white, ZIndex = 2, Parent = toggle })
	Kit.corner(dot, 18)
	Kit.outline(dot, 2.5)
	local shown: boolean? = nil
	local function showShake(on: boolean)
		if shown == on then
			return
		end
		local color = if on then C.green else C.grey
		toggleShade.Color = ColorSequence.new(Kit.darken(color, 0.15), Kit.lighten(color, 0.1))
		toggleText.Text = if on then "ON" else "OFF"
		toggleText.Position = UDim2.new(0, if on then 34 else 70, 0.5, 0)
		local goal = UDim2.new(0, if on then 82 else 22, 0.5, 0)
		if shown == nil then
			dot.Position = goal
		else
			Kit.tween(dot, 0.16, { Position = goal })
		end
		shown = on
	end
	showShake(true)
	Kit.press(toggle, function()
		if shakeBusy or not profile then
			return
		end
		shakeBusy = true
		showShake(not shown)
		save("shake", shown)
		shakeBusy = false
		if alive then
			showShake(profile.settings.shake)
		end
	end)

	local stats = {}
	for i, spec in {
		{ key = "kills", text = "Zombies killed", icon = "skull", color = C.green },
		{ key = "bossKills", text = "Bosses killed", icon = "crown", color = C.orange },
		{ key = "runs", text = "Runs played", icon = "sword", color = C.blue },
	} do
		local outer, inner = Kit.card(body, { name = spec.key, color = spec.color })
		Kit.icon(inner, spec.icon, { size = UDim2.fromOffset(52, 52), anchor = CENTER, position = UDim2.new(0, 28, 0, 24), rotation = -6, z = 2 })
		local amount = Kit.text(inner, { name = "Amount", text = "0", size = UDim2.new(1, -62, 0, 36), position = UDim2.fromOffset(54, 5), z = 3, stroke = 3 })
		Kit.text(inner, { name = "Label", text = spec.text, size = UDim2.new(1, -10, 0, 23), anchor = Vector2.new(0.5, 1), position = UDim2.new(0.5, 0, 1, -4), z = 3, stroke = 2 })
		stats[i] = { key = spec.key, outer = outer, amount = amount }
	end

	local warning = Kit.new("Frame", { Name = "NotSaved", BackgroundColor3 = Color3.fromRGB(122, 28, 38), Visible = false, Parent = body })
	Kit.corner(warning, 10)
	Kit.outline(warning, 3)
	Kit.icon(warning, "info", { size = UDim2.fromOffset(38, 38), anchor = CENTER, position = UDim2.new(0, 22, 0.5, 0), z = 2 })
	Kit.text(warning, { text = "Saving is off. This session will not be kept.", align = "Left", stroke = 2, size = UDim2.new(1, -54, 0, 23), anchor = Vector2.new(0, 0.5), position = UDim2.new(0, 46, 0.5, 0) })

	local function layout()
		local pad = 14
		local width = window.width - 2 * pad
		local unsaved = profile ~= nil and profile.saved == false
		local bottom = window.height - pad
		warning.Visible = unsaved
		local gap = if unsaved then 9 else 12
		if unsaved then
			warning.Position, warning.Size = UDim2.fromOffset(pad, bottom - 36), UDim2.fromOffset(width, 36)
			bottom -= 36 + gap
		end
		local statHeight = 88
		local each = (width - 2 * 10) / 3
		for i, stat in stats do
			stat.outer.Position, stat.outer.Size = UDim2.fromOffset(pad + (i - 1) * (each + 10), bottom - statHeight), UDim2.fromOffset(each, statHeight)
		end
		bottom -= statHeight + gap
		local tall = (bottom - pad - 2 * gap) / 3
		for i, frame in { music.root, sfx.root, shakeRow } do
			frame.Position, frame.Size = UDim2.fromOffset(pad, pad + (i - 1) * (tall + gap)), UDim2.fromOffset(width, tall)
		end
	end

	table.insert(connections, Data.onProfile(function(new)
		local savedBefore = profile and profile.saved
		profile = new
		music.refresh()
		sfx.refresh()
		if not shakeBusy then
			showShake(new.settings.shake)
		end
		for _, stat in stats do
			stat.amount.Text = Kit.short(new[stat.key] or 0)
		end
		if new.saved ~= savedBefore then
			layout()
		end
	end))
	return {
		layout = layout,
		close = function()
			alive = false
			for _, connection in connections do
				if type(connection) == "function" then
					(connection :: any)()
				else
					connection:Disconnect()
				end
			end
			-- Zamknięcie w trakcie przesuwania też zapisuje.
			task.spawn(music.flush)
			task.spawn(sfx.flush)
		end,
	}
end

return { title = "Settings", icon = "settings", color = COLOR, width = 560, height = 460, build = build } :: App.Panel
