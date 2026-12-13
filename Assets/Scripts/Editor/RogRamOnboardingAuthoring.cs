#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Authors Rog's RAM onboarding in the Loom Lab: his dialogue, the RAM tutorial and variant-offer sequences, his
/// interaction profile, the Rog NPC and the RogLabSet prefab (Rog, the rack-gap trigger, the lab_before_racks spawn and
/// his waypoints). Dialogue text is written only into new or empty assets, and a line's camera only where it has none,
/// so hand edits survive a re-run; steps, sequences and wiring are structural and are rewritten, and step assets no
/// sequence uses any more are deleted. Scenes and other sequences change only through the explicit
/// PlaceInLab / EditIntro / EditReynard calls, never from Apply.
/// </summary>
public static class RogRamOnboardingAuthoring
{
    public const string NpcId = "rog";
    public const string OfferTriggerId = "rog_offer";
    public const string RackTriggerId = "trigger_rog_racks";
    public const string RackSpawnId = "lab_before_racks";
    public const string InterceptWaypoint = "rog_intercept";
    public const string IdleWaypoint = "rog_idle";
    public const string TutorialDoneFlag = "rog_ram_tutorial_done";
    public const string OfferSeenFlag = "rog_variant_offer_seen";
    public const string ShopUnlockedFlag = "ram_shop_unlocked";
    public const string MenuFlag = "world.player.menu";
    public const string RackGateLabel = "rog_rack_gate";

    private const string ContentFolder = "Assets/Scripts/NPC/Interaction/Ambient/Rog";
    private const string SequenceFolder = "Assets/Scripts/Narrative/Quests/rog_ram_onboarding/Sequence";
    private const string TutorialStepsFolder = SequenceFolder + "/rog_ram_tutorial_Steps";
    private const string OfferStepsFolder = SequenceFolder + "/rog_variant_offer_Steps";
    private const string ConditionsFolder = SequenceFolder + "/Conditions";
    public const string TutorialSequencePath = SequenceFolder + "/rog_ram_tutorial_sequence.asset";
    public const string OfferSequencePath = SequenceFolder + "/rog_variant_offer_sequence.asset";
    private const string ProfilePath = ContentFolder + "/rog_profile.asset";
    private const string NpcTemplatePath = "Assets/Prefabs/NPC/NPC.prefab";
    private const string InteractionBehaviorSource = "Assets/Prefabs/NPC/Fisher-Ape.prefab";
    public const string RogPrefabPath = "Assets/Prefabs/NPC/Rog.prefab";
    public const string LabSetPath = "Assets/Prefabs/World/NPC/RogLabSet.prefab";
    private const string ChatterPath = "Assets/Data/Audio/SFX/NPC_CHATTER.asset";
    private const string MenuCardPath = "Assets/Data/UI/TutorialReadAlong_Menu.asset";
    private const string OfferCatalogPath = "Assets/Data/Economy/StarterVariantOffers.asset";
    private const string IntroSequencePath = "Assets/Scripts/Narrative/Quests/chainbound_intro/Sequence/chainbound_intro_sequence.asset";
    private const string IntroStepsFolder = "Assets/Scripts/Narrative/Quests/chainbound_intro/Sequence/chainbound_intro_Steps";
    private const string ReynardSequencePath = "Assets/Scripts/Narrative/Quests/coffee_and_beer/Sequence/coffee_reynard_checkin_sequence.asset";
    private const string SpeakerShotPath = "Assets/Scripts/Narrative/Quests/chainbound_intro/Sequence/CameraShots/Default_Shot/DefaultShot1.asset";
    /// <summary>Token key for the intro menu-gate exemption Rog's beat holds while it needs the menu.</summary>
    public const string MenuTokenKey = "rog_menu";
    /// <summary>Played in the menu's overlay, where the world camera stays put.</summary>
    private static readonly HashSet<string> MenuOnlyDialogue = new HashSet<string> { "ShopOpen" };
    /// <summary>The intro used to call Rog's sequences; a called sequence replaced the intro, so the beat is inlined now.</summary>
    private static readonly string[] RetiredIntroSteps = { "intro_rog_call_ram_tutorial", "intro_rog_call_variant_offer" };

    // Lab placement (world space; the set's root sits at the origin). Rog waits beside the racks on the exit side.
    private static readonly Vector3 TriggerCenter = new Vector3(0.2f, 1.5f, 21.1f);
    private static readonly Vector3 TriggerSize = new Vector3(6.6f, 3f, 3f);
    private static readonly Vector3 SpawnPosition = new Vector3(5f, 0.49f, 38f);
    private static readonly Vector3 InterceptPosition = new Vector3(0.2f, 0f, 17.5f);
    private static readonly Vector3 IdlePosition = new Vector3(4.5f, 0f, 16.5f);

    private sealed class Line
    {
        public string Text;
        public (string label, string value)[] Choices;
        public Line(string text, params (string, string)[] choices)
        {
            Text = text;
            Choices = choices;
        }
    }

    // Short, dry and folksy (SCENE_DESIGN_BRIEF tone rule): Pokemon-Red-length lines, Graveyard Keeper humour.
    private static readonly Dictionary<string, Line[]> Dialogue = new Dictionary<string, Line[]>
    {
        ["Intro"] = new[]
        {
            new Line("Hold it. Fresh partner, fresh shoes. You're heading out."),
            new Line("Name's Rog. I keep these racks humming. Mostly by glaring at them."),
            new Line("Out there, everything runs on RAM. Moves. Gear. Decent coffee."),
            new Line("You'll win some in battles. You can buy more if you're in a hurry. Most folks are."),
            new Line("Pop open your menu. I'll show you where it lives."),
        },
        ["MenuNudge"] = new[] { new Line("The menu, friend. I'm patient. The racks aren't.") },
        ["MenuClosed"] = new[] { new Line("Other way round. Open the menu. Your RAM's on the right.") },
        ["ShopOpen"] = new[]
        {
            new Line("That's the RAM Shop. Bigger packs throw in bonus RAM. Generous, for a machine."),
            new Line("It's here whenever you need to re-up. Day or night. Mostly night."),
        },
        ["MenuUnavailable"] = new[] { new Line("Huh. Your menu's not answering here. Shop's unlocked all the same. Check it later.") },
        ["Flavor_validape"] = new[] { new Line("That Validape's got a proud look. Proud things like nice clothes.") },
        ["Flavor_gilarime"] = new[] { new Line("That Gilarime's a slow burner. Slow burners like a good coat.") },
        ["Flavor_kitsauto"] = new[] { new Line("That Kitsauto's quick. Quick things scuff.") },
        ["Flavor_generic"] = new[] { new Line("That {starterSpecies} of yours could use a little shine.") },
        ["OfferAfford"] = new[]
        {
            new Line("I can fit it with a variant. Same {starterSpecies}, better coat. 1,000 RAM.",
                ("Accept", "accept"), ("No thanks", "decline")),
        },
        ["OfferShort"] = new[]
        {
            new Line("I can fit it with a variant. Same {starterSpecies}, better coat. 1,000 RAM."),
            new Line("You've got {ramBalance}. The shop can make up the rest.",
                ("Buy RAM", "buy_ram"), ("No thanks", "decline")),
        },
        ["Stitching"] = new[]
        {
            new Line("I'd fit it with a variant, but my tailor's still stitching."),
            new Line("Come back later. I'll be here. I'm always here."),
        },
        ["ComeBack"] = new[] { new Line("Suit yourself. The offer keeps. Come back any time.") },
        ["Thanks"] = new[] { new Line("Looks good on it. Try not to roll it in anything.") },
        ["Owned"] = new[] { new Line("That {starterSpecies} is already dressed for it. Off you go.") },
        ["TryLater"] = new[] { new Line("Hm. The racks hiccupped. Try me again in a bit.") },
        ["BackFromShop"] = new[] { new Line("Back already. Let's have another look.") },
        ["ShopClosed"] = new[] { new Line("Shop's not open right now. Come find me later.") },
        ["NoStarter"] = new[] { new Line("Get yourself a partner first. Toby's got a few.") },
    };

