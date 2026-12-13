using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

/// <summary>
/// A step that branches after waiting jumps the sequence that runs it, even when another track ran a step meanwhile
/// and became the runner's active execution (Rog's offer runs as a child track from his interaction).
/// </summary>
public class SequenceRunnerContextJumpTests
{
    private GameObject host;
    private readonly List<Object> created = new List<Object>();

    [TearDown]
    public void TearDown()
    {
        foreach (Object item in created)
            if (item != null) Object.DestroyImmediate(item);
        created.Clear();
        if (host != null) Object.DestroyImmediate(host);
    }

    private SequenceAsset FourLabels(string name)
    {
        var sequence = ScriptableObject.CreateInstance<SequenceAsset>();
        sequence.name = name;
        var steps = new List<SequenceStep>();
        for (int i = 0; i < 4; i++)
        {
            var step = ScriptableObject.CreateInstance<Step_Label>();
            created.Add(step);
            steps.Add(step);
        }

        NarrativeTestUtility.SetPrivateField(sequence, "steps", steps);
        created.Add(sequence);
        return sequence;
    }

    private SequenceExecution Track(string trackId, SequenceContext context, int labelStep)
    {
        var exec = new SequenceExecution { TrackId = trackId, Sequence = FourLabels(trackId), Context = context, IsRunning = true };
        exec.LabelIndex["branch"] = labelStep;
        return exec;
    }

    [Test]
    public void JumpWithAContext_MovesTheTrackThatOwnsIt_NotTheActiveOne()
    {
        host = new GameObject("SequenceRunner_ContextJumpTest");
        SequenceRunner runner = host.AddComponent<SequenceRunner>();

        var main = NarrativeTestUtility.GetPrivateField<SequenceExecution>(runner, "mainExecution");
        main.Sequence = FourLabels("main");
        main.Context = new SequenceContext();
        main.IsRunning = true;
        main.LabelIndex["branch"] = 1;

        SequenceExecution rog = Track("rog_offer", SequenceContext.CreateChildFrom(main.Context), 3);
        SequenceExecution ambient = Track("ambient", SequenceContext.CreateChildFrom(main.Context), 2);
        var children = NarrativeTestUtility.GetPrivateField<Dictionary<string, SequenceExecution>>(runner, "childExecutions");
        children[rog.TrackId] = rog;
        children[ambient.TrackId] = ambient;

        // The ambient track ran a step after Rog's offer started waiting, so it is the active execution.
        NarrativeTestUtility.SetPrivateField(runner, "activeControlExecution", ambient);

        runner.JumpToLabel(rog.Context, "branch");
        Assert.That(rog.CurrentStepIndex, Is.EqualTo(2), "Rog's track lands on its label (the runner pre-increments)");
        Assert.That(ambient.CurrentStepIndex, Is.EqualTo(-1), "the active track is untouched");
        Assert.That(main.CurrentStepIndex, Is.EqualTo(-1));

        runner.JumpToLabel(main.Context, "branch");
        Assert.That(main.CurrentStepIndex, Is.EqualTo(0), "the main sequence's own context moves main");
        Assert.That(ambient.CurrentStepIndex, Is.EqualTo(-1));
    }
}
