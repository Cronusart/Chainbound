#if UNITY_EDITOR
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

/// <summary>Rog's RAM onboarding as authored: sequences that can't dead-end, the intro gate, Reynard's skip, the lab set.</summary>
public sealed class RogRamOnboardingAuthoringTests
{
    private const string IntroPath = "Assets/Scripts/Narrative/Quests/chainbound_intro/Sequence/chainbound_intro_sequence.asset";
    private const string ReynardPath = "Assets/Scripts/Narrative/Quests/coffee_and_beer/Sequence/coffee_reynard_checkin_sequence.asset";

    private static SequenceAsset Load(string path)
    {
        var sequence = AssetDatabase.LoadAssetAtPath<SequenceAsset>(path);
        Assert.That(sequence, Is.Not.Null, path);
        return sequence;
    }

    private static List<SequenceStep> Steps(SequenceAsset sequence) =>
        Enumerable.Range(0, sequence.StepCount).Select(sequence.GetStep).ToList();

    private static string Field(Object step, string name) => new SerializedObject(step).FindProperty(name)?.stringValue ?? "";

    private static Object Reference(Object step, string name) => new SerializedObject(step).FindProperty(name)?.objectReferenceValue;

    [TestCase(RogRamOnboardingAuthoring.TutorialSequencePath)]
    [TestCase(RogRamOnboardingAuthoring.OfferSequencePath)]
    [TestCase(IntroPath)]
    [TestCase(ReynardPath)]
    public void EveryJump_LandsOnALabelInItsSequence(string path)
    {
        List<SequenceStep> steps = Steps(Load(path));
        Assert.That(steps, Has.None.Null, "no missing step assets");
        var labels = new HashSet<string>(steps.OfType<Step_Label>().Select(step => Field(step, "labelName")));
        var missing = new List<string>();
        foreach (SequenceStep step in steps)
        {
            var so = new SerializedObject(step);
            bool failJumps = so.FindProperty("failurePolicy").enumValueIndex == (int)StepFailurePolicy.GotoLabel;
            SerializedProperty property = so.GetIterator();
            while (property.Next(true))
            {
                bool target = property.propertyType == SerializedPropertyType.String &&
                              (property.name.EndsWith("Label") || (property.name == "label" && property.propertyPath.Contains("cases"))) &&
                              property.name != "checkpointLabel" && property.name != "labelName" &&
                              (property.name != "onFailLabel" || failJumps);
                if (target && !string.IsNullOrEmpty(property.stringValue) && !labels.Contains(property.stringValue))
                    missing.Add(step.name + "." + property.propertyPath + " -> " + property.stringValue);
            }
        }

        Assert.That(missing, Is.Empty, string.Join("\n", missing));
    }

    [Test]
    public void RogsStepGuids_AreUsedByNoOtherStep()
    {
        // Every step Rog's tooling authored (his two sequences and the intro's rack gate) has a GUID no other step in
        // the intro or his sequences shares, so execute-once tracking can never confuse them. The intro inlines his
        // steps by reference, so a shared step is one object and counts once. (Older intro steps are out of scope
        // here: NPC_Toby_DisableAuto and NPC_Admiral_DisableAuto share one, with execute-once off.)
        var all = new List<SequenceStep>();
        foreach (string path in new[] { IntroPath, RogRamOnboardingAuthoring.TutorialSequencePath, RogRamOnboardingAuthoring.OfferSequencePath })
            all.AddRange(Steps(Load(path)));
        var counts = all.Distinct().GroupBy(step => step.StepGuid).ToDictionary(group => group.Key, group => group.Count());
        var ours = Steps(Load(RogRamOnboardingAuthoring.TutorialSequencePath))
            .Concat(Steps(Load(RogRamOnboardingAuthoring.OfferSequencePath)))
            .Concat(Steps(Load(IntroPath)).Where(step => step.name.StartsWith("intro_rog_")))
            .ToList();
        Assert.That(ours.Count(step => step.name.StartsWith("intro_rog_")), Is.EqualTo(3), "the intro's rack gate: checkpoint, label, trigger wait");
        Assert.That(ours.Where(step => counts[step.StepGuid] != 1).Select(step => step.name), Is.Empty);
    }