    [MenuItem("Tools/Chainbound/Narrative/Author Rog RAM Onboarding")]
    public static void ApplyFromMenu() => Debug.Log("[RogRamOnboardingAuthoring] " + Apply());

    /// <summary>Dialogue, conditions, steps, sequences, profile and prefabs. Never touches a scene or another sequence.</summary>
    public static string Apply()
    {
        foreach (string folder in new[] { ContentFolder, TutorialStepsFolder, OfferStepsFolder, ConditionsFolder, "Assets/Prefabs/World/NPC" })
            EnsureFolder(folder);

        var log = new List<string>();
        var chatter = AssetDatabase.LoadAssetAtPath<SoundEventSO>(ChatterPath);
        var dialogues = new Dictionary<string, DialogueSequenceSO>();
        foreach (KeyValuePair<string, Line[]> entry in Dialogue)
        {
            DialogueSequenceSO dialogue = EnsureAsset<DialogueSequenceSO>($"{ContentFolder}/Dial_Rog_{entry.Key}.asset", out bool created);
            if (created || dialogue.LineCount == 0)
            {
                AuthorDialogue(dialogue, chatter, entry.Value);
                log.Add("dialogue " + entry.Key);
            }

            dialogues[entry.Key] = dialogue;
        }

        var shot = AssetDatabase.LoadAssetAtPath<ScriptableObject>(SpeakerShotPath);
        if (shot == null)
        {
            log.Add("missing " + SpeakerShotPath + ": Rog's lines keep the follow camera");
        }
        else
        {
            int framed = 0;
            foreach (KeyValuePair<string, DialogueSequenceSO> entry in dialogues)
                if (!MenuOnlyDialogue.Contains(entry.Key))
                    framed += FrameSpeaker(entry.Value, shot);
            if (framed > 0) log.Add("speaker camera on " + framed + " of Rog's lines");
        }

        var catalog = AssetDatabase.LoadAssetAtPath<OfferCatalogSO>(OfferCatalogPath);
        if (catalog == null)
            return "missing " + OfferCatalogPath + " (author the offer catalog first)";

        SequenceAsset tutorial = EnsureAsset<SequenceAsset>(TutorialSequencePath, out _);
        SequenceAsset offer = EnsureAsset<SequenceAsset>(OfferSequencePath, out _);
        AuthorTutorial(tutorial, dialogues);
        AuthorOffer(offer, dialogues, catalog);
        log.Add("sequences: tutorial " + Steps(tutorial) + " steps, offer " + Steps(offer) + " steps");

        QuestInteractionProfileSO profile = EnsureAsset<QuestInteractionProfileSO>(ProfilePath, out bool profileCreated);
        if (profileCreated)
        {
            AuthorProfile(profile, dialogues["ComeBack"]);
            log.Add("interaction profile");
        }

        log.Add(AuthorRogPrefab(profile, offer));
        log.Add(AuthorLabSet());
        // Only what this tool wrote: a project-wide SaveAssets would also write unrelated dirty assets.
        foreach (UnityEngine.Object asset in Touched)
            if (asset != null) AssetDatabase.SaveAssetIfDirty(asset);
        Touched.Clear();
        List<string> removed = RemoveStaleSteps();
        if (removed.Count > 0) log.Add("removed " + removed.Count + " unused step assets");
        return string.Join("\n", log);
    }

