Shader "Environment/FireGlow"
{
    // The warm halo round a fire: a camera-facing quad (pivot at its middle) drawn additively as a
    // soft disc in pixel steps, its size and strength flickering on each fire's own beat. Stands in
    // for a light on the fires a real light does not reach (FireLightPool lights the nearest few).
    Properties
    {
        [HDR] _Color("Glow", Color) = (1.0, 0.55, 0.2, 1)
        _Steps("Rings of brightness", Float) = 4
        _Flicker("Flicker", Range(0.0, 1.0)) = 0.25
        _Speed("Flicker speed", Float) = 7
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Glow"
            Tags { "LightMode" = "UniversalForward" }
            Blend One One
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                float _Steps;
                float _Flicker;
                float _Speed;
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
                half strength : TEXCOORD1;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                float3 pivot = TransformObjectToWorld(float3(0.0, 0.0, 0.0));
                float size = length(UNITY_MATRIX_M._m00_m10_m20);
                float seed = frac(sin(dot(pivot.xz, float2(12.9898, 78.233))) * 43758.5453) * 6.2831853;
                float t = _Time.y * _Speed + seed;
                float wobble = 0.5 * sin(t) + 0.3 * sin(t * 2.3 + 1.7) + 0.2 * sin(t * 4.1 + 0.4);
                float grow = 1.0 + _Flicker * 0.35 * wobble;
                float3 right = UNITY_MATRIX_V[0].xyz;
                float3 up = UNITY_MATRIX_V[1].xyz;
                float3 world = pivot + (right * input.positionOS.x + up * input.positionOS.y) * size * grow;
                output.positionCS = TransformWorldToHClip(world);
                output.uv = input.uv;
                output.strength = 1.0 + _Flicker * wobble;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float d = length(input.uv * 2.0 - 1.0);
                float glow = saturate(1.0 - d);
                glow = floor(glow * glow * _Steps + 0.5) / _Steps;      // in bands, like the pixel art
                return half4(_Color.rgb * glow * input.strength * 0.5, 0.0);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
