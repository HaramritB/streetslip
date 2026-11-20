"""Bake the WGS84 NYC extracts into a bounded driveable district."""
import json, math, random, gzip
from streetlife import populate
from broadway import marquees, road_details, sidewalk_fixture
from puddles import curb_puddles
from survey_surfaces import load_survey, SurveyBuilding
from pathlib import Path
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import Point, LineString, Polygon, box, shape
from shapely.ops import nearest_points, unary_union, transform
from shapely.geometry.polygon import orient
from meshpack import MeshPack, OUT

ROOT=Path(__file__).resolve().parents[2]
LON,LAT=-73.985538562669,40.757981533704
def project(x,y,z=None):
    return ((x-LON)*84440.,(LAT-y)*111055.)
def geometry(row):
    return transform(project,shape(row["the_geom"]))
def pieces(g,kind):
    if g.is_empty:return []
    if g.geom_type==kind:return [g]
    if hasattr(g,"geoms"):return [p for sub in g.geoms for p in pieces(sub,kind)]
    return []

def write_json(name,data):
    (OUT/(name+".json")).write_text(json.dumps(data,separators=(",",":"))+"\n")

pack=MeshPack()
footprints=[];fixtures=[]
with gzip.open(ROOT/'Sources/Architecture/Facades.json.gz','rt') as f:
    kit=json.load(f)
def install_module(key,a,b,t,y,width,depth=.33):
    x,z=inset(a,b,t);length=math.dist(a,b);dx=(b[0]-a[0])/length;dz=(b[1]-a[1])/length
    group=tile(x,z)
    for mat,vs in kit[key]:
        batch=pack.batches[group,"Kit_"+mat];verts=[]
        for px,py,pz,nx,ny,nz,u,v in vs:
            verts.append((x-dx*px*width+dz*(pz+depth),y+py,z-dz*px*width-dx*(pz+depth),-dx*nx+dz*nz,ny,-dz*nx-dx*nz,u,v))
        batch.tri(*verts)

def tile(x,z):
    return f"city_{math.floor(x/115)}_{math.floor(z/115)}"

def surface(poly,y,mat,tiling):
    for p in pieces(poly,"Polygon"):
        p=orient(p,1)
        rings=[list(r.coords)[:-1] for r in [p.exterior,*p.interiors]]
        points=np.array([pt for ring in rings for pt in ring],dtype=np.float64)
        ids=earcut.triangulate_float64(points,np.cumsum([len(r) for r in rings],dtype=np.uint32))
        batch=pack.batches[tile(*p.centroid.coords[0]),mat]
        verts=[(x,y,z,0,1,0,x/tiling,-z/tiling) for x,z in points]
        for a,b,c in ids.reshape(-1,3):
            batch.tri(verts[a],verts[c],verts[b])

def panel(a,b,low,high,mat,u=1,v=1,shift=0,offset=0):
    ax,az=a;bx,bz=b
    length=math.hypot(bx-ax,bz-az)
    if length<.02:return
    nx,nz=(bz-az)/length,-(bx-ax)/length
    ax+=nx*offset;bx+=nx*offset;az+=nz*offset;bz+=nz*offset
    pts=[(bx,low,bz),(ax,low,az),(ax,high,az),(bx,high,bz)]
    pack.quad(tile((ax+bx)/2,(az+bz)/2),mat,pts,((shift,0),(shift+u,0),(shift+u,v),(shift,v)))

def stripe(a,b,width,y,mat):
    ax,az=a;bx,bz=b;dx=bx-ax;dz=bz-az
    size=math.hypot(dx,dz)
    if size<.01:return
    x,z=dz/size*width/2,-dx/size*width/2
    quad=[(ax-x,y,az-z),(bx-x,y,bz-z),(bx+x,y,bz+z),(ax+x,y,az+z)]
    if mat in ("PaintLine","Crossing"):
        polygon=Polygon([(x,z) for x,_,z in quad])
        if not road.covers(polygon):
            surface(road.intersection(polygon),y,mat,4)
            return
    pack.quad(tile((ax+bx)/2,(az+bz)/2),mat,quad)

def pillar(x,z,w,h,mat):
    pts=[(x-w/2,z-w/2),(x+w/2,z-w/2),(x+w/2,z+w/2),(x-w/2,z+w/2)]
    fixtures.append(Polygon(pts))
    for a,b in zip(pts,pts[1:]+pts[:1]): panel(a,b,.1,h,mat)

def inset(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))

