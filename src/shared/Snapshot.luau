--!strict
-- Pozycje wrogów spakowane do bufora: 4 bajty numeru + 8 bajtów na wroga.
local Snapshot = {}

export type Entry = { id: number, kind: number, health: number, x: number, z: number }

local SCALE = 100

function Snapshot.write(
	sequence: number,
	enemies: { { id: number, def: { id: number }, hp: number, maxHp: number, x: number, z: number } }
): buffer
	local data = buffer.create(4 + 8 * #enemies)
	buffer.writeu32(data, 0, sequence)
	for i, enemy in enemies do
		local at = 4 + (i - 1) * 8
		buffer.writeu16(data, at, enemy.id)
		buffer.writeu8(data, at + 2, enemy.def.id)
		buffer.writeu8(data, at + 3, math.clamp(math.ceil(enemy.hp / enemy.maxHp * 255), 0, 255))
		buffer.writei16(data, at + 4, math.round(enemy.x * SCALE))
		buffer.writei16(data, at + 6, math.round(enemy.z * SCALE))
	end
	return data
end

function Snapshot.read(data: buffer): (number, { Entry })
	local entries = {}
	for at = 4, buffer.len(data) - 8, 8 do
		table.insert(entries, {
			id = buffer.readu16(data, at),
			kind = buffer.readu8(data, at + 2),
			health = buffer.readu8(data, at + 3) / 255,
			x = buffer.readi16(data, at + 4) / SCALE,
			z = buffer.readi16(data, at + 6) / SCALE,
		})
	end
	return buffer.readu32(data, 0), entries
end

return Snapshot
