"""Mitsuba exploded assembly. Millimetres in PCB coordinates, +Z above floor."""
from render import (out,pos,W,H,sx,sy,mi,T,rgb,block,face,key,slider,shell,oled,meshes,add_meshes)
from pathlib import Path
import numpy as np
from PIL import Image
import shapely as s
from shapely.geometry import Point,box
import sys
sys.path.insert(0,str(out.parents[1]/'plate'))
from check_plate import material
from build import rx,ry,port_x

gold=(231,169,61)
dark=(34,43,48)
white=(221,223,213)
green=(21,115,94)
switches=[pos(f'SW{i}') for i in range(1,18)]
mounts=[pos(f'H{i}') for i in range(1,7)]
def slab(g,z,h,c):
    for t in s.constrained_delaunay_triangles(g).geoms:
        a,b,d=list(s.orient_polygons(t,exterior_cw=True).exterior.coords)[:3]
        face(c,(*a,z+h),(*b,z+h),(*d,z+h))
        face(c,(*d,z),(*b,z),(*a,z))
    for poly in s.get_parts(s.orient_polygons(g)):
        for path in [poly.exterior,*poly.interiors]:
            for a,b in zip(path.coords,list(path.coords)[1:]):
                face(c,(*a,z),(*a,z+h),(*b,z+h),(*b,z))
def disc(x,y,r,z,h,c,inner=0):
    g=Point(x,y).buffer(r,quad_segs=10)
    if inner:g-=Point(x,y).buffer(inner,quad_segs=10)
    slab(g,z,h,c)
def wire(points,c,r=.56):
    for a,b in zip(points,points[1:]):
        v=np.subtract(b,a)
        v=v/np.linalg.norm(v)
        u=np.cross(v,[0,0,1] if abs(v[2])<.9 else [1,0,0])
        u=u/np.linalg.norm(u)
        t=np.linspace(0,np.pi*2,15)[:,None]
        offsets=r*(u*np.cos(t)+np.cross(v,u)*np.sin(t))
        for p,q in zip(offsets,offsets[1:]):
            face(c,a+p,b+p,b+q,a+q)
def base():
    shell('base',[27,77,66])
    for x,y in mounts[1:]:
        disc(x,y,1.8,9,4,gold,1)
        disc(x,y,2.2,14,5,white,1.2)
    slider()
    for y in [sy-2.5,sy,sy+2.5]:block(69.7,y,7.5,4.4,.65,.55,gold)
    # Pouch and insulated lead exit.
    slab(box(24,56,52,81).buffer(1.5),2.65,5.8,(182,190,195))
    block(38,54,5.6,30,3.8,5.7,(240,164,45))
    block(38,81,5.6,30,2.4,5.7,(240,164,45))
    block(38,67,8.52,24,17,.12,(225,226,217))
    for y,w in [(62,16),(64,12),(69,18),(71,18),(73,11)]:
        block(28+w/2,y,8.61,w,.55,.08,(86,95,96))
    red=(224,54,36)
    wire([(43,54,6),(44,51,6),(48,49,6),(60,48,6),(64,45,7),(65,38,7.5),(69,38,7.5)],red)
    wire([(69,35.5,7.5),(65,35.5,7),(63,33,6),(62,23,5),(58,20,5),(55.425,17,6),(55.425,12.675,9.5)],red)
    wire([(39,54,6),(40,49,6),(44,47,6),(56,46,5),(60,42,5),(60,25,5),(57.425,21,5),(57.425,12.675,9.5)],(20,25,30))
    block(56.425,12.675,11.5,4,4.5,4.2,white)
