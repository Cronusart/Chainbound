using System;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>The projector flicker on combat panels never drops a layer below its opacity floor.</summary>
    public sealed class ProjectionAlphaFlickerTests
    {
        private GameObject _go;

        [TearDown]
        public void TearDown()
        {
            if (_go != null)
                UnityEngine.Object.DestroyImmediate(_go);
        }

        [Test]
        public void Flicker_NeverDipsBelowTheFloor_EvenWithSpikesAndAZeroMinimum()
        {
            ProjectionAlphaFlicker flicker = Build(minAlpha: 0f, maxAlpha: 1f, spikeChance: 1f, spikeMultiplier: 3f, floor: 0.4f);
            CanvasGroup group = _go.GetComponent<CanvasGroup>();
            object sequence = PlayAndGetSequence(flicker);

            float duration = Duration(sequence);
            float lowest = 1f;
            for (float t = 0f; t <= duration * 2f; t += 0.005f)
            {
                Goto(sequence, t);
                lowest = Mathf.Min(lowest, group.alpha);
            }
            Assert.GreaterOrEqual(lowest, 0.4f - 1e-4f);
            flicker.Stop();
        }

        [Test]
        public void Flicker_LoopsReplayTheSameCurve_RegardlessOfTheAlphaWhenItStarted()
        {
            ProjectionAlphaFlicker flicker = Build(minAlpha: 0.9f, maxAlpha: 1f, spikeChance: 0f, spikeMultiplier: 1f, floor: 0.4f);
            CanvasGroup group = _go.GetComponent<CanvasGroup>();
            object sequence = PlayAndGetSequence(flicker);

            // Another fade (the panel reveal) pulls the shared CanvasGroup to 0 right as the flicker starts.
            group.alpha = 0f;
            float loop = Duration(sequence);
            Goto(sequence, loop * 0.5f);
            float firstLoop = group.alpha;
            Goto(sequence, loop * 1.5f);
            Assert.AreEqual(firstLoop, group.alpha, 1e-4f, "Each loop must replay the same values.");
            Assert.GreaterOrEqual(group.alpha, 0.85f, "A 0.9-1 flicker stays near the top, never near zero.");
            flicker.Stop();
        }

        [Test]
        public void Flicker_HoldsOtherFadesOnTheSameGroupAtTheFloorWhileRunning()
        {
            ProjectionAlphaFlicker flicker = Build(minAlpha: 0.9f, maxAlpha: 1f, spikeChance: 0f, spikeMultiplier: 1f, floor: 0.4f);
            CanvasGroup group = _go.GetComponent<CanvasGroup>();
            PlayAndGetSequence(flicker);

            group.alpha = 0.05f;
            typeof(ProjectionAlphaFlicker).GetMethod("LateUpdate", BindingFlags.NonPublic | BindingFlags.Instance)
                .Invoke(flicker, null);
            Assert.AreEqual(0.4f, group.alpha, 1e-4f);

            flicker.Stop();
            group.alpha = 0.05f;
            typeof(ProjectionAlphaFlicker).GetMethod("LateUpdate", BindingFlags.NonPublic | BindingFlags.Instance)
                .Invoke(flicker, null);
            Assert.AreEqual(0.05f, group.alpha, 1e-4f, "Stopped, the floor no longer applies (panel fades out normally).");
        }

        private ProjectionAlphaFlicker Build(float minAlpha, float maxAlpha, float spikeChance, float spikeMultiplier, float floor)
        {
            _go = new GameObject("Flicker", typeof(RectTransform), typeof(CanvasGroup));
            _go.SetActive(false);
            var flicker = _go.AddComponent<ProjectionAlphaFlicker>();
            var so = new SerializedObject(flicker);
            so.FindProperty("canvasGroup").objectReferenceValue = _go.GetComponent<CanvasGroup>();
            so.FindProperty("baseAlpha").floatValue = 1f;
            so.FindProperty("minAlpha").floatValue = minAlpha;
            so.FindProperty("maxAlpha").floatValue = maxAlpha;
            so.FindProperty("spikeChance").floatValue = spikeChance;
            so.FindProperty("spikeMultiplier").floatValue = spikeMultiplier;
            so.FindProperty("opacityFloor").floatValue = floor;
            so.FindProperty("playOnEnable").boolValue = false;
            so.ApplyModifiedPropertiesWithoutUndo();
            return flicker;
        }

        // The tests assembly does not reference DOTween, so the flicker's sequence is driven by reflection.
        private static readonly Type TweenType = FindType("DG.Tweening.Tween");
        private static readonly Type TweenExtensions = FindType("DG.Tweening.TweenExtensions");

        private static object PlayAndGetSequence(ProjectionAlphaFlicker flicker)
        {
            flicker.Play();
            object sequence = typeof(ProjectionAlphaFlicker)
                .GetField("_seq", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(flicker);
            Assert.IsNotNull(sequence);
            MethodInfo pause = TweenExtensions.GetMethods().First(m => m.Name == "Pause" && m.IsGenericMethodDefinition);
            pause.MakeGenericMethod(TweenType).Invoke(null, new[] { sequence });
            return sequence;
        }

        private static float Duration(object tween)
        {
            return (float)TweenExtensions.GetMethod("Duration", new[] { TweenType, typeof(bool) })
                .Invoke(null, new object[] { tween, false });
        }

        private static void Goto(object tween, float to)
        {
            TweenExtensions.GetMethod("Goto", new[] { TweenType, typeof(float), typeof(bool) })
                .Invoke(null, new object[] { tween, to, false });
        }

        private static Type FindType(string fullName)
        {
            foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
            {
                Type type = assembly.GetType(fullName);
                if (type != null)
                    return type;
            }
            throw new InvalidOperationException("DOTween type not loaded: " + fullName);
        }
    }
}
