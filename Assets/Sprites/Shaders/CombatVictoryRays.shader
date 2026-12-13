Shader "Hidden/Chainbound/UI/VictoryRays"
{
    // Pixel light rays and a glow circle turning behind the post-battle VICTORY banner (CombatVictoryCelebration).
    // Drawn at an art-pixel grid: coverage is binary per art pixel with a 4x4 ordered dither for the falloff, and each
    // covered pixel is translucent, its opacity fading out from the centre along with the dither. The colours are the
    // two palette colours passed in.
    Properties
    {
        [PerRendererData] _MainTex ("Texture", 2D) = "white" {}
        _ColorA ("Ray Colour", Color) = (1, 0.84, 0.25, 1)
        _ColorB ("Core Colour", Color) = (1, 1, 1, 1)
        _Rays ("Ray Count", Float) = 14
        _Spin ("Turns Per Second", Float) = 0.035
        _Grid ("Art Pixels Across (x, y)", Vector) = (320, 180, 0, 0)
        _Center ("Centre (rect uv)", Vector) = (0.5, 0.6, 0, 0)
        _Fade ("Fade Radius (rect heights)", Float) = 0.75
        _Intensity ("Intensity", Range(0, 1)) = 1
        _Duty ("Ray Width (share of each turn)", Range(0.05, 0.5)) = 0.26
        _Card ("Banner Band (rect uv min xy, max zw)", Vector) = (0, 0, 0, 0)
        _Opacity ("Ray Opacity At Centre", Range(0, 1)) = 0.6
        _CoreOpacity ("Glow Circle Opacity At Centre", Range(0, 1)) = 0.5
        _OpacityFalloff ("Opacity Falloff (1 = even to the fade radius)", Range(0.25, 4)) = 1
        _Density ("Ray Dither Density At Centre", Range(0.1, 1)) = 0.62

        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255
        _ColorMask ("Color Mask", Float) = 15
    }

    SubShader
    {
        Tags
        {
            "Queue" = "Transparent"
            "IgnoreProjector" = "True"
            "RenderType" = "Transparent"
            "PreviewType" = "Plane"
            "CanUseSpriteAtlas" = "True"
        }

        Stencil
        {
            Ref [_Stencil]
            Comp [_StencilComp]
            Pass [_StencilOp]
            ReadMask [_StencilReadMask]
            WriteMask [_StencilWriteMask]
        }

        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha
        ColorMask [_ColorMask]

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            float4 _ColorA;
            float4 _ColorB;
            float4 _Grid;
            float4 _Center;
            float _Rays;
            float _Spin;
            float _Fade;
            float _Intensity;
            float _Duty;
            float4 _Card;
            float _Opacity;
            float _CoreOpacity;
            float _OpacityFalloff;
            float _Density;

            static const float BayerMatrix[16] =
            {
                0.0, 8.0, 2.0, 10.0,
                12.0, 4.0, 14.0, 6.0,
                3.0, 11.0, 1.0, 9.0,
                15.0, 7.0, 13.0, 5.0
            };

            float Bayer4(float2 cell)
            {
                int2 p = int2(fmod(cell, 4.0));
                return (BayerMatrix[p.y * 4 + p.x] + 0.5) / 16.0;
            }

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 grid = max(_Grid.xy, float2(1.0, 1.0));
                float2 cell = floor(i.uv * grid);
                float2 uv = (cell + 0.5) / grid;
                float2 p = (uv - _Center.xy) * float2(grid.x / grid.y, 1.0);
                float r = length(p);
                float turn = atan2(p.y, p.x) / 6.2831853 + _Time.y * _Spin;
                float ray = step(1.0 - _Duty, frac(turn * _Rays));
                float threshold = Bayer4(cell);
                float fall = saturate(1.0 - r / max(0.01, _Fade));
                float rayCover = ray * step(threshold, fall * _Density * _Intensity);
                float coreCover = step(threshold, saturate(1.0 - r / max(0.01, _Fade * 0.28)) * _Intensity);
                // Opacity fades out from the centre with the same radial falloff the dither thins out on, so the light
                // gets sparser and fainter together. Constant per art pixel, so the pixels stay crisp.
                float glow = pow(max(fall, 0.0001), max(0.01, _OpacityFalloff));
                float rayAlpha = rayCover * saturate(_Opacity) * glow;
                float coreAlpha = coreCover * saturate(_CoreOpacity) * glow;
                // Glow circle over the rays.
                float alpha = coreAlpha + rayAlpha * (1.0 - coreAlpha);
                float3 rgb = (_ColorB.rgb * coreAlpha + _ColorA.rgb * rayAlpha * (1.0 - coreAlpha)) / max(alpha, 0.0001);
                // Keep the banner band clean so the title reads.
                float inCard = step(_Card.x, uv.x) * step(uv.x, _Card.z) * step(_Card.y, uv.y) * step(uv.y, _Card.w);
                return fixed4(rgb, alpha * i.color.a * (1.0 - inCard));
            }
            ENDCG
        }
    }

    FallBack Off
}
