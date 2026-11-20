using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace StreetSlip
{
    internal sealed class StreetActorView
    {
        sealed class DrawGroup
        {
            public Mesh mesh;
            public Material material;
            public Matrix4x4[] matrices=new Matrix4x4[128];
            public int count;
            public void Add(Matrix4x4 m)
            {
                if(count==matrices.Length)Array.Resize(ref matrices,matrices.Length*2);
                matrices[count++]=m;
            }
        }
        readonly Dictionary<(int,int,int),List<DrawGroup>> models=new Dictionary<(int,int,int),List<DrawGroup>>();
        readonly List<DrawGroup> draws=new List<DrawGroup>();
        readonly Matrix4x4[] overflow=new Matrix4x4[1023];
        readonly string[] paints={"236a9b","e3d2ac","dfbe26","9b3644","718a78","4d5263"};

        public StreetActorView(Dictionary<string,Material> library,List<UnityEngine.Object> owned,Transform player)
        {
            foreach(string file in new[]{"Residents","Traffic","Concept"})
            using(var stream=new MemoryStream(Resources.Load<TextAsset>("Midtown/"+file).bytes))
            MeshContent.Read(stream,(group,surface,raw,indices)=>{
                var mesh=MidtownDrive.CreateMesh(group,raw,indices);owned.Add(mesh);
                bool citizen=file=="Residents";int pose=0,first=0,last=paints.Length;
                if(citizen){var id=group.Substring(1).Split('_');first=int.Parse(id[0]);last=first+1;pose=int.Parse(id[1]);}
                for(int model=first;model<last;model++)
                {
                    if (!citizen && (file=="Concept") != (model==0 || model==3 || model==4))continue;
                    var key=(citizen?2:1,model,pose);
                    if(!models.TryGetValue(key,out var pieces))models[key]=pieces=new List<DrawGroup>();
                    var material=library[surface];
                    if(!citizen && surface=="Paint")
                    {
                        material=new Material(material);ColorUtility.TryParseHtmlString("#"+paints[model],out Color shade);
                        material.SetColor("_BaseColor",shade);owned.Add(material);
                    }
                    material.enableInstancing=true;
                    var draw=new DrawGroup{mesh=mesh,material=material};pieces.Add(draw);draws.Add(draw);
                }
            });
            var shadow=Resources.Load<Material>("ContactShadow");
            var chassis=GroundShadow(2.26f,4.85f);var feet=GroundShadow(.65f,.49f);
            owned.Add(chassis);owned.Add(feet);
            var carShadow=new DrawGroup{mesh=chassis,material=shadow};
            var footShadow=new DrawGroup{mesh=feet,material=shadow};
            draws.Add(carShadow);draws.Add(footShadow);
            foreach(var pair in models)pair.Value.Add(pair.Key.Item1==1?carShadow:footShadow);
            var contact=new GameObject("Chassis contact shadow");contact.transform.SetParent(player,false);
            contact.AddComponent<MeshFilter>().sharedMesh=chassis;
            var renderer=contact.AddComponent<MeshRenderer>();renderer.sharedMaterial=shadow;renderer.shadowCastingMode=ShadowCastingMode.Off;
        }
        static Mesh GroundShadow(float width,float length)
        {
            float x=width*.5f,z=length*.5f;var m=new Mesh{name="Contact footprint"};
            m.vertices=new[]{new Vector3(-x,.037f,-z),new Vector3(-x,.037f,z),new Vector3(x,.037f,z),new Vector3(x,.037f,-z)};
            m.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};m.triangles=new[]{0,1,2,0,2,3};
            m.RecalculateBounds();return m;
        }
        public void Draw(DriveSession drive)
        {
            foreach(var g in draws)g.count=0;
            float sx=Mathf.Sin(drive.Heading),cz=Mathf.Cos(drive.Heading);
            foreach(var a in drive.Life.Actors)
            {
                float dx=a.x-drive.X,dz=a.z-drive.Z,dist=dx*dx+dz*dz;
                if(a.active==0 || dist>(a.type==2?135*135:230*230) || (dist>400 && dx*sx-dz*cz < -15))continue;
                var m=Matrix4x4.TRS(new Vector3(a.x,a.type==2?.14f:0,-a.z),Quaternion.Euler(0,a.heading*Mathf.Rad2Deg+(a.type==2?180:0),0),Vector3.one*a.scale);
                foreach(var g in models[(a.type,a.model,a.pose)])g.Add(m);
            }
            foreach(var g in draws)
            {
                if(g.count==0)continue;
                var rp=new RenderParams(g.material){shadowCastingMode=ShadowCastingMode.Off,receiveShadows=true,worldBounds=new Bounds(Vector3.zero,Vector3.one*2100)};
                for(int i=0;i<g.count;i+=1023)
                {
                    int n=Math.Min(1023,g.count-i);
                    if(i==0)Graphics.RenderMeshInstanced(rp,g.mesh,0,g.matrices,n);
                    else{Array.Copy(g.matrices,i,overflow,0,n);Graphics.RenderMeshInstanced(rp,g.mesh,0,overflow,n);}
                }
            }
        }
    }
}
