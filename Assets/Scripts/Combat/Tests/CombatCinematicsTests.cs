using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Battle cinematics: weight resolution, profile defaults and wiring, VFX depth in front of targets, and the
    /// projectile tip (travel lead) landing on its endpoint.
    /// </summary>
    public sealed class CombatCinematicsTests
    {
        private const string LibraryPath = "Assets/Data/Combat/VFX/Registry/CombatVFXLibrary.asset";
        private const string IntroProfilePath = "Assets/Data/Combat/IntroPresentation/BattleIntroVfx_Standard.asset";
        private readonly List<Object> _created = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            foreach (Object o in _created)
            {
                if (o != null)
                    Object.DestroyImmediate(o);
            }

            _created.Clear();
        }

        [Test]
        public void WeightResolver_ReadsPrefabNamesUnlessTheEntryOverrides()
        {
            Assert.That(CombatCinematicWeightResolver.Resolve(null), Is.EqualTo(CombatCinematicWeight.Light));
            Assert.That(CombatCinematicWeightResolver.Resolve(Entry("PF_VFX_Burned_Impact")), Is.EqualTo(CombatCinematicWeight.Light));
            Assert.That(CombatCinematicWeightResolver.Resolve(Entry("PF_VFX_Block_ImpactHeavy")), Is.EqualTo(CombatCinematicWeight.Heavy));
            Assert.That(CombatCinematicWeightResolver.Resolve(Entry("PF_PixelBattle_ImpactBlast")), Is.EqualTo(CombatCinematicWeight.Heavy));
            Assert.That(CombatCinematicWeightResolver.Resolve(Entry("PF_VFX_Sig_Hammer")), Is.EqualTo(CombatCinematicWeight.Signature));

            CombatVFXLibrary.VFXEntry overridden = Entry("PF_VFX_Sig_Hammer");
            overridden.cinematicWeight = CombatCinematicWeightSetting.Light;
            Assert.That(CombatCinematicWeightResolver.Resolve(overridden), Is.EqualTo(CombatCinematicWeight.Light));
            Assert.That(overridden.Clone().cinematicWeight, Is.EqualTo(CombatCinematicWeightSetting.Light), "Clone keeps the override");
        }

        [Test]
        public void ProfileDefaults_HitHarderAsTheWeightGoesUp()
        {
            var profile = ScriptableObject.CreateInstance<CombatCinematicsProfileSO>();
            _created.Add(profile);
            CombatCinematicsProfileSO.HitBeat light = profile.Hit(CombatCinematicWeight.Light);
            CombatCinematicsProfileSO.HitBeat heavy = profile.Hit(CombatCinematicWeight.Heavy);
            CombatCinematicsProfileSO.HitBeat signature = profile.Hit(CombatCinematicWeight.Signature);

            Assert.That(heavy.fovPunch, Is.LessThan(light.fovPunch), "heavier hits zoom in further");
            Assert.That(signature.fovPunch, Is.LessThan(heavy.fovPunch));
            Assert.That(heavy.hitStopSeconds, Is.GreaterThan(light.hitStopSeconds));
            Assert.That(signature.hitStopSeconds, Is.GreaterThan(heavy.hitStopSeconds));
            Assert.That(heavy.kick, Is.GreaterThan(light.kick));
            Assert.That(signature.focusLines, Is.GreaterThanOrEqualTo(heavy.focusLines));
            Assert.That(profile.knockOut.hitStopTimeScale, Is.GreaterThan(signature.hitStopTimeScale), "the knockout plays as slow motion, not a freeze");
            Assert.That(profile.Cast(CombatCinematicWeight.Signature).fovPush, Is.LessThan(profile.Cast(CombatCinematicWeight.Light).fovPush));
        }

        [Test]
        public void LibraryProfile_IsWiredWithShadersAndParticleSheets()
        {
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            Assert.That(library, Is.Not.Null);
            CombatCinematicsProfileSO profile = library.Cinematics;
            Assert.That(profile, Is.Not.Null, "CombatVFXLibrary must reference the cinematics profile");
            Assert.That(profile.screenFxShader, Is.Not.Null);
            Assert.That(profile.backgroundDimShader, Is.Not.Null);
            Assert.That(profile.victoryRaysShader, Is.Not.Null);
            Assert.That(profile.victoryGlintFrames, Is.Not.Empty, "the VICTORY banner plays the encounter glint sweep");
            Assert.That(profile.victoryGlintFrames, Has.None.Null);
            Assert.That(profile.glintsTexture, Is.Not.Null);
            foreach (string tag in new[] { "sparks", "dust", "glints", "shards" })
                Assert.That(profile.FindSheet(tag), Is.Not.Null, "particle sheet " + tag);

            foreach (ChainlingType type in System.Enum.GetValues(typeof(ChainlingType)))
            {
                string sheet = CombatCinematicsProfileSO.TypeSheet(type);
                Assert.That(profile.FindSheet(sheet), Is.Not.Null, $"{type} uses sheet '{sheet}', which the profile must carry");
            }
        }

        [Test]
        public void VictoryGlint_IsTheEncounterBannerSweep()
        {
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            var intro = AssetDatabase.LoadAssetAtPath<BattleIntroVfxProfileSO>(IntroProfilePath);
            Assert.That(intro, Is.Not.Null);
            Assert.That(library.Cinematics.victoryGlintFrames, Is.EqualTo(intro.bannerGlintFrames.ToArray()),
                "the VICTORY banner sweeps with the same frames, in the same order, as the encounter banner");
            Assert.That(library.Cinematics.victory.glintFps, Is.EqualTo(intro.bannerGlintFps), "and at the same speed");
        }

        [Test]
        public void VictoryGlint_PlaysEachFrameOnceAtItsFps()
        {
            Assert.That(CombatVictoryCelebration.GlintFrameAt(-0.01f, 15f, 15), Is.EqualTo(-1), "hidden before the sweep starts");
            Assert.That(CombatVictoryCelebration.GlintFrameAt(0f, 15f, 15), Is.EqualTo(0));
            Assert.That(CombatVictoryCelebration.GlintFrameAt(0.5f, 15f, 15), Is.EqualTo(7));
            Assert.That(CombatVictoryCelebration.GlintFrameAt(14.5f / 15f, 15f, 15), Is.EqualTo(14), "the last frame plays");
            Assert.That(CombatVictoryCelebration.GlintFrameAt(1f, 15f, 15), Is.EqualTo(-1), "hidden once the sweep has played");
            Assert.That(CombatVictoryCelebration.GlintFrameAt(0f, 15f, 0), Is.EqualTo(-1), "no frames, no sweep");
        }

        [Test]
        public void VictoryOverlay_SweepsTheCardWithoutConfetti()
        {
            var surfaceGo = new GameObject("BannerSurface", typeof(RectTransform));
            _created.Add(surfaceGo);
            var surface = (RectTransform)surfaceGo.transform;
            surface.sizeDelta = new Vector2(3420f, 1540f);
            var cardGo = new GameObject("BannerCard", typeof(RectTransform), typeof(Image));
            var card = (RectTransform)cardGo.transform;
            card.SetParent(surface, false);
            card.anchorMin = new Vector2(0f, 0.5f);
            card.anchorMax = new Vector2(1f, 0.5f);
            card.sizeDelta = new Vector2(0f, 463f);
            new GameObject("BannerContents", typeof(RectTransform)).transform.SetParent(card, false);

            var texture = new Texture2D(534, 72);
            _created.Add(texture);
            Sprite frame = Sprite.Create(texture, new Rect(0f, 0f, 534f, 72f), new Vector2(0.5f, 0.5f));
            _created.Add(frame);
            var profile = ScriptableObject.CreateInstance<CombatCinematicsProfileSO>();
            _created.Add(profile);
            profile.victoryRaysShader = Shader.Find("Hidden/Chainbound/UI/VictoryRays");
            profile.victoryGlintFrames = new[] { frame, frame, frame };
            profile.victory.rayOpacity = 0.45f;
            profile.victory.glowCircleOpacity = 0.35f;
            profile.victory.opacityFalloff = 1.5f;

            CombatVictoryCelebration celebration = CombatVictoryCelebration.BeginOverlay(surface, card, profile);
            Assert.That(celebration, Is.Not.Null);
            foreach (Transform t in surface.GetComponentsInChildren<Transform>(true))
                Assert.That(t.name, Does.Not.Contain("Confetti"), "the banner celebration has no confetti");

            Transform glint = card.GetChild(0);
            Assert.That(glint.name, Is.EqualTo(CombatVictoryCelebration.GlintName), "the glint sits over the card art, under its title");
            var glintImage = glint.GetComponent<Image>();
            Assert.That(glintImage.preserveAspect, Is.True, "aspect-locked like the banner sprite, so the frames line up with it");
            Assert.That(glintImage.raycastTarget, Is.False);
            Assert.That(glintImage.enabled, Is.False, "hidden until the first beat");
            var glintRect = (RectTransform)glint;
            Assert.That(glintRect.anchorMin, Is.EqualTo(Vector2.zero));
            Assert.That(glintRect.anchorMax, Is.EqualTo(Vector2.one));

            Material rays = celebration.transform.Find(CombatVictoryCelebration.RaysName).GetComponent<RawImage>().material;
            Assert.That(rays.GetFloat("_Opacity"), Is.EqualTo(0.45f));
            Assert.That(rays.GetFloat("_CoreOpacity"), Is.EqualTo(0.35f));
            Assert.That(rays.GetFloat("_OpacityFalloff"), Is.EqualTo(1.5f));

            celebration.End();
            Assert.That(card.Find(CombatVictoryCelebration.GlintName), Is.Null, "End removes the glint from the card");
            Assert.That(surface.Find(CombatVictoryCelebration.TwinklesName), Is.Null);
            Assert.That(surface.childCount, Is.EqualTo(1), "only the card is left");
        }

        [Test]
        public void EveryStrikeImpactAndProjectile_SitsInFrontOfItsTarget()
        {
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            var offenders = new List<string>();
            foreach (CombatVFXLibrary.VFXEntry entry in library.Entries)
            {
                if (entry == null)
                    continue;
                foreach (CombatVFXLibrary.VFXPhase phase in new[]
                         {
                             CombatVFXLibrary.VFXPhase.Strike, CombatVFXLibrary.VFXPhase.Impact, CombatVFXLibrary.VFXPhase.Projectile,
                         })
                {
                    if (entry.TryGetPhaseConfig(phase, out CombatVFXLibrary.VFXPhaseConfig config) && config.vfxPrefab != null &&
                        config.cameraDepthOffset < 0.3f)
                        offenders.Add($"{entry.moveDefinitionId} {phase} depth {config.cameraDepthOffset}");
                }
            }

            Assert.That(offenders, Is.Empty, "phases at the target's depth are hidden by its sprite");
        }

        [Test]
        public void EveryProjectilePrefab_HasAMeasuredTip()
        {
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            var missing = new List<string>();
            foreach (CombatVFXLibrary.VFXEntry entry in library.Entries)
            {
                CombatVFXLibrary.VFXPhaseConfig projectile = entry?.projectileVfx;
                bool travels = projectile != null && projectile.enabled && projectile.travel != null && projectile.travel.enabled;
                GameObject prefab = travels ? projectile.vfxPrefab : null;
                CombatMoveVFX vfx = prefab != null ? prefab.GetComponent<CombatMoveVFX>() : null;
                if (vfx != null && vfx.TravelLeadPixels.x <= 0f)
                    missing.Add(prefab.name);
            }

            Assert.That(missing, Is.Empty, "run AgentScripts/AuthorCombatCinematics.cs Leads");
        }

        [TestCase(false)]
        [TestCase(true)]
        public void TravelLead_LandsTheTipOnTheEndpoint(bool mirrored)
        {
            var root = new GameObject("LeadProbe");
            _created.Add(root);
            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.transform.SetParent(root.transform, false);
            var vfx = root.AddComponent<CombatMoveVFX>();
            vfx.SetAutoDestroy(false);
            vfx.SetSpriteCanvasSize(new Vector2Int(48, 24));
            vfx.SetSpriteSize(new Vector2(3.75f, 1.875f));
            var so = new SerializedObject(vfx);
            so.FindProperty("travelLeadPixels").vector2Value = new Vector2(16.5f, 0f);
            so.ApplyModifiedPropertiesWithoutUndo();
            vfx.SetMirrorX(mirrored);

            Vector3 start = new Vector3(0f, 2f, 0f);
            Vector3 end = new Vector3(mirrored ? -8f : 8f, 2f, 0f);
            vfx.ConfigureTravel(new CombatMoveVFX.TravelPath(
                start, end, null, null, Vector3.zero, Vector3.zero, false, false, 0.3f,
                AnimationCurve.Linear(0f, 0f, 1f, 1f), 0f, Vector3.one, Vector3.one, AnimationCurve.Linear(0f, 0f, 1f, 1f),
                CombatVFXLibrary.VFXTravelSpriteTimingMode.PreservePrefabFps));

            Vector3 TipNow() => quad.transform.TransformPoint(new Vector3(16.5f / 48f, 0f, 0f));
            Assert.That(Vector3.Distance(TipNow(), start), Is.LessThan(0.01f), "the tip leaves from the start anchor");
            vfx.StepPlayback(0.3f);
            Assert.That(Vector3.Distance(TipNow(), end), Is.LessThan(0.01f), "the tip stops on the end anchor");
            Assert.That(Vector3.Distance(root.transform.position, end), Is.GreaterThan(0.1f), "the centre stays behind the tip");
        }

        [Test]
        public void CinematicShaders_Compile()
        {
            foreach (string name in new[] { "Hidden/Chainbound/CombatScreenFx", "Hidden/Chainbound/UI/VictoryRays", "Hidden/Chainbound/CombatBackgroundDim" })
            {
                Shader shader = Shader.Find(name);
                Assert.That(shader, Is.Not.Null, name);
                Assert.That(shader.isSupported, Is.True, name);
                Assert.That(ShaderUtil.ShaderHasError(shader), Is.False, name);
            }
        }

        private CombatVFXLibrary.VFXEntry Entry(string impactPrefabName)
        {
            var prefab = new GameObject(impactPrefabName);
            _created.Add(prefab);
            var entry = new CombatVFXLibrary.VFXEntry { moveDefinitionId = "probe" };
            entry.impactVfx = new CombatVFXLibrary.VFXPhaseConfig { enabled = true, vfxPrefab = prefab };
            return entry;
        }
    }
}