roads=json.loads((ROOT/"Sources/NYC/roads.json").read_text())
buildings=json.loads((ROOT/"Sources/NYC/buildings.json").read_text())
# Match the outer limits to the area actually covered by the source query.
domain=box(*(-348,-363,321,337))
centerlines=[];seventh={};road_names=[]
for r in roads:
    lines=pieces(geometry(r),"LineString")
    label=" ".join(r["full_street_name"].split()).replace(" ST"," St").replace(" AVE"," Ave")
    if r["rw_type"]!="1":continue
    width=float(r.get("streetwidth") or 33)*.3048
    for line in lines:
        road_names.append((label,line))
        if label=="7 Ave":
            for p in (line.coords[0],line.coords[-1]):seventh[tuple(p)]=True
        for seg in pieces(line.intersection(domain),"LineString"):
            for a,b in zip(seg.coords,list(seg.coords)[1:]):
                centerlines.append(dict(ax=a[0],az=a[1],bx=b[0],bz=b[1],width=width,name=label))
roadbeds=json.loads((ROOT/"Sources/NYC/roadbeds.json").read_text())
network=unary_union([geometry(row).intersection(domain) for row in roadbeds]).buffer(0)
# Include only the connected street network around Times Square.
road=max(pieces(network,"Polygon"),key=lambda p:p.area).simplify(.065,preserve_topology=True)
surface(road,0,"Asphalt",4)
pools=unary_union(curb_puddles(road,centerlines))
surface(pools,.007,"Puddle",4)
print(f"Puddles cover {100*pools.area/road.area:.2f}% of the driveable carriageway")
sidewalk=domain.buffer(105).difference(road)
surface(sidewalk,.14,"Paving",5)
edges=[]
for ring in [road.exterior,*road.interiors]:
    for a,b in zip(ring.coords,list(ring.coords)[1:]):
        edges.append(dict(ax=a[0],az=a[1],bx=b[0],bz=b[1]))
        panel(a,b,0,.14,"Kerb")
        if abs(a[0]-b[0])<.01 and abs(abs(a[0])-348)<.01 or abs(a[1]-b[1])<.01 and (abs(a[1]+363)<.01 or abs(a[1]-337)<.01) or abs(a[0]-321)<.01 and abs(b[0]-321)<.01:
            panel(a,b,0,.9,"Closure")
for s in centerlines:
    a=(s["ax"],s["az"]);b=(s["bx"],s["bz"]);size=math.dist(a,b)
    if size<26:continue
    dx=(b[0]-a[0])/size;dz=(b[1]-a[1])/size
    def at(t,side=0):return (a[0]+dx*t-dz*side,a[1]+dz*t+dx*side)
    width=s["width"];road_details(size,width,at,road,tile,pack);lanes=max(2,round(width/3.6))
    for lane in range(1,lanes):
        offset=(lane/lanes-.5)*width
        for along in range(14,int(size)-15,9):
            stripe(at(along,offset),at(along+3,offset),.12,.019,"PaintLine")
    for along in (9,size-9):
        for j in np.arange(-width*.43,width*.45,.92):
            stripe(at(along-1.8,j),at(along+1.8,j),.44,.024,"Crossing")
    def curb_station(t,side):
        start=Point(at(t))
        ray=LineString([start,at(t,side*28)])
        intersections=ray.intersection(road.boundary)
        if intersections.is_empty or not road.covers(start):return None
        return side*start.distance(nearest_points(start,intersections)[1])
    if math.dist(at(size/2),(0,0))<300 and size>50:
        curb=curb_station(11,1)
        if curb is not None:
            px,pz=at(11,curb+1)
            pillar(px,pz,.16,5.7,"Metal")
            tip=at(11,curb-3.2)
            panel((px,pz),tip,5.46,5.6,"Metal")
            panel(tip,at(11,curb-2.7),4.55,5.48,"Signal")
            if s["name"]=="7 Ave":panel(at(11,curb-.6),at(11,curb+1.85),3.8,4.18,"StreetSign")
    if size>80:
        for along in range(25,int(size)-9,34):
            curb=curb_station(along,-1)
            if curb is None:continue
            px,pz=at(along,curb-.85)
            pillar(px,pz,.17,6.2,"Metal")
            panel((px,pz),at(along,curb+.65),6.0,6.18,"Lamp")
