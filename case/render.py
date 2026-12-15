"""Render Pepper with Mitsuba 3.9 (scalar_rgb), Pillow, NumPy and Shapely."""
from collections import defaultdict
import mitsuba as mi
from PIL import Image,ImageFont,ImageDraw
import numpy as np
from build import out, pos, W,H,sx,sy
from shapely.geometry import box
from math import sin,cos,radians
import sys
mi.set_variant("scalar_rgb")
T=mi.ScalarTransform4f
def rgb(v):return dict(type='rgb',value=list(v))
def matte(c):
    return dict(type='diffuse',reflectance=rgb((np.array(c)/255)**2.2))
meshes=defaultdict(list)
def face(c,*p):
    for i in range(1,len(p)-1):
        meshes[tuple(c)].append([p[0],p[i],p[i+1]])
def ring(x,y,w,h,r,z):
    return np.array([(u,v,z) for u,v in box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=10).exterior.coords])
def rect(x,y,w,h,r,z,col):
    face(col,*ring(x,y,w,h,r,z)[:-1])
def shell(name,color):
    raw=(out/f'pepper-{name}.stl').read_bytes()
    m=np.ndarray((len(raw[84:])//50,3,3),'<f4',raw,96,(50,12,4)).astype(float)
    m[:,:,0]-=5
    if name=='base':
        m[:,:,1]=H+5-m[:,:,1]
    else:
        m[:,:,1]-=5
        m[:,:,2]=28.6-m[:,:,2]
    meshes[tuple(color)].extend(m)
def block(x,y,z,w,d,h,c):
    a,b=x-w/2,x+w/2
    l,r=y-d/2,y+d/2
    u=z+h/2
    v=z-h/2
    face(c,(a,l,u),(a,r,u),(b,r,u),(b,l,u))
    face(c,(a,l,v),(b,l,v),(b,r,v),(a,r,v))
    for p,q in [((a,l),(b,l)),((b,l),(b,r)),((b,r),(a,r)),((a,r),(a,l))]:
        face(c,(*p,v),(*p,u),(*q,u),(*q,v))
def slider():
    block(sx-2.5,sy,7.5,5,19,5,[39,43,47])
    block(sx+2.55,sy+1.6,7.5,5.1,3.2,3,[192,105,47])
    for j in range(-2,3):block(sx+5.15,sy+1.6+j*.61,7.5,.15,.25,2.85,[240,165,83])
cyan=[161,247,254]
ox,oy=pos('J1')
def oled():
    block(ox,oy,27.7,38,11.9,2.6,[33,43,47])
    block(ox+2,oy,29.15,28,10,.3,[8,17,26])
    def indicator(x,y,w,h,filled):
        if filled:rect(x,y,w,h,.1,29.36,cyan)
        else:
            for sign in (-1,1):
                rect(x,y+sign*(h/2-.085),w,.17,.07,29.36,cyan)
                rect(x+sign*(w/2-.085),y,.17,h-.34,.07,29.36,cyan)
    for k in range(20):
        if k not in (7,15,17):indicator(ox-9.2+3.6*(k%4),oy-2.6+1.3*(k//4),3,1,k==10)
    for j in [0,1]:indicator(ox+9,oy-1.6+j*3,5.6,1.65,j)
    for j in range(4):rect(ox-17,oy-3.81+j*2.54,1.45,1.45,.67,29.5,[145,154,146])
labels=['Num','/','×','−','7','8','9','4','5','6','+','1','2','3','0','.','Enter']
palette=np.array([[195,231,188],[154,211,162],[105,187,139],[61,151,115],[36,115,95]])
def key(i,stem=True):
    x,y=pos(f'SW{i}')
    w=37.1 if i==15 else 18.1
    h=37.1 if i in (11,17) else 18.1
    row=round((y-32.385)/19.05)
    c=palette[row]
    if i in (11,17):c=np.array([29,99,81])
    top=[40,39,38,38.5,39.4][row]
    base=29.2
    if stem: block(x,y,27,13,13,5,[30,33,34])
    rings=[(0,base,1.15),(.28,base+.5,1.18),(2.24,top-1,1.54),(2.45,top-.48,1.64),(2.72,top-.16,1.7),(3.1,top,1.78)]
    prev=None
    for j,(d,z,rad) in enumerate(rings):
        cur=ring(x,y,w-2*d,h-2*d,rad,z)
        if prev is not None:
            for a,b,g,f in zip(prev,prev[1:],cur[1:],cur):
                face(c,a,b,g,f)
        prev=cur
    for t in np.linspace(.05,1,16):
        cur=ring(x,y,w-6.2-t*4,h-6.2-t*2,1.78-t,top-.46*sin(t*1.57))
        for a,b,g,f in zip(prev,prev[1:],cur[1:],cur): face(c,a,b,g,f)
        prev=cur
    face(c,*cur[:-1])
    label=labels[i-1]
    ink=[245,250,220] if row>=2 or i in (11,17) else [18,63,54]
    img=Image.new('L',(220,60))
    ImageDraw.Draw(img).text((110,29),label,fill=255,font=ImageFont.truetype('arialbd.ttf',42 if len(label)>1 else 52),anchor='mm')
    def at(u,v):
        zz=top-2.9-(v-30)*.061
        yy=y+h/2-2.24+1.96*(top-1-zz)/(top-base-1.5)+.08
        return (x+(u-110)*.061,yy,zz)
    for v,line in enumerate(np.array(img)>120):
        for a,b in np.flatnonzero(np.diff(np.r_[False,line,False])).reshape(-1,2):
            face(ink,at(a,v),at(a,v+1),at(b,v+1),at(b,v))
def add_meshes(scene):
    for j,(c,faces) in enumerate(meshes.items()):
        m=np.array(faces,np.float32)
        m[:,:,1]*=-1
        p=mi.Properties()
        p['bsdf']=mi.load_dict(matte(c))
        if list(c)==cyan:p['emitter']=mi.load_dict(dict(type='area',radiance=rgb([.4,2,3])))
        shape=mi.Mesh(str(j),len(m)*3,len(m),p)
        params=mi.traverse(shape)
        params['vertex_positions']=m.ravel()
        params['faces']=np.arange(len(m)*3,dtype=np.uint32)
        params.update()
        scene[f'mesh{j}']=shape
if __name__=='__main__':
    shell('base',[27,77,66])
    shell('bezel',[49,113,91])
    slider()
    oled()
    block(W/2,H/2,24,76.2,H,1.5,[60,69,67])
    for i in range(1,18):key(i)
    n=int(sys.argv[1]) if len(sys.argv)>1 else 1500
    spp=int(sys.argv[2]) if len(sys.argv)>2 else 192
    scene={'type':'scene','integrator':dict(type='path',max_depth=4),
           'sensor':dict(type='perspective',fov=27.8,to_world=T.look_at(origin=[177,-242,319],target=[38,-59,8],up=[0,0,1]),
                         film=dict(type='hdrfilm',width=n,height=int(n*.93)),sampler=dict(type='independent',sample_count=spp)),
           'ambient':dict(type='constant',radiance=rgb([.42,.45,.5])),
           'desk':dict(type='rectangle',to_world=T.translate([0,0,-.08])@T.scale(3000),bsdf=matte([223,219,207]))}
    for j,(loc,size,power) in enumerate([([-120,-155,260],145,3.3),([164,80,170],90,2.4)]):
        scene[f'light{j}']=dict(type='rectangle',to_world=T.look_at(origin=loc,target=[38,-60,0],up=[0,0,1])@T.scale(size),emitter=dict(type='area',radiance=rgb([power]*3)))
    add_meshes(scene)
    render=mi.render(mi.load_dict(scene))
    mi.util.write_bitmap(str(out.parent/('check.png' if n<1000 else 'assembled.png')),render)