def usb_socket():
    # Illustrative cross-section, axis normal to the USB wall.
    mouth=-.55972
    def profile(r):
        return box(-2.9,-.01,2.9,.01).buffer(r,quad_segs=12)
    for outline,offset,length,color in [
        (profile(1.59)-profile(1.35),0,7.35,(192,199,196)),
        (profile(1.35),5,2.35,dark),
        (box(-3.2,-.32,3.2,.32),.75,4.25,dark)]:
        start=len(meshes[color])
        slab(outline,0,length,color)
        for i in range(start,len(meshes[color])):
            meshes[color][i]=[(port_x+a,mouth+offset+c,-3.2-b) for a,b,c in meshes[color][i]]

def switch_xy(i,dx,dy):
    x,y=switches[i-1]
    return (x+dy,y-dx) if i in (11,17) else (x+dx,y+dy)

def switch_block(i,dx,dy,z,w,d,h,c):
    if i in (11,17): w,d=d,w
    block(*switch_xy(i,dx,dy),z,w,d,h,c)

def board(flush=False):
    drills=[Point(x,y).buffer(1.1) for x,y in mounts]
    for i in range(1,18):
        for dx,dy,r in [(0,0,2),(-3.81,-2.54,1.525),(2.54,-5.08,1.525)]:
            drills.append(Point(*switch_xy(i,dx,dy)).buffer(r,quad_segs=9))
        switch_block(i,-.6,-3.85,-1.2,11.3,3.9,2.4,dark)
        switch_block(i,-4.1,-2.6,-1.2,4,3.7,2.4,dark)
        for dx,dy in [(-7.085,-2.54),(5.842,-5.08)]:
            switch_block(i,dx,dy,-.27,2.55,2.5,.54,gold)
        for dx,dy in [(-3.81,-2.54),(2.54,-5.08)]:
            disc(*switch_xy(i,dx,dy),1.48,-2.52,.1,gold,.78)
    slab(box(0,0,W,H)-s.union_all(drills),0,1.6,green)
    for i in range(1,18):
        x,y=pos(f'D{i}')
        block(x,y,-.6,1.6,3,1.2,dark)
        for dy in (-1.65,1.65):block(x,y+dy,-.25,1.4,.75,.5,(170,177,177))
    for name in ['C1','C2','C3']:
        x,y=pos(name)
        block(x,y,-.65,2,1.25,1.3,(189,153,95))
    x,y=pos('U1')
    block(x,y,-.8,17.8,21,1.6,(26,49,62))
    block(x,y+1,-2.1,11,10,1.4,(175,185,188))
    usb_socket()
    block(rx,ry,-1.62,1.6,2.6,.44,(203,195,163))
    disc(rx,ry,.5,-1.93,.09,(240,116,43))
    block(x+1.804725,y+9.402401,-1.92,3.2,1.6,1.04,(197,203,202))
    for j in range(7):
        for dx in [-8.1,8.1]:block(x+dx,y+2.54*(j-3),-1.42,1.7,1,.25,gold)
    jx,jy=pos('J2')
    block(jx,jy+1.75,-.5,7.95,5,1,white)
    for dx in [-3.45,3.45]:block(jx+dx,jy+1.75,-3.8,1.05,5,5.6,white)
    for dy in [-.42,3.92]:block(jx,jy+dy,-3.8,6.1,.65,5.6,white)
    for dx in [-1,1]:block(jx+dx,jy+1.75,-3.2,.5,.5,4.4,gold)
    for j in range(4):
        y=11.425+2.54*(j-1.5)
        if flush:
            block(32.425,y,3.55,.55,.55,3.9,gold)
        else:
            block(32.425,y,5.65,2.5,2.5,8.1,dark)
            block(32.425,y,9.73,1.2,1.2,.12,gold)
        disc(32.425,y,.85,-1.1,1.1,(182,187,190))

def plate():
    slab(s.affinity.affine_transform(material,[1,0,0,-1,0,H]),0,1.5,(174,186,188))
    for x,y in mounts[1:]:
        disc(x,y,2,-7,3.5,white,1.1)
        disc(x,y,1,-1,16,(128,140,145))
        disc(x,y,1.95,15,1.3,(178,185,188))
        block(x,y,16.31,2.4,.4,.06,dark)
        block(x,y,16.31,.4,2.4,.06,dark)