    [TestCase(RogRamOnboardingAuthoring.TutorialSequencePath)]
    [TestCase(RogRamOnboardingAuthoring.OfferSequencePath)]
    [TestCase(IntroPath)]
    public void Labels_AreUniqueInTheirSequence(string path)
    {
        // The intro inlines Rog's steps, so his labels share its label space: one name, one place.
        var duplicates = Steps(Load(path)).OfType<Step_Label>().GroupBy(step => Field(step, "labelName"))
            .Where(group => group.Count() > 1).Select(group => group.Key).ToList();
        Assert.That(duplicates, Is.Empty);
    }

    [Test]
    public void MenuGate_IsLiftedBeforeTheMenuIsNeededAndRestoredOnEveryWayOut()
    {
        static bool Gate(SequenceStep step, Step_SetGameplayMenuAvailability.AvailabilityAction action) =>
            step is Step_SetGameplayMenuAvailability &&
            new SerializedObject(step).FindProperty("action").enumValueIndex == (int)action &&
            Field(step, "tokenKey") == RogRamOnboardingAuthoring.MenuTokenKey;

        List<SequenceStep> tutorial = Steps(Load(RogRamOnboardingAuthoring.TutorialSequencePath));
        int allow = tutorial.FindIndex(step => Gate(step, Step_SetGameplayMenuAvailability.AvailabilityAction.AllowDuringIntro));
        int firstWait = tutorial.FindIndex(step => step is Step_WaitForPlayerMenu);
        int end = tutorial.FindIndex(step => step is Step_Label && Field(step, "labelName") == "rog_tutorial_end");
        int restore = tutorial.FindIndex(step => Gate(step, Step_SetGameplayMenuAvailability.AvailabilityAction.Release));
        Assert.That(allow, Is.GreaterThanOrEqualTo(0).And.LessThan(firstWait), "lifted before the menu prompt");
        Assert.That(restore, Is.GreaterThan(end), "restored after the tutorial's last label, which every path reaches");

        List<SequenceStep> offer = Steps(Load(RogRamOnboardingAuthoring.OfferSequencePath));
        int offerAllow = offer.FindIndex(step => Gate(step, Step_SetGameplayMenuAvailability.AvailabilityAction.AllowDuringIntro));
        int open = offer.FindIndex(step => step is Step_OpenRamShop);
        int closed = offer.FindIndex(step => step is Step_WaitForPlayerMenu);
        int offerEnd = offer.FindIndex(step => step is Step_Label && Field(step, "labelName") == "rog_offer_end");
        var restores = Enumerable.Range(0, offer.Count)
            .Where(i => Gate(offer[i], Step_SetGameplayMenuAvailability.AvailabilityAction.Release)).ToList();
        Assert.That(offerAllow, Is.GreaterThanOrEqualTo(0).And.LessThan(open), "lifted before Buy RAM opens the shop");
        Assert.That(restores.Any(i => i > closed && i < offerEnd), Is.True, "restored when the shop closes");
        Assert.That(restores.Any(i => i > offerEnd), Is.True, "and at the end, which a shop that failed to open jumps to");
    }

