"""Place shallow irregular pools near actual curb edges; keep lane centres clear."""
import math
import random
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

def curb_puddles(road, streets):
    rng = random.Random(4663)
    pools = []
    for street in streets:
        dx = street['bx'] - street['ax']
        dz = street['bz'] - street['az']
        length = math.hypot(dx, dz)
        if length < 22:continue
        dx /= length
        dz /= length
        for station in range(13, int(length)-6, 8):
            for direction in (-1, 1):
                if rng.random() > .58:continue
                t = station + rng.uniform(-3, 3)
                center = Point(street['ax']+dx*t, street['az']+dz*t)
                ray=LineString([center,(center.x-dz*direction*18,center.y+dx*direction*18)])
                intersection=ray.intersection(road.boundary)
                if intersection.is_empty:continue
                curb=nearest_points(center,intersection)[1]
                cx, cz = curb.x-center.x, curb.y-center.y
                distance = math.hypot(cx,cz)
                if not (2.4 < distance < 16):continue
                if (dx*cz-dz*cx)*direction <= 0:continue
                inset = rng.uniform(.65,1.4)
                x = curb.x - cx/distance*inset
                z = curb.y - cz/distance*inset
                long, short = rng.uniform(1.4,4.0), rng.uniform(.28,.88)
                phase = rng.uniform(0,2*math.pi)
                outline = []
                for j in range(24):
                    a = j*math.tau/24
                    radius = 1+.16*math.sin(3*a+phase)+.1*math.cos(5*a-phase)+rng.uniform(-.045,.045)
                    u,v = radius*long*math.cos(a),radius*short*math.sin(a)
                    outline.append((x+dx*u-dz*v,z+dz*u+dx*v))
                shape = Polygon(outline)
                if road.covers(shape):pools.append(shape)
    return pools
