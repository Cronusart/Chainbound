Shader "Hidden/Chainbound/BoundInk"
{
    Properties
    {
        [PerRendererData] _MainTex ("Font atlas", 2D) = "white" {}
        _DistanceField ("Distance field", Float) = 1
        _StencilComp ("Comparison", Float) = 8
        _Stencil ("ID", Float) = 0
        _StencilOp ("Operation", Float) = 0
        _StencilWriteMask ("Write", Float) = 255
        _StencilReadMask ("Read", Float) = 255
        _ColorMask ("Channels", Float) = 15
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" }
        Stencil
        {
            Ref [_Stencil]
            Comp [_StencilComp]
            Pass [_StencilOp]
            ReadMask [_StencilReadMask]
            WriteMask [_StencilWriteMask]
        }
        Cull Off ZWrite Off ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha
        ColorMask [_ColorMask]
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #include "UnityCG.cginc"
            #include "UnityUI.cginc"
            sampler2D _MainTex;
            float4 _ClipRect;
            half _DistanceField;
            struct Varyings
            {
                float4 position : SV_POSITION;
                float2 uv : TEXCOORD0;
                float2 local : TEXCOORD1;
                half4 tint : COLOR;
            };
            Varyings vert(appdata_full v)
            {
                Varyings o;
                o.position = UnityObjectToClipPos(v.vertex);
                o.local = v.vertex.xy;
                o.uv = v.texcoord.xy;
                o.tint = v.color;
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                half a = tex2D(_MainTex,i.uv).a;
                // The curl changes projected scale continuously. Derive the
                // edge from screen derivatives instead of TMP's flat scale.
                half edge = clamp(fwidth(a)*0.5h,0.01h,0.24h);
                if (_DistanceField > 0.5h) a = smoothstep(0.5h-edge,0.5h+edge,a);
                #ifdef UNITY_UI_CLIP_RECT
                a *= UnityGet2DClipping(i.local,_ClipRect);
                #endif
                return half4(i.tint.rgb,i.tint.a*a);
            }
            ENDCG
        }
    }
}
