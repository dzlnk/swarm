# Lobby and arenas

| File | What | Where |
| --- | --- | --- |
| `Lobby.rbxmx` | studded simulator lobby | centre (0, 0, 600) |
| `arenas/City.rbxmx` | abandoned city | origin (0, 0, 0) |
| `arenas/Frost.rbxmx` | ice fortress and frozen harbour | origin (1000, 0, 0) |
| `arenas/Inferno.rbxmx` | volcano fortress | origin (2000, 0, 0) |

Ground top is Y = 0. Only Parts, lights, particles and text signs, no scripts. Names and attributes follow `docs/KONTRAKT.md`; lighting is in `src/shared/Looks.luau`.
`textures/` holds the original stud, plank and tile textures for the MaterialVariants `Studs`, `Planks` and `Tiles` (`make_textures.py` draws them).

## Editing in Blender

Open `blender/<place>.blend`, move, scale, rotate, copy or delete objects, save, then run in `blender/`:

    blender -b lobby.blend --python export.py -- Lobby

Keep the custom properties on objects: the export reads material, colour, collision and attributes from them.
`build.py [City Frost Inferno Lobby]` rebuilds the .blend files from `pieces/` and overwrites edits made by hand.
`check.py` checks lots, part limits and narrow gaps, and renders views from the game camera.
