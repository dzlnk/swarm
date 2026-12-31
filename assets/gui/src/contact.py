"""python3 contact.py plik.png nazwa... — podgląd ikon na jednym obrazku."""
import sys, os
from PIL import Image
d=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","icons"); n=sys.argv[2:]; c=min(6,len(n)); r=-(-len(n)//c)
s=Image.new("RGBA",(c*200,r*200),(70,140,220,255))
for i,x in enumerate(n):
    im=Image.open(f"{d}/{x}.png").convert("RGBA").resize((200,200)); s.alpha_composite(im,(i%c*200,i//c*200))
s.save(sys.argv[1])
