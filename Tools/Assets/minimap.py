"""Render the same surveyed street boundaries that constrain the vehicles, north up."""
import json
from pathlib import Path
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point
from shapely.ops import polygonize
from meshpack import OUT

district=json.loads((OUT / "District.json").read_text())
lines=[LineString([(s["ax"],s["az"]),(s["bx"],s["bz"])]) for s in district["edges"]]
spawn=Point(district["spawnX"],district["spawnZ"])
road=next(p for p in polygonize(lines) if p.covers(spawn))
image=Image.new("RGB",(800,800),(18,28,39))
draw=ImageDraw.Draw(image)
def screen(ring):return [(x+400,z+400) for x,z in ring.coords]
draw.polygon(screen(road.exterior),fill=(99,119,132))
for ring in road.interiors:draw.polygon(screen(ring),fill=(18,28,39))
footprints=Path(__file__).resolve().parents[2]/"Sources/NYC/buildings.json"
for row in json.loads(footprints.read_text()):
    geometry=row["the_geom"]
    polygons=geometry["coordinates"] if geometry["type"]=="MultiPolygon" else [geometry["coordinates"]]
    for polygon in polygons:
        pts=[((lon+73.985538562669)*84440+400,(40.757981533704-lat)*111055+400) for lon,lat in polygon[0]]
        draw.polygon(pts,fill=(37,49,63),outline=(27,39,52))
image.save(OUT/"StreetMap.png")