survey=load_survey(ROOT/"Sources/NYC/midtown-3d.json.gz")
surveyed=set();bay_count=0;detailed_buildings=set()
avenue=unary_union([line for label,line in road_names if label in ("7 Ave","BROADWAY")])
campaign_positions=[[] for _ in range(14)]
rng=random.Random(1029);facade_count=0;posters=0
for row in buildings:
    raw=geometry(row)
    for p in pieces(raw,"Polygon"):
        p=orient(p.simplify(.22,preserve_topology=True),1)
        if p.area<35 or not p.intersects(domain.buffer(40)):continue
        center=p.centroid;h=max(5,float(row.get("height_roof") or 45)*.3048)
        k=rng.randrange(4);facade_count+=1
        if h>48:k=(0,1,2,4,5)[int(row['bin'])%5]
        elif h<28:k=(3,5,6)[int(row['bin'])%3]
        module_width,module_height=((26,11.2),(20,17.4),(15,17.7),(16,10.5),(13,7),(12,16),(7.3,4.2))[k]
        model=SurveyBuilding(survey[row["bin"]]) if row["bin"] in survey else None
        if model and model.matches(p):
            count=model.emit(pack,tile,f"Facade{k}",(module_width,module_height),avenue if p.distance(avenue)<65 else None)
            if count:
                detailed_buildings.add(row["bin"]);bay_count+=count
            surveyed.add(row["bin"])
            footprints.extend(pieces(p.union(model.footprint).simplify(.08,preserve_topology=True),"Polygon"))
        else:
            model=None
            surface(p,h,"Roof",9)
            footprints.append(p)
        for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
            lx,lz=b[0]-a[0],b[1]-a[1];length=math.hypot(lx,lz)
            if length<.22:continue
            shift=rng.random()
            if not model:panel(a,b,.12,h,f"Facade{k}",max(.05,length/module_width),h/module_height,shift)
            mid=Point(inset(a,b,.5));near=mid.distance(road)
            if model and length>4 and near<28:
                # The footprint and 3D surfaces came from different surveys. Bring the
                # dressing out to the actual street wall when the newer outline is inset.
                normal=(lz/length,-lx/length)
                offsets=[(line.interpolate(line.project(mid)).x-mid.x)*normal[0]+
                         (line.interpolate(line.project(mid)).y-mid.y)*normal[1]
                         for line,low,high in model.frontages if low<5 and high>4 and line.distance(mid)<3]
                shift=max([0,*offsets])+.09
                a=(a[0]+normal[0]*shift,a[1]+normal[1]*shift);b=(b[0]+normal[0]*shift,b[1]+normal[1]*shift)
            if near<14 and length>4:
                panel(a,b,.15,min(h,4.5),"Interior"+str(facade_count%3),length/13,1,0,.035)
                panel(a,b,4.4,min(h,4.75),"Metal",offset=.13)
            # Times Square's advertising district faces Broadway and Seventh Avenue.
            core=min(line.distance(mid) for label,line in road_names if label in ("7 Ave","BROADWAY"))
            if core<77 and abs(mid.y)<255 and near<17 and 6<length<95 and h>8:
                bays=max(1,int(length/5))
                for bay in range(bays):
                    t=(bay+.5)/bays
                    if bay%4==1:
                        install_module("door_centered_small_01",a,b,t,.14,1.15)
                    if bay%2==0 or core>33:
                        install_module("window_centered_double_01" if bay%3 else "window_centered_large_01",a,b,t,5.25,1.12)
                    install_module("cornice_standard_standard_01",a,b,t,4.7,length/(3*bays),.21)
                    if core>=56 and bay%3==0:
                        left=inset(a,b,max(0,t-.45/bays));right=inset(a,b,min(1,t+.45/bays))
                        panel(left,right,3.05,4.12,"Retail"+str((bay+facade_count)%6),offset=.72)
                if h>20:
                    for y in (10.0,min(h-1,18.6)):
                        panel(a,b,y,y+.32,"Kit_trim_01",length/4,.12,0,.23)
            frontage=model.facade_height(mid,h) if model else h
            style=int(row['bin'])%5
            if core<56 and abs(mid.y)<245 and near<22 and length>5 and h>6:
                shop=(int(row['bin'])+round(mid.x/7)+round(mid.y/9))%10
                marquees(a,b,frontage,style,shop,panel,inset,pack,tile,road,fixtures)
            if core<54 and abs(mid.y)<220 and near<26 and length>4.2 and frontage>10:
                bottom=5.3
                for deck in range(3):
                    height=min(frontage-2-bottom,rng.uniform(6,14) if deck==0 else rng.uniform(9,19))
                    if height<4:break
                    left=inset(a,b,.03);right=inset(a,b,.96)
                    panel(left,right,bottom-.18,bottom+height+.18,"Frame",offset=.30)
                    # Split long billboard faces into distinct printed campaigns.
                    count=max(1,round(length/(12,22,15,26,18)[style]))
                    for idx in range(count):
                        aa=inset(left,right,(idx+.012)/count);bb=inset(left,right,(idx+.988)/count)
                        x,z=inset(aa,bb,.5)
                        position=(x,bottom+height*.5,z)
                        first=(posters+5*idx+int(row['bin']))%14
                        # Prefer artwork unseen nearby, including the other side of a corner.
                        candidates=[(first+i)%14 for i in range(14)]
                        art=max(candidates,key=lambda i:min((math.dist(position,q) for q in campaign_positions[i]),default=10000))
                        campaign_positions[art].append(position)
                        panel(aa,bb,bottom,bottom+height,"Poster"+str(art),offset=.39)
                    posters+=1;bottom+=height+.64
        if row['bin']=='1022581':
            # The slender northern end of One Times Square carries the stacked screens.
            for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
                if math.dist(a,b)<2 or inset(a,b,.5)[1]>center.y+3:continue
                for level,(low,high) in enumerate(((7,18),(19,34),(35,53),(54,76),(77,h-2))):
                    if high<=low:continue
                    panel(a,b,low-.3,high+.3,"Frame",offset=.7)
                    panel(a,b,low,high,"Poster"+str([4,1,7,0,6][level]),offset=.82)
            pillar(center.x,center.y,.44,h+9,"Chrome")
        # Shallow rooftop parapet around the surveyed perimeter.
        if h>14 and not model:
            for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):panel(a,b,h-.5,h+.35,"Roof")
