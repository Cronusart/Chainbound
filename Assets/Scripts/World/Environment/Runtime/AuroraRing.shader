Shader "Environment/AuroraRing"
{
    // A party ring's light: an open cylinder of curtains rising from a line on the floor, drawn
    // additively in one colour. The curtains are folds of light that drift round the ring and
    // brighten and fade, like an aurora; they fade out toward the top. uv.x runs round the ring
    // (0 to 1), uv.y up the curtain (0 at the floor). The floor line is the mesh's lowest band.
    // _Intensity is driven per ring (HubGatherRing): brighter while players stand inside.
    Properties
    {
        [HDR] _Color("Colour", Color) = (0.2, 1.0, 0.85, 1)
        _Intensity("Intensity", Float) = 1
        _Folds("Folds round the ring", Float) = 7
        _Drift("Drift speed", Float) = 0.05
        _Shimmer("Shimmer speed", Float) = 0.6
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Aurora"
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
                float _Intensity;
                float _Folds;
                float _Drift;
                float _Shimmer;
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
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float t = _Time.y;
                float a = input.uv.x * 6.2831853;
                float h = input.uv.y;
                // folds of light drifting round the ring, two layers at unrelated rates
                float f1 = sin(a * _Folds + t * _Drift * 6.2831853 * 3.0 + sin(h * 3.0 + t * _Shimmer) * 0.8);
                float f2 = sin(a * (_Folds * 1.7) - t * _Drift * 6.2831853 * 2.0 + h * 2.0);
                float curtain = saturate(0.55 + 0.35 * f1 + 0.25 * f2);
                // each fold brightens and fades on its own
                curtain *= 0.65 + 0.35 * sin(a * 3.0 + t * _Shimmer * 2.3);
                // bright at the floor, gone at the top, a bright band where it meets the floor
                float rise = pow(saturate(1.0 - h), 1.6);
                float line_ = saturate(1.0 - h * 14.0);
                float glow = curtain * rise * 0.6 + line_ * 0.9;
                return half4(_Color.rgb * glow * _Intensity, 0.0);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
