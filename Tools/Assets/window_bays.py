"""Cut real window openings into street-facing vertical CityGML polygons."""
import math
import mapbox_earcut as earcut
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

# Bay spacing, floor pitch, frame width, sill, reveal depth, wall material.
SYSTEMS = ((3.4,3.6,.16,.62,.28,'SteelCounter'), (3.8,3.8,.64,.96,.55,'Limestone'),
           (2.9,3.6,.22,.78,.32,'Metal'), (3.5,3.9,.72,1.13,.59,'Limestone'),
           (4.1,3.65,.13,.36,.22,'SteelCounter'), (3.35,3.65,.50,.93,.46,'BrickPier'),
           (2.9,3.5,.47,.85,.41,'Limestone'))


def emit_bays(pack, group, surface, rings, normal, u, v, dimensions):
    coords=[np.column_stack((r@u,r@v)) for r in rings]
    wall=Polygon(coords[0],coords[1:])
    if not wall.is_valid or wall.area<28:return 0
    a,b,c,d=wall.bounds
    width,pitch,pier,sill,depth,frame=SYSTEMS[int(surface[-1])]
    origin=normal*np.dot(normal,rings[0][0]);column_count=max(1,round((c-a)/width));span=(c-a)/column_count
    if span<1.7:return 0
    def loc(x,y,z):return tuple(origin+u*x+v*y+normal*z)
    def rect(l,low,r,hi,z):return [loc(l,low,z),loc(r,low,z),loc(r,hi,z),loc(l,hi,z)]
    def extrusion(l,bot,r,top,z,offset,mat):
        near=rect(l,bot,r,top,z);far=rect(l,bot,r,top,offset)
        pack.quad(group,mat,far)
        for j in range(4):pack.quad(group,mat,[near[j],near[(j+1)%4],far[(j+1)%4],far[j]])
    cells=[]
    for floor in range(max(0,math.ceil((b-4.75)/pitch)),math.floor((min(d,58)-4.75)/pitch)):
        bot=4.75+floor*pitch;top=bot+pitch
        for col in range(column_count):
            l=a+col*span;r=l+span;cell=box(l,bot,r,top)
            if not wall.buffer(.005).covers(cell):continue
            cells.append(cell);left=l+pier*.5;right=r-pier*.5;low=bot+sill;hi=top-.22
            for x0,y0,x1,y1 in [(l,bot,r,low),(l,hi,r,top),(l,low,left,hi),(right,low,r,hi)]:
                pack.quad(group,frame,rect(x0,y0,x1,y1,0))
            face=rect(left,low,right,hi,0);back=rect(left,low,right,hi,-depth)
            for j in range(4):pack.quad(group,frame,[face[j],face[(j+1)%4],back[(j+1)%4],back[j]])
            # The atlas contains individual photographed panes and blinds.
            pane=(col*13+floor*7+int(abs(a)))%8;s=(pane%4)/4;t=(pane//4)/2
            pack.quad(group,'BayGlazing',back,[(s+.002,t+.004),(s+.248,t+.004),(s+.248,t+.496),(s+.002,t+.496)])
            mid=(right+left)/2;extrusion(mid-.036,low,mid+.036,hi,-depth,-depth+.085,'Frame')
            if floor%4==0 or frame in ('Limestone','BrickPier'):
                extrusion(l,low-.16,r,low,0,.24 if floor%4 else .43,frame)
    if not cells:return 0
    # Retain the surveyed silhouette, party-wall steps and existing courtyard holes.
    remainder=wall.difference(unary_union(cells));parts=[remainder] if remainder.geom_type=='Polygon' else remainder.geoms
    batch=pack.batches[group,surface]
    for part in parts:
        if part.geom_type!='Polygon' or part.area<.001:continue
        loops=[list(r.coords)[:-1] for r in (part.exterior,*part.interiors)]
        points=np.concatenate(loops);vertices=[(*loc(x,y,0),*normal,x/dimensions[0],y/dimensions[1]) for x,y in points]
        ids=earcut.triangulate_float64(points,np.cumsum([len(r) for r in loops],dtype=np.uint32))
        for i,j,k in ids.reshape(-1,3):batch.tri(vertices[i],vertices[j],vertices[k])
    return len(cells)
