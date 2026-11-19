"""Original storefront and LED posters for the Midtown district."""
from pathlib import Path
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from meshpack import OUT

FONTS=Path("/System/Library/Fonts/Supplemental")
def font(size,face="DIN Condensed Bold.ttf"):
    return ImageFont.truetype(str(FONTS/face),size)

def storefront():
    rng=random.Random(4820)
    im=Image.new("RGB",(512,256),(39,42,47));d=ImageDraw.Draw(im)
    for i in range(7):
        x=i*76
        d.rectangle((x+4,37,x+70,221),fill=(151,132,109),outline=(34,38,45),width=5)
        d.rectangle((x+10,48,x+62,75),fill=(231,199,146))
        for j in range(5):
            yy=88+j*18
            d.rectangle((x+9,yy,x+66,yy+8),fill=rng.choice([(91,85,80),(179,143,106),(62,73,78)]))
        d.polygon([(x+8,201),(x+8,151),(x+61,69),(x+61,114)],fill=(118,133,133))
        d.line((x+37,40,x+37,217),fill=(43,47,51),width=3)
    d.rectangle((0,19,512,29),fill=(237,210,153))
    im.save(OUT/"Storefront.png")

def posters():
    # Original artwork for the playable district. No advertiser logos.
    s=768
    yy,xx=np.mgrid[:s,:s];x=xx/s;y=yy/s
    rng=np.random.default_rng(1407)
    for k in range(8):
        palettes=[((255,79,36),(95,17,65)),((40,89,255),(10,22,89)),((254,228,148),(210,74,73)),((13,61,65),(22,151,114)),((232,219,202),(140,115,141)),((115,26,50),(228,67,93)),((237,176,22),(244,96,19)),((226,232,230),(68,175,206))]
        a,b=map(np.array,palettes[k]);t=np.clip(.56*y+.46*x,0,1)
        ar=a[None,None,:]*(1-t[:,:,None])+b[None,None,:]*t[:,:,None]
        cx,cy=(.75,.30) if k%2==0 else (.77,.68)
        radius=np.hypot(x-cx,y-cy)
        if k in (0,2,5,7):
            mask=radius<.32
            z=np.sqrt(np.clip(.32**2-radius**2,0,1))
            light=np.clip((cx-x)*1.9+(cy-y)*1.5+z*2.9,.05,1.15)
            stripes=.78+.22*np.sin(95*y+8*np.sin(x*11)+z*21)
            ar[mask]=(np.array([253,228,185]) * (light*stripes)[mask,None])
        else:
            wave=np.cos(62*radius+8*np.sin(4*x+2*y))
            ar=np.where((wave>.68)[:,:,None],ar*.48+np.array([70,77,91]),ar)
        ar+=rng.normal(0,1.5,(s,s,1))
        im=Image.fromarray(np.uint8(np.clip(ar,0,255)));d=ImageDraw.Draw(im)
        ink=(246,243,228) if k in (0,1,3,5) else (28,26,40)
        names=[("SOLAR","FIELD","OPTICAL RESEARCH"),("NIGHT","FREQUENCY","LIVE IN NEW YORK"),("STILL","MOVING","MOTION PICTURES"),("ECHO","FORM","SOUND / SYSTEMS"),("MODERN","TYPE","DESIGN IN MOTION"),("AFTER","HOURS","THE MIDNIGHT SERIES"),("CITY","PACE","ATHLETIC CLUB"),("NEW","WAVE","MUSIC FESTIVAL")]
        l1,l2,sub=names[k]
        d.text((35,34),sub,font=font(25,"Arial Bold.ttf"),fill=ink)
        d.line((37,84,728,84),fill=ink,width=3)
        d.text((28,325),l1,font=font(147),fill=ink)
        d.text((28,452),l2,font=font(min(151,int(1060/len(l2)))),fill=ink)
        d.line((37,653,728,653),fill=ink,width=2)
        d.text((37,677),"MIDTOWN  /  NEW YORK",font=font(30),fill=ink)
        im.save(OUT/f"Poster{k}.jpg",quality=92)
    im=Image.new('RGB',(1024,128),(14,64,48));d=ImageDraw.Draw(im)
    d.rounded_rectangle((4,4,1019,123),9,outline=(200,219,204),width=4)
    d.text((35,12),"7 AV     /     TIMES SQUARE",font=font(93),fill=(237,238,222))
    im.save(OUT/"StreetSign.png")

if __name__=="__main__":
    storefront();posters()
