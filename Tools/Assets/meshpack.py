"""Small indexed mesh interchange used by both local players. Right-handed, Y-up."""
import math
import struct
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "StreetSlip/Assets/Resources/Midtown"


class Batch:
    def __init__(self):
        self.vertices = []
        self.indices = []
        self.lookup = {}

    def vertex(self, vertex):
        key = tuple(round(v, 5) for v in vertex)
        if key not in self.lookup:
            self.lookup[key] = len(self.vertices)
            self.vertices.append(key)
        return self.lookup[key]

    def tri(self, a, b, c):
        self.indices.extend(self.vertex(v) for v in (a, b, c))


class MeshPack:
    def __init__(self):
        self.batches = defaultdict(Batch)

    def quad(self, group, mat, points, uv=((0,0),(1,0),(1,1),(0,1))):
        a,b,c = points[:3]
        u = [b[i]-a[i] for i in range(3)]
        v = [c[i]-a[i] for i in range(3)]
        n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        length = math.sqrt(sum(x*x for x in n))
        if length < 1e-7:
            return
        normal = tuple(x/length for x in n)
        verts = [(*p, *normal, *t) for p,t in zip(points, uv)]
        batch = self.batches[group,mat]
        batch.tri(verts[0],verts[1],verts[2])
        batch.tri(verts[0],verts[2],verts[3])

    def save(self, name):
        with (OUT/(name+".bytes")).open("wb") as f:
            f.write(struct.pack("<4sI", b"SSM1", len(self.batches)))
            for (group, mat), batch in sorted(self.batches.items()):
                for label in (group,mat):
                    raw = label.encode()
                    f.write(struct.pack("<H",len(raw))+raw)
                f.write(struct.pack("<II",len(batch.vertices),len(batch.indices)))
                for v in batch.vertices:
                    f.write(struct.pack("<8f",*v))
                f.write(struct.pack("<%dI"%len(batch.indices), *batch.indices))
        print(name, len(self.batches), "batches,",sum(len(b.indices)//3 for b in self.batches.values()),"triangles")
