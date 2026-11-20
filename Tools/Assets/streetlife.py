"""Populate only verified walkable spaces; reserve a swept volume for each walking lane."""
import math, random
from collections import defaultdict
from shapely.geometry import Point,LineString
from shapely.ops import unary_union

def populate(domain,road,footprints,fixtures,roads):
    rng=random.Random(1442)
    solids=unary_union([*footprints,*fixtures])
    walkable=domain.difference(road.buffer(.55).union(solids.buffer(.50)))
    reservations=defaultdict(list);people=[];parked=[]
    def cells(bounds):
        x0,z0,x1,z1=bounds
        for x in range(math.floor(x0/8),math.floor(x1/8)+1):
            for z in range(math.floor(z0/8),math.floor(z1/8)+1):yield (x,z)
    def reserve(area):
        keys=list(cells(area.bounds))
        if any(o.intersects(area) for k in keys for o in reservations[k]):return False
        for k in keys:reservations[k].append(area)
        return True
    for s in sorted(roads,key=lambda r:0 if r["name"]=="7 Ave" else 1):
        x,z,dx,dz=s['ax'],s['az'],s['bx']-s['ax'],s['bz']-s['az']
        length=math.hypot(dx,dz)
        if length<25:continue
        dx/=length;dz/=length
        def at(t,side):return (x+dx*t-dz*side,z+dz*t+dx*side)
        core=abs(at(length/2,0)[0])<160 and abs(at(length/2,0)[1])<245
        targets=min(128,int(length*(1.3 if core else .17)))
        added=0
        for _ in range(targets*10):
            side=rng.choice([-1,1])*(s['width']/2+rng.uniform(1.1,13 if core else 5))
            t=rng.uniform(4,length-4);span=rng.uniform(3.5,13) if rng.random()<.60 else .02
            a=at(t,side);b=at(min(length-2,t+span),side)
            # Reserve both speakers atomically. Face one another across a conversational gap.
            if core and span<1 and rng.random()<.88:
                partner=at(t+rng.uniform(.8,1.3),side+rng.uniform(-.65,.65))
                group=Point(a).buffer(.39).union(Point(partner).buffer(.39))
                if walkable.covers(group) and reserve(group):
                    angle=math.atan2(partner[0]-a[0],a[1]-partner[1]);phase=rng.random()
                    first=rng.randrange(8);second=(first+rng.randrange(1,8))%8
                    for pos,h,role,model in [(a,angle,1,first),(partner,angle+math.pi,2,second)]:
                        people.append(dict(ax=pos[0],az=pos[1],bx=pos[0]+.001,bz=pos[1],model=model,
                            phase=phase,speed=0,heading=h,activity=role,scale=rng.uniform(.94,1.065)))
                    added+=2
                    if added>=targets:break
                continue
            path=LineString([a,b]).buffer(.37)
            if walkable.covers(path) and reserve(path):
                people.append(dict(ax=a[0],az=a[1],bx=b[0],bz=b[1],model=rng.randrange(8),phase=rng.random(),
                    speed=rng.uniform(.68,1.18) if span>1 else 0,heading=rng.uniform(-math.pi,math.pi),scale=rng.uniform(.94,1.065)))
                added+=1
                if added>=targets:break
        if s['name']!='7 Ave' and length>48 and len(parked)<55:
            for t in range(19,int(length)-13,20):
                if rng.random()<.44:continue
                px,pz=at(t,s['width']/2-1.6)
                extent=LineString([at(t-2.2,s['width']/2-1.6),at(t+2.2,s['width']/2-1.6)]).buffer(1)
                if road.covers(extent) and not solids.intersects(extent):
                    parked.append(dict(x=px,z=pz,heading=math.atan2(dx,-dz),paint=rng.randrange(6)))
    junctions=defaultdict(set)
    for r in roads:
        for p in [(r['ax'],r['az']),(r['bx'],r['bz'])]:junctions[tuple(round(v,2) for v in p)].add(r['name'])
    def cross(ave,street):
        return next(p for p,names in junctions.items() if ave in names and street in names)
    waypoints=[cross('7 Ave','W '+str(i)+' St') for i in (46,45,44,43)]
    waypoints += [cross('8 Ave','W '+str(i)+' St') for i in (43,44,45,46)]
    # A few attended crossings on side streets. The simulation yields to vehicles.
    for street in ('W 44 St','W 46 St'):
        r=next(r for r in roads if r['name']==street and abs(r['bx']-r['ax'])>50 and abs(r['bx'])<290)
        a=(r['ax'],r['az']);b=(r['bx'],r['bz']);l=math.dist(a,b);dx=(b[0]-a[0])/l;dz=(b[1]-a[1])/l
        for station in (12,l-12):
            x=a[0]+dx*station;z=a[1]+dz*station;w=r['width']/2+1.4
            p=(x-dz*w,z+dx*w);q=(x+dz*w,z-dx*w);swept=LineString([p,q]).buffer(.4)
            if not solids.intersects(swept) and reserve(swept):
                people.append(dict(ax=p[0],az=p[1],bx=q[0],bz=q[1],model=rng.randrange(8),phase=.2,speed=.95,heading=0,scale=1))
    return people,parked,[dict(x=x,z=z) for x,z in waypoints]
