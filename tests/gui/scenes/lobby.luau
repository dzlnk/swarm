-- Lobby: HUD, wszystko gotowe do kupienia, nic do kupienia, odebranie prezentu, komunikaty.
return {
	lobby = { run = function() end },
	lobbyRich = {
		settle = 0.75,
		run = function(ctx)
			ctx.profile({
				money = 632.6e6, best = { City = 131, Frost = 100, Inferno = 63 }, unlocked = { City = true, Frost = true, Inferno = true }, dailyAt = ctx.client.game:GetService("Workspace"):GetServerTimeNow() - 3000,
				boosts = { money2 = 1754, exp2 = 65, luck2 = 3599 }, perma = { money = 50, exp = 40, luck = 33, power = 50, health = 50 },
			})
			ctx.wait(1.5)
			ctx.profile({ money = 633.8e6 })
		end,
	},
	lobbyNew = {
		run = function(ctx)
			ctx.profile({
				money = 0, best = { City = 0, Frost = 0, Inferno = 0 }, unlocked = { City = true }, boosts = {}, swords = { wood = true }, armors = { cloth = true },
				sword = "wood", armor = "cloth", perma = { money = 0, exp = 0, luck = 0, power = 0, health = 0 },
			})
		end,
	},
	-- Klik w prezent: +$500, licznik 20 h, drugi klik daje komunikat z czasem.
	lobbyDaily = {
		settle = 0.8,
		run = function(ctx)
			ctx.click("LobbyHud.Daily")
			ctx.wait(1)
			ctx.click("LobbyHud.Daily")
			assert(not ctx.find("Daily").Badge.Visible, "prezent powinien być odebrany")
			ctx.event("Notice", "good", "New arena unlocked: Frozen Outpost!")
			ctx.event("Notice", "bad", "Not enough money")
		end,
	},
	-- Czwarty komunikat wypycha najstarszy, powtórzony się nie dubluje; długi ma dwa wiersze.
	notices = {
		settle = 0.6,
		run = function(ctx)
			ctx.event("Notice", "info", "This one must be gone")
			ctx.event("Notice", "info", "Saving is off here. Progress lasts until you leave.")
			ctx.event("Notice", "good", "Free chest: +$1.2M and 2x Money for 10 minutes!")
			ctx.event("Notice", "bad", "Clear wave 100 in Abandoned City to unlock Frozen Outpost!")
			ctx.event("Notice", "bad", "Clear wave 100 in Abandoned City to unlock Frozen Outpost!")
		end,
	},
	-- Komunikaty same znikają.
	noticesGone = {
		run = function(ctx)
			ctx.event("Notice", "info", "Bye")
			ctx.wait(1)
			assert(ctx.find("Toast"), "komunikat ma być widoczny")
			ctx.wait(3)
			assert(not ctx.find("Toast"), "komunikat ma zniknąć po 3 s")
		end,
	},
	lobbyOpen = {
		run = function(ctx)
			ctx.click("LobbyHud.Swords")
			ctx.event("Notice", "bad", "Not enough money")
		end,
		settle = 0.8,
	},
}
