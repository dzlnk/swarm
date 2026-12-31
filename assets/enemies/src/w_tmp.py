import sys; from icewitch import *
from PIL import Image
if sys.argv[1]=='draft': build(m,True)
else: load(m)
I0=m.pose('idle',0); S=(250,300)
def row(c,ts,yaw=30,**k): return np.hstack([shot(m,m.pose(c,t),yaw,size=S,**{**dict(zoom=.75,center=(0,9.5,0)),**k}) for t in ts])
top=np.hstack([shot(m,I0,y,size=(500,500),zoom=z,center=c) for y,z,c in ((25,.95,(0,8.5,0)),(180,.95,(0,8.5,0)),(8,3.2,(0,12.8,0)),(-60,.95,(0,8.5,0)))])
Image.fromarray(np.vstack([top,row('intro',(1.6,2.4,2.7,3.1,3.35,3.9,5.1,6.3),pitch=-6),row('attack',(.3,.4,.5,.62))[:, :1000].repeat(1,0) if 0 else np.hstack([row('attack',(.4,.5,.62)),row('slam',(.95,1.14)),row('charge',(.95,1.5)),row('rain',(1.1,))])])).save('/tmp/w.png')
