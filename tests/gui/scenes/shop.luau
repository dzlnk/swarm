-- Sklep za Robuxy. Atrapa Roblox nie zna PolicyService ani GetProductInfoAsync, więc podstawiamy je tutaj;
-- w samej grze nie ma żadnego obejścia zasad.
local R = require("@lune/roblox")
local Vector2 = R.Vector2
local I = require("../../roblox/instance")

local function services(restricted: boolean?, prices: { [number]: number }?)
	I.methods.PolicyService = if restricted == nil
		then nil
		else {
			GetPolicyInfoForPlayerAsync = function()
				return { ArePaidRandomItemsRestricted = restricted }
			end,
		}
	I.methods.MarketplaceService = if prices
		then {
			GetProductInfoAsync = function(_, id)
				return { PriceInRobux = prices[id] }
			end,
		}
		else nil
end
-- Udaje, że produkty istnieją już na koncie Roblox.
local function live(ctx)
	local World = require("../../roblox/world")
	local shared = ctx.client.game:GetService("ReplicatedStorage").Shared
	for i, product in World.require(ctx.client, shared.Products).Order do
		product.id = 1000 + i
	end
end
local function scroll(ctx, y)
	ctx.wait(0.3)
	ctx.find("ShopScroll").CanvasPosition = Vector2.new(0, y)
end
local FRESH = { swords = { wood = true }, armors = { cloth = true }, boosts = {} }

return {
	-- Tak jak dziś: wszystko "Soon", gracz ma już cały Starter Pack.
	shop = {
		run = function(ctx)
			services(false)
			ctx.open("RobuxShop")
			ctx.wait(0.3)
			ctx.click("RobuxShop.Buy_hunter")
		end,
	},
	-- Produkty działają; Legend ma w Roblox inną cenę niż w pliku.
	shop_live = {
		run = function(ctx)
			services(false, { [1009] = 1299 })
			live(ctx)
			ctx.profile(FRESH)
			ctx.open("RobuxShop")
			ctx.wait(0.5)
			ctx.click("RobuxShop.Buy_hunter")
			ctx.wait(0.03)
			assert(not ctx.find("Buy_hunter").Active, "przycisk powinien być zablokowany w trakcie zakupu")
			ctx.wait(0.5)
			assert(ctx.find("Buy_hunter").Active, "przycisk powinien wrócić po zakupie")
			assert(ctx.find("Buy_legend").Face.Price.Text == "1,299", "cena powinna pochodzić z Roblox")
		end,
	},
	-- Gracz ma jedną rzecz z paczki; zmiana profilu przy otwartym oknie.
	shop_part = {
		run = function(ctx)
			services(false)
			live(ctx)
			ctx.profile(FRESH)
			ctx.open("RobuxShop")
			ctx.wait(0.3)
			ctx.profile({ swords = { wood = true, steel = true }, armors = { cloth = true, crystal = true } })
		end,
	},
	shop_boosts = {
		run = function(ctx)
			services(false)
			ctx.profile({ boosts = { money2 = 754, luck2 = 5025 } })
			ctx.open("RobuxShop")
			ctx.wait(0.3)
			ctx.click("RobuxShop.Tab_boosts")
		end,
	},
	shop_cash = {
		run = function(ctx)
			services(false)
			live(ctx)
			ctx.open("RobuxShop")
			ctx.wait(0.3)
			ctx.click("RobuxShop.Tab_money")
		end,
	},
	shop_odds = {
		run = function(ctx)
			services(false)
			ctx.profile({ perma = { money = 6, exp = 3, luck = 7, power = 4, health = 50 } })
			ctx.open("RobuxShop")
			ctx.wait(0.3)
			ctx.click("RobuxShop.PackOdds")
		end,
	},
	-- Ze szczegółów wracamy do sklepu; zamykanie okna nie zostawia połączeń.
	shop_close = {
		run = function(ctx)
			local World = require("../../roblox/world")
			services(false)
			local counts = {}
			for i = 1, 3 do
				ctx.open("RobuxShop")
				ctx.wait(0.4)
				ctx.click("RobuxShop.ViewOdds")
				assert(ctx.find("Odds").Visible and not ctx.find("ShopScroll").Visible)
				ctx.click("RobuxShop.Back")
				assert(not ctx.find("Odds").Visible and ctx.find("ShopScroll").Visible)
				ctx.click("RobuxShop.Close")
				ctx.wait(1)
				assert(not ctx.find("ShopScroll"))
				counts[i] = World.count(ctx.client)
				ctx.profile({ money = 100 * i })
			end
			assert(counts[2].connections == counts[3].connections, "okno zostawia połączenia")
			ctx.open("RobuxShop")
		end,
	},
	-- Zasady niedostępne (błąd): bez 2x Luck i Hunter Pack.
	shop_restricted = {
		run = function(ctx)
			services(nil)
			ctx.open("RobuxShop")
			ctx.wait(0.3)
			assert(not ctx.find("Product_luck2").Visible and not ctx.find("Product_hunter").Visible and not ctx.find("PackOdds").Visible)
		end,
	},
	shop_restricted_boosts = {
		run = function(ctx)
			services(true)
			ctx.open("RobuxShop")
			scroll(ctx, 470)
		end,
	},
}
