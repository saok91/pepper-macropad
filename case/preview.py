"""Render both delivered STLs from above, in assembly orientation. Requires Pillow and NumPy."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).parent
canvas = np.full((1560,2800,3),[244,243,238],np.uint8)
depth = np.full(canvas.shape[:2],-np.inf)
view = np.array([[.866,.5,0],[-.4,.693,-.6],[.3,-.52,-.8]])
for idx,part in enumerate(('base','bezel')):
    raw = (folder/'print'/f'pepper-{part}.stl').read_bytes()
    mesh = np.ndarray((len(raw[84:])//50,3,3),'<f4',raw,96,(50,12,4)).astype(float)
    if idx:
        mesh[:,:,1:] *= -1
    mesh -= (mesh.min(axis=(0,1))+mesh.max(axis=(0,1)))/2
    mesh[:,:,:2] *= -1
    pts = (mesh @ view.T)*9.1 + [720+idx*1360,810,0]
    for tri in pts:
        a,c,b = tri
        n = np.cross(b-a,c-a)
        if n[2] >= -1e-6: continue
        x0,y0 = np.floor(tri.min(axis=0)[:2]).astype(int)
        x1,y1 = np.ceil(tri.max(axis=0)[:2]).astype(int)
        y,x = np.ogrid[y0:y1,x0:x1]
        z = a[2] - ((x-a[0])*n[0]+(y-a[1])*n[1])/n[2]
        d = depth[y0:y1,x0:x1]
        ok = z< -d
        for p,q in ((a,b),(b,c),(c,a)):
            ok &= (x-p[0])*(q[1]-p[1]) >= (y-p[1])*(q[0]-p[0])-1e-7
        d[ok] = -z[ok]
        light = .67 + .44*np.dot(n/np.linalg.norm(n),[-.48,-.38,-.79])
        canvas[y0:y1,x0:x1][ok] = np.array(([47,139,125],[221,120,67])[idx])*light
# Undo the horizontal reflection of the raster projection without swapping parts.
im = Image.fromarray(canvas.reshape(1560,2,1400,3)[:,:,::-1,:].reshape(canvas.shape))
draw = ImageDraw.Draw(im)
font = ImageFont.truetype('arialbd.ttf',52)
for x,t in [(90,'01   /   PEPPER     BASE'),(1460,'02   /   BEZEL')]:
    draw.text((x,52),t,fill='#163739',font=font)
im.resize((1400,780), Image.Resampling.LANCZOS).save(folder/'preview.png')


