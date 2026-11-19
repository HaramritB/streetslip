"""North-up 800 metre map, one pixel per metre."""
import json
from PIL import Image,ImageDraw
from meshpack import OUT
im=Image.new('RGB',(800,800),(17,24,34));draw=ImageDraw.Draw(im)
for row in json.loads((OUT/'District.json').read_text())['roads']:
    draw.line((row['ax']+400,row['az']+400,row['bx']+400,row['bz']+400),fill=(108,124,140),width=max(3,int(row['width']*.8)))
im.save(OUT/'StreetMap.png')
