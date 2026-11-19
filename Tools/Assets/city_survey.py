"""Extract the bounded StreetSlip layer from NYC OTI's 2014 CityGML, EPSG:2263.

Pass an unzipped DA12_3D_Buildings_Merged.gml. The checked-in compact extract
keeps original BINs, surface types and holes. Coordinates are local centimetres.
"""
import gzip
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
OTI = ROOT / "Sources/NYC"
GML = "{http://www.opengis.net/gml}"
origin = (-73.985538562669, 40.757981533704)

def extract(source):
    chosen = {r["bin"] for r in json.loads((OTI / "buildings.json").read_text())}
    inverse = Transformer.from_crs(2263, 4326, always_xy=True)
    out = {}
    skyline = {}
    for _, building in ET.iterparse(source, events=("end",)):
        if not building.tag.endswith("}Building"):
            continue
        key = building.findtext("./{*}stringAttribute[@name='BIN']/{*}value")
        background = key not in chosen and key != "1015862"
        if background:
            first=building.find(".//"+GML+"posList")
            if first is None or not key:
                building.clear()
                continue
            e,n,_=first.text.split(maxsplit=3)[:3]
            lon,lat=inverse.transform(float(e),float(n))
            x,z=(lon-origin[0])*84440,(origin[1]-lat)*111055
            distance=(x*x+z*z)**.5
            if distance>1450 or (-395<x<365 and -412<z<385):
                building.clear()
                continue
        faces = []
        for bound in building.findall("./{*}boundedBy"):
            obj = bound[0]
            kind = obj.tag.split("}")[-1].replace("Surface", "")
            if kind not in ("Roof","Wall","Ground"):
                continue
            for polygon in obj.findall(".//" + GML + "Polygon"):
                rings = []
                for el in polygon.iter(GML+"posList"):
                    p = np.fromstring(el.text, sep=" ").reshape(-1,3)
                    lon, lat = inverse.transform(p[:,0],p[:,1])
                    xyz = np.column_stack(((lon-origin[0])*84440, p[:,2]*.3048006096012192, (origin[1]-lat)*111055))
                    ring = np.rint(xyz * 100).astype(int).tolist()
                    if ring and ring[-1]==ring[0]:ring.pop()
                    if len(ring)>=3:rings.append(ring)
                if rings:faces.append([kind,rings])
        if faces:
            if background:
                heights=[p[1] for _,rings in faces for p in rings[0]]
                if max(heights)-min(heights)>100*(36+max(0,distance-520)*.09):
                    skyline.setdefault(key,[]).extend(faces)
            else:out.setdefault(key,[]).extend(faces)
        building.clear()
    for faces in (*out.values(),*skyline.values()):
        ground = [p[1] for kind,rings in faces if kind=="Ground" for p in rings[0]]
        lowest = min(ground or [p[1] for _,rings in faces for p in rings[0]])
        for _, rings in faces:
            for ring in rings:
                for p in ring:p[1]-=lowest
    raw=json.dumps(out,separators=(",",":")).encode()
    (OTI/"midtown-3d.json.gz").write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    raw=json.dumps(skyline,separators=(",",":")).encode()
    (OTI/"skyline-3d.json.gz").write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    print(f"Retained {len(skyline)} surrounding survey buildings.")
    print(f"Extracted {len(out)} survey BINs and {sum(map(len,out.values()))} original surfaces.")

if __name__=="__main__":
    extract(sys.argv[1])
