Shader "Environment/CrowdCheerLit"
{
    // A stadium crowd in one mesh: a quad per spectator, cut out of a pixel-art atlas cell. Each
    // spectator hops in whole texels and throws their arms up on their own beat (uv2: phase, rate),
    // switching to the cheering cell below their seated one. Lit by the main light and ambient,
    // receives shadows and fog; casts none. Cheap enough for phones: all work is in the vertex.
    Properties
    {
        [MainTexture] _BaseMap("Atlas", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Cutoff("Alpha Cutoff", Range(0.0, 1.0)) = 0.5
        _CheerRow("Cheering cell, atlas px below the seated one", Float) = 16
        _Excitement("Excitement (0 seated, 1 on their feet)", Range(0.0, 1.0)) = 0.6
        _HopTexels("Hop height in texels", Float) = 2
        _TexelSize("Object units per texel", Float) = 0.3125
        _CheerSpeed("Cheers per second", Float) = 1.1
    }

    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        TEXTURE2D(_BaseMap);
        SAMPLER(sampler_BaseMap);

        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            float4 _BaseMap_TexelSize;
            half4 _BaseColor;
            half _Cutoff;
            float _CheerRow;
            float _Excitement;
            float _HopTexels;
            float _TexelSize;
            float _CheerSpeed;
        CBUFFER_END

        // The spectator's hop (object units) and how far down the atlas their cell moves (uv).
        void Cheer(float2 beat, out float hop, out float rowShift)
        {
            float t = _Time.y * _CheerSpeed * beat.y + beat.x;
            float wave = sin(t * 6.2831853);
            // excited crowds spend longer on their feet; a calm one barely stirs
            float up = saturate((wave - (1.0 - 1.6 * _Excitement)) * 2.0);
            hop = round(up * _HopTexels * _Excitement) * _TexelSize;
            rowShift = up > 0.5 ? _CheerRow * _BaseMap_TexelSize.y : 0.0;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                float2 beat : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                half3 normalWS : TEXCOORD2;
                half fog : TEXCOORD3;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                float hop, rowShift;
                Cheer(input.beat, hop, rowShift);
                float3 positionOS = input.positionOS.xyz + float3(0.0, hop, 0.0);
                output.positionWS = TransformObjectToWorld(positionOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.uv = input.uv - float2(0.0, rowShift);
                output.fog = ComputeFogFactor(output.positionCS.z);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half4 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv) * _BaseColor;
                clip(albedo.a - _Cutoff);
                half3 normal = normalize(input.normalWS);
                Light light = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                // both sides of the quad are lit as the front, so the crowd never goes black
                half lambert = saturate(abs(dot(normal, light.direction)) * 0.6 + 0.4);
                half3 lit = albedo.rgb * (light.color * lambert * light.shadowAttenuation + SampleSH(normal));
                return half4(MixFog(lit, input.fog), 1.0);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask R
            Cull Off

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                float2 beat : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                UNITY_SETUP_INSTANCE_ID(input);
                float hop, rowShift;
                Cheer(input.beat, hop, rowShift);
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz + float3(0.0, hop, 0.0));
                output.uv = input.uv - float2(0.0, rowShift);
                return output;
            }

            half Frag(Varyings input) : SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv).a - _Cutoff);
                return input.positionCS.z;
            }
            ENDHLSL
        }
    }

    FallBack Off
}
