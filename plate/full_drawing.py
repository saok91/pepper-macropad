"""Export an A4 RFQ drawing and a top-view preview from the verified full DXF."""
import pymupdf as pdf
from check_plate import P, full_polys, full_circles, full_outline

stem = P / 'pepper-plate-full-1.5mm.dxf'
mm = 72 / 25.4
_, _, width, height = full_outline.bounds
doc = pdf.open()
page = doc.new_page(width=210*mm, height=297*mm)
ink, teal = (.08,.16,.22), (.02,.42,.41)

def pt(x,y):
    return pdf.Point(x*mm,y*mm)

def label(x,y,text,size=10,bold=False,color=ink):
    page.insert_text(pt(x,y),text,fontsize=size,fontname='hebo' if bold else 'helv',color=color)

def part(x,y):
    return pt((210-width)/2+x,58+height-y)

def draw(fill=None):
    shape = page.new_shape()
    for poly in full_polys:
        shape.draw_polyline([part(x,y) for x,y in poly.exterior.coords])
    for x,y,r in full_circles:
        shape.draw_circle(part(x,y),r*mm)
    shape.finish(color=ink,fill=fill,even_odd=True,width=.45)
    shape.commit()

draw((.15,.42,.44))
page.get_pixmap(matrix=pdf.Matrix(4,4),clip=pdf.Rect(pt(61,52),pt(149,182))).save(stem.with_suffix('.png'))
doc.delete_page(0)
page = doc.new_page(width=210*mm,height=297*mm)
draw()
label(20,20,'PEPPER    /    MECHANICAL DRAWING                                     FULL PLATE     01 / 01',10,True,teal)
label(20,33,'Switch plate   /   Continuous XIAO cover',21,True)
label(20,41,'TOP VIEW      |      A4      |      1:1 at actual size      |      Dimensions in mm      |      No bends')
left, right = (210-width)/2, (210+width)/2
for x in (left,right):
    page.draw_line(pt(x,49),pt(x,56),color=teal,width=.5)
for y in (58,58+height):
    page.draw_line(pt(right+2,y),pt(right+10,y),color=teal,width=.5)
page.draw_line(pt(left,51),pt(right,51),color=teal,width=.5)
page.draw_line(pt(right+8,58),pt(right+8,58+height),color=teal,width=.5)
label(100,50,f'{width:.2f}',9,True,teal)
label(right+10,118,f'{height:.2f}',9,True,teal)
label(20,194,'FABRICATION NOTES',11,True,teal)
for i,line in enumerate([
    'Material: unclad FR-4, no copper on either face. Thickness: 1.50 +/- 0.10 mm.',
    'All profiles cut through. 5 x diameter 2.20 mm, unplated. OLED opening: 39.50 x 12.50 mm.',
    '17 MX switch openings: nominal 14.00 x 14.00 mm. Target fit tolerance: +/- 0.05 mm.',
    'Internal corner radius <= 0.30 mm. SW11 / SW17: 90 deg CCW, joined stabilizer openings.',
    'Use the accompanying DXF for nominal tool paths. Apply cutter compensation. Deburr lightly.',
    'Confirm switch and stabilizer fit on a sample before production.'
]):
    label(20,204+8*i,line)
page.draw_line(pt(20,263),pt(70,263),color=ink,width=2)
label(20,270,'50 mm scale check',9)
label(100,270,stem.name,9,True)
doc.save(stem.with_suffix('.pdf'),deflate=True)