    // ----------------------------------------------------------------------------------------------------------------
    private static void AuthorTutorial(SequenceAsset sequence, Dictionary<string, DialogueSequenceSO> d)
    {
        string f = TutorialStepsFolder;
        var menuCard = AssetDatabase.LoadAssetAtPath<TutorialReadAlongSnippetSO>(MenuCardPath);
        SequenceCondition tutorialDone = Condition<ConditionWorldFlag>("Cond_TutorialDone", so =>
        {
            so.FindProperty("flagKey").stringValue = TutorialDoneFlag;
            so.FindProperty("expectTrue").boolValue = true;
        });

        // Labels carry a rog_ prefix: the intro inlines these steps, so they share its label space.
        SequenceStep[] steps =
        {
            Lock(f, "01_lock_all", InputLockChannel.All, "Rog RAM tutorial"),
            Npc<Step_NPC_ClaimControl>(f, "02_claim_rog", so => so.FindProperty("reason").stringValue = "Rog RAM tutorial"),
            Npc<Step_NPC_MoveTo>(f, "03_rog_to_intercept", so =>
            {
                so.FindProperty("useWaypointId").boolValue = true;
                so.FindProperty("waypointId").stringValue = InterceptWaypoint;
                so.FindProperty("timeout").floatValue = 8f;
            }),
            Npc<Step_NPC_FaceTarget>(f, "04_rog_faces_player", _ => { }),
            Step<Step_Player_FaceTarget>(f, "05_player_faces_rog", so =>
            {
                so.FindProperty("targetType").enumValueIndex = (int)PlayerFaceTargetType.NpcId;
                so.FindProperty("npcId").stringValue = NpcId;
            }, skipOnFailure: true),
            If(f, "06_if_tutorial_done", tutorialDone, "rog_tutorial_end", ""),
            Say(f, "07_say_intro", d["Intro"]),
            Flag(f, "08_flag_menu", MenuFlag),
            Flag(f, "09_flag_shop_unlocked", ShopUnlockedFlag),
            Step<Step_UnlockInput>(f, "10_unlock", _ => { }),
            // During the intro the menu stays shut until the intro completes; this beat teaches it before that.
            MenuGate(f, "11_allow_menu_during_intro", allow: true, "Rog RAM tutorial"),
            Lock(f, "12_lock_movement", InputLockChannel.Movement, "Rog: open the menu"),
            Step<Step_ShowTutorialReadAlong>(f, "13_card_menu", so => so.FindProperty("snippet").objectReferenceValue = menuCard, skipOnFailure: true),
            Label(f, "14_label_menu_prompt", "rog_menu_prompt"),
            WaitMenu(f, "15_wait_menu_open", Step_WaitForPlayerMenu.Until.Opened, "", 25f, "rog_menu_nudge", ""),
            Jump(f, "16_jump_menu_open", "rog_menu_open"),
            Label(f, "17_label_menu_nudge", "rog_menu_nudge"),
            Say(f, "18_say_menu_nudge", d["MenuNudge"]),
            WaitMenu(f, "19_wait_menu_open_again", Step_WaitForPlayerMenu.Until.Opened, "", 15f, "rog_menu_force", ""),
            Jump(f, "20_jump_menu_open", "rog_menu_open"),
            Label(f, "21_label_menu_force", "rog_menu_force"),
            Step<Step_SetPlayerMenuOpen>(f, "22_open_menu_for_player", so =>
            {
                so.FindProperty("open").boolValue = true;
                so.FindProperty("failedLabel").stringValue = "rog_menu_unavailable";
            }),
            Label(f, "23_label_menu_open", "rog_menu_open"),
            Step<Step_ShowMenuGuide>(f, "24_guide_ram_shop", so =>
            {
                so.FindProperty("show").boolValue = true;
                so.FindProperty("anchorId").stringValue = "hub.ram_shop";
                so.FindProperty("caption").stringValue = "RAM SHOP";
            }, skipOnFailure: true),
            WaitMenu(f, "25_wait_shop", Step_WaitForPlayerMenu.Until.ScreenShown, RamShopScreenId, 30f, "rog_shop_nudge", "rog_menu_closed"),
            Jump(f, "26_jump_shop_open", "rog_shop_open"),
            Label(f, "27_label_shop_nudge", "rog_shop_nudge"),
            Step<Step_OpenRamShop>(f, "28_open_shop_for_player", so =>
            {
                so.FindProperty("speakerName").stringValue = "Rog";
                so.FindProperty("failedLabel").stringValue = "rog_menu_unavailable";
            }),
            Jump(f, "29_jump_shop_open", "rog_shop_open"),
            Label(f, "30_label_menu_closed", "rog_menu_closed"),
            Step<Step_ShowMenuGuide>(f, "31_guide_hide_closed", so => so.FindProperty("show").boolValue = false, skipOnFailure: true),
            Say(f, "32_say_menu_closed", d["MenuClosed"]),
            Jump(f, "33_jump_menu_prompt", "rog_menu_prompt"),
            Label(f, "34_label_shop_open", "rog_shop_open"),
            Step<Step_ShowMenuGuide>(f, "35_guide_hide", so => so.FindProperty("show").boolValue = false, skipOnFailure: true),
            Step<Step_PlayMenuDialogue>(f, "36_menu_say_shop_open", so => so.FindProperty("dialogue").objectReferenceValue = d["ShopOpen"], skipOnFailure: true),
            Step<Step_SetPlayerMenuOpen>(f, "37_close_menu", so => so.FindProperty("open").boolValue = false, skipOnFailure: true),
            Jump(f, "38_jump_tutorial_done", "rog_tutorial_done"),
            Label(f, "39_label_menu_unavailable", "rog_menu_unavailable"),
            Step<Step_ShowMenuGuide>(f, "40_guide_hide_unavailable", so => so.FindProperty("show").boolValue = false, skipOnFailure: true),
            Say(f, "41_say_menu_unavailable", d["MenuUnavailable"]),
            Label(f, "42_label_tutorial_done", "rog_tutorial_done"),
            Flag(f, "43_flag_tutorial_done", TutorialDoneFlag),
            Label(f, "44_label_tutorial_end", "rog_tutorial_end"),
            MenuGate(f, "45_restore_intro_menu_gate", allow: false, ""),
            Step<Step_UnlockInput>(f, "46_unlock", _ => { }),
        };

        WriteSequence(sequence, "rog_ram_tutorial", steps);
    }

