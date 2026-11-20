"""Triangulate NYC facade and roof rings in the local plane of each survey face."""
import gzip
import json
import mapbox_earcut as earcut
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from window_bays import emit_bays
from shapely.ops import unary_union

class SurveyBuilding:
    def __init__(self, faces):
        self.faces=[]
        ground=[]
        self.frontages=[]
        for kind, rings in faces:
            rings=[np.asarray(ring,dtype=float)*.01 for ring in rings]
            p=rings[0]
            if kind=='Ground':
                outline=Polygon(p[:,[0,2]],[hole[:,[0,2]] for hole in rings[1:]]).buffer(0)
                if not outline.is_empty:ground.append(outline)
                continue
            normal=np.cross(p,np.roll(p,-1,axis=0)).sum(axis=0)
            magnitude=np.linalg.norm(normal)
            if magnitude<.005:continue
            normal/=magnitude
            if kind=='Wall' and abs(normal[1])<.25:
                self.frontages.append((LineString(p[:,[0,2]]),p[:,1].min(),p[:,1].max()))
            self.faces.append((kind,rings,normal))
        self.footprint=unary_union(ground)

    def matches(self, outline):
        if self.footprint.is_empty:return False
        return self.footprint.intersection(outline).area > .78*max(self.footprint.area,outline.area)

    def facade_height(self, point, default):
        # Stop attached signage at the first setback in the surveyed street wall.
        ranges=sorted((low,high) for line,low,high in self.frontages if line.distance(point)<1.6)
        top=0.
        for low,high in ranges:
            if low<=top+2.5:top=max(high,top)
        return min(default,top) if top>2.5 else min(5,default)

    def emit(self, pack, tile, facade, dimensions, avenue=None):
        bays=0
        for kind,rings,n in self.faces:
            all_points=np.concatenate(rings)
            u=np.cross([0.,1.,0.],n)
            if np.linalg.norm(u)<.02:u=np.cross([0.,0.,1.],n)
            u/=np.linalg.norm(u)
            v=np.cross(n,u)
            x,_,z=all_points.mean(axis=0)
            if avenue is not None and kind=="Wall" and abs(n[1])<.001 and abs(z)<255:
                frontage=Point(x,z);distance=avenue.distance(frontage)
                if distance<62 and avenue.distance(Point(x+n[0],z+n[2]))<distance-.28:
                    count=emit_bays(pack,"relief_"+tile(x,z),facade,rings,n,u,v,dimensions)
                    if count:
                        bays+=count
                        continue
            coords=np.column_stack((all_points@u,all_points@v))
            indices=earcut.triangulate_float64(coords,np.cumsum([len(r) for r in rings],dtype=np.uint32))
            x,_,z=all_points.mean(axis=0)
            roof=kind=='Roof'
            mat='Roof' if roof else facade
            uv=coords/(np.array([8.,8.]) if roof else dimensions)
            vertices=[tuple(point)+tuple(n)+tuple(tex) for point,tex in zip(all_points,uv)]
            batch=pack.batches[tile(x,z),mat]
            for a,b,c in indices.reshape(-1,3):batch.tri(vertices[a],vertices[b],vertices[c])
        return bays

def load_survey(path):
    with gzip.open(path,'rt') as f:return json.load(f)
