using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace StreetSlip
{
    internal sealed class WetStreet : MonoBehaviour
    {
        public const int ReflectedLayer=8;
        Camera driver, mirror;
        RenderTexture reflection;
        bool savedCulling;
        public void Follow(Camera source)
        {
            driver=source;
            mirror=gameObject.AddComponent<Camera>();
            reflection=new RenderTexture(448,252,16,RenderTextureFormat.ARGBHalf){
                name="Wet road reflections",filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp};
            reflection.Create();
            mirror.targetTexture=reflection;mirror.depth=source.depth-5;mirror.cullingMask=1<<ReflectedLayer;
            mirror.clearFlags=CameraClearFlags.SolidColor;mirror.backgroundColor=source.backgroundColor;
            var ranges=new float[32];ranges[ReflectedLayer]=195;mirror.layerCullDistances=ranges;
            mirror.allowMSAA=false;mirror.useOcclusionCulling=false;
            var data=mirror.GetUniversalAdditionalCameraData();data.renderShadows=false;data.renderPostProcessing=false;
            data.requiresColorOption=CameraOverrideOption.Off;data.requiresDepthOption=CameraOverrideOption.Off;
            Shader.SetGlobalTexture("_StreetReflection",reflection);
            RenderPipelineManager.beginCameraRendering+=Begin;
            RenderPipelineManager.endCameraRendering+=End;
            Synchronize();
        }
        public void Synchronize()
        {
            if(!mirror)return;
            var reflectionMatrix=Matrix4x4.Scale(new Vector3(1,-1,1));
            transform.position=reflectionMatrix.MultiplyPoint(driver.transform.position);
            mirror.worldToCameraMatrix=driver.worldToCameraMatrix*reflectionMatrix;
            mirror.projectionMatrix=driver.projectionMatrix;
        }
        void Begin(ScriptableRenderContext ctx,Camera c){if(c==mirror){savedCulling=GL.invertCulling;GL.invertCulling=!savedCulling;}}
        void End(ScriptableRenderContext ctx,Camera c){if(c==mirror)GL.invertCulling=savedCulling;}
        void OnDestroy()
        {
            RenderPipelineManager.beginCameraRendering-=Begin;
            RenderPipelineManager.endCameraRendering-=End;
            if(reflection){reflection.Release();Destroy(reflection);}
        }
    }
}