# The Empire State Building is visible beyond the driving district at its surveyed position.
if "1015862" in survey:
    SurveyBuilding(survey["1015862"]).emit(pack,tile,"Facade1",(20,17.4))
def skyline_tile(x,z):return f"skyline_{math.floor(x/260)}_{math.floor(z/260)}"
for bin_id,faces in load_survey(ROOT/"Sources/NYC/skyline-3d.json.gz").items():
    material=int(bin_id)%3
    dimensions=((26,11.2),(20,17.4),(15,17.7))[material]
    SurveyBuilding(faces).emit(pack,skyline_tile,f"Facade{material}",dimensions)
print(f"Recessed glazing: {bay_count} bays across {len(detailed_buildings)} buildings")
print(f"Official 3D geometry matches {len(surveyed)} district building IDs")
# Duffy Square's red TKTS stairs face south. The elevation is a visual approximation.
stair_ground=project(-73.98504,40.75914)
for n in range(14):
    x,z=stair_ground
    # The local Manhattan grid runs NE/SW. Each step recedes toward 47th Street.
    along=(.46,-.888);across=(.888,.46)
    def step_point(d,w):return (x+along[0]*d+across[0]*w,z+along[1]*d+across[1]*w)
    if n==0:fixtures.append(Polygon([step_point(0,-5.5),step_point(7.56,-5.5),step_point(7.56,5.5),step_point(0,5.5)]))
    a=step_point(n*.54,-5.5);b=step_point(n*.54,5.5)
    panel(b,a,.14,.3+n*.22,"Steps");stripe(step_point(n*.54+.27,-5.5),step_point(n*.54+.27,5.5),.54,.31+n*.22,"Steps")
# Southbound timed sprint ends just before the W 42 St intersection.
nodes=sorted(seventh,key=lambda p:p[1])
def junction(street):
    return min(nodes,key=lambda p:min(l.distance(Point(p)) for name,l in road_names if name==street))
gates=[junction("W "+str(i)+" St") for i in (47,46,45,44,43,42)]
start=inset(gates[0],gates[1],.15)
heading=math.atan2(gates[1][0]-start[0],start[1]-gates[1][1])
for block,(a,b) in enumerate(zip(gates,gates[1:])):
    length=math.dist(a,b);dx,dz=(b[0]-a[0])/length,(b[1]-a[1])/length
    for j,(t,side,stand) in enumerate(((.29,1,True),(.67,-1,True),(.45,(-1)**block,False))):
        pos=Point(inset(a,b,t));end=(pos.x+dz*side*47,pos.y-dx*side*47)
        crossing=LineString([pos,end]).intersection(road.boundary)
        if crossing.is_empty:continue
        curb=nearest_points(pos,crossing)[1];offset=side*(2.45 if stand else 3.5)
        sidewalk_fixture(curb.x+dz*offset,curb.y-dx*offset,dx,dz,block*3+j,stand,road,footprints,fixtures,panel,pack,tile)
people,parked,loop=populate(domain,road,footprints,fixtures,centerlines)
obstacles=[]
for poly in [*footprints,*fixtures]:
    for a,b in zip(poly.exterior.coords,list(poly.exterior.coords)[1:]):
        obstacles.append(dict(ax=a[0],az=a[1],bx=b[0],bz=b[1]))
start=(start[0]+math.cos(heading)*2.2,start[1]+math.sin(heading)*2.2)
print("Population",len(people),"parked",len(parked),"collision surfaces",len(obstacles))
write_json("District",dict(people=people,parked=parked,trafficLoop=loop,solids=obstacles,spawnX=start[0],spawnZ=start[1],spawnHeading=heading,edges=edges,roads=centerlines,
    gates=[dict(x=p[0],z=p[1],name="W "+str(i)+" St") for p,i in zip(gates[1:],(46,45,44,43,42))]))
pack.save("TimesSquare")
print(f"{facade_count} footprints, {len(centerlines)} road lines, {len(edges)} boundary segments, {posters} advertising faces",start,heading,gates)
