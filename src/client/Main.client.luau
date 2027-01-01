--!strict
for _, name in { "Data", "Audio", "ArenaView", "CameraRig", "SeeThrough", "GearView", "EnemyRenderer", "WeaponFx", "LobbyPads" } do
	-- Osobne wątki: błąd w jednym module nie zabiera graczowi pozostałych.
	task.spawn(function()
		(require :: any)(script.Parent:WaitForChild(name)).start()
	end)
end
task.spawn(function()
	(require :: any)(script.Parent:WaitForChild("gui"):WaitForChild("App")).start()
end)
