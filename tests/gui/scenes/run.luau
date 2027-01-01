-- Runda: zwykła fala, boss, mało życia z drużyną, śmierć, potwierdzenie wyjścia, banery.
local World = require("../../roblox/world")

local function begin(ctx, changes)
	local attributes = {
		Arena = "City", Wave = 24, WaveKills = 15, WaveNeed = 24, Boss = "", BossHp = 0, Paused = false, Hp = 186, MaxHp = 240, Level = 12, Xp = 31, XpNeed = 62,
		Kills = 412, RespawnIn = 0, RunMoney = 1830, Lv_damage = 3, Lv_rate = 2, Lv_blades = 1, Lv_crit = 5,
	}
	for name, value in changes or {} do
		attributes[name] = value
	end
	ctx.set(attributes)
	ctx.set({ Phase = attributes.Phase or "Playing" })
	ctx.wait(0.6)
end
local function mates(ctx, list)
	for i, changes in list do
		local mate = World.join("Teammate" .. i)
		changes.Arena = "City"
		World.on(World.server, function()
			for name, value in changes do
				mate.player:SetAttribute(name, value)
			end
		end)
	end
end

return {
	run = {
		background = "run", settle = 0.75,
		run = function(ctx)
			begin(ctx)
			ctx.wait(1)
			ctx.set({ RunMoney = 1884, WaveKills = 17, Kills = 414 })
		end,
	},
	runBoss = {
		background = "run", settle = 0.3,
		run = function(ctx)
			begin(ctx, { Wave = 75, WaveKills = 0, WaveNeed = 1, Boss = "Plague", BossHp = 0.8, Hp = 11873, MaxHp = 24500, Level = 48, RunMoney = 1.24e6, Kills = 3120 })
			ctx.wait(1)
			ctx.set({ BossHp = 0.62 })
		end,
	},
	runFull = {
		background = "run",
		run = function(ctx)
			local all = { Wave = 137, Hp = 31, MaxHp = 240, Paused = true, Level = 104, Kills = 24130, RunMoney = 633.4e6 }
			for i, id in { "damage", "rate", "reach", "crit", "bolts", "pierce", "blades", "aura", "hp", "regen", "lifesteal", "speed", "pickup" } do
				all["Lv_" .. id] = i % 6 + 1
			end
			mates(ctx, { { Phase = "Playing", Hp = 80, MaxHp = 100 }, { Phase = "Playing", Hp = 30, MaxHp = 140 }, { Phase = "Dead", Hp = 0, MaxHp = 100, RespawnIn = 23 } })
			begin(ctx, all)
		end,
	},
	runDead = {
		background = "run",
		run = function(ctx)
			begin(ctx, { Phase = "Dead", RespawnIn = 23, Hp = 0 })
		end,
	},
	runExit = {
		background = "run",
		run = function(ctx)
			begin(ctx)
			ctx.click("RunHud.Exit")
			assert(ctx.player:GetAttribute("UiOpen") == true, "okno wyjścia ma zwolnić kursor")
			ctx.click("ExitDialog.Stay")
			assert(ctx.player:GetAttribute("UiOpen") == false and not ctx.find("Confirm"), "Keep fighting zamyka okno")
			ctx.click("RunHud.Exit")
		end,
	},
	-- Oferta w trakcie pytania o wyjście: karty zostają same, a kursor dalej wolny.
	runExitOffer = {
		background = "run",
		run = function(ctx)
			begin(ctx)
			ctx.click("RunHud.Exit")
			ctx.event("Offer", 1, { "damage", "bolts", "speed" })
			ctx.wait(0.5)
			assert(not ctx.find("Confirm"), "oferta ma zamknąć pytanie o wyjście")
			assert(ctx.player:GetAttribute("UiOpen") == true, "karty mają trzymać kursor")
		end,
	},
	-- Awans w trakcie ruchu paska XP: stary ruch nie może nadpisać nowej wartości.
	runLevelBar = {
		background = "run",
		run = function(ctx)
			begin(ctx, { Xp = 40 })
			ctx.set({ Xp = 60 })
			ctx.wait(0.1)
			ctx.set({ Xp = 3 })
			ctx.wait(0.5)
			local fill = ctx.find("Xp").Fill.Size.X.Scale
			assert(math.abs(fill - 3 / 62) < 0.01, `pasek XP pokazuje {fill}`)
		end,
	},
	runWave = {
		background = "run", settle = 0.6,
		run = function(ctx)
			begin(ctx)
			ctx.event("Fx", { wave = 24 })
		end,
	},
	runBest = {
		background = "run", settle = 0.6,
		run = function(ctx)
			begin(ctx, { Wave = 65 })
			ctx.event("Fx", { wave = 65 })
		end,
	},
	runBossWave = {
		background = "run", settle = 0.6,
		run = function(ctx)
			begin(ctx, { Wave = 25, WaveNeed = 1, WaveKills = 0, Boss = "Butcher", BossHp = 1 })
			ctx.event("Fx", { wave = 25 })
		end,
	},
	-- Intro bossa zabiera cały HUD i oddaje go później; powrót do lobby chowa wszystko.
	runCinematic = {
		background = "run",
		run = function(ctx)
			begin(ctx)
			ctx.set({ Cinematic = true })
			assert(not ctx.find("RunHud").Root.Visible, "HUD ma zniknąć na intro")
			ctx.set({ Cinematic = false })
			assert(ctx.find("RunHud").Root.Visible, "HUD ma wrócić po intro")
			ctx.click("RunHud.Exit")
			ctx.click("ExitDialog.Leave")
			ctx.wait(0.5)
			ctx.set({ Phase = "Lobby", Arena = "" })
			assert(not ctx.find("RunHud").Root.Visible and not ctx.find("Confirm") and ctx.player:GetAttribute("UiOpen") == false, "po wyjściu czysty ekran")
			assert(ctx.find("LobbyHud").Root.Visible, "lobby widoczne")
		end,
	},
}
