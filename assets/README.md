# Map and lobby

- `Map.rbxmx`: abandoned city, 300 x 300 studs, centre (0, 0, 0), ground top at Y = 0.
- `Lobby.rbxmx`: stud-brick lobby, centre (0, 0, 600), floor top at Y = 0.

Both hold only Parts, WedgeParts, PointLights and text signs. No scripts.

| Folder | Meaning |
| --- | --- |
| `Map.Obstacles` | invisible collision boxes, axis aligned |
| `Map.Spawns`, `Lobby.Spawns` | 4 player spawn markers |
| `Map.ZombieSpawns` | 16 zombie spawn markers |

Named lobby parts for the game code: `StartPad`, `PlayerPad1`..`PlayerPad4`, `ShopPad`, `LeaderboardScreen` (use its Left face).

## Editing in Blender

Open `blender/map.blend` or `blender/lobby.blend`, move, scale, rotate, copy or delete objects, save, then run in `blender/`:

    blender -b map.blend --python export.py -- Map
    blender -b lobby.blend --python export.py -- Lobby

Keep the custom properties on objects: the export reads material, colour and collision from them.
`build.py` rebuilds the .blend files from `pieces/` and overwrites edits made by hand.
`check.py` checks lots, part limits and gaps that are too narrow for bosses.
