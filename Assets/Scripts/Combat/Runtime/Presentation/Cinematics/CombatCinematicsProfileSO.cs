using System;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>Per-move override for how hard the battle cinematics hit. Auto reads the move's effect prefabs.</summary>
    public enum CombatCinematicWeightSetting
    {
        Auto = 0,
        Light = 1,
        Heavy = 2,
        Signature = 3,
    }

    /// <summary>Resolved weight class of a move's cinematics.</summary>
    public enum CombatCinematicWeight
    {
        Light = 0,
        Heavy = 1,
        Signature = 2,
    }

    /// <summary>
    /// Tuning for the battle cinematics <see cref="CombatCinematicsDirector"/> layers on top of the move VFX: camera
    /// push, punch and kick, hit-stop, the pixel screen pass (focus lines, dithered flash, tinted vignette, signal
    /// tears), lens and chromatic punches, light flashes, pixel particle bursts, the background dim and the victory
    /// celebration. Values are per beat and per weight so a light jab, a heavy slam and a signature move read
    /// differently. Colours come from the move's type, snapped to Resurrect 64 at runtime.
    /// </summary>
    [CreateAssetMenu(fileName = "CombatCinematicsProfile", menuName = "Chainbound/Combat/Presentation/Cinematics Profile")]
    public sealed class CombatCinematicsProfileSO : ScriptableObject
    {
        [Serializable]
        public sealed class CastBeat
        {
            [Tooltip("Camera field-of-view multiplier while the user winds up (below 1 pushes in).")]
            [Range(0.7f, 1f)] public float fovPush = 0.985f;
            [Min(0f)] public float pushInSeconds = 0.25f;
            [Min(0f)] public float pushHoldSeconds = 0.2f;
            [Min(0f)] public float pushOutSeconds = 0.35f;
            [Tooltip("Share of the way the camera pans toward the user while pushing in.")]
            [Range(0f, 0.3f)] public float panToSource = 0.02f;
            [Tooltip("Focus lines converging on the user.")]
            [Range(0f, 1f)] public float focusLines;
            [Min(0f)] public float focusLinesSeconds = 0.3f;
            [Tooltip("Dithered vignette in a dark shade of the move's type.")]
            [Range(0f, 1f)] public float vignette;
            [Min(0f)] public float vignetteSeconds = 0.7f;
            [Tooltip("Extra background dim on top of the move pulse.")]
            [Range(0f, 1f)] public float dimSpike;
            [Min(0f)] public float dimSpikeSeconds = 0.6f;
            [Range(0f, 1f)] public float chromatic;
            [Tooltip("Type-coloured point light on the user while it charges.")]
            [Min(0f)] public float glowIntensity;
            [Min(0f)] public float glowRange = 5f;
            [Min(0f)] public float glowSeconds = 0.6f;
            [Tooltip("Pixel motes drawn into the user (damage moves) or rising off it (support moves).")]
            [Min(0)] public int motes;
        }

        [Serializable]
        public sealed class HitBeat
        {
            [Header("Time")]
            [Tooltip("Unscaled seconds the battle slows on contact (hit-stop).")]
            [Min(0f)] public float hitStopSeconds = 0.05f;
            [Tooltip("Time scale during the hit-stop. Near 0 freezes; 0.3 reads as slow motion.")]
            [Range(0.01f, 1f)] public float hitStopTimeScale = 0.06f;

            [Header("Camera")]
            [Tooltip("Field-of-view multiplier at the peak of the punch (below 1 zooms in).")]
            [Range(0.7f, 1f)] public float fovPunch = 0.97f;
            [Min(0f)] public float punchInSeconds = 0.04f;
            [Min(0f)] public float punchOutSeconds = 0.22f;
            [Range(0f, 0.3f)] public float panToTarget = 0.04f;
            [Tooltip("World units the camera kicks along the hit direction.")]
            [Min(0f)] public float kick = 0.06f;
            [Min(0f)] public float kickSeconds = 0.2f;
            [Min(1f)] public float kickFrequency = 26f;

            [Header("Screen")]
            [Range(0f, 1f)] public float focusLines = 0.5f;
            [Min(0f)] public float focusLinesSeconds = 0.14f;
            [Range(0f, 1f)] public float flash;
            [Min(0f)] public float flashSeconds = 0.06f;
            [Range(0f, 1f)] public float signalTear;
            [Min(0f)] public float signalTearSeconds = 0.12f;
            [Range(0f, 1f)] public float lensPunch;
            [Range(0f, 1f)] public float chromaticPunch = 0.12f;
            [Min(0f)] public float lensSeconds = 0.2f;
            [Range(0f, 1f)] public float dimSpike = 0.06f;
            [Min(0f)] public float dimSpikeSeconds = 0.18f;

            [Header("Light")]
            [Min(0f)] public float lightIntensity = 10f;
            [Min(0f)] public float lightRange = 5f;
            [Min(0f)] public float lightSeconds = 0.22f;

            [Header("Particles")]
            [Min(0)] public int sparks = 8;
            [Tooltip("Particles from the type's own sheet (embers, snow, bits...).")]
            [Min(0)] public int typeBits = 4;
            [Tooltip("Dust puffs spreading along the ground under the target.")]
            [Min(0)] public int dust;
        }

        [Serializable]
        public sealed class VictorySettings
        {
            [Tooltip("Seconds between celebration beats (hops, fireworks, the banner glint sweep).")]
            [Min(0.5f)] public float loopSeconds = 2.6f;
            [Range(0.7f, 1f)] public float fovPush = 0.86f;
            [Min(0f)] public float pushSeconds = 1.4f;
            [Range(0f, 0.3f)] public float panToWinners = 0.1f;
            [Min(0f)] public float hopHeight = 0.55f;
            [Min(0.05f)] public float hopSeconds = 0.34f;
            [Min(0f)] public float hopStagger = 0.14f;
            [Range(0f, 1f)] public float dim = 0.3f;
            [Min(0f)] public float glowIntensity = 12f;
            [Min(0f)] public float glowRange = 9f;
            [Min(0)] public int fireworkSparks = 26;
            [Min(0)] public int risingGlints = 8;
            [Min(0)] public int rayCount = 14;
            [Tooltip("Turns per second of the light rays behind the banner.")]
            public float raySpin = 0.035f;
            [Tooltip("Opacity of the light rays at the banner's centre. It fades out toward their edge along with the dither.")]
            [Range(0f, 1f)] public float rayOpacity = 0.6f;
            [Tooltip("Opacity of the dithered glow circle at the banner's centre. It fades out the same way.")]
            [Range(0f, 1f)] public float glowCircleOpacity = 0.5f;
            [Tooltip("How opacity falls off from the centre: 1 fades evenly out to the edge of the rays, higher fades sooner.")]
            [Range(0.25f, 4f)] public float opacityFalloff = 1f;
            [Tooltip("Frames per second of the banner glint sweep (the encounter banner plays it at 15).")]
            [Min(1f)] public float glintFps = 15f;
            [Tooltip("Seconds after each beat before the glint sweep starts.")]
            [Min(0f)] public float glintDelay = 0.2f;
        }

        [Serializable]
        public sealed class ParticleSheet
        {
            [Tooltip("Sheet tag: sparks, embers, dust, glints, shards, bits, snow, bubbles, coins, confetti...")]
            public string tag;
            public Material material;
            [Min(1)] public int tiles = 4;
            [Tooltip("Gravity modifier for this sheet's particles.")]
            public float gravity = 1f;
            [Tooltip("Velocity damping (0 none, 1 stops at once).")]
            [Range(0f, 1f)] public float drag = 0.1f;
        }

        [Header("Layers")]
        [Tooltip("Master switch for every cinematic layer.")]
        public bool cinematicsEnabled = true;
        public bool cameraMotion = true;
        public bool hitStop = true;
        public bool screenEffects = true;
        public bool volumePunches = true;
        public bool lights = true;
        public bool particles = true;
        public bool backgroundDim = true;

        [Header("Background Dim")]
        public CombatBackgroundDimController.DimMode dimMode = CombatBackgroundDimController.DimMode.ConstantPlusPulse;
        [Range(0f, 1f)] public float dimConstant = 0.12f;
        [Range(0f, 1f)] public float dimPulse = 0.24f;

        [Header("Screen Pass")]
        [Tooltip("Art-pixel rows the screen pass draws at (chunky pixels, matching the sprite scale).")]
        [Min(60f)] public float artPixelRows = 180f;
        [Min(8)] public int focusLineCount = 32;
        [Tooltip("Where focus lines stop, in screen heights from their centre.")]
        [Range(0.05f, 1f)] public float focusLineInner = 0.36f;
        [Tooltip("Radius of the impact flash burst around the target, in screen heights.")]
        [Range(0.1f, 1.5f)] public float flashRadius = 0.6f;
        [Tooltip("Focus lines re-roll this many times a second (the flicker).")]
        [Min(1f)] public float focusLineFlickerHz = 15f;

        [Header("Anchors")]
        [Tooltip("Height above a Chainling's impact anchor treated as its body centre (matches the impact VFX offset).")]
        public float bodyHeight = 2f;
        [Tooltip("World units effects move toward the camera so they draw in front of the Chainling plane.")]
        public float towardCamera = 0.6f;

        [Header("Casts")]
        public CastBeat castLight = new CastBeat();
        public CastBeat castHeavy = new CastBeat
        {
            fovPush = 0.965f, pushInSeconds = 0.3f, pushHoldSeconds = 0.25f, pushOutSeconds = 0.35f, panToSource = 0.04f,
            vignette = 0.3f, vignetteSeconds = 0.7f, dimSpike = 0.08f, dimSpikeSeconds = 0.6f, chromatic = 0.08f,
            glowIntensity = 9f, glowRange = 5f, glowSeconds = 0.7f, motes = 8,
        };
        public CastBeat castSignature = new CastBeat
        {
            fovPush = 0.94f, pushInSeconds = 0.35f, pushHoldSeconds = 0.35f, pushOutSeconds = 0.4f, panToSource = 0.06f,
            focusLines = 0.55f, focusLinesSeconds = 0.34f, vignette = 0.45f, vignetteSeconds = 0.8f, dimSpike = 0.16f,
            dimSpikeSeconds = 0.8f, chromatic = 0.18f, glowIntensity = 16f, glowRange = 6f, glowSeconds = 0.9f, motes = 14,
        };
        public CastBeat castSupport = new CastBeat
        {
            fovPush = 0.985f, panToSource = 0.02f, glowIntensity = 7f, glowRange = 5f, glowSeconds = 0.7f, motes = 6,
        };

        [Header("Release (ranged)")]
        [Tooltip("Camera kick when a projectile leaves the user.")]
        [Min(0f)] public float releaseKick = 0.035f;
        [Range(0f, 1f)] public float releaseFocusLinesSignature = 0.4f;

        [Header("Hits")]
        public HitBeat hitLight = new HitBeat();
        public HitBeat hitHeavy = new HitBeat
        {
            hitStopSeconds = 0.075f, hitStopTimeScale = 0.05f, fovPunch = 0.94f, punchInSeconds = 0.05f, punchOutSeconds = 0.3f,
            panToTarget = 0.07f, kick = 0.14f, kickSeconds = 0.3f, kickFrequency = 22f, focusLines = 0.7f,
            focusLinesSeconds = 0.2f, flash = 0.16f, flashSeconds = 0.05f, lensPunch = 0.16f, chromaticPunch = 0.28f,
            lensSeconds = 0.28f, dimSpike = 0.12f, dimSpikeSeconds = 0.25f, lightIntensity = 20f, lightRange = 7f,
            lightSeconds = 0.3f, sparks = 14, typeBits = 6, dust = 8,
        };
        public HitBeat hitSignature = new HitBeat
        {
            hitStopSeconds = 0.09f, hitStopTimeScale = 0.05f, fovPunch = 0.91f, punchInSeconds = 0.05f, punchOutSeconds = 0.36f,
            panToTarget = 0.09f, kick = 0.2f, kickSeconds = 0.36f, kickFrequency = 20f, focusLines = 1f,
            focusLinesSeconds = 0.28f, flash = 0.28f, flashSeconds = 0.07f, signalTear = 0.35f, signalTearSeconds = 0.14f,
            lensPunch = 0.24f, chromaticPunch = 0.42f, lensSeconds = 0.32f, dimSpike = 0.18f, dimSpikeSeconds = 0.32f,
            lightIntensity = 30f, lightRange = 8f, lightSeconds = 0.38f, sparks = 20, typeBits = 10, dust = 10,
        };
        public HitBeat blocked = new HitBeat
        {
            hitStopSeconds = 0.05f, fovPunch = 0.97f, panToTarget = 0.03f, kick = 0.07f, kickSeconds = 0.2f,
            focusLines = 0.25f, flash = 0.1f, chromaticPunch = 0.14f, lightIntensity = 12f, lightRange = 5f, sparks = 10,
            typeBits = 0,
        };
        public HitBeat knockOut = new HitBeat
        {
            hitStopSeconds = 0.32f, hitStopTimeScale = 0.3f, fovPunch = 0.88f, punchInSeconds = 0.06f, punchOutSeconds = 0.7f,
            panToTarget = 0.12f, kick = 0.24f, kickSeconds = 0.45f, kickFrequency = 18f, focusLines = 1f,
            focusLinesSeconds = 0.4f, flash = 0.34f, flashSeconds = 0.08f, signalTear = 0.6f, signalTearSeconds = 0.26f,
            lensPunch = 0.3f, chromaticPunch = 0.55f, lensSeconds = 0.5f, dimSpike = 0.25f, dimSpikeSeconds = 0.7f,
            lightIntensity = 28f, lightRange = 9f, lightSeconds = 0.5f, sparks = 24, typeBits = 12, dust = 12,
        };

        [Header("Critical Hits")]
        [Min(0f)] public float critExtraHitStop = 0.03f;
        [Range(0.8f, 1f)] public float critFovScale = 0.97f;
        [Range(0f, 1f)] public float critExtraFlash = 0.22f;
        [Range(0f, 1f)] public float critSignalTear = 0.45f;
        [Min(1f)] public float critParticleScale = 1.5f;
        [Tooltip("Extra strength for a hit worth the target's whole health (scaled by damage / max HP).")]
        [Range(0f, 1f)] public float damageShareBonus = 0.35f;

        [Header("Support")]
        [Min(0f)] public float supportGlowIntensity = 7f;
        [Min(0)] public int supportMotes = 6;

        [Header("Victory")]
        public VictorySettings victory = new VictorySettings();

        [Header("Assets")]
        public Shader screenFxShader;
        public Shader backgroundDimShader;
        public Shader victoryRaysShader;
        [Tooltip("Pixel particle sheets and their palette materials.")]
        public ParticleSheet[] particleSheets = Array.Empty<ParticleSheet>();
        [Tooltip("Glint sweep frames played across the VICTORY banner card on every beat: the encounter banner's sweep (encounter_banner_glintsweep), drawn on the banner sprite's 534x72 canvas.")]
        public Sprite[] victoryGlintFrames = Array.Empty<Sprite>();
        [Tooltip("Glint sheet for the victory overlay twinkles (8 px cells).")]
        public Texture2D glintsTexture;

        public CastBeat Cast(CombatCinematicWeight weight)
        {
            switch (weight)
            {
                case CombatCinematicWeight.Signature:
                    return castSignature;
                case CombatCinematicWeight.Heavy:
                    return castHeavy;
                default:
                    return castLight;
            }
        }

        public HitBeat Hit(CombatCinematicWeight weight)
        {
            switch (weight)
            {
                case CombatCinematicWeight.Signature:
                    return hitSignature;
                case CombatCinematicWeight.Heavy:
                    return hitHeavy;
                default:
                    return hitLight;
            }
        }

        public ParticleSheet FindSheet(string sheetTag)
        {
            if (particleSheets == null || string.IsNullOrEmpty(sheetTag))
                return null;

            for (int i = 0; i < particleSheets.Length; i++)
            {
                ParticleSheet sheet = particleSheets[i];
                if (sheet != null && sheet.material != null && string.Equals(sheet.tag, sheetTag, StringComparison.Ordinal))
                    return sheet;
            }

            return null;
        }

        /// <summary>Particle sheet that reads as the type's matter (embers for Burned, snow for Frozen...).</summary>
        public static string TypeSheet(ChainlingType type)
        {
            switch (type)
            {
                case ChainlingType.Burned:
                    return "embers";
                case ChainlingType.Frozen:
                    return "snow";
                case ChainlingType.Gas:
                    return "bubbles";
                case ChainlingType.Meme:
                    return "confetti";
                case ChainlingType.Staked:
                    return "coins";
                case ChainlingType.Mined:
                case ChainlingType.Block:
                    return "dust";
                case ChainlingType.Shard:
                case ChainlingType.Compressed:
                    return "shards";
                case ChainlingType.Node:
                case ChainlingType.Forked:
                    return "glints";
                default:
                    return "bits";
            }
        }
    }
}
