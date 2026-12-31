-- Sceny podglądu, po jednym pliku na część GUI: tests/gui/scenes/<plik>.luau zwraca
-- { nazwa = { background = "lobby" | "run", settle = sekundy?, run = function(ctx) end } }.
local all = {}
for _, list in {
	require("./scenes/kit"),
	require("./scenes/lobby"),
	require("./scenes/run"),
	require("./scenes/cards"),
	require("./scenes/shop"),
	require("./scenes/gear"),
	require("./scenes/upgrades"),
} do
	for name, scene in list :: any do
		all[name] = scene
	end
end
return all
