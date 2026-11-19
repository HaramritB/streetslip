Shader "StreetSlip/Wet Asphalt"
{
    Properties
    {
        _BaseMap("Asphalt aggregate", 2D) = "white" {}
        _Roughness("Roughness variation", 2D) = "white" {}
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
                half wet=smoothstep(.28h,.78h,broad*.7h+fine*.3h);
                half3 diffuse=grain*half3(.40h,.44h,.50h)+half3(.011h,.013h,.019h);
                #if defined(_ADDITIONAL_LIGHTS)
                uint count=GetAdditionalLightsCount();
                for(uint j=0;j<count;j++)
                {
                    Light l=GetAdditionalLight(j,f.world);
                    half ndl=saturate(l.direction.y);
                    half spec=pow(saturate(normalize(l.direction+view).y),48);
                    diffuse+=l.color*l.distanceAttenuation*(grain*.38h*ndl+spec*.17h);
                }
                #endif
                float2 uv=GetNormalizedScreenSpaceUV(f.clip.xy);
                float2 warp=float2(fine-.48h,broad-.48h)*.004;
                half3 reflected=SAMPLE_TEXTURE2D(_StreetReflection,sampler_StreetReflection,saturate(uv+warp)).rgb;
                half fresnel=pow(1-saturate(view.y),2);
                half3 result=diffuse+reflected*(.09h+.44h*wet)*fresnel;
                return half4(MixFog(result,f.fog),1);
            }
            ENDHLSL
        }
    }
}
