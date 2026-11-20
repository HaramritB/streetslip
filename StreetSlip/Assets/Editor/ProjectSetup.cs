using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace StreetSlip.Editor
{
    public static class ProjectSetup
    {
        public const string Scene="Assets/Scenes/TimesSquare.unity";
        const string Settings="Assets/Settings/";
        const string PipelinePath=Settings+"StreetSlipURP.asset";
        [InitializeOnLoadMethod]
        static void OnLoad()
        {
            EditorApplication.delayCall+=()=>{
                if(EditorApplication.isPlayingOrWillChangePlaymode)return;
                Configure();
                var scene=EditorSceneManager.GetActiveScene();
                if(!Application.isBatchMode && string.IsNullOrEmpty(scene.path) && !scene.isDirty)
                    EditorSceneManager.OpenScene(Scene);
            };
        }

        [MenuItem("StreetSlip/Configure project")]
        public static void Configure()
        {
            var pipeline=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
            if(!pipeline)
            {
                const string package="Packages/com.unity.render-pipelines.universal";
                var renderer=ScriptableObject.CreateInstance<UniversalRendererData>();
                renderer.postProcessData=AssetDatabase.LoadAssetAtPath<PostProcessData>(package+"/Runtime/Data/PostProcessData.asset");
                ResourceReloader.ReloadAllNullIn(renderer,package);
                AssetDatabase.CreateAsset(renderer,Settings+"StreetSlipRenderer.asset");
                pipeline=UniversalRenderPipelineAsset.Create(renderer);
                pipeline.msaaSampleCount=2;pipeline.shadowDistance=65;pipeline.renderScale=1;
                AssetDatabase.CreateAsset(pipeline,PipelinePath);
            }
            if(GraphicsSettings.defaultRenderPipeline!=pipeline)GraphicsSettings.defaultRenderPipeline=pipeline;
            if(QualitySettings.renderPipeline!=pipeline)QualitySettings.renderPipeline=pipeline;
            const string litPath="Assets/Resources/RuntimeLit.mat",skyPath="Assets/Resources/RuntimeSky.mat";
            if(!AssetDatabase.LoadAssetAtPath<Material>(litPath))
                AssetDatabase.CreateAsset(new Material(Shader.Find("Universal Render Pipeline/Lit")),litPath);
            var sky=AssetDatabase.LoadAssetAtPath<Material>(skyPath);
            if(!sky){sky=new Material(Shader.Find("Skybox/Panoramic"));AssetDatabase.CreateAsset(sky,skyPath);}
            sky.SetTexture("_MainTex",AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/Midtown/AfterRain.hdr"));
            sky.SetFloat("_Exposure",1.16f);sky.SetFloat("_Rotation",48);
            sky.SetColor("_Tint",new Color(.48f,.53f,.61f));EditorUtility.SetDirty(sky);
            if(!AssetDatabase.IsValidFolder("Assets/Resources/Surfaces"))
                AssetDatabase.CreateFolder("Assets/Resources","Surfaces");
            foreach(var surface in JsonUtility.FromJson<Palette>(Resources.Load<TextAsset>("Midtown/Materials").text).materials)
            {
                string path="Assets/Resources/Surfaces/"+surface.name+".mat";
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(!m){m=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(m,path);}
                MidtownDrive.ApplySurface(m,surface);
                EditorUtility.SetDirty(m);
            }
            const string shadowPath="Assets/Resources/ContactShadow.mat";
            if(!AssetDatabase.LoadAssetAtPath<Material>(shadowPath))
                AssetDatabase.CreateAsset(new Material(Shader.Find("StreetSlip/Contact Shadow")){enableInstancing=true},shadowPath);
            PlayerSettings.productName="StreetSlip";PlayerSettings.companyName="StreetSlip";
            PlayerSettings.colorSpace=ColorSpace.Linear;
            PlayerSettings.defaultScreenWidth=1920;PlayerSettings.defaultScreenHeight=1080;
            PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneOSX,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneOSX,new[]{GraphicsDeviceType.Metal});
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Standalone,"local.streetslip.unity");
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Scene,true)};
            AssetDatabase.SaveAssets();
        }

        [MenuItem("StreetSlip/Build Mac player")]
        public static void BuildMac()
        {
            Configure();
            var output=Path.GetFullPath("../Builds/Unity/StreetSlip.app");
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{Scene},locationPathName=output,target=BuildTarget.StandaloneOSX,options=BuildOptions.None});
            if(report.summary.result!=BuildResult.Succeeded)throw new Exception("Mac build failed: "+report.summary.result);
            Debug.Log("StreetSlip Unity player: "+output);
        }
    }
}