    [Test]
    public void WorldLines_FrameRogWithTheSpeakerCamera()
    {
        var says = Steps(Load(RogRamOnboardingAuthoring.TutorialSequencePath))
            .Concat(Steps(Load(RogRamOnboardingAuthoring.OfferSequencePath)))
            .OfType<Step_PlayDialogue>().ToList();
        Assert.That(says, Is.Not.Empty);
        foreach (Step_PlayDialogue say in says)
        {
            Assert.That(new SerializedObject(say).FindProperty("useSpeakerCameraBridge").boolValue, Is.True, say.name);
            var dialogue = (DialogueSequenceSO)Reference(say, "dialogueSequence");
            Assert.That(dialogue.SpeakerNpcId, Is.EqualTo(RogRamOnboardingAuthoring.NpcId), dialogue.name);
            for (int i = 0; i < dialogue.LineCount; i++)
            {
                DialogueLine line = dialogue.GetLine(i);
                Assert.That(line.camera != null && line.camera.shotPreset != null, Is.True, dialogue.name + " line " + i + " has a shot");
                Assert.That(line.camera.targetSource, Is.EqualTo(DialogueCameraTargetSource.SequenceSpeaker).Or.EqualTo(DialogueCameraTargetSource.NpcId),
                    dialogue.name + " line " + i + " targets Rog");
            }
        }
    }

    [Test]
    public void Tutorial_UnlocksTheShopThenTeachesTheMenuAndTheShop()
    {
        List<SequenceStep> steps = Steps(Load(RogRamOnboardingAuthoring.TutorialSequencePath));
        int Index(System.Func<SequenceStep, bool> match, string what)
        {
            int index = steps.FindIndex(step => match(step));
            Assert.That(index, Is.GreaterThanOrEqualTo(0), what);
            return index;
        }

        int menuFlag = Index(s => s is Step_SetProfileWorldFlag && Field(s, "flagKey") == RogRamOnboardingAuthoring.MenuFlag, "menu flag");
        int shopFlag = Index(s => s is Step_SetProfileWorldFlag && Field(s, "flagKey") == RogRamOnboardingAuthoring.ShopUnlockedFlag, "shop flag");
        int card = Index(s => s is Step_ShowTutorialReadAlong && Reference(s, "snippet") != null && Reference(s, "snippet").name == "TutorialReadAlong_Menu", "menu card");
        int opened = Index(s => s is Step_WaitForPlayerMenu && new SerializedObject(s).FindProperty("until").enumValueIndex == (int)Step_WaitForPlayerMenu.Until.Opened, "wait opened");
        int guide = Index(s => s is Step_ShowMenuGuide && Field(s, "anchorId") == "hub.ram_shop", "guide");
        int shop = Index(s => s is Step_WaitForPlayerMenu && Field(s, "screenId") == "ram_shop", "wait shop");
        int line = Index(s => s is Step_PlayMenuDialogue, "come back any time");
        int close = Index(s => s is Step_SetPlayerMenuOpen && !new SerializedObject(s).FindProperty("open").boolValue, "close menu");
        int done = Index(s => s is Step_SetProfileWorldFlag && Field(s, "flagKey") == RogRamOnboardingAuthoring.TutorialDoneFlag, "done flag");
        Assert.That(new[] { menuFlag, shopFlag, card, opened, guide, shop, line, close, done }, Is.Ordered);

        // Every menu wait can time out or branch, so the beat never hangs.
        foreach (Step_WaitForPlayerMenu wait in steps.OfType<Step_WaitForPlayerMenu>())
            Assert.That(Field(wait, "timeoutLabel") != "" || Field(wait, "closedLabel") != "", Is.True, wait.name);

        var dialogue = (DialogueSequenceSO)Reference(steps[line], "dialogue");
        Assert.That(string.Join(" ", Enumerable.Range(0, dialogue.LineCount).Select(i => dialogue.GetLine(i).text)), Does.Contain("whenever you need to re-up"));
    }

