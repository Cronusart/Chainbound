Shader "Hidden/Chainbound/CombatBackgroundDim"
{
    // Full-screen multiply used by CombatBackgroundDimPass: dst = dst * _DimColor.
    // No colour-buffer copy; ZTest Always so it covers everything drawn so far.
    Properties
    {
        _DimColor ("Dim Multiplier (linear)", Color) = (1, 1, 1, 1)
    }

    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" }

        Pass
        {
            Name "CombatBackgroundDim"
            ZTest Always
            ZWrite Off
            Cull Off
            Blend DstColor Zero

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"

            float4 _DimColor;

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
            };

            Varyings Vert(uint vertexID : SV_VertexID)
            {
                Varyings output;
                output.positionCS = GetFullScreenTriangleVertexPosition(vertexID);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                return half4(_DimColor.rgb, 1.0);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
