"""Skleja ikony w arkusze 1024x1024 do wgrania w Roblox i zapisuje src/client/gui/IconMap.luau."""
import glob, os
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); I=os.path.join(H,"..","icons"); S=os.path.join(H,"..","sheets")
names=sorted(os.path.basename(p)[:-4] for p in glob.glob(I+"/*.png") if "arena_" not in p)
# Nowsze ikony na końcu, żeby wgrane już arkusze 1-4 się nie zmieniły.
late=[n for n in names if n.startswith("item_") or n=="up_might"]; names=[n for n in names if n not in late]
names+=[None]*(-len(names)%16)+late
rows=[]
for k in range(0,len(names),16):
    s=Image.new("RGBA",(1024,1024),(0,0,0,0))
    for i,n in enumerate(names[k:k+16]):
        if not n: continue
        x,y=i%4*256,i//4*256; s.paste(Image.open(f"{I}/{n}.png").convert("RGBA").resize((252,252),Image.LANCZOS),(x+2,y+2))
        rows.append(f'\t{n} = {{ "icons{k//16+1}", {x}, {y}, 256, 256 }},')
    s.save(f"{S}/icons{k//16+1}.png",optimize=True)
s=Image.new("RGB",(1024,1024))
for i,n in enumerate(["City","Frost","Inferno"]):
    s.paste(Image.open(f"{I}/arena_{n}.png").convert("RGB").resize((600,338),Image.LANCZOS),(0,i*341)); rows.append(f'\tarena_{n} = {{ "arenas", 0, {i*341}, 600, 338 }},')
s.save(f"{S}/arenas.png",optimize=True)
open(os.path.join(H,"../../../src/client/gui/IconMap.luau"),"w").write("--!strict\n-- Plik tworzy assets/gui/src/pack.py. Nie zmieniaj ręcznie.\nreturn {\n"+"\n".join(rows)+"\n} :: { [string]: { any } }\n")
