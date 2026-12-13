using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using SignalJam.VisualFx;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Guards the palette-exact combat VFX set: strips stay on Resurrect 64 with binary alpha, the
    /// palette material/preset keep the native grid and ordered-dither mode, generated prefabs keep
    /// creature-pixel sizing, utility Impact phases land on the right recipients, and every usable
    /// move resolves an effect.
    /// </summary>
    public sealed class CombatVfxPaletteTests
    {
        private const string StripRoot = "Assets/Sprites/Combat/VFX";
        private const string PaletteMaterialPath = "Assets/Data/Combat/VFX/PixelBattle/Materials/M_PixelBattle_Palette.mat";
        private const string PalettePresetPath = "Assets/Data/Combat/VFX/PixelBattle/Presets/PixelBattle_Palette.asset";
        private const string LibraryPath = "Assets/Data/Combat/VFX/Registry/CombatVFXLibrary.asset";

        private static readonly string[] Resurrect64 =
        {
            "2e222f", "3e3546", "625565", "966c6c", "ab947a", "694f62", "7f708a", "9babb2", "c7dcd0", "ffffff",
            "6e2727", "b33831", "ea4f36", "f57d4a", "ae2334", "e83b3b", "fb6b1d", "f79617", "f9c22b",
            "7a3045", "9e4539", "cd683d", "e6904e", "fbb954", "4c3e24", "676633", "a2a947", "d5e04b", "fbff86",
            "165a4c", "239063", "1ebc73", "91db69", "cddf6c", "313638", "374e4a", "547e64", "92a984", "b2ba90",
            "0b5e65", "0b8a8f", "0eaf9b", "30e1b9", "8ff8e2", "323353", "484a77", "4d65b4", "4d9be6", "8fd3ff",
            "45293f", "6b3e75", "905ea9", "a884f3", "eaaded", "753c54", "a24b6f", "cf657f", "ed8099",
            "831c5d", "c32454", "f04f78", "f68181", "fca790", "fdcbb0",
        };

        private readonly List<Object> _cleanup = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            foreach (Object o in _cleanup)
            {
                if (o != null)
                    Object.DestroyImmediate(o);
            }

            _cleanup.Clear();
        }

        [Test]
        public void Strips_AreResurrect64_WithBinaryAlpha()
        {
            var palette = new HashSet<string>(Resurrect64);
            string[] files = Directory.GetFiles(StripRoot, "*.png", SearchOption.AllDirectories);
            Assert.That(files.Length, Is.GreaterThan(100), "expected the generated strip set");
            var problems = new List<string>();
            foreach (string file in files)
            {
                var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                _cleanup.Add(tex);
                Assert.That(tex.LoadImage(File.ReadAllBytes(file)), Is.True, file);
                Color32[] px = tex.GetPixels32();
                for (int i = 0; i < px.Length; i++)
                {
                    Color32 c = px[i];
                    if (c.a == 0)
                        continue;
                    string hex = $"{c.r:x2}{c.g:x2}{c.b:x2}";
                    if (c.a != 255 || !palette.Contains(hex))
                    {
                        problems.Add($"{file} pixel {i}: {hex} a={c.a}");
                        break;
                    }
                }
            }

            Assert.That(problems, Is.Empty, string.Join("\n", problems.Take(10)));
        }

        [Test]
        public void PaletteMaterialAndPreset_UseNativeGridAndDitheredAlpha()
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterialPath);
            Assert.That(material, Is.Not.Null);
            Assert.That(material.shader.name, Is.EqualTo("SignalJam/VFX/PixelBattleVfx"));
            Assert.That(material.GetFloat("_PaletteExact"), Is.EqualTo(1f));
            Assert.That(material.GetFloat("_PixelCells"), Is.EqualTo(0f));
            Assert.That(material.GetFloat("_DstBlend"), Is.EqualTo((float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha),
                "palette art must alpha blend, never add onto the background");

            var preset = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>(PalettePresetPath);
            Assert.That(preset, Is.Not.Null);
            // Unity identity is the native object: a reimport can hand out a fresh managed wrapper for the same asset.
            Assert.That(preset.Material == material, Is.True, "the preset must reference the palette material asset");
            Assert.That(preset.NativePixelGrid, Is.True);
            Assert.That(preset.ResolvePixelCells(), Is.EqualTo(0f));
            Assert.That(preset.Tint, Is.EqualTo(Color.white), "colour lives in the pixels, not the tint");
            Assert.That(preset.EmissionStrength, Is.EqualTo(1f));
        }

        [Test]
        public void GeneratedPrefabs_UsePalettePresetAtCreaturePixelSize()
        {
            var preset = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>(PalettePresetPath);
            string[] guids = AssetDatabase.FindAssets("t:Prefab", new[]
            {
                "Assets/Prefabs/Combat/VFX/Types", "Assets/Prefabs/Combat/VFX/Shared",
                "Assets/Prefabs/Combat/VFX/Roles", "Assets/Prefabs/Combat/VFX/Signature",
                "Assets/Prefabs/Combat/VFX/PixelBattle",
            });
            Assert.That(guids.Length, Is.GreaterThan(100));
            var problems = new List<string>();
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                var vfx = prefab.GetComponent<CombatMoveVFX>();
                if (vfx == null || vfx.SpriteFrameCount == 0)
                {
                    problems.Add(path + ": no sprite sequence");
                    continue;
                }

                var applicator = prefab.GetComponentInChildren<PixelBattleVfxApplicator>(true);
                if (applicator == null || applicator.Preset != preset)
                    problems.Add(path + ": not on the palette preset");

                Vector2 expected = new Vector2(vfx.SpriteCanvasSize.x, vfx.SpriteCanvasSize.y) * (5f / 64f);
                if ((vfx.SpriteSize - expected).sqrMagnitude > 0.0001f)
                    problems.Add($"{path}: sprite size {vfx.SpriteSize} != canvas x 5/64 {expected}");
            }

            Assert.That(problems, Is.Empty, string.Join("\n", problems.Take(10)));
        }

        [Test]
        public void LoopSpriteSequence_WrapsInsteadOfHoldingLastFrame()
        {
            CombatMoveVFX looping = MakeSequence(loop: true, out Sprite[] sprites);
            looping.StepPlayback(0.35f); // frame 3 at 10 fps -> wraps to 0
            Assert.That(looping.CurrentSpriteFrame, Is.EqualTo(0));
            Assert.That(looping.CurrentSpriteFrameSprite, Is.SameAs(sprites[0]));

            CombatMoveVFX holding = MakeSequence(loop: false, out _);
            holding.StepPlayback(0.25f); // frame 2, the last one
            holding.StepPlayback(0.04f);
            Assert.That(holding.CurrentSpriteFrame, Is.EqualTo(2));
        }

        [TestCase(MoveTargeting.Self, new[] { 0 })]
        [TestCase(MoveTargeting.SingleAlly, new[] { 1 })]
        [TestCase(MoveTargeting.SingleEnemy, new[] { 2 })]
        [TestCase(MoveTargeting.AllAllies, new[] { 0, 1 })]
        [TestCase(MoveTargeting.AllEnemies, new[] { 2, 3 })]
        [TestCase(MoveTargeting.Field, new[] { 0, 1, 2, 3 })]
        public void UtilityRecipients_FollowMoveTargeting(MoveTargeting targeting, int[] expected)
        {
            Combat2BattlefieldPresenter presenter = MakePresenter(out Combat2ChainlingView[] views);
            Combat2ChainlingView target = targeting == MoveTargeting.SingleAlly ? views[1] : views[2];
            List<Combat2ChainlingView> recipients = ResolveRecipients(presenter, targeting, views[0], target);
            CollectionAssert.AreEquivalent(expected.Select(i => views[i]).ToList(), recipients);
        }

        [Test]
        public void UtilityRecipients_SkipEmptySlots()
        {
            Combat2BattlefieldPresenter presenter = MakePresenter(out Combat2ChainlingView[] views);
            SetField(views[3], "_instanceId", null);
            views[1].gameObject.SetActive(false);
            CollectionAssert.AreEquivalent(new[] { views[2] },
                ResolveRecipients(presenter, MoveTargeting.AllEnemies, views[0], views[2]));
            CollectionAssert.AreEquivalent(new[] { views[0] },
                ResolveRecipients(presenter, MoveTargeting.AllAllies, views[0], views[0]));
        }

        [Test]
        public void EveryUsableMove_ResolvesAnExplicitEffect()
        {
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            Assert.That(library, Is.Not.Null);
            List<MoveDefinitionSO> moves = AssetDatabase.FindAssets("t:MoveDefinitionSO", new[] { "Assets/Data/Combat/Moves" })
                .Select(g => AssetDatabase.LoadAssetAtPath<MoveDefinitionSO>(AssetDatabase.GUIDToAssetPath(g)))
                .Where(m => m != null && m.category != MoveCategory.Passive)
                .ToList();
            var missing = new List<string>();
            foreach (MoveDefinitionSO move in moves)
            {
                VfxResolution r = CombatVfxResolver.Resolve(VfxMoveKey.From(move), library.Entries, library.Fallbacks);
                bool damage = move.category == MoveCategory.DamagingMelee || move.category == MoveCategory.DamagingRanged;
                bool hasImpact = r.PhaseTier(CombatVFXLibrary.VFXPhase.Impact) != VfxResolveTier.None;
                bool hasCast = r.PhaseTier(CombatVFXLibrary.VFXPhase.Cast) != VfxResolveTier.None;
                if (r.tier != VfxResolveTier.Explicit || !hasImpact || (!damage && !hasCast))
                    missing.Add($"{move.moveId} ({r.tier})");
            }

            Assert.That(missing, Is.Empty, string.Join(", ", missing));
        }

        // ------------------------------------------------------------------ helpers

        private CombatMoveVFX MakeSequence(bool loop, out Sprite[] sprites)
        {
            var root = new GameObject("LoopTest");
            _cleanup.Add(root);
            var renderer = root.AddComponent<MeshRenderer>();
            sprites = new Sprite[3];
            for (int i = 0; i < sprites.Length; i++)
            {
                var tex = new Texture2D(2, 2);
                _cleanup.Add(tex);
                sprites[i] = Sprite.Create(tex, new Rect(0f, 0f, 2f, 2f), Vector2.one * 0.5f);
                _cleanup.Add(sprites[i]);
            }

            var vfx = root.AddComponent<CombatMoveVFX>();
            SetField(vfx, "spriteRenderer", renderer);
            SetField(vfx, "spriteSequence", new SpriteAnimationSequence(sprites));
            SetField(vfx, "spriteFPS", 10f);
            SetField(vfx, "loopSpriteSequence", loop);
            SetField(vfx, "autoDestroy", false);
            SetField(vfx, "durationMode", CombatMoveVFX.DurationMode.Manual);
            SetField(vfx, "manualDuration", 5f);
            typeof(CombatMoveVFX).GetMethod("Awake", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(vfx, null);
            return vfx;
        }

        private Combat2BattlefieldPresenter MakePresenter(out Combat2ChainlingView[] views)
        {
            var presenterObject = new GameObject("Presenter");
            _cleanup.Add(presenterObject);
            var presenter = presenterObject.AddComponent<Combat2BattlefieldPresenter>();
            string[] slots = { "team0Slot0", "team0Slot1", "team1Slot0", "team1Slot1" };
            views = new Combat2ChainlingView[slots.Length];
            for (int i = 0; i < slots.Length; i++)
            {
                var go = new GameObject(slots[i]);
                _cleanup.Add(go);
                views[i] = go.AddComponent<Combat2ChainlingView>();
                SetField(views[i], "_instanceId", "chainling-" + i);
                SetField(presenter, slots[i], views[i]);
            }

            return presenter;
        }

        private static List<Combat2ChainlingView> ResolveRecipients(
            Combat2BattlefieldPresenter presenter,
            MoveTargeting targeting,
            Combat2ChainlingView source,
            Combat2ChainlingView target)
        {
            MethodInfo method = typeof(Combat2BattlefieldPresenter).GetMethod(
                "ResolveUtilityRecipients", BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.That(method, Is.Not.Null, "ResolveUtilityRecipients is missing");
            return (List<Combat2ChainlingView>)method.Invoke(presenter, new object[] { targeting, source, target });
        }

        private static void SetField(object target, string name, object value)
        {
            FieldInfo field = target.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.That(field, Is.Not.Null, $"missing field {name}");
            field.SetValue(target, value);
        }
    }
}
