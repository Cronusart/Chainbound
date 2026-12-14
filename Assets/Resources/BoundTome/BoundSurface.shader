Shader "Hidden/Chainbound/BoundSurface"
{
    Properties { _MainTex ("Wrap", 2D) = "white" {} }
    SubShader
    {
        Pass
        {
            Cull Off ZWrite On ZTest LEqual Blend Off
            CGPROGRAM
            #pragma vertex Project
            #pragma fragment SampleWrap
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            struct Output { float4 vertex : SV_POSITION; float2 uv : TEXCOORD0; };
            Output Project(float4 pos : POSITION, float2 uv : TEXCOORD0)
            {
                Output o;
                // xy already in clip space, z is normalized distance to the viewer.
                #if UNITY_UV_STARTS_AT_TOP
                    pos.y = -pos.y;
                #endif
                #if defined(UNITY_REVERSED_Z)
                    pos.z = 1 - pos.z;
                #else
                    pos.z = lerp(UNITY_NEAR_CLIP_VALUE, 1.0, pos.z);
                #endif
                o.vertex = float4(pos.xyz, 1);
                o.uv = uv;
                return o;
            }
            half4 SampleWrap(Output i) : SV_Target { return half4(tex2D(_MainTex,i.uv).rgb,1); }
            ENDCG
        }
    }
}
