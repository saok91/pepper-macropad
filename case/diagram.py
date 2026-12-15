"""Compose Persian assembly sheet from exploded.py output."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from bidi.algorithm import get_display
import arabic_reshaper
folder=Path(__file__).parent
ink='#163e38'
accent='#c05827'
grey='#496a62'
bg='#f6f5ee'
im=Image.new('RGB',(2300,3230),bg)
d=ImageDraw.Draw(im)
def text(x,y,t,size,color=ink,bold=True,align='rm'):
    font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
    d.text((x,y),get_display(arabic_reshaper.reshape(t)),fill=color,font=font,anchor=align)
def line(pts,color='#9bb2a8',width=3):
    d.line(pts,fill=color,width=width)
def dot(x,y):
    d.ellipse((x-10,y-10,x+10,y+10),fill=accent,outline=bg,width=3)
def put(name,x,y,width):
    layer=Image.open(folder/'.layers'/(name+'.png'))
    w,h=layer.size
    layer=layer.resize((width,round(width*h/w)),Image.Resampling.LANCZOS)
    px,py=x-width//2,y-layer.height//2
    mask=layer.getchannel('A')
    im.paste('#253e39',(px+3,py+12,px+3+width,py+12+layer.height),mask.filter(ImageFilter.GaussianBlur(14)).point(lambda a:a*.14))
    im.paste(layer,(px,py),mask)
def pointer(x,y,end,label,sub):
    line([(x,y),(end,y)],accent,3)
    dot(x,y)
    text(2225,y-25,label,37)
    text(2225,y+29,sub,30,grey,False)
text(77,90,'PEPPER',72,align='lm')
text(410,94,'/   17   MX',38,accent,align='lm')
text(2225,90,'نمای انفجاری و راهنمای مونتاژ',64)
line([(75,165),(2225,165)],ink,4)
line([(1340,215),(1340,3085)],'#ccd5ce',3)
for x in [237,830]:
    for y in range(458,2830,23):
        line([(x,y),(x,y+11)],'#adbfb5',2)
layers=[
 ('caps',405,'کی‌کپ‌ها','۱۴ تک‌عرض و ۳ دو‌عرض','01'),
 ('bezel',877,'قاب بالا و نمایشگر','نمایشگر روی هدر برد','02'),
 ('mx',1340,'سوئیچ‌های قرمز','۱۷ سوئیچ و ۳ استبیلایزر','03'),
 ('plate',1780,'پلیت فلزی','ضخامت ۱٫۵ میلی‌متر','04'),
 ('board',2240,'برد اصلی','سمت سوکت‌ها رو به کف','05'),
 ('base',2760,'بدنهٔ زیرین','۵ پایه برای اتصال برد','06')]
for name,y,title,sub,num in layers:
    put(name,520,y,1000)
    text(1280,y-57,num,34,accent)
    line([(990,y-23),(1280,y-23)],'#a4b8ac',2)
    text(1280,y+23,title,44)
    text(1280,y+81,sub,31,grey,False)
    if name=='plate': text(1280,y+132,'فاصله‌دهندهٔ ۳٫۵ میلی‌متری',30,grey,False)
text(2225,262,'داخل کیس، پیش از نصب برد',51)
text(2225,332,'لبهٔ بالایی در سمت درگاه شارژ است.',34,grey,False)
put('inside',1700,880,770)
# 112 mm across the inset. X coordinates measured from the left of the PCB.
def call(x,y,label,sub,shift=0):
    a=1700+round((x-38.1)*770/112)
    b=880+round((y-59.055)*770/112)
    c=b+shift
    line([(a,b),(1990,b),(2020,c),(2225,c)],accent,3)
    dot(a,b)
    text(2225,c-34,label,34)
    text(2225,c+32,sub,29,grey,False)
line([(1573,504),(1514,585),(1430,585)],'#ffab64',4)
text(1585,624,'ریست ۳ میلی‌متر',24,'#ffffff')
call(56.425,12.675,'فیش باتری','به J2 زیر برد',-42)
call(74,38,'کلید کشویی','سمت راست',0)
call(49,67,'باتری','LiPo 603030')
call(56.15,99,'پایهٔ پیچ','M2')
text(2225,1422,'سیم مثبت از کلید می‌گذرد و سیم منفی مستقیم به فیش می‌رسد.',32,grey,False)
line([(1400,1497),(2225,1497)])
text(2225,1586,'پشت برد، پس از برگرداندن',51)
text(2225,1658,'چپ و راست نسبت به نمای بالا معکوس‌اند.',34,grey,False)
put('back',1700,2170,770)
def back(x,y,label,sub,shift=0):
    a=1700+round((x-38.1)*770/112)
    b=2170+round((y-59.055)*770/112)
    c=b+shift
    line([(a,b),(1990,b),(2025,c),(2225,c)],accent,3)
    dot(a,b)
    text(2225,c-34,label,34)
    text(2225,c+32,sub,29,grey,False)
back(61,11,'کنترلر','XIAO Plus',-68)
back(19.775,12.675,'ورودی باتری','J2',72)
back(69,48,'هات‌سواپ','Kailh MX')
back(61.27,89.58,'دیود','1N4148W')
line([(1400,2685),(2225,2685)])
text(2225,2760,'ترتیب بستن قطعات',47)
for i,t in enumerate(['باتری و کلید را پیش از برد مهار کن.','سوئیچ‌ها را با پلیت روی برد جا بزن.','فیش را وصل کن و مجموعه را روی پایه‌ها ببند.','نمایشگر، قاب بالا و سپس کی‌کپ‌ها را نصب کن.']):
    text(2225,2840+i*63,'۱۲۳۴'[i],37,accent)
    text(2160,2840+i*63,t,36,ink,False)
line([(75,3110),(2225,3110)],ink,3)
text(2225,3170,'فاصلهٔ لایه‌ها برای نمایش بیشتر شده است. شکل قطعات و مسیر سیم‌ها تقریبی‌اند.',33,grey,False)
text(75,3170,'PEPPER    /    ASSEMBLY',28,grey,align='lm')
im.save(folder/'exploded.png')

# Detail views with the USB edge at the top. Invert X only for the underside.
im=Image.new('RGB',(2020,1150),bg)
d=ImageDraw.Draw(im)
text(65,80,'PEPPER   /   K1',48,align='lm')
text(1955,80,'دسترسی به دکمهٔ ریست از زیر کیس',54)
line([(65,145),(1955,145)],ink,3)
for x,name,title,px,py in [(365,'inside','کف از داخل کیس',21.254525,2.85328),
                         (1010,'back','پشت برد',76.2-21.254525,2.85328),
                         (1655,'reset','نمای نزدیک از زیر کیس',0,0)]:
    src=Image.open(folder/'.layers'/(name+'.png'))
    if name!='reset':
        cx=460+(px-38.1)*920/112
        cy=560+(py-59.0548125)*920/112
        crop=src.crop((round(cx)-134,round(cy)-78,round(cx)+134,round(cy)+190))
        rad=28
    else:
        crop=src.crop((0,100,920,1020))
        rad=53
    tile=crop.resize((590,590),Image.Resampling.LANCZOS)
    im.paste(tile,(x-295,245),tile)
    yy=540 if name=='reset' else 417
    d.ellipse((x-rad,yy-rad,x+rad,yy+rad),outline='#ffad64',width=4)
    line([(x,yy+rad),(x,720)],'#ffad64',3)
    text(x,763,'Ø 3 mm' if name!='back' else 'RESET  /  K1',30,'white',align='mm')
    text(x,195,title,40,align='mm')
text(1955,920,'لبهٔ درگاه USB در بالای هر سه نما قرار دارد. نمای پشت برد و زیر کیس نسبت به نمای داخل، چپ و راست معکوس دارند.',36)
text(1955,1000,'از داخل کیس، مرکز سوراخ ۲۶٫۲۵ میلی‌متر از چپ و ۷٫۸۵ میلی‌متر از لبهٔ بیرونی بالا فاصله دارد.',37)
text(1955,1080,'موقعیت دکمه از نقشهٔ رسمی نسخهٔ ۱٫۱ به دست آمده است. ظاهر دکمه و قطعات تقریبی است.',32,grey,False)
im.save(folder/'reset.png')
