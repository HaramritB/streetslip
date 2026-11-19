Shader "StreetSlip/Wet Asphalt"
{
    Properties
    {
        _BaseMap("Asphalt aggregate", 2D) = "white" {}
        _Roughness("Roughness variation", 2D) = "white" {}
        _Water("Standing water", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags {"LightMode"="UniversalForward"}
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_Roughness); SAMPLER(sampler_Roughness);
            TEXTURE2D(_StreetReflection); SAMPLER(sampler_StreetReflection);
            float _Water;
            struct Vertex { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Surface { float4 clip : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; half fog : TEXCOORD2; };
            Surface vert(Vertex v)
            {
                Surface o;
                VertexPositionInputs p=GetVertexPositionInputs(v.positionOS.xyz);
                o.clip=p.positionCS; o.world=p.positionWS; o.uv=v.uv; o.fog=ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half4 frag(Surface f) : SV_Target
            {
                half3 grain=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,f.uv).rgb;
                half fine=SAMPLE_TEXTURE2D(_Roughness,sampler_Roughness,f.uv).r;
                half broad=SAMPLE_TEXTURE2D(_Roughness,sampler_Roughness,f.uv*.13).r;
                float3 view=SafeNormalize(GetWorldSpaceViewDir(f.world));
                half3 diffuse=grain*half3(.40h,.44h,.50h)+half3(.011h,.013h,.019h);
                #if defined(_ADDITIONAL_LIGHTS)
                uint count=GetAdditionalLightsCount();
                for(uint j=0;j<count;j++)
                {
                    Light l=GetAdditionalLight(j,f.world);
                    half ndl=saturate(l.direction.y);
                    diffuse+=l.color*l.distanceAttenuation*grain*.38h*ndl;
                }
                #endif
                if(_Water<.5)return half4(MixFog(diffuse,f.fog),1);
                float2 uv=GetNormalizedScreenSpaceUV(f.clip.xy);
                float2 warp=float2(fine-.48h,broad-.48h)*.0014;
                half3 reflected=SAMPLE_TEXTURE2D(_StreetReflection,sampler_StreetReflection,saturate(uv+warp)).rgb;
                // Water has about 2% normal-incidence reflectance, rising at grazing angles.
                half fresnel=.02h+.98h*pow(1-saturate(view.y),5);
                half3 result=lerp(diffuse*.53h,reflected,saturate(fresnel*.83h));
                return half4(MixFog(result,f.fog),1);
            }
            ENDHLSL
        }
    }
}
