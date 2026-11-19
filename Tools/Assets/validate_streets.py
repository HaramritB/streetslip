"""Check the exported road mesh, puddle coverage and paint against NYC roadbeds."""
import json, struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, shape, box
from shapely.ops import transform, unary_union
from meshpack import OUT

def project(x,y,z=None):
    return ((x+73.985538562669)*84440,(40.757981533704-y)*111055)

rows=json.loads((Path(__file__).resolve().parents[2]/"Sources/NYC/roadbeds.json").read_text())
bounds=box(-348,-363,321,337)
parts=unary_union([transform(project,shape(row["the_geom"])).intersection(bounds) for row in rows]).buffer(0)
survey=max(parts.geoms,key=lambda p:p.area)
triangles={key:[] for key in ("Asphalt","Puddle","Crossing","PaintLine")}
with (OUT/"TimesSquare.bytes").open("rb") as f:
    def number():return struct.unpack("<I",f.read(4))[0]
    def label():return f.read(struct.unpack("<H",f.read(2))[0]).decode()
    assert f.read(4)==b"SSM1"
    for _ in range(number()):
        label()
        material=label()
        nv,ni=number(),number()
        if material not in triangles:
            f.seek(32*nv+4*ni,1)
            continue
        vertices=np.frombuffer(f.read(32*nv),dtype="<f4").reshape(nv,8)[:,[0,2]]
        indices=np.frombuffer(f.read(4*ni),dtype="<u4").reshape(-1,3)
        triangles[material].extend(Polygon(t) for t in vertices[indices])

layers={k:unary_union(v) for k,v in triangles.items()}
road=layers["Asphalt"]
agreement=road.intersection(survey).area/road.union(survey).area
coverage=layers["Puddle"].area/road.area
assert agreement>.997, f"Road shape agreement {agreement:.3%}"
assert .008<coverage<.07, f"Pool fraction {coverage:.3%}"
for k in ("Puddle","Crossing","PaintLine"):
    excess=layers[k].difference(road.buffer(.002)).area
    assert excess<.02, f"{k} outside the game roadway: {excess:.2f} square metres"
print(f"PASS  Roadbed overlap {agreement:.3%}, isolated puddle coverage {coverage:.2%}, all lane paint and pools inside the carriageway")
