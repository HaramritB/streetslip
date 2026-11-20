using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace StreetSlip
{
    public sealed class MidtownDrive : MonoBehaviour
    {
        const string Root="Midtown/";
        DriveSession drive;
        Transform car, shell;
        Camera chase;
        readonly Dictionary<string,Transform> wheels=new Dictionary<string,Transform>();
        readonly Dictionary<string,Material> materials=new Dictionary<string,Material>();
        readonly List<UnityEngine.Object> transient=new List<UnityEngine.Object>();
        WetStreet wetStreet;
        DriveHud hud;
        StreetActorView streetActors;
        PlayerVerification verification;
        Vector2 viewAngle;
        public DriveSession Session => drive;

        static T Data<T>(string name) => JsonUtility.FromJson<T>(Resources.Load<TextAsset>(Root+name).text);
        static Vector3 Position(float x,float y,float z) => new Vector3(x,y,-z);
        static Transform Child(string name,Transform parent)
        {
            var obj=new GameObject(name);
            obj.transform.SetParent(parent,false);
            return obj.transform;
        }

        void Awake()
        {
            Application.targetFrameRate=60;
            drive=new DriveSession(Data<District>("District"));
            verification=PlayerVerification.FromArguments();
            if(verification==null)drive.Best=PlayerPrefs.GetFloat("SeventhSprintBest",0);
            var palette=Data<Palette>("Materials");
            foreach (var surface in palette.materials) materials.Add(surface.name,MakeMaterial(surface));
            car=Child("BMW 1 Series M",transform);
            shell=Child("Body",car);
            foreach (var w in Data<WheelSet>("Wheels").wheels)
            {
                var t=Child(w.name,car);t.localPosition=Position(w.x,w.y,w.z);wheels.Add(w.name,t);
            }
            LoadGeometry("TimesSquare",false);
            LoadGeometry("BMW1M",true);
            streetActors=new StreetActorView(materials,transient,car);
            ConfigureLight();
            chase=Child("Chase camera",transform).gameObject.AddComponent<Camera>();
            chase.tag="MainCamera";chase.fieldOfView=68;chase.nearClipPlane=.18f;chase.farClipPlane=1700;
            chase.clearFlags=CameraClearFlags.Skybox;
            chase.allowHDR=true;chase.GetUniversalAdditionalCameraData().renderPostProcessing=true;
            chase.gameObject.AddComponent<AudioListener>();
            wetStreet=Child("Wet asphalt reflection camera",transform).gameObject.AddComponent<WetStreet>();
            wetStreet.Follow(chase);
            gameObject.AddComponent<MotorAudio>().Follow(drive);
            hud=new DriveHud(drive);
            Pose();
        }

        Material MakeMaterial(Surface s)
        {
            var saved=Resources.Load<Material>("Surfaces/"+s.name);
            if(saved)return saved;
            var m=new Material(Resources.Load<Material>("RuntimeLit"));transient.Add(m);
            ApplySurface(m,s);return m;
        }
        public static void ApplySurface(Material m,Surface s)
        {
            m.name=s.name;m.enableInstancing=true;
            if(s.name=="Asphalt" || s.name=="Puddle"){
                m.shader=Shader.Find("StreetSlip/Wet Asphalt");
                m.SetFloat("_Water",s.name=="Puddle"?1:0);
                m.SetTexture("_BaseMap",Texture(s.texture));m.SetTexture("_Roughness",Texture(s.roughnessMap));return;
            }
            ColorUtility.TryParseHtmlString("#"+s.color,out Color color);color.a=s.alpha;
            m.SetColor("_BaseColor",color);m.SetFloat("_Metallic",s.metal);m.SetFloat("_Smoothness",1-s.rough);
            if (!string.IsNullOrEmpty(s.texture)) m.SetTexture("_BaseMap",Texture(s.texture));
            if (s.glow>0)
            {
                m.EnableKeyword("_EMISSION");m.SetColor("_EmissionColor",(string.IsNullOrEmpty(s.emissionMap)?color:Color.white)*s.glow);
                if (!string.IsNullOrEmpty(s.emissionMap))m.SetTexture("_EmissionMap",Texture(s.emissionMap));
            }
            if(s.cutout){m.SetFloat("_AlphaClip",1);m.SetFloat("_Cutoff",.45f);m.SetFloat("_Cull",0);m.EnableKeyword("_ALPHATEST_ON");m.renderQueue=(int)RenderQueue.AlphaTest;}
            if (s.alpha<1)
            {
                m.SetFloat("_Surface",1);m.SetFloat("_ZWrite",0);m.SetFloat("_SrcBlend",(int)BlendMode.SrcAlpha);
                m.SetFloat("_DstBlend",(int)BlendMode.OneMinusSrcAlpha);m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                m.renderQueue=(int)RenderQueue.Transparent;
            }
            if (s.name=="StreetSign" || s.name=="Signal" || s.name=="Closure")m.SetFloat("_Cull",0);
        }
        static Texture2D Texture(string file) => Resources.Load<Texture2D>(Root+Path.GetFileNameWithoutExtension(file));

        void LoadGeometry(string asset,bool vehicle)
        {
            var groups=new Dictionary<string,Transform>();
            using(var stream=new MemoryStream(Resources.Load<TextAsset>(Root+asset).bytes))
            MeshContent.Read(stream,(group,surface,raw,indices)=>{
                Transform parent;
                if (vehicle)parent=wheels.TryGetValue(group,out var wheel)?wheel:shell;
                else if (!groups.TryGetValue(group,out parent))groups[group]=parent=Child(group,transform);
                var node=Child(surface,parent).gameObject;
                if(!vehicle && !group.StartsWith("skyline_") && (surface.StartsWith("Facade") || surface.StartsWith("Poster") || surface.StartsWith("Retail") || surface.StartsWith("Interior") || surface=="Frame" || surface=="Roof"))node.layer=WetStreet.ReflectedLayer;
                var mesh=CreateMesh(surface,raw,indices);
                transient.Add(mesh);node.AddComponent<MeshFilter>().sharedMesh=mesh;
                var renderer=node.AddComponent<MeshRenderer>();renderer.sharedMaterial=materials[surface];
                if (!vehicle && !group.StartsWith("relief_")) renderer.shadowCastingMode=ShadowCastingMode.Off;
            });
        }

        internal static Mesh CreateMesh(string label,float[] raw,int[] indices)
        {
                int count=raw.Length/8;var p=new Vector3[count];var n=new Vector3[count];var uv=new Vector2[count];
                for(int i=0,j=0;i<count;i++,j+=8)
                {
                    p[i]=Position(raw[j],raw[j+1],raw[j+2]);n[i]=Position(raw[j+3],raw[j+4],raw[j+5]);
                    uv[i]=new Vector2(raw[j+6],raw[j+7]);
                }
                // Preserve the outward geometric normal after reflecting the Z coordinate.
                for(int t=0;t<indices.Length;t+=3)(indices[t+1],indices[t+2])=(indices[t+2],indices[t+1]);
                var mesh=new Mesh{name=label,indexFormat=count>65535 ? IndexFormat.UInt32 : IndexFormat.UInt16};
                mesh.vertices=p;mesh.normals=n;mesh.uv=uv;mesh.triangles=indices;mesh.RecalculateBounds();
            return mesh;
        }

        void LateUpdate(){streetActors?.Draw(drive);}

        void ConfigureLight()
        {
            RenderSettings.fog=true;RenderSettings.fogMode=FogMode.Linear;
            RenderSettings.fogColor=new Color(.38f,.43f,.56f);RenderSettings.fogStartDistance=210;RenderSettings.fogEndDistance=1550;
            RenderSettings.ambientMode=AmbientMode.Trilight;
            RenderSettings.ambientSkyColor=new Color(.53f,.60f,.77f);RenderSettings.ambientEquatorColor=new Color(.35f,.34f,.41f);
            RenderSettings.ambientGroundColor=new Color(.22f,.20f,.22f);
            var sky=Resources.Load<Material>("RuntimeSky");
            if(sky)RenderSettings.skybox=sky;
            var sun=Child("Evening sun",transform).gameObject.AddComponent<Light>();
            sun.type=LightType.Directional;sun.color=new Color(1f,.89f,.78f);sun.intensity=1.25f;sun.shadows=LightShadows.Soft;
            sun.transform.rotation=Quaternion.Euler(29,-57,0);
            // Billboard spill along the Seventh Avenue corridor. These lights illuminate
            // the moving cars and the people beneath the emissive signs.
            for(int i=0;i<drive.Map.gates.Length;i++)
            {
                var g=drive.Map.gates[i];
                Vector3 center=Position(g.x,6,g.z);
                for(int side=-1;side<=1;side+=2){
                    var glow=Child("Marquee spill",transform).gameObject.AddComponent<Light>();
                    glow.type=LightType.Point;glow.range=44;glow.intensity=15;glow.shadows=LightShadows.None;
                    glow.color=side<0 ? new Color(1,.58f,.31f) : new Color(.42f,.73f,1);
                    glow.transform.position=center+new Vector3(side*8,0,side*18);
                }
            }
            var fill=Child("Seventh Avenue sky fill",transform).gameObject.AddComponent<Light>();
            fill.type=LightType.Directional;fill.intensity=.50f;fill.color=new Color(.80f,.83f,.95f);
            fill.transform.rotation=Quaternion.Euler(36,151,0);
            foreach(float x in new[]{-.64f,.64f})
            {
                var lamp=Child("Headlamp",car).gameObject.AddComponent<Light>();lamp.type=LightType.Spot;
                lamp.color=new Color(1,.91f,.77f);lamp.range=42;lamp.intensity=16;lamp.spotAngle=58;lamp.innerSpotAngle=28;
                lamp.transform.localPosition=new Vector3(x,.64f,1.85f);lamp.transform.localRotation=Quaternion.Euler(7,0,0);
            }
            var probe=Child("Times Square reflections",transform).gameObject.AddComponent<ReflectionProbe>();
            probe.transform.position=Position(drive.X,2,drive.Z);probe.mode=ReflectionProbeMode.Realtime;
            probe.refreshMode=ReflectionProbeRefreshMode.OnAwake;probe.resolution=128;probe.size=new Vector3(1200,260,1200);
            var volume=Child("Dusk grade",transform).gameObject.AddComponent<Volume>();volume.isGlobal=true;
            var profile=ScriptableObject.CreateInstance<VolumeProfile>();transient.Add(profile);volume.sharedProfile=profile;
            var bloom=profile.Add<Bloom>(true);bloom.intensity.Override(.23f);bloom.threshold.Override(.98f);
            var tone=profile.Add<Tonemapping>(true);tone.mode.Override(TonemappingMode.ACES);
        }

        void Update()
        {
            bool pad=Input.GetJoystickNames().Length>0;
            if(Input.GetKeyDown(KeyCode.R)||Input.GetKeyDown(KeyCode.JoystickButton3))drive.Reset(drive.State!=RunState.Roaming);
            if(Input.GetKeyDown(KeyCode.T)||Input.GetKeyDown(KeyCode.JoystickButton2))drive.Reset(drive.State==RunState.Roaming);
            if(Input.GetKeyDown(KeyCode.Escape))Application.Quit();
            float axis=Input.GetAxisRaw("Horizontal");
            float power=Input.GetAxisRaw("Vertical");
            var input=new Controls{steer=axis,throttle=Mathf.Max(power,pad && Input.GetKey(KeyCode.JoystickButton0)?1:0),
                brake=Mathf.Max(-power,pad && Input.GetKey(KeyCode.JoystickButton1)?1:0),
                handbrake=Input.GetKey(KeyCode.Space)||Input.GetKey(KeyCode.JoystickButton4)};
            if(verification!=null)
            {
                input=verification.Read(drive);
                viewAngle=verification.CameraAngle;
            }
            else if(Input.GetMouseButton(1))
            {
                viewAngle.x=Mathf.Clamp(viewAngle.x+Input.GetAxisRaw("Mouse X")*3,-125,125);
                viewAngle.y=Mathf.Clamp(viewAngle.y+Input.GetAxisRaw("Mouse Y")*3,-22,65);
            }
            else viewAngle=Vector2.Lerp(viewAngle,Vector2.zero,1-Mathf.Exp(-7*Time.unscaledDeltaTime));
            float best=drive.Best;drive.Advance(Time.unscaledDeltaTime,input);
            if(verification==null && drive.Best!=best){PlayerPrefs.SetFloat("SeventhSprintBest",drive.Best);PlayerPrefs.Save();}
            Pose();
        }
        void Pose()
        {
            car.SetPositionAndRotation(Position(drive.X,0,drive.Z),Quaternion.Euler(0,drive.Heading*Mathf.Rad2Deg,0));
            shell.localRotation=Quaternion.Euler(-drive.Pitch*Mathf.Rad2Deg,0,drive.Lean*Mathf.Rad2Deg);
            foreach(var w in wheels)
                w.Value.localRotation=Quaternion.Euler(0,w.Key.StartsWith("front")?drive.Steer*23:0,0)*Quaternion.Euler(drive.WheelAngle*Mathf.Rad2Deg,0,0);
            chase.transform.position=Position(drive.CameraX,drive.CameraY,drive.CameraZ);
            chase.transform.LookAt(Position(drive.TargetX,1.43f,drive.TargetZ));
            chase.transform.rotation*=Quaternion.Euler(-viewAngle.y,viewAngle.x,0);
            if(wetStreet)wetStreet.Synchronize();
        }
        void OnGUI(){hud?.Draw();}
        void OnDestroy(){foreach(var obj in transient)if(obj)Destroy(obj);}
    }
}
