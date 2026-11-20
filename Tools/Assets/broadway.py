"""Street-facing marquees, projecting signs, upper-story piers and road ironwork."""
import math
from shapely.geometry import Polygon


def marquees(a,b,height,style,store,panel,inset):
    length=math.dist(a,b)
    nx,nz=(b[1]-a[1])/length,(a[0]-b[0])/length
    def point(t,depth):
        x,z=inset(a,b,t);return x+nx*depth,z+nz*depth
    # Continuous fascia with visible returns, canopy soffit and bulbs along its lip.
    for j in range(max(1,round(length/15))):
        n=max(1,round(length/15));l=(j+.025)/n;r=(j+.975)/n
        brand=(store+j)%10;left,right=point(l,1.12),point(r,1.12)
        panel(left,right,3.05,4.45,'Retail'+str(brand));panel(point(l,.06),left,3,4.48,'Frame');panel(right,point(r,.06),3,4.48,'Frame')
        panel(left,right,2.94,3.04,'CanopyLight');panel(left,right,4.46,4.60,'Frame')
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
