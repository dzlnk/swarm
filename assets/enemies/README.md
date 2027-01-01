# Enemies: sculpting, textures and animation in code

`src/sdf.py` shapes and patterns, `src/kit.py` segments, meshing, baking, clips, previews. One file per enemy, `src/<key lowercase>.py`; `src/walker.py` is the reference for quality and structure. Read all three before you start.

Run with Blender's Python module (`pip install bpy scikit-image fast-simplification numba pillow scipy`; here: `/tmp/bv/bin/python`):

    python walker.py draft               quick look: half resolution, many triangles, rough colour edges
    python walker.py build walk attack   final meshes and textures, plus strips of those clips
    python walker.py anim walk           only clips, reuses the last build (seconds)

Pictures land in `preview/<Key>.png` and `preview/<Key>_<clip>.png`, data in `out/<Key>/`.

## Conventions
- Studs, Y up, feet at Y = 0, faces -Z, its RIGHT hand is +X. Rest pose: arms hanging, legs straight.
- Root segment is `Torso` (parent None), pivot at the hips. Legs are children of Torso, so when the torso leans, counter-rotate the legs to keep the feet on the ground, and use the root's position offsets (px, py, pz) for bob and falls.
- Rotation order is CFrame.fromOrientation(rx, ry, rz). +rx swings a hanging limb FORWARD (arms at +80 = classic zombie) and tips a head UP. A forward lean of the torso is NEGATIVE rx. +rz on the right arm lifts it sideways, away from the body; the left arm uses -rz. +ry turns left.
- Overlap neighbouring segments at joints (ball shapes) so that no gap opens in extreme poses.
- `s.add(shape, colour, k)`: k is the blend radius. Big soft k for flesh, ~0.02 for clothes, armour, teeth. `cut` carves and paints the inside.
- Glow segments (`glow='#hex'`) are flat Neon parts: eyes, lava cracks, runes, magic. They need their own segment, attached to the parent they sit on (`pivot` anywhere), and must stick out slightly from the surface. Few and strong.
- `variants` not needed unless you want them.

## Look: chunky, rounded, saturated, premium simulator style
Strong silhouette that reads at 60 studs, large head and hands, clear 60/30/10 palette, one asymmetric feature, real design ideas (clothes, straps, buckles, wounds, teeth, props), not just coloured blobs. Shapes carry the detail; use paint for dirt, spots, patterns. Cartoon horror: small wounds and exposed ribs or brain are fine, no realistic gore, no blood sprays. Original designs, no copies of existing characters. The player sees them from close behind at eye height, bosses from below.

## Budgets
- Regular: 8 to 10 segments including one glow, 2,500 to 3,200 triangles in all, atlas 1024.
- Boss: 14 to 24 segments including glows, 14,000 to 20,000 triangles, no single segment over 9,000, `atlas=0/1` pages of 1024 each (head and torso on one page, the rest on the other).
- Boss body no wider than 14 studs at ground level in the walk pose (arms, wings and weapons may be wider above 8 studs).
- Height (top of the model) within 5% of `height` in `src/shared/Config.luau`.

## Clips
Regular: `idle` (loop, 2-3 s), `walk` (loop), `attack` (0.7-0.9 s, event `hit`), `hit` (0.3 s), `death` (1.1-1.4 s, event `fall`; ends sunk under the ground), `spawn` (0.9 s, climbs out of the ground from fully below; event `burst`).
Bosses also: `roar` (2 s, event `roar`), `slam` (event `hit` at 1.0-1.3 s, total about 2.2 s), `charge` (a wind-up of ~1 s, then the rushing pose held to the end; event `hit` at the start of the rush), `rain` (cast to the sky, event `hit` when it releases, ~2.2 s), `summon` (~2.2 s, event `hit`), `intro` (exactly 7.0 s, below), `death` 2.5-3 s with a heavy collapse. Make every one of these for every boss, also when Config lists fewer attacks for it.
All non-looping clips start and end in the idle pose (first idle key), except death (and charge, which holds). Feet must not slide or sink noticeably: walk stride should match speed (Config speed x clip length = distance of the full cycle, roughly).
Principles: anticipation, fast strike, overshoot, settle; hips lead, then torso, then arms, then hands and props 2-3 frames later (bosses 5-8 frames). Giants are slow to start and slow to stop. Asymmetry everywhere; no mirrored mechanical swings.

### Boss intro beats (the camera, light and particles follow this fixed timeline)
0.0-0.8 not visible yet, or a still silhouette (fully below ground, far above, or crouched with head down). 0.8-2.6 rises, lands or slowly stands up, power gathering, head still low. 2.6-3.2 coils: tense, everything stops, pose held still from 2.9. 3.2-3.35 explodes into its strongest silhouette. 3.35-4.2 the roar, trembling with power. 4.2-5.8 signature move that shows its weapon or power. 5.8-7.0 settles into a menacing hero pose, last 0.3 s blends to idle.
Events: any of `rise`, `land`, `step`, `whoosh`, `burst` (must be 3.2), `roar` (3.35), `signature` (the impact moment) as they fit.