    [Test]
    public void Offer_BranchesOnOwnedLiveAndBalance_AndBuyRamTargetsThePrice()
    {
        List<SequenceStep> steps = Steps(Load(RogRamOnboardingAuthoring.OfferSequencePath));
        var conditions = steps.OfType<Step_If>().Select(step => Reference(step, "condition")).ToList();
        Assert.That(conditions.OfType<ConditionOffer>().Select(c => (ConditionOffer.Check)new SerializedObject(c).FindProperty("check").enumValueIndex),
            Is.EquivalentTo(new[] { ConditionOffer.Check.Owned, ConditionOffer.Check.Live }));
        ConditionRamBalanceAtLeast affords = conditions.OfType<ConditionRamBalanceAtLeast>().Single();
        Assert.That(new SerializedObject(affords).FindProperty("amountVariable").stringValue, Is.EqualTo(Step_ResolveStarterOffer.OfferPriceVariable));

        Step_OpenRamShop open = steps.OfType<Step_OpenRamShop>().Single();
        Assert.That(Field(open, "targetRamVariable"), Is.EqualTo(Step_ResolveStarterOffer.OfferPriceVariable));
        Assert.That(steps.OfType<Step_PurchaseOffer>().Count(), Is.EqualTo(1));

        var choices = steps.OfType<Step_PlayDialogue>()
            .Select(step => (DialogueSequenceSO)Reference(step, "dialogueSequence"))
            .Where(d => d != null)
            .SelectMany(d => Enumerable.Range(0, d.LineCount).Select(d.GetLine))
            .Where(line => line.HasChoices)
            .Select(line => string.Join("/", line.choices.Select(choice => choice.value)))
            .ToList();
        Assert.That(choices, Is.EquivalentTo(new[] { "accept/decline", "buy_ram/decline" }), "Accept only when affordable; Buy RAM when short");
    }

    [Test]
    public void Intro_WaitsAtTheRacksAfterTobysDispatchAndResumesOnTobysSide()
    {
        List<SequenceStep> steps = Steps(Load(IntroPath));
        int dispatch = steps.FindIndex(step => step.name == "intro_setquestobjective_dispatch_reynard");
        Assert.That(dispatch, Is.GreaterThanOrEqualTo(0));
        Assert.That(steps[dispatch + 1], Is.InstanceOf<Step_SetCheckpoint>());
        Assert.That(Field(steps[dispatch + 1], "checkpointLabel"), Is.EqualTo(RogRamOnboardingAuthoring.RackGateLabel));
        Assert.That(Field(steps[dispatch + 1], "resumeSpawnId"), Is.EqualTo(RogRamOnboardingAuthoring.RackSpawnId));
        Assert.That(Field(steps[dispatch + 2], "labelName"), Is.EqualTo(RogRamOnboardingAuthoring.RackGateLabel));
        Assert.That(Field(steps[dispatch + 3], "triggerId"), Is.EqualTo(RogRamOnboardingAuthoring.RackTriggerId));
        Assert.That(new SerializedObject(steps[dispatch + 3]).FindProperty("armTrigger").boolValue, Is.True);

        // Rog's beat inline: a called sequence would replace the intro (and save itself as the intro's progress).
        List<SequenceStep> beat = Steps(Load(RogRamOnboardingAuthoring.TutorialSequencePath))
            .Concat(Steps(Load(RogRamOnboardingAuthoring.OfferSequencePath))).ToList();
        Assert.That(steps.Skip(dispatch + 4).Take(beat.Count), Is.EqualTo(beat), "the tutorial's then the offer's steps, by reference");
        Assert.That(steps.OfType<Step_CallSequence>(), Is.Empty, "nothing in the intro hands the main sequence away");
        Assert.That(steps[dispatch + 4 + beat.Count].name, Is.EqualTo("intro_releaseintrobarriers"), "then the intro carries on");
        Assert.That(steps.Skip(dispatch + 4 + beat.Count).Any(step => step is Step_CompleteQuestWithResolution), Is.True, "the intro completes after Rog's beat");

        SequenceStep starterCheckpoint = steps.Single(step => step.name == "intro_checkpoint_after_choose_starter");
        Assert.That(Field(starterCheckpoint, "resumeSpawnId"), Is.EqualTo(RogRamOnboardingAuthoring.RackSpawnId), "a quit after the starter respawns before the racks");
    }