    private static void AuthorOffer(SequenceAsset sequence, Dictionary<string, DialogueSequenceSO> d, OfferCatalogSO catalog)
    {
        string f = OfferStepsFolder;
        SequenceCondition owned = Condition<ConditionOffer>("Cond_OfferOwned", so =>
        {
            so.FindProperty("catalog").objectReferenceValue = catalog;
            so.FindProperty("check").enumValueIndex = (int)ConditionOffer.Check.Owned;
        });
        SequenceCondition live = Condition<ConditionOffer>("Cond_OfferLive", so =>
        {
            so.FindProperty("catalog").objectReferenceValue = catalog;
            so.FindProperty("check").enumValueIndex = (int)ConditionOffer.Check.Live;
        });
        SequenceCondition affords = Condition<ConditionRamBalanceAtLeast>("Cond_AffordsOffer", so =>
            so.FindProperty("amountVariable").stringValue = Step_ResolveStarterOffer.OfferPriceVariable);

        // Labels carry a rog_ prefix: the intro inlines these steps, so they share its label space.
        SequenceStep[] steps =
        {
            Lock(f, "01_lock_all", InputLockChannel.All, "Rog variant offer"),
            Npc<Step_NPC_ClaimControl>(f, "02_claim_rog", so => so.FindProperty("reason").stringValue = "Rog variant offer"),
            Npc<Step_NPC_FaceTarget>(f, "03_rog_faces_player", _ => { }),
            Step<Step_Player_FaceTarget>(f, "04_player_faces_rog", so =>
            {
                so.FindProperty("targetType").enumValueIndex = (int)PlayerFaceTargetType.NpcId;
                so.FindProperty("npcId").stringValue = NpcId;
            }, skipOnFailure: true),
            Step<Step_ResolveStarterOffer>(f, "05_resolve_offer", so =>
            {
                so.FindProperty("catalog").objectReferenceValue = catalog;
                so.FindProperty("noOfferLabel").stringValue = "rog_no_starter";
            }),
            Switch(f, "06_switch_flavor", Step_ResolveStarterOffer.SpeciesVariable, "rog_flavor_generic",
                ("validape", "rog_flavor_validape"), ("gilarime", "rog_flavor_gilarime"), ("kitsauto", "rog_flavor_kitsauto")),
            Label(f, "07_label_flavor_validape", "rog_flavor_validape"),
            Say(f, "08_say_flavor_validape", d["Flavor_validape"]),
            Jump(f, "09_jump_offer_start", "rog_offer_start"),
            Label(f, "10_label_flavor_gilarime", "rog_flavor_gilarime"),
            Say(f, "11_say_flavor_gilarime", d["Flavor_gilarime"]),
            Jump(f, "12_jump_offer_start", "rog_offer_start"),
            Label(f, "13_label_flavor_kitsauto", "rog_flavor_kitsauto"),
            Say(f, "14_say_flavor_kitsauto", d["Flavor_kitsauto"]),
            Jump(f, "15_jump_offer_start", "rog_offer_start"),
            Label(f, "16_label_flavor_generic", "rog_flavor_generic"),
            Say(f, "17_say_flavor_generic", d["Flavor_generic"]),
            Label(f, "18_label_offer_start", "rog_offer_start"),
            If(f, "19_if_owned", owned, "rog_owned", ""),
            If(f, "20_if_live", live, "", "rog_not_live"),
            If(f, "21_if_affords", affords, "", "rog_short"),
            Say(f, "22_say_offer_afford", d["OfferAfford"], "offer_choice"),
            Switch(f, "23_switch_afford_choice", "offer_choice", "rog_decline", ("accept", "rog_buy")),
            Label(f, "24_label_short", "rog_short"),
            Say(f, "25_say_offer_short", d["OfferShort"], "offer_choice"),
            Switch(f, "26_switch_short_choice", "offer_choice", "rog_decline", ("buy_ram", "rog_shop")),
            Label(f, "27_label_shop", "rog_shop"),
            Step<Step_UnlockInput>(f, "28_unlock_for_shop", _ => { }),
            // Inlined in the intro, the shop opens before the intro completes.
            MenuGate(f, "29_allow_menu_during_intro", allow: true, "Rog variant offer"),
            Step<Step_OpenRamShop>(f, "30_open_shop", so =>
            {
                so.FindProperty("targetRamVariable").stringValue = Step_ResolveStarterOffer.OfferPriceVariable;
                so.FindProperty("speakerName").stringValue = "Rog";
                so.FindProperty("reasonLine").stringValue = "{starterSpecies} VARIANT  ·  1,000 RAM";
                so.FindProperty("failedLabel").stringValue = "rog_shop_failed";
            }),
            WaitMenu(f, "31_wait_shop_closed", Step_WaitForPlayerMenu.Until.Closed, "", 0f, "", ""),
            MenuGate(f, "32_restore_intro_menu_gate", allow: false, ""),
            Lock(f, "33_lock_after_shop", InputLockChannel.All, "Rog variant offer"),
            Say(f, "34_say_back_from_shop", d["BackFromShop"]),
            Jump(f, "35_jump_offer_start", "rog_offer_start"),
            Label(f, "36_label_buy", "rog_buy"),
            Step<Step_PurchaseOffer>(f, "37_purchase", so => so.FindProperty("catalog").objectReferenceValue = catalog),
            Switch(f, "38_switch_result", Step_PurchaseOffer.ResultVariable, "rog_try_later",
                ("purchased", "rog_thanks"), ("insufficient", "rog_short"), ("unavailable", "rog_not_live")),
            Label(f, "39_label_thanks", "rog_thanks"),
            Say(f, "40_say_thanks", d["Thanks"]),
            Jump(f, "41_jump_end", "rog_offer_end"),
            Label(f, "42_label_owned", "rog_owned"),
            Say(f, "43_say_owned", d["Owned"]),
            Jump(f, "44_jump_end", "rog_offer_end"),
            Label(f, "45_label_not_live", "rog_not_live"),
            Say(f, "46_say_stitching", d["Stitching"]),
            Jump(f, "47_jump_end", "rog_offer_end"),
            Label(f, "48_label_try_later", "rog_try_later"),
            Say(f, "49_say_try_later", d["TryLater"]),
            Jump(f, "50_jump_end", "rog_offer_end"),
            Label(f, "51_label_shop_failed", "rog_shop_failed"),
            Say(f, "52_say_shop_closed", d["ShopClosed"]),
            Jump(f, "53_jump_end", "rog_offer_end"),
            Label(f, "54_label_no_starter", "rog_no_starter"),
            Say(f, "55_say_no_starter", d["NoStarter"]),
            Jump(f, "56_jump_end", "rog_offer_end"),
            Label(f, "57_label_decline", "rog_decline"),
            Say(f, "58_say_come_back", d["ComeBack"]),
            Label(f, "59_label_offer_end", "rog_offer_end"),
            // Also covers a shop that failed to open (rog_shop_failed skips 32).
            MenuGate(f, "60_restore_intro_menu_gate", allow: false, ""),
            Flag(f, "61_flag_offer_seen", OfferSeenFlag),
            Npc<Step_NPC_MoveTo>(f, "62_rog_to_idle", so =>
            {
                so.FindProperty("useWaypointId").boolValue = true;
                so.FindProperty("waypointId").stringValue = IdleWaypoint;
                so.FindProperty("timeout").floatValue = 8f;
                so.FindProperty("fireAndForget").boolValue = true;
            }),
            Npc<Step_NPC_ReleaseControl>(f, "63_release_rog", _ => { }),
            Step<Step_UnlockInput>(f, "64_unlock", _ => { }),
        };

        WriteSequence(sequence, "rog_variant_offer", steps);
    }

    private const string RamShopScreenId = "ram_shop";

    // ----------------------------------------------------------------------------------------------------------------
    private static string AuthorRogPrefab(QuestInteractionProfileSO profile, SequenceAsset offer)
    {
        if (AssetDatabase.LoadAssetAtPath<GameObject>(RogPrefabPath) == null)
        {
            var template = AssetDatabase.LoadAssetAtPath<GameObject>(NpcTemplatePath);
            if (template == null) return "missing " + NpcTemplatePath;
            var instance = (GameObject)PrefabUtility.InstantiatePrefab(template);
            instance.name = "Rog";
            PrefabUtility.SaveAsPrefabAsset(instance, RogPrefabPath);
            UnityEngine.Object.DestroyImmediate(instance);
        }

        GameObject root = PrefabUtility.LoadPrefabContents(RogPrefabPath);
        try
        {
            root.transform.localPosition = Vector3.zero;
            var controller = root.GetComponent<NPCController>();
            var so = new SerializedObject(controller);
            so.FindProperty("npcId").stringValue = NpcId;
            if (so.FindProperty("interactionBehavior").objectReferenceValue == null)
            {
                GameObject source = AssetDatabase.LoadAssetAtPath<GameObject>(InteractionBehaviorSource);
                NPCController sourceController = source != null ? source.GetComponent<NPCController>() : null;
                if (sourceController != null)
                    so.FindProperty("interactionBehavior").objectReferenceValue =
                        new SerializedObject(sourceController).FindProperty("interactionBehavior").objectReferenceValue;
            }

            so.ApplyModifiedPropertiesWithoutUndo();

            // GetComponent hands back the Editor's fake null, so no ?? here.
            var bridge = root.GetComponent<QuestProgressInteractionBridge>();
            if (bridge == null) bridge = root.AddComponent<QuestProgressInteractionBridge>();
            var bridgeSo = new SerializedObject(bridge);
            bridgeSo.FindProperty("defaultProfile").objectReferenceValue = profile;
            bridgeSo.ApplyModifiedPropertiesWithoutUndo();

            var listener = root.GetComponent<SequenceOnTrigger>();
            if (listener == null) listener = root.AddComponent<SequenceOnTrigger>();
            var listenerSo = new SerializedObject(listener);
            listenerSo.FindProperty("triggerId").stringValue = OfferTriggerId;
            listenerSo.FindProperty("sequence").objectReferenceValue = offer;
            listenerSo.FindProperty("trackId").stringValue = "rog_variant_offer";
            listenerSo.FindProperty("trackType").enumValueIndex = (int)SequenceTrackType.NPC;
            listenerSo.FindProperty("contextMode").enumValueIndex = (int)TrackContextMode.Child;
            listenerSo.FindProperty("cancelPolicy").enumValueIndex = (int)TrackCancelPolicy.ManualOnly;
            listenerSo.ApplyModifiedPropertiesWithoutUndo();
            PrefabUtility.SaveAsPrefabAsset(root, RogPrefabPath);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }

        return "Rog prefab (variant of NPC.prefab, npcId rog, offer on interaction)";
    }

