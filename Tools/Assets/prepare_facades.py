"""Convert selected existing Poly Haven glTF modules to a compact source kit in Blender."""
import sys,json,gzip
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index("--")+1])
groups={}
for name in ["door_centered_small_01","window_centered_large_01","window_centered_double_01","cornice_standard_standard_01","crown_standard_standard_01"]:
    obj=bpy.data.objects[name]
    if len(obj.data.polygons)>250:
        dec=obj.modifiers.new("Street distance","DECIMATE");dec.ratio=.24
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
    uv=m.uv_layers.active
    tris=[]
    for tri in m.loop_triangles:
        mat=m.materials[tri.material_index].name.split("facade_")[-1].split(".")[0]
        vertices=[]
        for loop in tri.loops:
            p=m.vertices[m.loops[loop].vertex_index].co;n=m.corner_normals[loop].vector
            vertices.append([round(t,5) for t in [p.x+1.5,p.z,-p.y,n.x,n.z,-n.y,*uv.data[loop].uv]])
        tris.append([mat,vertices])
    groups[name]=tris;ev.to_mesh_clear()
(root/'Sources/Architecture').mkdir(exist_ok=True)
with gzip.open(root/'Sources/Architecture/Facades.json.gz','wt') as f:json.dump(groups,f,separators=(',',':'))
print([(k,len(v)) for k,v in groups.items()])
