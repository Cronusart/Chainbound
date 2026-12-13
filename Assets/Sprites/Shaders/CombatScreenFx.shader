Shader "Hidden/Chainbound/CombatScreenFx"
{
    // Full-screen battle cinematics drawn by CombatScreenFxPass before post-processing, at an art-pixel grid
    // (_FxGrid.x screen pixels per art pixel) so every shape is as chunky as the sprites. Coverage is binary per
    // art pixel (a 4x4 ordered dither turns amounts into density), so colours stay the palette colours passed in.
    // Layers, bottom to top: tinted vignette, flash, focus lines, signal tears. Premultiplied alpha.
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" }

        Pass
        {
            Name "CombatScreenFx"
            ZTest Always
            ZWrite Off
            Cull Off
            Blend One OneMinusSrcAlpha

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            float4 _FxGrid;     // x: screen pixels per art pixel, y: aspect (width / height), z: flash radius (screen heights)
            float4 _FxCenter;   // xy: focus point (viewport uv, bottom-left origin), z: inner radius in screen heights, w: line count
            float4 _LinesEdge;  // rgb: edge colour (linear), a: intensity 0..1
            float4 _LinesCore;  // rgb: core colour (linear), a: seed
            float4 _Flash;      // rgb: colour (linear), a: amount
            float4 _Vignette;   // rgb: colour (linear), a: amount
            float4 _TearA;      // rgb: colour (linear), a: amount
            float4 _TearB;      // rgb: colour (linear), a: seed

            static const float BayerMatrix[16] =
            {
                0.0, 8.0, 2.0, 10.0,
                12.0, 4.0, 14.0, 6.0,
                3.0, 11.0, 1.0, 9.0,
                15.0, 7.0, 13.0, 5.0
            };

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

            float Hash(float n)
            {
                return frac(sin(n * 12.9898 + 78.233) * 43758.5453);
            }

            float Bayer4(float2 cell)
            {
                int2 p = int2(fmod(cell, 4.0));
                return (BayerMatrix[p.y * 4 + p.x] + 0.5) / 16.0;
            }

            float4 Over(float4 dst, float3 rgb, float coverage)
            {
                return float4(rgb * coverage + dst.rgb * (1.0 - coverage), coverage + dst.a * (1.0 - coverage));
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float2 uv = GetNormalizedScreenSpaceUV(input.positionCS);
                float2 sizePx = _ScaledScreenParams.xy;
                float pixel = max(1.0, _FxGrid.x);
                float2 cell = floor(uv * sizePx / pixel);
                float2 cuv = (cell + 0.5) * pixel / sizePx;
                float aspect = max(0.01, _FxGrid.y);
                float threshold = Bayer4(cell);
                float4 acc = float4(0.0, 0.0, 0.0, 0.0);

                // Tinted vignette.
                if (_Vignette.a > 0.001)
                {
                    float2 d = (cuv - 0.5) * float2(aspect, 1.0);
                    float v = saturate((length(d) - 0.3) / 0.55) * _Vignette.a;
                    acc = Over(acc, _Vignette.rgb, step(threshold, v));
                }

                // Flash: a burst of one palette colour around the focus point, dense at the centre and
                // dithering out with distance (a full-screen dither read as a screen door).
                if (_Flash.a > 0.001)
                {
                    float2 fp = (cuv - _FxCenter.xy) * float2(aspect, 1.0);
                    float radius = max(0.05, _FxGrid.z);
                    float density = saturate(_Flash.a * 2.2 * (1.0 - length(fp) / radius));
                    acc = Over(acc, _Flash.rgb, step(threshold, density));
                }

                // Focus lines: wedges from beyond the screen edge toward the focus point, white core, type edge.
                if (_LinesEdge.a > 0.001)
                {
                    float2 p = (cuv - _FxCenter.xy) * float2(aspect, 1.0);
                    float r = length(p);
                    float count = max(8.0, _FxCenter.w);
                    float seed = _LinesCore.a;
                    float sector = (atan2(p.y, p.x) / 6.2831853 + 0.5) * count;
                    float id = floor(sector);
                    float f = frac(sector) - 0.5;
                    float rA = Hash(id * 3.17 + seed * 1.37);
                    float rB = Hash(id * 7.31 + seed * 2.11);
                    float rC = Hash(id * 1.93 + seed * 3.71);
                    float intensity = _LinesEdge.a;
                    float present = step(rC, 0.35 + 0.55 * intensity);
                    float inner = _FxCenter.z * lerp(0.8, 1.6, rA) + (1.0 - intensity) * 0.3;
                    float grow = saturate((r - inner) / 0.6);
                    float halfWidth = lerp(0.04, 0.22, rB) * grow;
                    float onLine = present * step(abs(f), halfWidth) * step(inner, r);
                    float core = step(abs(f), halfWidth * 0.4);
                    float3 lineColour = lerp(_LinesEdge.rgb, _LinesCore.rgb, core);
                    acc = Over(acc, lineColour, onLine);
                }

                // Signal tears: short horizontal bands, as if the battle feed glitched.
                if (_TearA.a > 0.001)
                {
                    float band = floor(cell.y / 3.0);
                    float seed = _TearB.a;
                    float h = Hash(band * 1.37 + seed * 4.1);
                    float active = step(1.0 - 0.22 * _TearA.a, h);
                    float x0 = Hash(band * 4.13 + seed * 7.7);
                    float len = 0.12 + 0.45 * Hash(band * 9.71 + seed * 1.3);
                    float inX = step(x0, cuv.x) * step(cuv.x, x0 + len);
                    float3 tearColour = lerp(_TearA.rgb, _TearB.rgb, step(0.5, Hash(band * 2.9 + seed)));
                    acc = Over(acc, tearColour, active * inX);
                }

                return half4(acc.rgb, acc.a);
            }
            ENDHLSL
        }
    }

    FallBack Off
}
