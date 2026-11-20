"""Produce the district's fictional commercial art from licensed photographs and original lettering."""
import math,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps,ImageEnhance
from artwork import font,OUT

photos=Path(sys.argv[1]); size=1024
cream='#fff2d9'; red='#e52331'; black='#14121c'

def copy(d,pos,text,height,ink,face='DIN Condensed Bold.ttf',width=940,anchor='la'):
    f=font(height,face)
    while d.textlength(text,font=f)>width and height>10:
        height-=2;f=font(height,face)
    d.text(pos,text,fill=ink,font=f,anchor=anchor,stroke_width=0)

def photo(name,rect,center=(.5,.5)):
    img=Image.open(photos/(str(name)+'.jpg')).convert('RGB');return ImageOps.fit(img,rect,centering=center)

def save(im,i):im.save(OUT/f'Poster{i}.jpg',quality=92,subsampling=0)

def print_ad(i,bg,art,dims,xy,kicker,lines,ink,face='DIN Condensed Bold.ttf'):
    im=Image.new('RGB',(size,size),bg);im.paste(photo(art,dims),xy);d=ImageDraw.Draw(im)
    copy(d,(38,25),kicker,36,ink,'Arial Bold.ttf');
    for x,y,text,height in lines:copy(d,(x,y),text,height,ink,face)
    save(im,i)

print_ad(0,red,70497,(1024,630),(0,394),'BUN & RUN   /   7TH AVENUE',[(24,55,'DOUBLE',192),(24,213,'STACK.',192)],cream)
print_ad(1,black,4133141,(1024,685),(0,0),'MIDTOWN LIVE',[(30,660,'AFTER HOURS',185),(35,875,'FRIDAY  •  11 PM',59)],cream)
print_ad(2,'#f5e4bf',302899,(1024,685),(0,335),'47TH STREET COFFEE ROASTERS',[(35,85,'Night Shift',156)],'#32211e','Georgia Bold Italic.ttf')
print_ad(3,'#0b584e',1148496,(1024,730),(0,295),'PRISM   /   DESIGN WEEK',[(35,68,'COLOR THEORY',158)],'#e5ff78')
print_ad(5,'#e6e1d6',1029604,(1024,520),(0,500),'FORM STUDIO    •    OBJECTS',[(36,86,'Still life.',169),(40,298,'VOL. 03',64)],'#2e3742','Georgia.ttf')
# Theater bills use oversized lettering that remains readable in a moving camera.
for i,title,sub,paper,ink,accent in [(6,'MIDNIGHT','ON BROADWAY','#100d24','#ffe5a8','#ff533b'),(8,'THE STATIC','LIVE IN CONCERT','#f4e9ca','#111222','#1665cc'),(9,'RED LINE','A NEW MUSICAL','#c31929','#ffe1b0','#2d1220'),(10,'APEX','RACING CHRONOGRAPHS','#141e2d','#fbf8ef','#f2a237'),(11,'ENCORE','THE WINTER REVUE','#192d4b','#f5d08d','#bd4358'),(12,'ZEST','BLOOD ORANGE SODA','#ff7829','#25172e','#ffce43'),(13,'VOLT','CITY ELECTRIC','#2535b0','#e3ff59','#64bdfb')]:
    im=Image.new('RGB',(size,size),paper);d=ImageDraw.Draw(im)
    if i==10:
        d.ellipse((300,-40,1120,780),fill='#263045',outline=accent,width=20)
        for j in range(60):
            a=j*math.tau/60;rad=365 if j%5 else 331;d.line((710+rad*math.sin(a),370-rad*math.cos(a),710+379*math.sin(a),370-379*math.cos(a)),fill=ink,width=5 if j%5 else 11)
        d.line((484,281,710,370,821,138),fill=ink,width=17)
    elif i==12:
        for x,y,r in [(715,330,300),(218,154,146),(994,750,175)]:
            d.ellipse((x-r,y-r,x+r,y+r),fill=cream);r-=14
            for j in range(10):d.pieslice((x-r,y-r,x+r,y+r),j*36+2,j*36+34,fill=accent if j%3 else '#ec4132')
    elif i in (6,9,11):
        for x in range(-500,1600,92):d.polygon([(512,656),(x,0),(x+44,0)],fill=accent)
        d.ellipse((385,292,639,548),fill=paper,outline=ink,width=10);copy(d,(511,431),'✦',120,ink,'Georgia.ttf',anchor='mm')
    else:
        for j in range(7):d.polygon([(0,55+j*81),(1024,-255+j*81),(1024,-205+j*81),(0,105+j*81)],fill=accent)
    d.rectangle((0,659,1024,1024),fill=paper);copy(d,(30,676),title,185,ink);copy(d,(40,913),sub,39,ink,'Arial Bold.ttf');save(im,i)

