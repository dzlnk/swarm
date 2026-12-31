--!strict
for _, name in { "CameraRig", "EnemyRenderer", "WeaponFx", "Hud", "UpgradeCards" } do
	(require :: any)(script.Parent:WaitForChild(name)).start()
end
