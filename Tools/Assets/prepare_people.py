"""Blender conversion of existing Rocketbox meshes and original idle/walk clips."""
import bpy, sys, math, json
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from meshpack import MeshPack, OUT
from crowd_models import adult_folders

root=Path(sys.argv[sys.argv.index("--")+1]);pack=MeshPack()
for index,folder in enumerate(adult_folders(root)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(folder/"Export"/(folder.name+".fbx")))
    rig=next(o for o in bpy.context.scene.objects if o.type=="ARMATURE")
    body=next(o for o in bpy.context.scene.objects if o.type=="MESH")
    # Reduce on the bind mesh once to keep topology stable throughout the walk.
    dec=body.modifiers.new("Crowd distance","DECIMATE");dec.ratio=.42
    bpy.context.view_layer.objects.active=body
    bpy.ops.object.modifier_move_to_index(modifier=dec.name,index=0)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    gender=folder.name[0].lower()
    for actionName,first_pose,poses in [("idle_neutral_01",0,1),("walk_neutral_01",1,8),
                                       ("gestic_talk_neutral_01",9,5),("gestic_listen_neutral_01",14,4)]:
        clip=next((root/"Assets/Animations").glob("*/"+gender+"_"+actionName+".max.fbx"))
        bpy.ops.import_scene.fbx(filepath=str(clip))
        ref=next(o for o in bpy.context.selected_objects if o.type=="ARMATURE")
        action=ref.animation_data.action
        constraints=[]
        for bone in rig.pose.bones:
            if bone.name not in ref.pose.bones:continue
            con=bone.constraints.new("COPY_TRANSFORMS")
            con.target=ref;con.subtarget=bone.name;con.owner_space='WORLD';con.target_space='WORLD'
            constraints.append((bone,con))
        # Strip the clip's object-level root motion; joint motion stays on the authored skeleton.
        start,end=action.frame_range
        for i in range(poses):
            bpy.context.scene.frame_set(round(start+(end-start)*(i+.15)/poses))
            ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
            pts=[ev.matrix_world @ v.co for v in m.vertices]
            lo=min(p.z for p in pts);hi=max(p.z for p in pts)
            pivot=rig.matrix_world @ rig.pose.bones["Bip01 Pelvis"].head
            scale=(1.65 if gender=='f' else 1.79)/(hi-lo)
            normal=ev.matrix_world.to_3x3().inverted().transposed()
            batch=pack.batches[f"p{index}_{first_pose+i}",f"Citizen{index}"]
            for tri in m.loop_triangles:
                mat=m.materials[tri.material_index].name.lower()
                # Each author's head/body/hair map occupies one quadrant of the packed atlas.
                u0,v0=(0,.5) if 'body' in mat else (.5,.5) if 'head' in mat else (0,0)
                for loop in tri.loops:
                    p=pts[m.loops[loop].vertex_index];n=(normal @ m.corner_normals[loop].vector).normalized()
                    uv=m.uv_layers.active.data[loop].uv
                    batch.indices.append(batch.vertex(((p.x-pivot.x)*scale,(p.z-lo)*scale,-(p.y-pivot.y)*scale,n.x,n.z,-n.y,u0+.5*min(.999,max(.001,uv.x)),v0+.5*min(.999,max(.001,uv.y)))))
            ev.to_mesh_clear()
        for bone,con in constraints:bone.constraints.remove(con)
        bpy.data.objects.remove(ref,do_unlink=True)
pack.save("Residents")
