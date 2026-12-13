using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// The big Mythic signature animations (AgentScripts/combat_vfx/fx_mythic.py): each of the ten rarest moves plays
    /// its own strip as a Signature beat, centred on the target with the canvas lifted so the art's ground row meets
    /// the target's feet, and the strikes and projectiles that build up at the target hold the hit until their climax.
    /// </summary>
    public sealed class CombatMythicSignatureTests
    {
        private const string LibraryPath = "Assets/Data/Combat/VFX/Registry/CombatVFXLibrary.asset";
        private const int GroundPad = 18;
        private const float UnitsPerPixel = 5f / 64f;

        private static readonly (string move, string prefab, CombatVFXLibrary.VFXPhase phase)[] Mythics =
        {
            ("fuel_surge", "PF_VFX_Sig_Fuel_Surge", CombatVFXLibrary.VFXPhase.Impact),
            ("voltage_rush", "PF_VFX_Sig_Voltage_Rush", CombatVFXLibrary.VFXPhase.Impact),
            ("risk_spike", "PF_VFX_Sig_Leverage_Up", CombatVFXLibrary.VFXPhase.Impact),
            ("data_scramble", "PF_VFX_Sig_Data_Scramble", CombatVFXLibrary.VFXPhase.Impact),
            ("chaos_strike", "PF_VFX_Sig_Chaos_Strike", CombatVFXLibrary.VFXPhase.Strike),
            ("all_in", "PF_VFX_Sig_All_In", CombatVFXLibrary.VFXPhase.Strike),
            ("jackpot_shot", "PF_VFX_Sig_Jackpot_Slots", CombatVFXLibrary.VFXPhase.Projectile),
            ("finish_burn", "PF_VFX_Sig_Finish_Burn", CombatVFXLibrary.VFXPhase.Projectile),
            ("viral_surge", "PF_VFX_Sig_Viral_Surge", CombatVFXLibrary.VFXPhase.Impact),
            ("glitch_barrage", "PF_VFX_Sig_Bit_Rot", CombatVFXLibrary.VFXPhase.Impact),
        };

        [Test]
        public void EveryMythicMove_PlaysItsSignatureStandingOnTheTarget()
        {
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            Assert.That(library, Is.Not.Null);
            var problems = new List<string>();
            foreach ((string move, string prefab, CombatVFXLibrary.VFXPhase phase) in Mythics)
            {
                CombatVFXLibrary.VFXEntry entry = Find(library, move);
                if (entry == null || !entry.TryGetPhaseConfig(phase, out CombatVFXLibrary.VFXPhaseConfig config) ||
                    config.vfxPrefab == null)
                {
                    problems.Add($"{move}: no {phase} phase");
                    continue;
                }

                if (config.vfxPrefab.name != prefab)
                    problems.Add($"{move}: {phase} plays {config.vfxPrefab.name}, expected {prefab}");
                if (config.anchor != CombatVFXLibrary.VFXAnchor.TargetImpact || (config.travel != null && config.travel.enabled))
                    problems.Add($"{move}: should play in place at the target");

                var vfx = config.vfxPrefab.GetComponent<CombatMoveVFX>();
                Vector2Int canvas = vfx != null ? vfx.SpriteCanvasSize : Vector2Int.zero;
                if (canvas.x < 128 || canvas.y < 128)
                    problems.Add($"{move}: canvas {canvas} is not a big signature");

                float lift = (canvas.y * 0.5f - GroundPad) * UnitsPerPixel * library.WorldScaleMultiplier;
                if (Mathf.Abs(config.spawnOffset.x) > 0.001f || Mathf.Abs(config.spawnOffset.y - lift) > 0.01f)
                    problems.Add($"{move}: offset {config.spawnOffset}, expected (0, {lift:0.###}, 0)");

                if (CombatCinematicWeightResolver.Resolve(entry) != CombatCinematicWeight.Signature)
                    problems.Add($"{move}: not a Signature beat");

                bool buildsUp = phase != CombatVFXLibrary.VFXPhase.Impact;
                if (buildsUp != (entry.impactDelay > 0f))
                    problems.Add($"{move}: impactDelay {entry.impactDelay}");
            }

            Assert.That(problems, Is.Empty, "run AgentScripts/AuthorCombatVfx.cs ImportMythic, PrefabsMythic, LibraryMythic");
        }

        // Art that reads one way keeps its facing when the right-hand team casts; the rest have a direction and mirror.
        private static readonly HashSet<string> KeepFacing = new HashSet<string>
        {
            "PF_VFX_Sig_Fuel_Surge", "PF_VFX_Sig_Leverage_Up", "PF_VFX_Sig_Data_Scramble", "PF_VFX_Sig_Viral_Surge",
            "PF_VFX_Sig_Jackpot_Slots",
        };

        [Test]
        public void MythicArtThatReadsOneWay_KeepsItsFacing_AndEveryOneStaysInView()
        {
            var problems = new List<string>();
            foreach (var (move, prefab, _) in Mythics)
            {
                string path = $"Assets/Prefabs/Combat/VFX/Signature/{prefab}.prefab";
                var vfx = AssetDatabase.LoadAssetAtPath<GameObject>(path)?.GetComponent<CombatMoveVFX>();
                if (vfx == null)
                {
                    problems.Add($"{move}: no {path}");
                    continue;
                }

                if (vfx.KeepAuthoredFacing != KeepFacing.Contains(prefab))
                    problems.Add($"{prefab}: keepAuthoredFacing {vfx.KeepAuthoredFacing}");
                int half = vfx.KeepInViewHalfWidthPixels;
                if (half < 16 || half > vfx.SpriteCanvasSize.x / 2)
                    problems.Add($"{prefab}: keep-in-view half-width {half} for a {vfx.SpriteCanvasSize.x} px canvas");
                if (vfx.KeepInViewMaxShiftPixels <= 0 || vfx.KeepInViewMaxShiftPixels > 32)
                    problems.Add($"{prefab}: keep-in-view max shift {vfx.KeepInViewMaxShiftPixels}");
            }

            Assert.That(problems, Is.Empty, "run AgentScripts/AuthorCombatVfx.cs PrefabsMythic");
        }

        [Test]
        public void KeepAuthoredFacing_LeavesAMirroredEffectUnflipped()
        {
            CombatMoveVFX kept = HiddenVfx("KeptFacing");
            CombatMoveVFX flipped = HiddenVfx("Mirrored");
            try
            {
                SetSerialized(kept, so => so.FindProperty("keepAuthoredFacing").boolValue = true);
                kept.SetMirrorX(true);
                flipped.SetMirrorX(true);
                Assert.That(kept.transform.localScale.x, Is.GreaterThan(0f));
                Assert.That(flipped.transform.localScale.x, Is.LessThan(0f));

                kept.ConfigurePhaseScale(1.2f, 1f, null);
                Assert.That(kept.transform.localScale.x, Is.EqualTo(1.2f).Within(0.0001f), "phase scale keeps the facing too");
            }
            finally
            {
                Object.DestroyImmediate(kept.gameObject);
                Object.DestroyImmediate(flipped.gameObject);
            }
        }

        [Test]
        public void KeepInView_MovesABackSlotEffectInward_AndLeavesAFrontSlotOneOnItsTarget()
        {
            // The combat camera's idle pose and a 160 x 188 Mythic canvas at 5/64 units per px under phase scale 1.2.
            GameObject camGo = EditorUtility.CreateGameObjectWithHideFlags("KeepInViewCam", HideFlags.HideAndDontSave, typeof(Camera));
            var cam = camGo.GetComponent<Camera>();
            cam.enabled = false;
            cam.fieldOfView = 32.57f;
            cam.aspect = 16f / 9f;
            cam.transform.SetPositionAndRotation(new Vector3(0f, 14.11f, -54.51f), Quaternion.Euler(16f, 0f, 0f));
            const float upp = 5f / 64f * 1.2f;
            var effects = new List<CombatMoveVFX>();
            try
            {
                CombatMoveVFX Spawn(string name, Vector3 slot)
                {
                    CombatMoveVFX vfx = HiddenVfx(name);
                    effects.Add(vfx);
                    SetSerialized(vfx, so =>
                    {
                        so.FindProperty("spriteSize").vector2Value = new Vector2(160f, 188f) * (5f / 64f);
                        so.FindProperty("spriteCanvasSize").vector2IntValue = new Vector2Int(160, 188);
                        so.FindProperty("keepInViewHalfWidthPixels").intValue = 61;
                        so.FindProperty("keepInViewMaxShiftPixels").intValue = 24;
                    });
                    vfx.transform.position = slot + new Vector3(0f, 1f + (94f - 18f) * upp, 0f);
                    vfx.SetBillboardCamera(cam);
                    vfx.ConfigurePhaseScale(1.2f, 1f, null);
                    return vfx;
                }

                CombatMoveVFX backRight = Spawn("BackRight", new Vector3(15f, 0f, -17.5f));
                CombatMoveVFX backLeft = Spawn("BackLeft", new Vector3(-15f, 0f, -17.5f));
                CombatMoveVFX front = Spawn("FrontRight", new Vector3(11f, 0f, -7.5f));

                Assert.That(backRight.KeepInViewShift.x, Is.LessThan(-0.5f), "back-right moves toward the middle");
                Assert.That(backLeft.KeepInViewShift.x, Is.GreaterThan(0.5f), "back-left moves toward the middle");
                Assert.That(Mathf.Abs(backRight.KeepInViewShift.x), Is.LessThanOrEqualTo(24f * upp + 0.001f), "capped");
                Assert.That(front.KeepInViewShift, Is.EqualTo(Vector3.zero), "the front slots already fit");

                float edge = cam.WorldToViewportPoint(backRight.transform.position + cam.transform.right * 61f * upp).x;
                float before = cam.WorldToViewportPoint(backRight.transform.position - backRight.KeepInViewShift + cam.transform.right * 61f * upp).x;
                Assert.That(before, Is.GreaterThan(1f), "the art crossed the screen edge before");
                Assert.That(edge, Is.LessThan(before));
            }
            finally
            {
                foreach (CombatMoveVFX vfx in effects)
                    Object.DestroyImmediate(vfx.gameObject);
                Object.DestroyImmediate(camGo);
            }
        }

        /// <summary>A bare effect on a hidden, unsaved object, so the open scene never turns dirty.</summary>
        private static CombatMoveVFX HiddenVfx(string name)
        {
            GameObject go = EditorUtility.CreateGameObjectWithHideFlags(name, HideFlags.HideAndDontSave);
            return go.AddComponent<CombatMoveVFX>();
        }

        private static void SetSerialized(Object target, System.Action<SerializedObject> edit)
        {
            var so = new SerializedObject(target);
            edit(so);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static CombatVFXLibrary.VFXEntry Find(CombatVFXLibrary library, string moveId)
        {
            foreach (CombatVFXLibrary.VFXEntry entry in library.Entries)
            {
                if (entry != null && !entry.isCategoryFallback && entry.moveDefinitionId == moveId)
                    return entry;
            }

            return null;
        }
    }
}
