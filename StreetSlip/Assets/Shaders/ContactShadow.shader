Shader "StreetSlip/Contact Shadow"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-30" "RenderType"="Transparent" }
        Pass
        {
            ZWrite Off
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct Vertex {float3 pos:POSITION; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID};
            struct Pixel {float4 pos:SV_POSITION; half2 uv:TEXCOORD0;};
            Pixel vert(Vertex v){UNITY_SETUP_INSTANCE_ID(v);Pixel o;o.pos=TransformObjectToHClip(v.pos);o.uv=v.uv*2-1;return o;}
            half4 frag(Pixel p):SV_Target{
                half2 a=abs(p.uv);half radius=pow(pow(a.x,3)+pow(a.y,3),1.0h/3.0h);
                return half4(.005,.008,.014,(1-smoothstep(.54h,1.h,radius))*.76h);
            }
            ENDHLSL
        }
    }
}
