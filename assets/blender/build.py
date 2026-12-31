"""python build.py  -  build map.blend and lobby.blend from pieces/, then export them."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, lots, check, export

for f, names in (('map', lots.MAP), ('lobby', lots.LOBBY)):
    check.build(names)
    p = os.path.join(HERE, f + '.blend')
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
    export.export(f.capitalize(), os.path.dirname(HERE))
