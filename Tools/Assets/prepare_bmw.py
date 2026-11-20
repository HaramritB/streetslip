"""Run with Blender --background --factory-startup --python-exit-code 1 -P this.py -- /path/to/bmw.obj"""
import bpy
from mathutils import Vector
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from meshpack import MeshPack, OUT

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=sys.argv[sys.argv.index("--")+1])
traffic="--traffic-lod" in sys.argv
objects = sorted(bpy.context.scene.objects,key=lambda o:o.name)
scale = 4.38 / (319.22+274.81)

def position(v):
    return ((v.y-2.16)*scale,(v.z+7.25)*scale,(v.x-22.2)*scale)

def center(obj):
    corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return sum(corners,Vector((0,0,0)))/8

def wheel_key(p):
    return ("front" if p.x<0 else "rear")+("R" if p.y>0 else "L")

wheels = {wheel_key(center(o)):position(center(o)) for o in objects if "TireRubber" in o.name}
assert len(wheels)==4
(OUT/"Wheels.json").write_text(json.dumps({"wheels":[dict(name=n,x=p[0],y=p[1],z=p[2]) for n,p in sorted(wheels.items())]},indent=2)+"\n")
materials = {
 "CarShellNew":"Paint", "Glass":"Glass", "Tailight":"TailLamp", "TireRubber":"Tire",
 "BMWWhite":"White", "BMWSilver":"Chrome", "BMWBlue":"BadgeBlue","BMWBlack":"Black",
 "HeadlightGlass":"LampLens", "HeadLightGlass":"LampLens","HeadLightAngelEye":"Lamp",
 "HeadlightChrome":"Chrome","HeadlightMatte":"Alloy","ChromeMatte":"Alloy","Chrome":"Chrome",
 "Plate":"Plate","Mirror":"Chrome","Material":"Caliper","Brake":"Brake","Interior":"Interior",
}
pack=MeshPack()
for o in objects:
    if o.type!="MESH":
        continue
    group = wheel_key(center(o)) if o.name.startswith(("Tire","Brake")) else "body"
    pivot = wheels.get(group,(0,0,0))
    # Keep silhouette and main crease lines while reducing the studio subdivision mesh.
    if len(o.data.polygons)>180:
        dec=o.modifiers.new("Realtime reduction","DECIMATE")
        dec.ratio=(.052 if group=="body" else .033) if traffic else (.32 if group=="body" else .23)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh()
    m.calc_loop_triangles()
    normal_matrix=o.matrix_world.to_3x3().inverted().transposed()
    plate_bounds=None
    if o.name.lower()=='plate' and not traffic:
        points=[position(o.matrix_world @ vertex.co) for vertex in m.vertices]
        plate_bounds=[(min(p[i] for p in points),max(p[i] for p in points)) for i in (0,1)]
    for tri in m.loop_triangles:
        mat=m.materials[tri.material_index]
        label=materials.get(mat.name if mat else "", "Black")
        if traffic:
            pivot=(0,0,0); label=label if label in ("Paint","Glass","TailLamp","Tire","Alloy","Chrome","Lamp") else "Black"
        batch=pack.batches["traffic" if traffic else group,label]
        for loop in tri.loops:
            vert=m.vertices[m.loops[loop].vertex_index]
            p=position(o.matrix_world @ vert.co)
            n=(normal_matrix @ m.corner_normals[loop].vector).normalized()
            uv=(0.,0.)
            if label=='Plate' and plate_bounds:
                uv=tuple((p[i]-low)/(high-low) for i,(low,high) in enumerate(plate_bounds))
            batch.indices.append(batch.vertex((p[0]-pivot[0],p[1]-pivot[1],p[2]-pivot[2],n.y,n.z,n.x,*uv)))
    ev.to_mesh_clear()
pack.save("Traffic" if traffic else "BMW1M")
