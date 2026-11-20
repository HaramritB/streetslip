"""Adapt four CC0 exterior photographs to the district's dusk palette.

The window regions are specified in the artist's original pixel coordinates.
Retain the photographed mullions, blinds and furniture within every lit bay.
"""
from pathlib import Path
import random
import numpy as np
from PIL import Image
from meshpack import OUT

SOURCES = Path(__file__).resolve().parents[2] / "Sources/Architecture/Urban"
# Crop at the same floor phase at top and bottom so floors tile vertically.
OFFICES = (
    ("lh1", (0, 15, 1024, 561), [(138, 204), (322, 386), (505, 567)], 43),
    ("office11", (0, 0, 1024, 859), [(19, 115), (191, 285), (364, 459), (534, 628), (707, 801)], 51),
    ("office8", (0, 0, 512, 512), [(15, 73), (115, 175), (218, 278), (321, 382), (424, 483)], 37),
)

def save_photo(index, rgb, emission):
    # Preserve the surface relief and colour of the source under blue-hour light.
    albedo = np.clip(rgb * np.array([.79, .85, .94]), 0, 255).astype(np.uint8)
    Image.fromarray(albedo).save(OUT / f"Facade{index}.png")
    Image.fromarray(np.clip(emission, 0, 255).astype(np.uint8)).save(OUT / f"Windows{index}.png")

def lit_pane(rgb, emission, region, tone):
    source = rgb[region]
    # Bright blinds retain their silhouette. Dark glass and mullions emit less.
    value = np.clip((source.mean(axis=-1) - 26) / 148, 0, 1) ** 1.36
    emission[region] = value[..., None] * tone

def bake():
    rng = random.Random(8236)
    tones = ((222, 163, 104), (231, 209, 166), (164, 190, 202), (249, 204, 135))
    for i, (name, crop, rows, bay) in enumerate(OFFICES):
        source = np.asarray(Image.open(SOURCES / f"building_{name}.png").convert("RGB"), dtype=float)
        emission = np.zeros_like(source)
        for top, bottom in rows:
            for x in range(0, source.shape[1], bay):
                if rng.random() < .51:
                    lit_pane(source, emission, np.s_[top:bottom, x+3:x+bay-3], rng.choice(tones))
        l,t,r,b = crop
        save_photo(i, source[t:b,l:r], emission[t:b,l:r])

    # An arched stone facade for shorter buildings. Select glazing inside the arches.
    stone = np.asarray(Image.open(SOURCES / "building_lb1.png").convert("RGB"), dtype=float)
    stone = np.asarray(Image.fromarray(stone.astype(np.uint8)).resize((512,402)), dtype=float)
    rgb = np.tile(stone, (2, 2, 1))
    emission = np.zeros_like(rgb)
    for row in range(2):
        for col in range(4):
            if rng.random() < .55:
                x, y = col*256, row*402
                lit_pane(rgb, emission, np.s_[y+247:y+383,x+48:x+197], rng.choice(tones))
    save_photo(3, rgb, emission)

    # Eight individual glazed bays keep photographed blinds and interior detail in the recesses.
    panes=Image.new('RGB',(1024,512));lit=Image.new('RGB',panes.size)
    office=Image.open(SOURCES/'building_office11.png').convert('RGB')
    for i in range(8):
        x=(i*97+10)%940;y=(19,191,364,534)[i%4]
        crop=office.crop((x,y,x+85,y+89)).resize((256,256),Image.Resampling.LANCZOS)
        at=((i%4)*256,(i//4)*256);panes.paste(crop,at)
        if i in (1,4,7):
            a=np.asarray(crop,dtype=float);lit.paste(Image.fromarray(np.uint8(a*np.array([.92,.72,.49]))),at)
    panes.save(OUT/'BayGlass.jpg',quality=92);lit.save(OUT/'BayLights.jpg',quality=92)

    for index,name in enumerate(('office4','office2','hsp'),4):
        image=Image.open(SOURCES/f'building_{name}.png').convert('RGB')
        source=np.asarray(image,dtype=float)
        # Retain the cooler glass, brick and limestone colors of the photographs.
        light=np.zeros_like(source);blue=source[:,:,2];red=source[:,:,0]
        glass=np.clip((blue-red+8)/50,0,1)*np.clip((source.mean(axis=2)-50)/180,0,1)
        light[:]=glass[:,:,None]*np.array([101,136,149]);save_photo(index,source,light)

if __name__ == "__main__":
    bake()
