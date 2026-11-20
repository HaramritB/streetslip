"""Convert Eric Chadwick's CC BY 4.0 Car Concept GLB to a traffic mesh in Blender."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from meshpack import MeshPack

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
points=[o.matrix_world@Vector(co) for o in objects for co in o.bound_box]
lo,hi=([f(p[i] for p in points) for i in range(3)] for f in (min,max))
scale=min(4.38/(hi[1]-lo[1]),1.91/(hi[0]-lo[0]));cx=(lo[0]+hi[0])/2;cy=(lo[1]+hi[1])/2
palette={'Paint 1 Carmine':'Paint','Paint 2 Carmine':'Alloy','Glass':'Glass','Brakelight':'TailLamp','Signallight':'TailLamp','Headlight':'Lamp','Mirror':'Chrome','Tireside':'Tire','Tiretread':'Tire','Rim1':'Chrome','Rim2':'Alloy','Disc':'Brake','Brake':'Caliper','License':'Black'}
pack=MeshPack()
for obj in objects:
    if len(obj.data.polygons)>200:
        dec=obj.modifiers.new('Street distance','DECIMATE');dec.ratio=.17
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
    normal_matrix=ev.matrix_world.to_3x3().inverted().transposed()
    for tri in mesh.loop_triangles:
        material=mesh.materials[tri.material_index];batch=pack.batches['concept',palette.get(material.name if material else '', 'Black')]
        for loop in tri.loops:
            p=ev.matrix_world@mesh.vertices[mesh.loops[loop].vertex_index].co
            n=(normal_matrix@mesh.corner_normals[loop].vector).normalized()
            batch.indices.append(batch.vertex(((cx-p.x)*scale,(p.z-lo[2])*scale,(p.y-cy)*scale,-n.x,n.z,n.y,0.,0.)))
    ev.to_mesh_clear()
pack.save('Concept')
