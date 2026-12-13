#ifndef CLOTH_WIND_INCLUDED
#define CLOTH_WIND_INCLUDED

// Wind and passer-by motion for pixel-art cloth (Environment/ClothWindLit).
// The meshes are one quad per opaque texel, with UVs pulled a hair inside the texel, so every
// vertex knows its texel. A whole row of texels (or column, for cloth anchored at the side)
// moves together by whole texels: the cloth ripples in pixel steps and the art never stretches.
// Include after LitInput.hlsl, which declares _BaseMap_TexelSize.

// Set each frame by ClothWindField.
float4 _ClothWind;              // xy: wind direction in world XZ, z: strength, w: gustiness 0..1
float4 _ClothInteractors[8];    // xyz: a walker's position, w: its speed
float _ClothInteractorCount;

// Per material, in atlas pixels with y running down the texture.
float4 _ClothAnchor;            // xy: where the cloth hangs from, zw: toward the free edge, length = cloth length
float4 _ClothMask;              // x0, y0, x1, y1: the texels that may move (x1, y1 exclusive)
float4 _ClothShift;             // xyz: object-space direction a row moves, w: object units per texel
float4 _ClothWave;              // x: ripple in texels, y: wavelength in texels, z: speed, w: texels per independent group (0 = one)
float4 _ClothPush;              // x: texels a walker pushes the free edge aside, y: reach in units, z: flutter in texels

float3 ClothWindDisplace(float3 positionOS, float2 uv)
{
    float2 size = _BaseMap_TexelSize.zw;
    float2 texel = float2(floor(uv.x * size.x), size.y - 1.0 - floor(uv.y * size.y));
    if (any(texel < _ClothMask.xy) || any(texel >= _ClothMask.zw))
        return positionOS;

    float clothLength = max(length(_ClothAnchor.zw), 1.0);
    float2 along = _ClothAnchor.zw / clothLength;
    float band = dot(texel + 0.5 - _ClothAnchor.xy, along);
    float hang = saturate(band / clothLength);
    if (hang <= 0.0)
        return positionOS;

    float2 across = abs(float2(-along.y, along.x));
    float group = _ClothWave.w > 0.5 ? floor(dot(texel - _ClothMask.xy, across) / _ClothWave.w) : 0.0;

    float3 pivotWS = TransformObjectToWorld(float3(0.0, 0.0, 0.0));
    float seed = dot(pivotWS.xz, float2(0.173, 0.291)) + group * 1.618;
    float time = _Time.y * _ClothWave.z;

    // Gusts swell and die irregularly; gustiness lets them drop the cloth almost slack.
    float gust = 0.6 + 0.4 * sin(time * 0.37 + seed * 3.1) * sin(time * 0.23 + seed * 1.7 + 1.3);
    gust *= lerp(1.0, saturate(0.55 + 0.45 * sin(time * 0.11 + seed)), _ClothWind.w);

    // Three ripples at unrelated rates, travelling down the cloth, read as an unsteady flow.
    float k = 6.2831853 / max(_ClothWave.y, 1.0);
    float ripple = sin(band * k - time * 2.3 + seed)
                 + 0.5 * sin(band * k * 1.9 - time * 3.7 + seed * 2.3)
                 + 0.25 * sin(time * 6.1 + band * 0.7 + seed * 4.7);
    ripple /= 1.75;

    // The cloth also leans with the wind along its own shift direction.
    float2 shiftXZ = TransformObjectToWorldDir(_ClothShift.xyz).xz;
    float lean = dot(_ClothWind.xy, shiftXZ);
    float texels = _ClothWave.x * _ClothWind.z * gust * (ripple + 0.6 * lean) * hang;

    // Walkers part the cloth away from themselves and set it fluttering.
    int count = (int)_ClothInteractorCount;
    for (int i = 0; i < 8; i++)
    {
        if (i >= count)
            break;
        float4 walker = _ClothInteractors[i];
        float2 offset = pivotWS.xz - walker.xz;
        float dist = length(offset);
        float near = saturate(1.0 - dist / max(_ClothPush.y, 0.001));
        if (near <= 0.0)
            continue;
        float side = dot(offset, shiftXZ) / max(dist, 0.001);
        side = side >= 0.0 ? max(side, 0.35) : min(side, -0.35);
        float speed = saturate(walker.w / 5.0);
        texels += near * hang * (side * _ClothPush.x + sin(_Time.y * 14.0 + band * 0.9 + i * 2.1) * _ClothPush.z * speed);
    }

    return positionOS + _ClothShift.xyz * round(texels) * _ClothShift.w;
}

#endif
