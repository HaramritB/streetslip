"""Bake licensed interior panoramas into perspective-correct shop windows and exhibition posters."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps,ImageEnhance
import numpy as np
from artwork import OUT,font
Image.MAX_IMAGE_PIXELS=500000000
sources=Path(sys.argv[1])
for i,key in enumerate(('decor_shop','cinema_lobby','warm_restaurant_night')):
    pano=Image.open(sources/(key+'.jpg')).convert('RGB')
    pano.thumbnail((6144,3072))
    src=np.asarray(pano); rows,cols=src.shape[:2]
    shop=Image.new('RGB',(1536,512));draw=ImageDraw.Draw(shop)
    for j in range(3):
        yy,xx=np.mgrid[0:512,0:512];u=(xx-256)/279;v=(232-yy)/285
        lon=np.arctan2(u,1)+(j*.84+i*.53);lat=np.arctan2(v,np.sqrt(1+u*u))
        px=((lon/(2*np.pi)+.5)*cols).astype(int)%cols
        py=np.clip(((.5-lat/np.pi)*rows).astype(int),0,rows-1)
        tile=Image.fromarray(src[py,px]);shop.paste(ImageEnhance.Contrast(tile).enhance(1.07),(j*512,0))
    for x in range(0,1536,128):
        draw.rectangle((x,35,x+7,486),fill='#24282d');draw.line((x+8,36,x+8,486),fill='#76817e',width=2)
    for y,w in ((11,20),(104,5),(479,28)):
        draw.rectangle((0,y,1536,y+w),fill='#303336');draw.line((0,y,1536,y),fill='#b0a694',width=2)
    shop.save(OUT/f'Interior{i}.jpg',quality=92)
art=ImageOps.fit(Image.open(sources/'portrait.jpg').convert('RGB'),(768,768),centering=(.5,.36))
d=ImageDraw.Draw(art);d.rectangle((0,571,768,768),fill='#182a35')
d.text((29,580),'THE PORTRAIT',font=font(90),fill='#f8e6bf');d.text((32,693),'ART AFTER DARK     /     NEW YORK',font=font(34),fill='#f8e6bf')
art.save(OUT/'Poster4.jpg',quality=93)
art=ImageOps.fit(Image.open(sources/'astronaut.jpg').convert('RGB'),(768,768));d=ImageDraw.Draw(art)
d.rectangle((0,0,768,87),fill='#ece8dc');d.text((25,11),'LUNAR   /   ARCHIVE',font=font(63),fill='#171b23')
art.save(OUT/'Poster7.jpg',quality=93)
