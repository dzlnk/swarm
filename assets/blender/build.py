"""python build.py  -  [City Frost Inferno Lobby]  build the .blend files from pieces/ and export them."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, lots, check, export

for name in sys.argv[1:] or lots.PLACES:
    check.build(lots.PLACES[name])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, name.lower() + '.blend'), compress=True)
    export.export(name, os.path.dirname(HERE))
