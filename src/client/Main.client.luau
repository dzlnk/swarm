--!strict
for _, name in { "CameraRig", "EnemyRenderer", "WeaponFx", "Hud", "UpgradeCards" } do
	-- Osobne wątki: błąd w jednym module nie zabiera graczowi pozostałych.
	task.spawn(function()
		(require :: any)(script.Parent:WaitForChild(name)).start()
	end)
end
