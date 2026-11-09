using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;

public sealed class FogVisualOverrideTests
{
    private readonly List<Object> cleanup = new List<Object>();
    private bool originalFog;
    private FogMode originalMode;
    private float originalDensity;
    private Color originalColor;
    private float originalStart;
    private float originalEnd;

    [SetUp]
    public void SetUp()
    {
        originalFog = RenderSettings.fog;
        originalMode = RenderSettings.fogMode;
        originalDensity = RenderSettings.fogDensity;
        originalColor = RenderSettings.fogColor;
        originalStart = RenderSettings.fogStartDistance;
        originalEnd = RenderSettings.fogEndDistance;
    }

    [TearDown]
    public void TearDown()
    {
        for (int i = cleanup.Count - 1; i >= 0; i--)
        {
            if (cleanup[i] != null)
                Object.DestroyImmediate(cleanup[i]);
        }

        cleanup.Clear();
        RenderSettings.fog = originalFog;
        RenderSettings.fogMode = originalMode;
        RenderSettings.fogDensity = originalDensity;
        RenderSettings.fogColor = originalColor;
        RenderSettings.fogStartDistance = originalStart;
        RenderSettings.fogEndDistance = originalEnd;
    }

    [Test]
    public void HighestPriorityOverrideWins_AndReleaseRestoresPreviousPresentation()
    {
        RenderSettings.fog = true;

        TimeOfDayConfigSO config = ScriptableObject.CreateInstance<TimeOfDayConfigSO>();
        FogVisualProfileSO disabled = CreateProfile(FogOverrideMode.Disabled);
        FogVisualProfileSO fixedFog = CreateProfile(FogOverrideMode.Fixed);
        NarrativeTestUtility.SetPrivateField(fixedFog, "fixedFogMode", FogMode.Exponential);
        NarrativeTestUtility.SetPrivateField(fixedFog, "fixedDensity", 0.0042f);
        NarrativeTestUtility.SetPrivateField(fixedFog, "fixedColor", Color.magenta);
        cleanup.Add(config);

        GameObject applierObject = new GameObject("Fog override applier");
        GameObject lowOwner = new GameObject("Low priority owner");
        GameObject highOwner = new GameObject("High priority owner");
        cleanup.Add(applierObject);
        cleanup.Add(lowOwner);
        cleanup.Add(highOwner);

        TimeOfDayVisualApplier applier = applierObject.AddComponent<TimeOfDayVisualApplier>();
        NarrativeTestUtility.SetPrivateField(applier, "config", config);
        NarrativeTestUtility.SetPrivateField(applier, "applyAmbient", false);
        NarrativeTestUtility.SetPrivateField(applier, "applyDirectional", false);

        FogOverrideHandle low = applier.AcquireFogOverride(lowOwner.transform, disabled, 10);
        FogOverrideHandle high = applier.AcquireFogOverride(highOwner.transform, fixedFog, 20);
        ApplyVisuals(applier);

        Assert.That(RenderSettings.fog, Is.True);
        Assert.That(RenderSettings.fogMode, Is.EqualTo(FogMode.Exponential));
        Assert.That(RenderSettings.fogDensity, Is.EqualTo(0.0042f).Within(0.000001f));
        Assert.That(RenderSettings.fogColor, Is.EqualTo(Color.magenta));

        high.Release();
        ApplyVisuals(applier);
        Assert.That(RenderSettings.fog, Is.False);

        low.Release();
        ApplyVisuals(applier);
        Assert.That(RenderSettings.fog, Is.True);
    }

    private FogVisualProfileSO CreateProfile(FogOverrideMode mode)
    {
        FogVisualProfileSO profile = ScriptableObject.CreateInstance<FogVisualProfileSO>();
        NarrativeTestUtility.SetPrivateField(profile, "mode", mode);
        cleanup.Add(profile);
        return profile;
    }

    private static void ApplyVisuals(TimeOfDayVisualApplier applier)
    {
        MethodInfo method = typeof(TimeOfDayVisualApplier).GetMethod(
            "ApplyVisuals",
            BindingFlags.Instance | BindingFlags.NonPublic);
        Assert.That(method, Is.Not.Null);
        method.Invoke(applier, new object[] { 0.5f });
    }
}