    private static string AuthorLabSet()
    {
        bool created = AssetDatabase.LoadAssetAtPath<GameObject>(LabSetPath) == null;
        GameObject root = created ? new GameObject("RogLabSet") : PrefabUtility.LoadPrefabContents(LabSetPath);
        try
        {
            if (root.transform.Find("Rog") == null)
            {
                var rog = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(RogPrefabPath), root.transform);
                rog.name = "Rog";
                rog.transform.localPosition = IdlePosition;
                rog.transform.localRotation = Quaternion.identity;
            }

            if (root.transform.Find("Trigger_RogRacks") == null)
            {
                var trigger = new GameObject("Trigger_RogRacks", typeof(BoxCollider));
                trigger.transform.SetParent(root.transform, false);
                trigger.transform.localPosition = TriggerCenter;
                var box = trigger.GetComponent<BoxCollider>();
                box.isTrigger = true;
                box.size = TriggerSize;
                var sequenceTrigger = trigger.AddComponent<SequenceTrigger>();
                var so = new SerializedObject(sequenceTrigger);
                so.FindProperty("triggerId").stringValue = RackTriggerId;
                so.FindProperty("fireOnce").boolValue = true;
                so.FindProperty("startArmed").boolValue = false;
                so.ApplyModifiedPropertiesWithoutUndo();
            }

            if (root.transform.Find(RackSpawnId) == null)
            {
                var spawn = new GameObject(RackSpawnId);
                spawn.transform.SetParent(root.transform, false);
                spawn.transform.localPosition = SpawnPosition;
                var point = spawn.AddComponent<SpawnPoint>();
                var so = new SerializedObject(point);
                so.FindProperty("spawnId").stringValue = RackSpawnId;
                so.FindProperty("spawnRotationY").floatValue = 180f;
                so.FindProperty("facingDirection").enumValueIndex = (int)SpawnPoint.SpawnFacingDirection.Down;
                so.ApplyModifiedPropertiesWithoutUndo();
            }

            foreach ((string id, Vector3 position) in new[] { (InterceptWaypoint, InterceptPosition), (IdleWaypoint, IdlePosition) })
            {
                if (root.transform.Find("Waypoint_" + id) != null) continue;
                var marker = new GameObject("Waypoint_" + id);
                marker.transform.SetParent(root.transform, false);
                marker.transform.localPosition = position;
                var waypoint = marker.AddComponent<NPCWaypointMarker>();
                var so = new SerializedObject(waypoint);
                so.FindProperty("waypointId").stringValue = id;
                so.ApplyModifiedPropertiesWithoutUndo();
            }

            PrefabUtility.SaveAsPrefabAsset(root, LabSetPath);
        }
        finally
        {
            if (created) UnityEngine.Object.DestroyImmediate(root);
            else PrefabUtility.UnloadPrefabContents(root);
        }

