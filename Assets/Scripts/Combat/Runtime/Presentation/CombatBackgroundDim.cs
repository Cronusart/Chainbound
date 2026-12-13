using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Chainbound.Combat
{
    /// <summary>
    /// Volume override for the combat background dim. <see cref="CombatBackgroundDimPass"/> multiplies
    /// everything drawn before transparents (the stage, its props and the sky) toward <see cref="tint"/>,
    /// then redraws the Chainling layer so creatures, walls and move VFX keep full contrast. Because it
    /// is a volume parameter, any combat volume (the dim controller's own volume or a post-FX cue's
    /// profile) can fade it with its weight.
    /// </summary>
    [Serializable]
    [VolumeComponentMenu("Chainbound/Combat Background Dim")]
    [SupportedOnRenderPipeline(typeof(UniversalRenderPipelineAsset))]
    public sealed class CombatBackgroundDim : VolumeComponent
    {
        [Tooltip("0 = off. How far the stage is multiplied toward the tint.")]
        public ClampedFloatParameter intensity = new ClampedFloatParameter(0f, 0f, 1f);

        [Tooltip("Multiply colour at full intensity. Default is the palette's darkest tone (2e222f).")]
        public ColorParameter tint = new ColorParameter(new Color32(0x2e, 0x22, 0x2f, 0xff), false, false, true);

        public bool IsDimming => active && intensity.value > 0.001f;

        /// <summary>Linear-space multiplier the pass applies: white lerped toward the tint by intensity.</summary>
        public Color ResolveMultiplier()
        {
            Color t = tint.value.linear;
            float k = Mathf.Clamp01(intensity.value);
            return new Color(Mathf.Lerp(1f, t.r, k), Mathf.Lerp(1f, t.g, k), Mathf.Lerp(1f, t.b, k), 1f);
        }
    }
}