    [Test]
    public void Reynard_SkipsTheMenuCardOnceRogTaughtTheMenu()
    {
        List<SequenceStep> steps = Steps(Load(ReynardPath));
        int card = steps.FindIndex(step => step.name == "coffee_checkin_menu_tutorial");
        Assert.That(card, Is.GreaterThan(0));
        var skip = steps[card - 1] as Step_If;
        Assert.That(skip, Is.Not.Null, "an If right before the Menu card");
        Assert.That(Field(Reference(skip, "condition"), "flagKey"), Is.EqualTo(RogRamOnboardingAuthoring.TutorialDoneFlag));
        Assert.That(Field(skip, "trueLabel"), Is.EqualTo("coffee_checkin_end"));
    }

    [Test]
    public void RogLabSet_HasRogTheRackTriggerTheSpawnAndHisWaypoints()
    {
        GameObject set = PrefabUtility.LoadPrefabContents(RogRamOnboardingAuthoring.LabSetPath);
        try
        {
            SequenceTrigger trigger = set.GetComponentsInChildren<SequenceTrigger>(true).Single();
            Assert.That(trigger.TriggerId, Is.EqualTo(RogRamOnboardingAuthoring.RackTriggerId));
            var triggerSo = new SerializedObject(trigger);
            Assert.That(triggerSo.FindProperty("startArmed").boolValue, Is.False, "armed only by the intro's wait");
            Assert.That(triggerSo.FindProperty("fireOnce").boolValue, Is.True);
            var box = trigger.GetComponent<BoxCollider>();
            Assert.That(box.isTrigger, Is.True);
            Assert.That(box.size.x, Is.GreaterThanOrEqualTo(6f), "spans the rack gap");

            SpawnPoint spawn = set.GetComponentsInChildren<SpawnPoint>(true).Single();
            Assert.That(spawn.SpawnId, Is.EqualTo(RogRamOnboardingAuthoring.RackSpawnId));
            Assert.That(spawn.transform.position.z, Is.GreaterThan(trigger.transform.position.z + 3f), "on Toby's side of the racks");

            var waypoints = set.GetComponentsInChildren<NPCWaypointMarker>(true)
                .Select(marker => new SerializedObject(marker).FindProperty("waypointId").stringValue).ToList();
            Assert.That(waypoints, Is.EquivalentTo(new[] { RogRamOnboardingAuthoring.InterceptWaypoint, RogRamOnboardingAuthoring.IdleWaypoint }));

            NPCController rog = set.GetComponentsInChildren<NPCController>(true).Single();
            Assert.That(rog.NPCId, Is.EqualTo(RogRamOnboardingAuthoring.NpcId));
            SequenceOnTrigger listener = rog.GetComponent<SequenceOnTrigger>();
            Assert.That(Field(listener, "triggerId"), Is.EqualTo(RogRamOnboardingAuthoring.OfferTriggerId));
            Assert.That(AssetDatabase.GetAssetPath(Reference(listener, "sequence")), Is.EqualTo(RogRamOnboardingAuthoring.OfferSequencePath));
            Assert.That(Reference(rog.GetComponent<QuestProgressInteractionBridge>(), "defaultProfile"), Is.Not.Null);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(set);
        }
    }

    [Test]
    public void LoomLab_PlacesTheSetOnce()
    {
        string guid = AssetDatabase.AssetPathToGUID(RogRamOnboardingAuthoring.LabSetPath);
        string scene = System.IO.File.ReadAllText("Assets/Scenes/loom_lab.unity");
        int instances = scene.Split(new[] { "guid: " + guid }, System.StringSplitOptions.None).Length - 1;
        Assert.That(instances, Is.GreaterThanOrEqualTo(1), "RogLabSet placed in loom_lab");
        Assert.That(scene.Split(new[] { "m_SourcePrefab: {fileID: 100100000, guid: " + guid }, System.StringSplitOptions.None).Length - 1, Is.EqualTo(1), "once");
    }
}
#endif
