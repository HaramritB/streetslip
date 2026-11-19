from pathlib import Path
from PIL import Image
import sys
from meshpack import OUT
from crowd_models import adult_folders
root=Path(sys.argv[1])
for i,p in enumerate(adult_folders(root)):
    atlas=Image.new("RGBA",(1024,1024),(0,0,0,0))
    for key,xy in [('body',(0,0)),('head',(512,0)),('opacity',(0,512))]:
        files=list((p/'Textures').glob('*_'+key+'_color.tga'))
        if files:
            im=Image.open(files[0]).convert("RGBA").resize((512,512),Image.Resampling.LANCZOS)
            atlas.paste(im,xy)
    atlas.save(OUT/f"Citizen{i}.png")