def mx():
    for i,(x,y) in enumerate(switches,1):
        block(x,y,0,13.8,13.8,4,dark)
        block(x,y,2.45,15.4,15.4,1,(75,82,84))
        block(x,y,4.45,13,13,3,(168,186,183))
        block(x,y,6.35,10,10,.9,(117,138,138))
        for w,h in [(4.2,1.35),(1.35,4.2)]:block(x,y,8.25,w,h,3.7,(226,48,46))
        disc(x,y,1.9,-5,3,dark)
        for dx,dy in [(-3.81,-2.54),(2.54,-5.08)]:switch_block(i,dx,dy,-3.7,.6,.35,4,gold)
        if i in (11,15,17):
            dx,dy=(11.9,0) if i==15 else (0,11.9)
            for k in (-1,1):
                block(x+k*dx,y+k*dy,2,5.8 if dx else 10,10 if dx else 5.8,9,dark)
                block(x+k*dx,y+k*dy,8,4,4,3,(80,92,93))
            wire([(x-dx+dy*.43,y-dy+dx*.43,-1),(x+dx+dy*.43,y+dy+dx*.43,-1)],white)
def bezel():
    shell('bezel',[49,113,91])
    oled()
def caps():
    for i in range(1,18):key(i,False)
cache=out.parent/'.layers'
cache.mkdir(exist_ok=True)
def layer(name,func,z,detail=False,invert=False):
    meshes.clear()
    func()
    if invert:
        for c,ts in meshes.items():
            meshes[c]=np.array(ts)*[-1,1,-1]+[W,0,0]
    target=np.array([W/2,-H/2,z])
    eye=np.array([0,-.001,1]) if detail else np.array([.56,-.825,.50])
    if name=='reset': target=np.array([W-rx,-ry,0])
    span=24 if name=='reset' else (112 if detail else 158)
    width=920 if detail else 1080
    height=1120 if detail else 684
    spp=int(sys.argv[1]) if len(sys.argv)>1 else 48
    scene={'type':'scene','integrator':dict(type='path',max_depth=4),
        'sensor':dict(type='orthographic',to_world=T.look_at(origin=target+eye*400,target=target,up=[0,1,0] if detail else [0,0,1])@T.scale(span/2),
            film=dict(type='hdrfilm',pixel_format='rgba',width=width,height=height),sampler=dict(type='independent',sample_count=spp))}
    for j,(loc,size,power) in enumerate([([-160,-130,210],156,4.8),([220,120,190],136,3.6),([-105,-245,60],75,4.0)]):
        scene[f'light{j}']=dict(type='rectangle',to_world=T.look_at(origin=target+loc,target=target,up=[0,0,1])@T.scale(size),emitter=dict(type='area',radiance=rgb([power]*3)))
    if name=='reset':
        scene['ambient']=dict(type='constant',radiance=rgb([.42,.45,.5]))
    add_meshes(scene)
    pixels=np.array(mi.render(mi.load_dict(scene)))
    alpha=pixels[:,:,3:]
    linear=pixels[:,:,:3]/np.maximum(alpha,.001)
    img=np.concatenate([np.maximum(linear,0)**(1/2.2),alpha],axis=2)
    Image.fromarray((np.clip(img,0,1)*255).astype('uint8')).save(cache/(name+'.png'))
    print(name,flush=True)
def bottom():
    board()
    for c,ts in meshes.items():
        meshes[c]=np.array(ts)+[0,0,18]
    shell('base',[27,77,66])
if __name__=='__main__':
    for args in [('base',base,12),('board',board,1),('plate',plate,2),('mx',mx,2),('bezel',bezel,26),('caps',caps,34),('inside',base,0,True),('back',board,0,True,True),('reset',bottom,0,True,True)]:
        layer(*args)
