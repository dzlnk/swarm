--!strict
-- Obrazki GUI. Po wgraniu arkuszy z assets/gui/sheets wpisz tu ich numery ("rbxassetid://...").
-- Puste pole = zapasowe emoji (ikony) albo brak wzoru (tekstury).
local IconMap = require("./IconMap")

local Icons = {}

Icons.Ids = {
	icons1 = "rbxassetid://78745237572715",
	icons2 = "rbxassetid://80676281918538",
	icons3 = "rbxassetid://74805735319712",
	icons4 = "rbxassetid://113184614600240",
	icons5 = "rbxassetid://84373589685604",
	icons6 = "rbxassetid://88513779887504",
	arenas = "rbxassetid://88695973098405",
	checker = "rbxassetid://124186000916174",
	studs = "rbxassetid://93526712009020",
	rays = "rbxassetid://127032297137681",
	glow = "rbxassetid://116849672309833",
} :: { [string]: string }

local EMOJI: { [string]: string } = {
	cash = "💵", star = "⭐", luck = "🍀", power = "💪", health = "❤️", shop = "🛒", sword = "⚔️", armor = "🛡️",
	upgrades = "⬆️", backpack = "🎒", portal = "🌀", settings = "⚙️", gift = "🎁", play = "▶️", exit = "🚪",
	skull = "💀", trophy = "🏆", lock = "🔒", check = "✅", info = "ℹ️", crown = "👑", robux = "💎",
	money2 = "💵", exp2 = "⭐", luck2 = "🍀", moneyS = "💵", moneyM = "💰", moneyL = "🏦",
	starter = "🎁", hunter = "🧪", legend = "👑", chest = "🧰", chest_open = "✨", clock = "⏰",
	potion = "🧪", medal = "🏅", revive = "❤️", people = "👥",
	up_damage = "💥", up_rate = "⚡", up_pierce = "🎯", up_blades = "🌪️", up_aura = "☣️", up_hp = "❤️",
	up_regen = "🌿", up_armor = "🛡️", up_speed = "👟", up_pickup = "🧲", up_heal = "🩹", up_reach = "⚔️", up_bolts = "🔮", up_lifesteal = "🩸", up_might = "👑", up_crit = "🎯",
}

function Icons.has(name: string): boolean
	return IconMap[name] ~= nil
end

-- Czy arkusz z tą ikoną jest już wgrany.
function Icons.ready(name: string): boolean
	local entry = IconMap[name]
	return entry ~= nil and (Icons.Ids[entry[1]] or "") ~= ""
end

function Icons.emoji(name: string): string
	return EMOJI[name] or (if string.sub(name, 1, 5) == "boss_" then "👹" else "")
end

-- Ustawia obrazek; false, gdy arkusz nie jest jeszcze wgrany.
function Icons.set(image: any, name: string): boolean
	local entry = IconMap[name]
	local id = if entry then Icons.Ids[entry[1]] else Icons.Ids[name]
	if not id or id == "" then
		image.Image = ""
		return false
	end
	image.Image = id
	if entry then
		image.ImageRectOffset = Vector2.new(entry[2], entry[3])
		image.ImageRectSize = Vector2.new(entry[4], entry[5])
	end
	return true
end

return Icons
