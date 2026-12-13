Shader "Environment/FlameFlipbook"
{
    // A pixel-art fire: a quad whose pivot is its foot, playing a strip of frames from an atlas.
    // It stays upright and turns only about its own vertical axis to face the camera (no tilt), all
    // in the vertex stage; each fire starts its loop at a different frame, from where it stands.
    // Unlit and bright, cut out of the atlas; casts and takes no shadows.
    Properties
    {
        [MainTexture] _BaseMap("Atlas", 2D) = "white" {}
        [HDR] _Tint("Tint", Color) = (1.6, 1.4, 1.2, 1)
        _Cutoff("Alpha Cutoff", Range(0.0, 1.0)) = 0.5
        _Frames("Frames in the strip", Float) = 8
        _FrameStep("Atlas px from one frame to the next", Float) = 16
        _Fps("Frames per second", Float) = 10
    }

    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Flame"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                float4 _BaseMap_TexelSize;
                half4 _Tint;
                half _Cutoff;
                float _Frames;
                float _FrameStep;
                float _Fps;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half fog : TEXCOORD1;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                float3 pivot = TransformObjectToWorld(float3(0.0, 0.0, 0.0));
                float3 scale = float3(length(UNITY_MATRIX_M._m00_m10_m20), length(UNITY_MATRIX_M._m01_m11_m21), 1.0);
                // turn about the vertical through the pivot to face the camera, never tilting
                float3 toCamera = GetCameraPositionWS() - pivot;
                toCamera.y = 0.0;
                float3 forward = normalize(toCamera + float3(1e-5, 0.0, 0.0));
                float3 right = float3(-forward.z, 0.0, forward.x);         // the camera's right, level
                float3 world = pivot + right * input.positionOS.x * scale.x + float3(0.0, input.positionOS.y * scale.y, 0.0);
                output.positionCS = TransformWorldToHClip(world);
                // each fire's loop starts where its position puts it
                float seed = frac(sin(dot(pivot.xz, float2(12.9898, 78.233))) * 43758.5453);
                float frame = floor(frac(_Time.y * _Fps / _Frames + seed) * _Frames);
                output.uv = input.uv + float2(frame * _FrameStep * _BaseMap_TexelSize.x, 0.0);
                output.fog = ComputeFogFactor(output.positionCS.z);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half4 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv);
                clip(c.a - _Cutoff);
                return half4(MixFog(c.rgb * _Tint.rgb, input.fog), 1.0);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
