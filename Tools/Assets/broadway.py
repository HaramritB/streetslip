"""Street-facing marquees, projecting signs, upper-story piers and road ironwork."""
import math
from shapely.geometry import Polygon


def marquees(a,b,height,style,store,panel,inset,pack,tile,road,fixtures):
    length=math.dist(a,b)
    nx,nz=(b[1]-a[1])/length,(a[0]-b[0])/length
    group=tile(*inset(a,b,.5))
    def point(t,depth):
        x,z=inset(a,b,t)
        return x+nx*depth,z+nz*depth
    def deck(corners,material):
        vertices=[]
        for t,y,depth in corners:
            x,z=point(t,depth)
            vertices.append((x,y,z))
        pack.quad(group,material,vertices)
    def display(l,r):
        # Project the display cases around a recessed door. The windows and door
        # stay at different depths even at an oblique angle from the road.
        front=.66
        corners=[point(l,0),point(r,0),point(r,front),point(l,front)]
        shape=Polygon(corners)
        if road.intersects(shape.buffer(.10)):return
        fixtures.append(shape)
        panel(point(l,front),point(r,front),.14,.47,'Metal')
        panel(point(l,front),point(r,front),.47,2.76,'Interior'+str(store%3))
        for t in (l,(l+r)/2,r-.075/length):
            panel(point(t,front+.018),point(t+.075/length,front+.018),.47,2.82,'Frame')
        panel(point(l,0),point(l,front),.14,2.82,'Chrome')
        panel(point(r,front),point(r,0),.14,2.82,'Chrome')
        panel(point(l,front),point(r,front),2.76,2.82,'Frame')
        deck([(l,2.82,0),(r,2.82,0),(r,2.82,front),(l,2.82,front)],'Metal')

    n=max(1,round(length/15))
    for j in range(n):
        l=(j+.025)/n;r=(j+.975)/n
        brand=(store+j)%10
        entry=(l+r)*.5
        if (r-l)*length>5:
            display(l,entry-.85/length)
            display(entry+.85/length,r)
        theater=brand in (1,7)
        reach=2.65 if theater else 1.12
        left,right=point(l,reach),point(r,reach)
        panel(left,right,3.05,4.45,'Retail'+str(brand))
        panel(point(l,.06),left,3,4.48,'Frame')
        panel(right,point(r,.06),3,4.48,'Frame')
        deck([(l,3,reach),(r,3,reach),(r,3,.06),(l,3,.06)],'SteelCounter')
        deck([(l,4.48,.06),(r,4.48,.06),(r,4.48,reach),(l,4.48,reach)],'Metal')
        panel(left,right,2.94,3.04,'CanopyLight')
        panel(left,right,4.46,4.60,'Frame')
        if theater:
            # A row of separate downlights under the Broadway theater canopy.
            lamps=max(3,int((r-l)*length/.62))
            for k in range(lamps):
                t=l+(k+.5)*(r-l)/lamps;w=.075/length
                deck([(t-w,2.97,reach-.24),(t+w,2.97,reach-.24),
                      (t+w,2.97,reach-.42),(t-w,2.97,reach-.42)],'CanopyLight')
    # Projecting blades and theater boxes are visible down the street from the car.
    if length>8 and height>10:
        left,right=point(.20,.2),point(.20,2.3)
        top=min(height-.5,14+style*1.3)
        panel(left,right,4.9,top,'Blade'+str(store%5));panel(right,left,4.9,top,'Blade'+str(store%5),offset=.15)
        panel(right,point(.20+.16/length,2.3),4.9,top,'CanopyLight')
    if style in (1,3) and height>22:
        # Vertical fluted piers on masonry towers, aluminium fins on curtain walls.
        for j in range(1,int(length/4.3)):
            t=j*4.3/length;end=min(height,54 if style==1 else 38)
            panel(point(t,.24),point(t+.32/length,.24),7,end,'Limestone' if style==1 else 'Chrome')
            panel(point(t,0),point(t,.24),7,end,'Frame')


def road_details(length,width,at,road,tile,pack):
    for t,offset,radius in [(length*.34,width*.17,.40),(length*.78,-width*.22,.34)]:
        x,z=at(t,offset)
        points=[(x+radius*math.cos(a*math.tau/32),z+radius*math.sin(a*math.tau/32)) for a in range(32)]
        if not road.covers(Polygon(points)):continue
        batch=pack.batches[tile(x,z),'Ironwork'];center=(x,.012,z,0,1,0,.5,.5)
        verts=[(px,.012,pz,0,1,0,.5+(px-x)/(2*radius),.5+(pz-z)/(2*radius)) for px,pz in points]
        for i,v in enumerate(verts):batch.tri(center,verts[(i+1)%32],v)
    for t in (length*.23,length*.68):
        left=-width*.24;right=width*.30
        pts=[at(t,left),at(t+2.6,left+.05),at(t+2.48,right),at(t+.07,right+.08)]
        if road.covers(Polygon(pts)):
            if not Polygon(pts).exterior.is_ccw:pts.reverse()
            vertices=[(x,.003,z) for x,z in reversed(pts)]
            pack.quad(tile(*pts[0]),'RoadRepair',vertices,[(x/2.4,-z/2.4) for x,z in reversed(pts)])


def sidewalk_fixture(x,z,dx,dz,style,stand,road,footprints,fixtures,panel,pack,tile):
    """Place a double-faced newsstand or a triangular LED pylon inside clear sidewalk space."""
    def at(u,v):return x+dx*u+dz*v,z+dz*u-dx*v
    shape=[(-1.9,-.85),(1.9,-.85),(1.9,.85),(-1.9,.85)] if stand else [(-2.1,-1),(2.1,-1),(-.22,1.28)]
    vertices=[at(u,v) for u,v in shape];ground=Polygon(vertices)
    if road.intersects(ground.buffer(.55)) or any(p.intersects(ground.buffer(.2)) for p in footprints+fixtures):return
    fixtures.append(ground)
    def band(low,high,material,scale=1):
        ring=[at(u*scale,v*scale) for u,v in shape]
        for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            panel(b,a,low,high,material(i) if callable(material) else material)
        # Cap the roof so elevated cameras see a solid object.
        batch=pack.batches[tile(x,z),'Metal'];top=[(px,high,pz,0,1,0,0,0) for px,pz in ring]
        for i in range(1,len(top)-1):batch.tri(top[0],top[i],top[i+1])
    if stand:
        band(.14,.36,'Frame');band(.36,1.20,'SteelCounter');band(1.2,2.04,'Interior2',.96)
        band(2.04,2.43,lambda i:'Retail'+str((style+3)%10));band(2.43,2.53,'CanopyLight',1.08)
    else:
        band(.14,.66,'Metal');band(.66,3,'Retail'+str(style%10));base=3.02
        for i,h in enumerate((4.8,5.9,4.3)):
            band(base,base+h,lambda face:'Poster'+str((style+3*i+face*4)%14));base+=h
            band(base,base+.20,'Frame',1.02);base+=.20
