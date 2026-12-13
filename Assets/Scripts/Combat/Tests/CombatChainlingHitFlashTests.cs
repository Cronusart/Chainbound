using System;
using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Guards the Chainling hit flash: the creature shader exposes the flash with a no-flash default, a hit turns
    /// every opaque pixel into one flat Resurrect 64 colour (white unless toned) for two 30 Hz frames, crits hold
    /// a third frame, the body tint is never multiplied, and every type tone snaps onto the palette.
    /// </summary>
    public sealed class CombatChainlingHitFlashTests
    {
        private const float FlashFrame = 1f / 30f;
        private static readonly int FlashColorId = Shader.PropertyToID("_FlashColor");
        private static readonly int FlashAmountId = Shader.PropertyToID("_FlashAmount");
        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private static readonly Color32 White = new Color32(255, 255, 255, 255);

        private readonly List<Object> _cleanup = new List<Object>();
        private readonly List<MeshFilter> _filters = new List<MeshFilter>();

        [TearDown]
        public void TearDown()
        {
            foreach (MeshFilter filter in _filters)
            {
                if (filter != null && filter.sharedMesh != null)
                    Object.DestroyImmediate(filter.sharedMesh);
            }

            foreach (Object o in _cleanup)
            {
                if (o != null)
                    Object.DestroyImmediate(o);
            }

            _filters.Clear();
            _cleanup.Clear();
        }

        [Test]
        public void CreatureShader_ExposesFlashThatDefaultsToOff()
        {
            Shader shader = Shader.Find("Sprites/DepthWrite");
            Assert.That(shader, Is.Not.Null, "Sprites/DepthWrite shader not found");

            int colorIndex = shader.FindPropertyIndex("_FlashColor");
            int amountIndex = shader.FindPropertyIndex("_FlashAmount");
            Assert.That(colorIndex, Is.GreaterThanOrEqualTo(0), "_FlashColor missing");
            Assert.That(amountIndex, Is.GreaterThanOrEqualTo(0), "_FlashAmount missing");
            Assert.That(shader.GetPropertyDefaultFloatValue(amountIndex), Is.EqualTo(0f),
                "NPCs and the player share this shader, so it must not flash by default");
            Assert.That(shader.GetPropertyDefaultVectorValue(colorIndex), Is.EqualTo(new Vector4(1f, 1f, 1f, 1f)));
        }

        [Test]
        public void Hit_ShowsWhiteSilhouetteForTwoFrames_ThenReturns()
        {
            CombatChainlingVisual visual = CreateVisual(out MeshRenderer renderer);
            AssertFlashAmount(renderer, 0f);

            float hold = visual.Flash(default(CombatHitFlashRequest));

            Assert.That(hold, Is.EqualTo(2f * FlashFrame).Within(1e-5f));
            Assert.That(visual.IsFlashing, Is.True);
            Assert.That(visual.FlashColor, Is.EqualTo(White));
            AssertFlashing(renderer, White, "the frame the hit lands");

            visual.StepPlayback(FlashFrame);
            AssertFlashing(renderer, White, "the second frame");

            visual.StepPlayback(FlashFrame);
            Assert.That(visual.IsFlashing, Is.False);
            AssertFlashAmount(renderer, 0f);
        }

        [Test]
        public void CriticalHit_HoldsOneFrameLonger()
        {
            CombatChainlingVisual visual = CreateVisual(out MeshRenderer renderer);

            float hold = visual.Flash(CombatHitFlashRequest.Neutral(critical: true));

            Assert.That(hold, Is.EqualTo(3f * FlashFrame).Within(1e-5f));
            visual.StepPlayback(FlashFrame);
            visual.StepPlayback(FlashFrame);
            AssertFlashing(renderer, White, "the third frame of a crit");

            visual.StepPlayback(FlashFrame);
            Assert.That(visual.IsFlashing, Is.False);
            AssertFlashAmount(renderer, 0f);
        }

        [Test]
        public void TypedFlash_UsesSnappedTone_AndKeepsBodyTint()
        {
            CombatChainlingVisual visual = CreateVisual(out MeshRenderer renderer);

            visual.Flash(CombatHitFlashRequest.Toned(CombatTypeColors.GetDefault(ChainlingType.Glitched)));

            var expected = new Color32(0x4d, 0x9b, 0xe6, 0xff);
            Assert.That(visual.FlashColor, Is.EqualTo(expected));
            AssertFlashing(renderer, expected, "a Glitched hit");
            Assert.That(ReadBlock(renderer).GetColor(ColorId), Is.EqualTo(Color.white),
                "the shader replaces pixels for the flash; the body tint must stay the material default");
        }

        [Test]
        public void EveryTypeTone_SnapsOntoResurrect64()
        {
            CombatChainlingVisual visual = CreateVisual(out MeshRenderer renderer);
            var expected = new Dictionary<ChainlingType, string>
            {
                { ChainlingType.Burned, "ea4f36" },
                { ChainlingType.Frozen, "8fd3ff" },
                { ChainlingType.Gas, "30e1b9" },
                { ChainlingType.Meme, "f57d4a" },
            };

            foreach (ChainlingType type in Enum.GetValues(typeof(ChainlingType)))
            {
                visual.Flash(CombatHitFlashRequest.ForHit(CombatHitFlashTone.AttackType, type, critical: false));

                Color32 flash = visual.FlashColor;
                Assert.That(Resurrect64Palette.Contains(flash), Is.True, type + " flashes " + Hex(flash) + ", off palette");
                if (type == ChainlingType.None)
                    Assert.That(flash, Is.EqualTo(White), "typeless hits stay neutral");
                if (expected.TryGetValue(type, out string hex))
                    Assert.That(Hex(flash), Is.EqualTo(hex), type.ToString());
                AssertFlashing(renderer, flash, type.ToString());

                visual.StopFlash();
                AssertFlashAmount(renderer, 0f);
            }
        }

        [Test]
        public void NeutralTone_IgnoresAttackType_AndPaletteSnaps()
        {
            CombatHitFlashRequest neutral = CombatHitFlashRequest.ForHit(CombatHitFlashTone.Neutral, ChainlingType.Burned, critical: true);
            Assert.That(neutral.HasTone, Is.False);
            Assert.That(neutral.Critical, Is.True);

            Assert.That(Resurrect64Palette.Count, Is.EqualTo(64));
            var unique = new HashSet<string>();
            for (int i = 0; i < Resurrect64Palette.Count; i++)
                unique.Add(Hex(Resurrect64Palette.Get(i)));
            Assert.That(unique.Count, Is.EqualTo(64));

            Assert.That(Hex(Resurrect64Palette.Snap(new Color(0.9f, 0.92f, 0.94f))), Is.EqualTo("ffffff"));
            Assert.That(Hex(Resurrect64Palette.Snap(new Color32(0xe8, 0x3b, 0x3b, 0xff))), Is.EqualTo("e83b3b"));
        }

        [Test]
        public void InactiveVisual_DoesNotFlash()
        {
            CombatChainlingVisual visual = CreateVisual(out _);
            visual.gameObject.SetActive(false);

            Assert.That(visual.Flash(default(CombatHitFlashRequest)), Is.EqualTo(0f));
            Assert.That(visual.IsFlashing, Is.False);
        }

        private CombatChainlingVisual CreateVisual(out MeshRenderer renderer)
        {
            var go = new GameObject("HitFlashVisual");
            _cleanup.Add(go);
            var material = new Material(Shader.Find("Sprites/DepthWrite"));
            _cleanup.Add(material);

            // EditMode never calls Awake (which reads renderer.material, a leak in edit mode), so wire the
            // material the way Awake would; the visual finds its renderer itself.
            CombatChainlingVisual visual = go.AddComponent<CombatChainlingVisual>();
            renderer = go.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            _filters.Add(go.GetComponent<MeshFilter>());
            FieldInfo materialField = typeof(CombatChainlingVisual).GetField("depthWriteMaterial", BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.That(materialField, Is.Not.Null, "CombatChainlingVisual.depthWriteMaterial not found");
            materialField.SetValue(visual, material);

            visual.SetBodyOverride(CombatChainlingVisual.CombatAnimState.Idle, CreateSequence(2), 4f);
            visual.StepPlayback(0f);
            return visual;
        }

        private SpriteAnimationSequence CreateSequence(int frameCount)
        {
            var sprites = new Sprite[frameCount];
            for (int i = 0; i < frameCount; i++)
            {
                var texture = new Texture2D(4, 4, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point };
                _cleanup.Add(texture);
                sprites[i] = Sprite.Create(texture, new Rect(0f, 0f, 4f, 4f), new Vector2(0.5f, 0f));
                _cleanup.Add(sprites[i]);
            }

            return new SpriteAnimationSequence(sprites);
        }

        private static MaterialPropertyBlock ReadBlock(Renderer renderer)
        {
            var block = new MaterialPropertyBlock();
            renderer.GetPropertyBlock(block);
            return block;
        }

        private static void AssertFlashing(Renderer renderer, Color32 expected, string when)
        {
            MaterialPropertyBlock block = ReadBlock(renderer);
            Assert.That(block.GetFloat(FlashAmountId), Is.EqualTo(1f), "flash should be fully on for " + when);
            Assert.That(Hex(block.GetColor(FlashColorId)), Is.EqualTo(Hex(expected)), "flash colour for " + when);
        }

        private static void AssertFlashAmount(Renderer renderer, float expected)
        {
            Assert.That(ReadBlock(renderer).GetFloat(FlashAmountId), Is.EqualTo(expected));
        }

        private static string Hex(Color32 c)
        {
            return c.r.ToString("x2") + c.g.ToString("x2") + c.b.ToString("x2");
        }
    }
}