brands=[('BUN & RUN','#b81523','#ffdc49'),('PALACE','#17213b','#ffdd94'),('NIGHT SHIFT','#123d36',cream),('CITY NEWS','#f3c43a','#171f31'),('GOLDEN SLICE','#9f2923',cream),('ASTOR RECORDS','#362458','#ffe1e7'),('7TH AV DELI','#173a21','#e7eacc'),('THE LYRIC','#201d24','#fcd779'),('PRISM','#2059a1','#ffeed9'),('NIGHT OWL','#542231','#fcddb2')]
for i,(name,bg,ink) in enumerate(brands):
    im=Image.new('RGB',(960,160),bg);d=ImageDraw.Draw(im);d.line((12,12,948,12),fill=ink,width=2);d.line((12,147,948,147),fill=ink,width=2)
    copy(d,(480,82),name,109,ink,'Georgia Bold.ttf' if i in (1,4,6) else 'DIN Condensed Bold.ttf',900,'mm');im.save(OUT/f'Retail{i}.jpg',quality=94)
for i,(word,bg,ink) in enumerate([('LYRIC','#a91522',cream),('DELI','#164b45','#ffd46a'),('SLICE','#e73f27',cream),('JAZZ','#142a5e','#ffb735'),('SHOWS','#582251',cream)]):
    im=Image.new('RGB',(220,900),bg);d=ImageDraw.Draw(im);d.rounded_rectangle((8,8,212,892),13,outline=ink,width=5)
    for j,ch in enumerate(word):copy(d,(110,60+(j+.5)*780/len(word)),ch,148,ink,'DIN Condensed Bold.ttf',160,'mm')
    im.save(OUT/f'Blade{i}.jpg',quality=94)
im=Image.new('RGB',(384,384),'#282a2a');d=ImageDraw.Draw(im)
for r in (182,174,160,113):d.ellipse((192-r,192-r,192+r,192+r),outline='#65645f',width=4)
for x in range(36,350,14):
    for y in range(36,350,13):
        if math.hypot(x-192,y-192)<148:d.line((x-3,y+2,x+3,y-2),fill='#62625f',width=4)
d.rectangle((97,174,287,210),fill='#313231');copy(d,(192,192),'N Y C   •   S E W E R',16,'#afb0a4','Arial Bold.ttf',185,'mm');im.save(OUT/'Ironwork.jpg',quality=93)

plate=Image.new('RGB',(512,188),'#efddb0');d=ImageDraw.Draw(plate)
d.rounded_rectangle((4,4,508,184),12,outline='#253d4c',width=5);d.rectangle((12,10,500,34),fill='#293d53')
copy(d,(256,21),'NEW YORK',22,cream,'Arial Bold.ttf',270,'mm');copy(d,(256,103),'SLP • 047',105,'#1e3546','DIN Condensed Bold.ttf',456,'mm')
copy(d,(256,161),'EMPIRE STATE',20,'#293d53','Arial Bold.ttf',230,'mm');plate.save(OUT/'Plate.jpg',quality=95)
# Weathered paint picks up the same granular aggregate as the base road.
aggregate=ImageOps.grayscale(Image.open(OUT/'Asphalt.jpg')).resize((512,512))
aggregate.point(lambda n:max(65,min(249,112+n))).convert('RGB').save(OUT/'WornPaint.jpg',quality=92)
