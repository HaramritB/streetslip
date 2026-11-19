"""Check swept pedestrian paths against each other, fixed geometry and parked cars."""
import json, math
from shapely.geometry import LineString
from shapely.strtree import STRtree
from meshpack import OUT
map_data=json.loads((OUT/'District.json').read_text())
def line(path):
    return LineString([(path['ax'],path['az']),(path['bx'],path['bz'])])
residents=[line(p).buffer(.31*p['scale']) for p in map_data['people']]
pairs=STRtree(residents).query(residents,predicate='intersects').T
assert all(a==b for a,b in pairs), 'Overlapping residents'
fixed=[line(s) for s in map_data['solids']]
walls=STRtree(fixed)
assert not walls.query(residents,predicate='intersects').size, 'A pedestrian route intersects a facade, stair or fixture'
parked=[]
for car in map_data['parked']:
    dx=math.sin(car['heading'])*1.23; dz=-math.cos(car['heading'])*1.23
    parked.append(LineString([(car['x']-dx,car['z']-dz),(car['x']+dx,car['z']+dz)]).buffer(.91))
parked_tree=STRtree(parked)
assert not parked_tree.query(residents,predicate='intersects').size,'A pedestrian route intersects a parked car'
assert all(a==b for a,b in parked_tree.query(parked,predicate='intersects').T),'Overlapping parked cars'
assert not walls.query(parked,predicate='intersects').size,'A parked car intersects street geometry'
print(f"PASS  {len(residents)} swept paths, {len(parked)} parked chassis and {len(fixed)} solid edges")