        return "RogLabSet (Rog, Trigger_RogRacks, lab_before_racks, rog_intercept, rog_idle)";
    }

    // ----------------------------------------------------------------------------------------------------------------
    /// <summary>Places one RogLabSet in the open loom_lab scene (the caller saves). Idempotent.</summary>
    public static string PlaceInLab()
    {
        UnityEngine.SceneManagement.Scene scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
        if (scene.name != "loom_lab") return "active scene is " + scene.name + ", not loom_lab";
        if (scene.GetRootGameObjects().Any(go => go.name == "RogLabSet")) return "RogLabSet already in loom_lab";
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(LabSetPath);
        if (prefab == null) return "missing " + LabSetPath;
        var set = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
        set.transform.position = Vector3.zero;
        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
        return "placed RogLabSet in loom_lab (unsaved)";
    }

    /// <summary>
    /// The intro's starter checkpoint resumes on Toby's side of the racks, and after Toby's dispatch the intro waits at
    /// the rack gap for Rog's beat: its own checkpoint, the trigger, then Rog's tutorial and offer steps inline. Run
    /// after Apply, which writes those steps. Idempotent; re-running after Apply refreshes the inlined beat.
    /// </summary>
    public static string EditIntro()
    {
        var sequence = AssetDatabase.LoadAssetAtPath<SequenceAsset>(IntroSequencePath);
        if (sequence == null) return "missing " + IntroSequencePath;
        var so = new SerializedObject(sequence);
        SerializedProperty steps = so.FindProperty("steps");
        var log = new List<string>();

        int starterCheckpoint = IndexOf(steps, "intro_checkpoint_after_choose_starter");
        if (starterCheckpoint < 0) return "no intro_checkpoint_after_choose_starter step";
        var checkpoint = new SerializedObject(steps.GetArrayElementAtIndex(starterCheckpoint).objectReferenceValue);
        if (checkpoint.FindProperty("resumeSpawnId").stringValue != RackSpawnId)
        {
            checkpoint.FindProperty("resumeSpawnId").stringValue = RackSpawnId;
            checkpoint.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(checkpoint.targetObject);
            log.Add("starter checkpoint resumes at " + RackSpawnId);
        }

        var tutorial = AssetDatabase.LoadAssetAtPath<SequenceAsset>(TutorialSequencePath);
        var offer = AssetDatabase.LoadAssetAtPath<SequenceAsset>(OfferSequencePath);
        if (tutorial == null || offer == null) return "author Rog's sequences first (Apply)";

        if (IndexOf(steps, "intro_rog_rack_gate_checkpoint") < 0)
        {
            int dispatch = IndexOf(steps, "intro_setquestobjective_dispatch_reynard");
            if (dispatch < 0) return "no intro_setquestobjective_dispatch_reynard step";

            string f = IntroStepsFolder;
            SequenceStep[] gate =
            {
                Step<Step_SetCheckpoint>(f, "intro_rog_rack_gate_checkpoint", s =>
                {
                    s.FindProperty("checkpointId").stringValue = "intro_rog_rack_gate";
                    s.FindProperty("checkpointLabel").stringValue = RackGateLabel;
                    s.FindProperty("saveToState").boolValue = true;
                    s.FindProperty("resumeSceneId").stringValue = "loom_lab";
                    s.FindProperty("resumeSpawnId").stringValue = RackSpawnId;
                }),
                Label(f, "intro_rog_rack_gate_label", RackGateLabel),
                Step<Step_WaitForTrigger>(f, "intro_rog_wait_racks", s =>
                {
                    s.FindProperty("triggerId").stringValue = RackTriggerId;
                    s.FindProperty("armTrigger").boolValue = true;
                }),
            };

            for (int i = 0; i < gate.Length; i++)
            {
                steps.InsertArrayElementAtIndex(dispatch + 1 + i);
                steps.GetArrayElementAtIndex(dispatch + 1 + i).objectReferenceValue = gate[i];
            }

            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(sequence);
            log.Add("rack gate after Toby's dispatch (" + gate.Length + " steps at " + (dispatch + 1) + ")");
        }

        // Rog's beat runs inline, right after the rack trigger: his tutorial's steps, then his offer's (the same step
        // assets his own sequences use, so there is one copy to edit). A Step_CallSequence would start his sequence as
        // the main sequence, which ends the intro and saves the called sequence as the intro's progress.
        int wait = IndexOf(steps, "intro_rog_wait_racks");
        if (wait < 0) return "no intro_rog_wait_racks step";
        var current = new List<UnityEngine.Object>();
        for (int i = 0; i < steps.arraySize; i++)
            current.Add(steps.GetArrayElementAtIndex(i).objectReferenceValue);

        // The previous beat: the old call steps, Rog's own steps, or holes his deleted steps left, up to the intro's next step.
        int after = wait + 1;
        while (after < current.Count && IsRogBeatEntry(current[after]))
            after++;

        var beat = new List<UnityEngine.Object>();
        foreach (SequenceAsset part in new[] { tutorial, offer })
            for (int i = 0; i < part.StepCount; i++)
                beat.Add(part.GetStep(i));

        bool same = after - (wait + 1) == beat.Count;
        for (int i = 0; same && i < beat.Count; i++)
            same = current[wait + 1 + i] == beat[i];
        if (!same)
        {
            var rebuilt = current.Take(wait + 1).Concat(beat).Concat(current.Skip(after)).ToList();
            steps.arraySize = rebuilt.Count;
            for (int i = 0; i < rebuilt.Count; i++)
                steps.GetArrayElementAtIndex(i).objectReferenceValue = rebuilt[i];
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(sequence);
            log.Add("Rog's beat inline after the rack trigger (" + beat.Count + " steps, replacing " + (after - wait - 1) + ")");
        }

        AssetDatabase.SaveAssetIfDirty(sequence);
        if (checkpoint.targetObject != null) AssetDatabase.SaveAssetIfDirty(checkpoint.targetObject);
        List<string> removed = RemoveStaleSteps();
        if (removed.Count > 0) log.Add("removed unused steps: " + string.Join(", ", removed));
        return log.Count == 0 ? "intro already edited" : string.Join("\n", log);
    }

    /// <summary>A step slot in the intro that belongs to Rog's beat: one of his steps, a retired call step, or a hole.</summary>
    private static bool IsRogBeatEntry(UnityEngine.Object step)
    {
        if (step == null) return true;
        if (Array.IndexOf(RetiredIntroSteps, step.name) >= 0) return true;
        string path = AssetDatabase.GetAssetPath(step);
        return path.StartsWith(TutorialStepsFolder + "/", StringComparison.Ordinal) ||
               path.StartsWith(OfferStepsFolder + "/", StringComparison.Ordinal);
    }

    /// <summary>Reynard's check-in skips its Menu card once Rog has taught the menu. Idempotent.</summary>
    public static string EditReynard()
    {
        var sequence = AssetDatabase.LoadAssetAtPath<SequenceAsset>(ReynardSequencePath);
        if (sequence == null) return "missing " + ReynardSequencePath;
        var so = new SerializedObject(sequence);
        SerializedProperty steps = so.FindProperty("steps");
        if (IndexOf(steps, "coffee_checkin_if_menu_taught") >= 0) return "Reynard already edited";
        int card = IndexOf(steps, "coffee_checkin_menu_tutorial");
        if (card < 0) return "no coffee_checkin_menu_tutorial step";

        string folder = System.IO.Path.GetDirectoryName(AssetDatabase.GetAssetPath(steps.GetArrayElementAtIndex(card).objectReferenceValue)).Replace('\\', '/');
        SequenceCondition taught = Condition<ConditionWorldFlag>("Cond_TutorialDone", s =>
        {
            s.FindProperty("flagKey").stringValue = TutorialDoneFlag;
            s.FindProperty("expectTrue").boolValue = true;
        });
        SequenceStep skip = If(folder, "coffee_checkin_if_menu_taught", taught, "coffee_checkin_end", "");
        steps.InsertArrayElementAtIndex(card);
        steps.GetArrayElementAtIndex(card).objectReferenceValue = skip;
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(sequence);
        AssetDatabase.SaveAssetIfDirty(sequence);
        return "Reynard skips the Menu card once rog_ram_tutorial_done is set";
    }

    // ----------------------------------------------------------------------------------------------------------------
    private static void AuthorProfile(QuestInteractionProfileSO profile, DialogueSequenceSO fallback)
    {
        var so = new SerializedObject(profile);
        so.FindProperty("questDefinition").objectReferenceValue = null;
        so.FindProperty("questId").stringValue = "ambient_npc_rog";
        so.FindProperty("inactiveDialogue").objectReferenceValue = fallback;
        so.FindProperty("inactiveTriggerId").stringValue = OfferTriggerId;
        so.FindProperty("activeFallbackDialogue").objectReferenceValue = fallback;
        so.FindProperty("activeFallbackTriggerId").stringValue = OfferTriggerId;
        so.FindProperty("activateQuestOnInactiveInteract").boolValue = false;
        so.FindProperty("completeObjectiveOnActivate").stringValue = "";
        so.FindProperty("designerNotes").stringValue =
            "Talking to Rog always runs rog_variant_offer_sequence: owned -> small talk, unreleased -> tailor still stitching, else the offer.";
        SerializedProperty rules = so.FindProperty("rules");
        rules.arraySize = 1;
        SerializedProperty rule = rules.GetArrayElementAtIndex(0);
        rule.FindPropertyRelative("label").stringValue = "always offer";
        rule.FindPropertyRelative("lifecycleScope").enumValueIndex = (int)QuestInteractionRuleLifecycleScope.UseLifecycleMask;
        rule.FindPropertyRelative("lifecycleMask").intValue = (int)NarrativeQuestLifecycleMask.Unknown;
        rule.FindPropertyRelative("objectiveId").stringValue = "";
        rule.FindPropertyRelative("objectiveComparison").enumValueIndex = (int)QuestInteractionObjectiveComparison.None;
        rule.FindPropertyRelative("dialogue").objectReferenceValue = null;
        rule.FindPropertyRelative("useDialogueCamera").boolValue = false;
        rule.FindPropertyRelative("triggerId").stringValue = OfferTriggerId;
        foreach (string array in new[] { "sequenceProgressPredicates", "resolutionPredicates", "flagPredicates", "counterPredicates", "worldFlagPredicates", "bagItemPredicates" })
        {
            SerializedProperty property = rule.FindPropertyRelative(array);
            if (property != null && property.isArray) property.arraySize = 0;
        }

        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(profile);
    }

    /// <summary>
    /// Points each line's camera at the dialogue's speaker (Rog) with the intro's default dialogue shot, like Toby's
    /// lines. Only lines with no camera yet, so a hand-authored shot survives. Returns how many lines it framed.
    /// </summary>
    private static int FrameSpeaker(DialogueSequenceSO dialogue, UnityEngine.Object shot)
    {
        var so = new SerializedObject(dialogue);
        SerializedProperty lines = so.FindProperty("lines");
        int framed = 0;
        for (int i = 0; i < lines.arraySize; i++)
        {
            SerializedProperty camera = lines.GetArrayElementAtIndex(i).FindPropertyRelative("camera");
            if (camera == null) continue;
            SerializedProperty preset = camera.FindPropertyRelative("shotPreset");
            SerializedProperty source = camera.FindPropertyRelative("targetSource");
            if (preset.objectReferenceValue != null || source.enumValueIndex != (int)DialogueCameraTargetSource.None) continue;
            preset.objectReferenceValue = shot;
            source.enumValueIndex = (int)DialogueCameraTargetSource.SequenceSpeaker;
            framed++;
        }

        if (framed > 0)
        {
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(dialogue);
        }

        return framed;
    }

    /// <summary>
    /// Deletes step assets in Rog's step folders, and the intro's retired call steps, that no sequence uses any more
    /// (renumbered or removed steps). A step the tutorial, the offer or the intro still references is kept.
    /// </summary>
    private static List<string> RemoveStaleSteps()
    {
        var used = new HashSet<UnityEngine.Object>();
        foreach (string path in new[] { TutorialSequencePath, OfferSequencePath, IntroSequencePath })
        {
            var sequence = AssetDatabase.LoadAssetAtPath<SequenceAsset>(path);
            if (sequence == null) continue;
            for (int i = 0; i < sequence.StepCount; i++)
            {
                SequenceStep step = sequence.GetStep(i);
                if (step != null) used.Add(step);
            }
        }

        var candidates = new List<string>();
        foreach (string folder in new[] { TutorialStepsFolder, OfferStepsFolder })
        {
            if (!AssetDatabase.IsValidFolder(folder)) continue;
            candidates.AddRange(AssetDatabase.FindAssets("", new[] { folder })
                .Select(AssetDatabase.GUIDToAssetPath)
                .Where(path => path.EndsWith(".asset", StringComparison.OrdinalIgnoreCase)));
        }

        foreach (string retired in RetiredIntroSteps)
            candidates.Add($"{IntroStepsFolder}/{retired}.asset");

        var removed = new List<string>();
        foreach (string path in candidates.Distinct())
        {
            var step = AssetDatabase.LoadAssetAtPath<SequenceStep>(path);
            if (step == null || used.Contains(step)) continue;
            if (AssetDatabase.DeleteAsset(path)) removed.Add(System.IO.Path.GetFileNameWithoutExtension(path));
        }

        return removed;
    }

    private static void AuthorDialogue(DialogueSequenceSO dialogue, SoundEventSO chatter, Line[] lines)
    {
        var so = new SerializedObject(dialogue);
        so.FindProperty("speakerNpcId").stringValue = NpcId;
        so.FindProperty("playerFacingPolicy").enumValueIndex = (int)DialoguePlayerFacingPolicy.FaceSpeakerOnStart;
        SerializedProperty list = so.FindProperty("lines");
        list.arraySize = lines.Length;
        for (int i = 0; i < lines.Length; i++)
        {
            SerializedProperty line = list.GetArrayElementAtIndex(i);
            line.FindPropertyRelative("speakerName").stringValue = "Rog";
            line.FindPropertyRelative("text").stringValue = lines[i].Text;
            line.FindPropertyRelative("typeSpeed").floatValue = 48f;
            line.FindPropertyRelative("soundEvent").objectReferenceValue = chatter;
            line.FindPropertyRelative("portraitSprite").objectReferenceValue = null;
            line.FindPropertyRelative("portraitTint").colorValue = Color.white;
            SerializedProperty choices = line.FindPropertyRelative("choices");
            choices.arraySize = lines[i].Choices != null ? lines[i].Choices.Length : 0;
            for (int c = 0; c < choices.arraySize; c++)
            {
                SerializedProperty choice = choices.GetArrayElementAtIndex(c);
                choice.FindPropertyRelative("label").stringValue = lines[i].Choices[c].label;
                choice.FindPropertyRelative("value").stringValue = lines[i].Choices[c].value;
                choice.FindPropertyRelative("endDialogue").boolValue = true;
            }
        }

        so.FindProperty("autoAdvance").boolValue = false;
        so.FindProperty("allowSkip").boolValue = true;
        so.FindProperty("skipToEndOfLine").boolValue = true;
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(dialogue);
    }

    // ----------------------------------------------------------------------------------------------------------------
    /// <summary>A world line from Rog; the speaker camera frames him (each line's camera targets the sequence speaker).</summary>
    private static SequenceStep Say(string folder, string name, DialogueSequenceSO dialogue, string choiceVariable = "") =>
        Step<Step_PlayDialogue>(folder, name, so =>
        {
            so.FindProperty("dialogueSequence").objectReferenceValue = dialogue;
            so.FindProperty("lockInputDuringDialogue").boolValue = true;
            so.FindProperty("choiceVariableKey").stringValue = choiceVariable ?? "";
            so.FindProperty("useSpeakerCameraBridge").boolValue = true;
            so.FindProperty("persistSpeakerCameraAfterDialogue").boolValue = false;
        }, skipOnFailure: string.IsNullOrEmpty(choiceVariable));

    /// <summary>
    /// Lifts the intro's menu gate for this beat (allow) or restores it (Release of the same token key; a no-op when
    /// nothing was lifted). After the intro the gate is open anyway, so both are harmless there.
    /// </summary>
    private static SequenceStep MenuGate(string folder, string name, bool allow, string reason) =>
        Step<Step_SetGameplayMenuAvailability>(folder, name, so =>
        {
            so.FindProperty("action").enumValueIndex = (int)(allow
                ? Step_SetGameplayMenuAvailability.AvailabilityAction.AllowDuringIntro
                : Step_SetGameplayMenuAvailability.AvailabilityAction.Release);
            so.FindProperty("tokenKey").stringValue = MenuTokenKey;
            so.FindProperty("reason").stringValue = reason ?? "";
            so.FindProperty("requireMatchingToken").boolValue = false;
        }, skipOnFailure: true);

    private static SequenceStep Lock(string folder, string name, InputLockChannel channel, string reason) =>
        Step<Step_LockInput>(folder, name, so =>
        {
            so.FindProperty("channel").enumValueIndex = (int)channel;
            so.FindProperty("reason").stringValue = reason;
        }, skipOnFailure: true);

    private static SequenceStep Flag(string folder, string name, string key) =>
        Step<Step_SetProfileWorldFlag>(folder, name, so =>
        {
            so.FindProperty("flagKey").stringValue = key;
            so.FindProperty("flagValue").boolValue = true;
        }, skipOnFailure: true);

    private static SequenceStep Label(string folder, string name, string label) =>
        Step<Step_Label>(folder, name, so => so.FindProperty("labelName").stringValue = label);

    private static SequenceStep Jump(string folder, string name, string label) =>
        Step<Step_JumpToLabel>(folder, name, so => so.FindProperty("targetLabel").stringValue = label);

    private static SequenceStep If(string folder, string name, SequenceCondition condition, string trueLabel, string falseLabel) =>
        Step<Step_If>(folder, name, so =>
        {
            so.FindProperty("condition").objectReferenceValue = condition;
            so.FindProperty("trueLabel").stringValue = trueLabel;
            so.FindProperty("falseLabel").stringValue = falseLabel;
        });

    private static SequenceStep WaitMenu(string folder, string name, Step_WaitForPlayerMenu.Until until, string screenId, float timeout, string timeoutLabel, string closedLabel) =>
        Step<Step_WaitForPlayerMenu>(folder, name, so =>
        {
            so.FindProperty("until").enumValueIndex = (int)until;
            so.FindProperty("screenId").stringValue = screenId;
            so.FindProperty("timeoutSeconds").floatValue = timeout;
            so.FindProperty("timeoutLabel").stringValue = timeoutLabel;
            so.FindProperty("closedLabel").stringValue = closedLabel;
        });

    private static SequenceStep Switch(string folder, string name, string variable, string defaultLabel, params (string value, string label)[] cases) =>
        Step<Step_Switch>(folder, name, so =>
        {
            so.FindProperty("variableKey").stringValue = variable;
            so.FindProperty("defaultLabel").stringValue = defaultLabel;
            SerializedProperty list = so.FindProperty("cases");
            list.arraySize = cases.Length;
            for (int i = 0; i < cases.Length; i++)
            {
                SerializedProperty entry = list.GetArrayElementAtIndex(i);
                SetFirstString(entry, new[] { "value", "caseValue", "matchValue" }, cases[i].value);
                SetFirstString(entry, new[] { "label", "targetLabel", "jumpLabel" }, cases[i].label);
            }
        });

    private static T Npc<T>(string folder, string name, Action<SerializedObject> configure) where T : SequenceStep =>
        Step<T>(folder, name, so =>
        {
            so.FindProperty("npcId").stringValue = NpcId;
            configure?.Invoke(so);
        }, skipOnFailure: true);

    private static T Step<T>(string folder, string name, Action<SerializedObject> configure, bool skipOnFailure = false) where T : SequenceStep
    {
        T step = EnsureAsset<T>($"{folder}/{name}.asset", out _);
        var so = new SerializedObject(step);
        so.FindProperty("stepName").stringValue = name;
        if (skipOnFailure)
            so.FindProperty("failurePolicy").enumValueIndex = (int)StepFailurePolicy.SkipAndContinue;
        configure?.Invoke(so);
        so.ApplyModifiedPropertiesWithoutUndo();
        _ = step.StepGuid;
        EditorUtility.SetDirty(step);
        return step;
    }

    private static T Condition<T>(string name, Action<SerializedObject> configure) where T : SequenceCondition
    {
        T condition = EnsureAsset<T>($"{ConditionsFolder}/{name}.asset", out _);
        var so = new SerializedObject(condition);
        configure?.Invoke(so);
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(condition);
        return condition;
    }

    private static void WriteSequence(SequenceAsset sequence, string sequenceId, SequenceStep[] steps)
    {
        var so = new SerializedObject(sequence);
        so.FindProperty("sequenceId").stringValue = sequenceId;
        so.FindProperty("startCheckpointId").stringValue = "";
        so.FindProperty("safeResumeLabel").stringValue = "";
        so.FindProperty("contentVersion").intValue = 1;
        so.FindProperty("autoStartWhenNoSequenceRunning").boolValue = false;
        SerializedProperty list = so.FindProperty("steps");
        list.arraySize = steps.Length;
        for (int i = 0; i < steps.Length; i++)
            list.GetArrayElementAtIndex(i).objectReferenceValue = steps[i];
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(sequence);
    }

    private static void SetFirstString(SerializedProperty parent, string[] names, string value)
    {
        foreach (string name in names)
        {
            SerializedProperty property = parent.FindPropertyRelative(name);
            if (property != null && property.propertyType == SerializedPropertyType.String)
            {
                property.stringValue = value;
                return;
            }
        }

        throw new InvalidOperationException("Step_Switch case has none of: " + string.Join(", ", names));
    }

    private static int IndexOf(SerializedProperty steps, string stepAssetName)
    {
        for (int i = 0; i < steps.arraySize; i++)
        {
            UnityEngine.Object step = steps.GetArrayElementAtIndex(i).objectReferenceValue;
            if (step != null && step.name == stepAssetName) return i;
        }

        return -1;
    }

    private static int Steps(SequenceAsset sequence) => new SerializedObject(sequence).FindProperty("steps").arraySize;

    private static readonly HashSet<UnityEngine.Object> Touched = new HashSet<UnityEngine.Object>();

    private static T EnsureAsset<T>(string path, out bool created) where T : ScriptableObject
    {
        T asset = AssetDatabase.LoadAssetAtPath<T>(path);
        created = asset == null;
        if (asset == null)
        {
            asset = ScriptableObject.CreateInstance<T>();
            AssetDatabase.CreateAsset(asset, path);
        }

        Touched.Add(asset);
        return asset;
    }

    private static void EnsureFolder(string path)
    {
        string normalized = path.Replace('\\', '/').TrimEnd('/');
        if (AssetDatabase.IsValidFolder(normalized))
            return;

        int slash = normalized.LastIndexOf('/');
        string parent = normalized.Substring(0, slash);
        EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, normalized.Substring(slash + 1));
    }
}
#endif
