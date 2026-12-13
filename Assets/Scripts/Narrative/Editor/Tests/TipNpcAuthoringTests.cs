#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.AI;

[TestFixture]
public sealed class TipNpcAuthoringTests
{
    private const string PrefabRoot = "Assets/Prefabs/NPC/";
    private const string AssetRoot = "Assets/Scripts/NPC/Interaction/Ambient/";
    private const string LoomvilleScene = "Assets/Scenes/Loomville.unity";
    private const string Link1Scene = "Assets/Scenes/Link1.unity";
    private const int NpcLayer = 13;

    private const TimeSegmentMask Night = TimeSegmentMask.Night;
    private const TimeSegmentMask Dawn = TimeSegmentMask.Dawn;
    private const TimeSegmentMask Day = TimeSegmentMask.Day;
    private const TimeSegmentMask Dusk = TimeSegmentMask.Dusk;

    private static readonly TimeSegment[] Segments =
    {
        TimeSegment.Night, TimeSegment.Dawn, TimeSegment.Day, TimeSegment.Dusk
    };

    public sealed class TipNpc
    {
        public string Name, Folder, Id, Speaker, Scene;
        public TimeSegmentMask Present;
        public bool HasSchedule = true;
        public string[] Lines;
        public string Prompt;
        public string[] ChoiceLabels;
        public override string ToString() => Name;
    }

    private static readonly TipNpc[] Npcs =
    {
        new TipNpc
        {
            Name = "Pruitt", Folder = "Pruitt", Id = "npc.loomville.pruitt", Speaker = "Old Man Pruitt", Scene = LoomvilleScene,
            Present = Dawn | Day | Dusk,
            Lines = new[]
            {
                "Tall grass hides wild Chainlings. Short grass hides nothing. I've checked.",
                "I've been leaning on this fence for 40 years. Fence hasn't fallen over once. You're welcome.",
            },
        },
        new TipNpc
        {
            Name = "Dot", Folder = "Dot", Id = "npc.loomville.dot", Speaker = "Dot", Scene = LoomvilleScene,
            Present = Day,
            Lines = new[]
            {
                "Every move costs AP! Big moves cost lots of AP! If you spend it all, you just stand there looking silly!",
                "My Chainling used a 1 AP move when it was almost out. Tiny moves still count!",
            },
        },
        new TipNpc
        {
            Name = "Vessa", Folder = "Vessa", Id = "npc.loomville.vessa", Speaker = "Clerk Vessa", Scene = LoomvilleScene,
            Present = Day,
            Prompt = "RAM. You want it, everyone wants it. What do you need?",
            ChoiceLabels = new[] { "Earn", "Lose", "Spend", "Bye" },
            Lines = new[]
            {
                "Win battles. Tougher fights pay better. There's a daily limit, though. The Network frowns on overachievers.",
                "Lose a fight in the wild and it'll cost you. Running away is free. Cowardice is very affordable these days.",
                "Stamping moves, the Candy Machine, upgrades. It all goes somewhere. Usually somewhere else.",
                "Most people say that. Then they come back.",
            },
        },
        new TipNpc
        {
            Name = "Gus", Folder = "Gus", Id = "npc.loomville.gus", Speaker = "Gus", Scene = LoomvilleScene,
            Present = TimeSegmentMask.All,
            Lines = new[]
            {
                "Types matter, kid. Bring the right type and the fight feels shorter. Bring the wrong one and it feels like a tax audit.",
                "I once won a battle using only Gas moves. Nobody wanted to stand near me afterward.",
                "Can't sleep. Every time I close my eyes I see a type chart.",
            },
        },
        new TipNpc
        {
            Name = "Thistlewick", Folder = "Thistlewick", Id = "npc.loomville.thistlewick", Speaker = "Mayor Thistlewick", Scene = LoomvilleScene,
            Present = Day | Dusk,
            Lines = new[]
            {
                "Welcome to Loomville! Population: a respectable number!",
                "Link1 is just north of here. Don't go into the grass without a Chainling. The insurance paperwork is horrendous.",
            },
        },
        new TipNpc
        {
            Name = "Scrounge", Folder = "Scrounge", Id = "npc.loomville.scrounge", Speaker = "Scrounge", Scene = LoomvilleScene,
            Present = TimeSegmentMask.All,
            Lines = new[]
            {
                "Folks leave stuff lying around. Crates, old backpacks, the works. Grab it once, though. It's gone after that. Trust me, I checked twice.",
            },
        },
        new TipNpc
        {
            Name = "Amberly", Folder = "Amberly", Id = "npc.loomville.amberly", Speaker = "Sister Amberly", Scene = LoomvilleScene,
            Present = TimeSegmentMask.All,
            Lines = new[]
            {
                "Lose everything out there and you'll wake up at the last sanctuary you passed. Walk by them often. Waking up somewhere new is less charming than it sounds.",
            },
        },
        new TipNpc
        {
            Name = "Pip", Folder = "Pip", Id = "npc.link1.pip", Speaker = "Pip", Scene = Link1Scene,
            Present = Dawn | Day,
            Lines = new[]
            {
                "Wild Chainlings jump out of the tall grass! I counted three jumps. Then I stopped counting and ran.",
                "If a battle's going badly, you can run! Mom says it's 'strategic retreating.'",
            },
        },
        new TipNpc
        {
            Name = "Nell", Folder = "Nell", Id = "npc.link1.nell", Speaker = "Nell", Scene = Link1Scene,
            Present = TimeSegmentMask.All,
            Lines = new[]
            {
                "Some Chainlings can put up walls and barriers. Hits land softer. It's like hiding behind a rock, but smarter.",
                "Don't laugh. This rock has never lost a battle.",
            },
        },
        new TipNpc
        {
            Name = "Mott", Folder = "Mott", Id = "npc.link1.mott", Speaker = "Mott", Scene = Link1Scene,
            Present = Dawn | Day,
            Prompt = "Ah, a fresh face! Want to know about catching Chainlings?",
            ChoiceLabels = new[] { "How", "Tips", "Rare", "Bye" },
            Lines = new[]
            {
                "Throw a Signal Orb, then hold it steady while it fights back. Keep it locked until the meter fills. Don't blink.",
                "A healthy Chainling squirms like a cat at bath time. Wear it down first. Not too far down, though.",
                "Rare and mutated ones thrash harder. Big prize, bigger tantrum.",
                "Off you go. The clipboard and I will be here, judging.",
            },
        },
        new TipNpc
        {
            Name = "Hattie", Folder = "Hattie", Id = "npc.link1.hattie", Speaker = "Hattie", Scene = Link1Scene,
            Present = Dawn | Dusk,
            Lines = new[]
            {
                "Some Chainlings drain your AP. You think you've got a turn planned, then poof, you're broke.",
                "Keep a cheap move in your loadout. Something that costs next to nothing. You'll thank me when you're running on fumes.",
            },
        },
        new TipNpc
        {
            Name = "Wren", Folder = "Wren", Id = "npc.link1.wren", Speaker = "Wren", Scene = Link1Scene,
            Present = Day,
            Lines = new[]
            {
                "Faster Chainlings usually act first! Unless someone uses a priority move. Then they go first! It's very unfair! I love it!",
                "I've been running around this tree since breakfast. I am the fastest person on this tree.",
            },
        },
        new TipNpc
        {
            Name = "Singe", Folder = "Singe", Id = "npc.link1.singe", Speaker = "Singe", Scene = Link1Scene,
            Present = Day | Dusk,
            Lines = new[]
            {
                "Got Kindled once. Burned me at the end of the turn, then fizzled out. Like most of my relationships.",
                "If your Chainling goes Offline, smack it. A hit wakes it right up. Works on my brother too.",
                "Rekt is the worst. Sometimes you just... don't get to act. I call that Tuesday.",
            },
        },
        new TipNpc
        {
            Name = "Fern", Folder = "Fern", Id = "npc.link1.fern", Speaker = "Fern", Scene = Link1Scene,
            Present = Day, HasSchedule = false,
            Lines = new[]
            {
                "A Chainling at full health fights the Orb like it owes it money. Rough it up first. Politely.",
            },
        },
        new TipNpc
        {
            Name = "Gravekeepers_Cousin", Folder = "GravekeepersCousin", Id = "npc.link1.gravekeepers_cousin",
            Speaker = "The Gravekeeper's Cousin", Scene = Link1Scene,
            Present = Night,
            Lines = new[]
            {
                "Oh, don't mind me. Just digging. For the future.",
                "Losing a battle won't send you here. Don't worry. Probably. I'm just being prepared.",
                "If you ever see a Chainling with 0 AP still causing trouble, tell me. I'd like to bury that problem early.",
            },
        },
    };

    private static IEnumerable<TipNpc> AllNpcs => Npcs;
    private static IEnumerable<TipNpc> ChoiceNpcs => Npcs.Where(n => n.Prompt != null);
    private static IEnumerable<TipNpc> RotatingNpcs => Npcs.Where(n => n.Prompt == null && n.Lines.Length > 1);
    private static IEnumerable<TipNpc> SingleLineNpcs => Npcs.Where(n => n.Prompt == null && n.Lines.Length == 1);

    private static GameObject LoadPrefab(TipNpc npc)
    {
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabRoot + npc.Name + ".prefab");
        Assert.That(prefab, Is.Not.Null, npc.Name + " prefab");
        return prefab;
    }

    // ------------------------------------------------------------ prefabs

    [TestCaseSource(nameof(AllNpcs))]
    public void Prefab_MatchesNpcStructure(TipNpc npc)
    {
        GameObject prefab = LoadPrefab(npc);
        Assert.That(prefab.tag, Is.EqualTo("NPC"));
        Assert.That(prefab.layer, Is.EqualTo(NpcLayer));
        Assert.That(LayerMask.LayerToName(NpcLayer), Is.EqualTo("NPC"));

        foreach (string childName in new[] { "Visual", "Shadow", "Silhouette" })
        {
            Transform child = prefab.transform.Find(childName);
            Assert.That(child, Is.Not.Null, childName);
            Assert.That(child.gameObject.layer, Is.EqualTo(NpcLayer), childName + " layer");
        }

        Assert.That(prefab.transform.Find("Visual").GetComponent<MeshRendererNPCVisual>(), Is.Not.Null);
        Assert.That(prefab.transform.Find("Shadow").GetComponent<NPCShadowCaster>(), Is.Not.Null);
        Assert.That(prefab.transform.Find("Silhouette").GetComponent<OcclusionSilhouette>(), Is.Not.Null);

        var movement = prefab.GetComponent<NPCMovementAgent>();
        var blackboard = prefab.GetComponent<NPCStateBlackboard>();
        var controller = prefab.GetComponent<NPCController>();
        Assert.That(movement, Is.Not.Null);
        Assert.That(blackboard, Is.Not.Null);
        Assert.That(controller, Is.Not.Null);
        Assert.That(prefab.GetComponent<CapsuleCollider>(), Is.Not.Null);
        Assert.That(prefab.GetComponent<NavMeshAgent>(), Is.Not.Null);
        Assert.That(prefab.GetComponent<NPCMemoryComponent>(), Is.Null, "ambient NPCs carry no memory component");

        Assert.That(controller.NPCId, Is.EqualTo(npc.Id));
        Assert.That(controller.InteractionBehavior, Is.Not.Null);
        var serialized = new SerializedObject(controller);
        Assert.That(serialized.FindProperty("movementAgent").objectReferenceValue, Is.SameAs(movement));
        Assert.That(serialized.FindProperty("blackboard").objectReferenceValue, Is.SameAs(blackboard));
        Assert.That(
            serialized.FindProperty("visual").objectReferenceValue,
            Is.SameAs(prefab.GetComponentInChildren<MeshRendererNPCVisual>(true)));
        Assert.That(controller.RouteSchedule != null, Is.EqualTo(npc.HasSchedule));

        InteractableObject interactable = prefab.GetComponentInChildren<InteractableObject>(true);
        Assert.That(interactable, Is.Not.Null);
        Assert.That(
            new SerializedObject(interactable).FindProperty("onInteracted.m_PersistentCalls.m_Calls").arraySize,
            Is.EqualTo(1));
    }

    [TestCaseSource(nameof(AllNpcs))]
    public void Prefab_NavMeshAgentMatchesBert(TipNpc npc)
    {
        NavMeshAgent bert = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabRoot + "Bert.prefab").GetComponent<NavMeshAgent>();
        NavMeshAgent agent = LoadPrefab(npc).GetComponent<NavMeshAgent>();
        Assert.That(agent.agentTypeID, Is.EqualTo(bert.agentTypeID));
        Assert.That(agent.radius, Is.EqualTo(bert.radius));
        Assert.That(agent.height, Is.EqualTo(bert.height));
        Assert.That(agent.speed, Is.EqualTo(bert.speed));
        Assert.That(agent.obstacleAvoidanceType, Is.EqualTo(bert.obstacleAvoidanceType));
        Assert.That(agent.avoidancePriority, Is.EqualTo(bert.avoidancePriority));
    }

    [Test]
    public void NpcIds_AreUniqueAcrossNpcPrefabs()
    {
        var tipIds = new HashSet<string>(Npcs.Select(n => n.Id));
        Assert.That(tipIds.Count, Is.EqualTo(Npcs.Length));

        var tipPaths = new HashSet<string>(Npcs.Select(n => PrefabRoot + n.Name + ".prefab"));
        foreach (string guid in AssetDatabase.FindAssets("t:Prefab", new[] { "Assets/Prefabs/NPC" }))
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            if (tipPaths.Contains(path))
                continue;

            NPCController other = AssetDatabase.LoadAssetAtPath<GameObject>(path).GetComponent<NPCController>();
            if (other != null)
                Assert.That(tipIds.Contains(other.NPCId), Is.False, path + " reuses " + other.NPCId);
        }
    }

    // ------------------------------------------------------------ sprites

    private const string SpriteRoot = "Assets/Sprites/NPCs/";
    private const int SpriteCanvas = 24;

    // The project palette (Resurrect 64), in the order of the swatch strip.
    private static readonly HashSet<string> Palette = new HashSet<string>((
        "2e222f 3e3546 625565 966c6c ab947a 694f62 7f708a 9babb2 c7dcd0 ffffff " +
        "6e2727 b33831 ea4f36 f57d4a ae2334 e83b3b fb6b1d f79617 f9c22b " +
        "7a3045 9e4539 cd683d e6904e fbb954 " +
        "4c3e24 676633 a2a947 d5e04b fbff86 " +
        "165a4c 239063 1ebc73 91db69 cddf6c " +
        "313638 374e4a 547e64 92a984 b2ba90 " +
        "0b5e65 0b8a8f 0eaf9b 30e1b9 8ff8e2 " +
        "323353 484a77 4d65b4 4d9be6 8fd3ff " +
        "45293f 6b3e75 905ea9 a884f3 eaaded " +
        "753c54 a24b6f cf657f ed8099 " +
        "831c5d c32454 f04f78 f68181 fca790 fdcbb0").Split(' '));

    private static string SpritePath(TipNpc npc, string frame)
    {
        return SpriteRoot + npc.Name + "/" + npc.Name.ToLowerInvariant() + "_" + frame + ".png";
    }

    [TestCaseSource(nameof(AllNpcs))]
    public void Sprites_FillEveryStateAndDirectionOnThePrefab(TipNpc npc)
    {
        var visual = new SerializedObject(LoadPrefab(npc).GetComponentInChildren<MeshRendererNPCVisual>(true));
        foreach (string state in new[] { "idle", "walk" })
        {
            foreach (string direction in new[] { "down", "left", "right", "up" })
            {
                SerializedProperty sprites = visual.FindProperty(state + "Sequences")
                    .FindPropertyRelative(direction)
                    .FindPropertyRelative("sprites");
                Assert.That(sprites.arraySize, Is.EqualTo(4), state + " " + direction);
                for (int frame = 0; frame < 4; frame++)
                {
                    string expected = SpritePath(npc, state + "_" + direction + (frame + 1));
                    Assert.That(
                        AssetDatabase.GetAssetPath(sprites.GetArrayElementAtIndex(frame).objectReferenceValue),
                        Is.EqualTo(expected));
                }
            }
        }

        foreach (string direction in new[] { "Down", "Left", "Right" })
        {
            Assert.That(
                AssetDatabase.GetAssetPath(visual.FindProperty("blink" + direction).objectReferenceValue),
                Is.EqualTo(SpritePath(npc, "blink_" + direction.ToLowerInvariant())));
        }
    }

    [TestCaseSource(nameof(AllNpcs))]
    public void Sprites_ShareOneCanvasAndUseOnlyPaletteColours(TipNpc npc)
    {
        string[] files = Directory.GetFiles(SpriteRoot + npc.Name, "*.png");
        Assert.That(files.Length, Is.EqualTo(35), "16 idle, 16 walk, 3 blink");

        var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        try
        {
            foreach (string file in files)
            {
                Assert.That(texture.LoadImage(File.ReadAllBytes(file)), Is.True, file);
                Assert.That(texture.width, Is.EqualTo(SpriteCanvas), file);
                Assert.That(texture.height, Is.EqualTo(SpriteCanvas), file);

                int opaque = 0;
                foreach (Color32 pixel in texture.GetPixels32())
                {
                    if (pixel.a == 0)
                        continue;

                    opaque++;
                    Assert.That(pixel.a, Is.EqualTo(255), file + " has a semi-transparent pixel");
                    string hex = pixel.r.ToString("x2") + pixel.g.ToString("x2") + pixel.b.ToString("x2");
                    Assert.That(Palette.Contains(hex), Is.True, file + " uses #" + hex);
                }

                Assert.That(opaque, Is.GreaterThan(100), file + " looks empty");
            }
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(texture);
        }
    }

    [TestCaseSource(nameof(AllNpcs))]
    public void Sprites_ImportLikeTheExistingNpcSprites(TipNpc npc)
    {
        var reference = (TextureImporter)AssetImporter.GetAtPath(SpriteRoot + "Crayon_Eater/crayoneater_idle_down1.png");
        foreach (string guid in AssetDatabase.FindAssets("t:Texture2D", new[] { SpriteRoot + npc.Name }))
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            Assert.That(importer.textureType, Is.EqualTo(TextureImporterType.Sprite), path);
            Assert.That(importer.spriteImportMode, Is.EqualTo(reference.spriteImportMode), path);
            Assert.That(importer.filterMode, Is.EqualTo(reference.filterMode), path);
            Assert.That(importer.spritePixelsPerUnit, Is.EqualTo(reference.spritePixelsPerUnit), path);
            Assert.That(importer.textureCompression, Is.EqualTo(reference.textureCompression), path);
            Assert.That(importer.mipmapEnabled, Is.False, path);
        }
    }

    [TestCaseSource(nameof(AllNpcs))]
    public void Dialogue_ShowsTheNpcPortrait(TipNpc npc)
    {
        string portraitPath = SpritePath(npc, "idle_down1");
        string[] guids = AssetDatabase.FindAssets("t:DialogueSequenceSO", new[] { AssetRoot + npc.Folder });
        Assert.That(guids.Length, Is.EqualTo(npc.Lines.Length + (npc.Prompt != null ? 1 : 0)));
        foreach (string guid in guids)
        {
            var dialogue = AssetDatabase.LoadAssetAtPath<DialogueSequenceSO>(AssetDatabase.GUIDToAssetPath(guid));
            Assert.That(AssetDatabase.GetAssetPath(dialogue.GetLine(0).portraitSprite), Is.EqualTo(portraitPath), dialogue.name);
        }
    }

    // ---------------------------------------------------------- schedules

    [TestCaseSource(nameof(AllNpcs))]
    public void Schedule_HasARouteForEachPresentSegment(TipNpc npc)
    {
        NPCRouteScheduleSO schedule = LoadPrefab(npc).GetComponent<NPCController>().RouteSchedule;
        if (!npc.HasSchedule)
        {
            Assert.That(schedule, Is.Null);
            return;
        }

        Assert.That(schedule.name, Is.EqualTo("RouteSchedule_" + npc.Name));
        string scene = File.ReadAllText(npc.Scene);
        foreach (TimeSegment segment in Segments)
        {
            NPCRouteAsset route = schedule.GetRouteForSegment(segment).routeAsset;
            bool present = TimeOfDayPredicateUtility.MatchesSegments(npc.Present, segment);
            Assert.That(route != null, Is.EqualTo(present), segment.ToString());
            if (route == null)
                continue;

            Assert.That(route.NodeCount, Is.GreaterThan(0), segment.ToString());
            foreach (string waypointId in route.GetWaypointIds())
                Assert.That(scene, Does.Contain("waypointId: " + waypointId), waypointId);
        }
    }

    [TestCase("Pruitt", NPCFaceDirectionPreset.WorldEast)]
    [TestCase("Vessa", NPCFaceDirectionPreset.WorldSouth)]
    [TestCase("Gus", NPCFaceDirectionPreset.WorldSouth)]
    [TestCase("Thistlewick", NPCFaceDirectionPreset.WorldSouth)]
    [TestCase("Amberly", NPCFaceDirectionPreset.WorldSouth)]
    [TestCase("Nell", NPCFaceDirectionPreset.WorldSouth)]
    [TestCase("Mott", NPCFaceDirectionPreset.WorldSouth)]
    [TestCase("Hattie", NPCFaceDirectionPreset.WorldEast)]
    [TestCase("Gravekeepers_Cousin", NPCFaceDirectionPreset.WorldEast)]
    public void StandingNpc_TurnsToItsAuthoredFacingOnArrival(string name, NPCFaceDirectionPreset expected)
    {
        TipNpc npc = Npcs.Single(n => n.Name == name);
        NPCRouteScheduleSO schedule = LoadPrefab(npc).GetComponent<NPCController>().RouteSchedule;
        foreach (TimeSegment segment in Segments)
        {
            NPCRouteAsset route = schedule.GetRouteForSegment(segment).routeAsset;
            if (route == null)
                continue;

            // The last node is where the NPC stands; earlier nodes are approach steps.
            RouteNode stand = route.GetNodeByIndex(route.NodeCount - 1);
            Assert.That(stand.faceOnArrival, Is.True, segment.ToString());
            Assert.That(stand.arrivalFacing, Is.EqualTo(expected), segment.ToString());
        }
    }

    [Test]
    public void RouteNode_KeepsWalkDirectionUnlessAskedToFace()
    {
        Assert.That(new RouteNode().faceOnArrival, Is.False);
    }

    [TestCaseSource(nameof(AllNpcs))]
    public void Scene_ContainsThePrefabInstance(TipNpc npc)
    {
        string guid = AssetDatabase.AssetPathToGUID(PrefabRoot + npc.Name + ".prefab");
        Assert.That(File.ReadAllText(npc.Scene), Does.Contain("guid: " + guid));
    }

    // ----------------------------------------------------------- presence

    [TestCaseSource(nameof(AllNpcs))]
    public void Presence_HidesTheNpcOutsideItsSegments(TipNpc npc)
    {
        GameObject instance = UnityEngine.Object.Instantiate(LoadPrefab(npc));
        var time = new FakeTimeOfDay();
        try
        {
            NPCTimeOfDayPresence presence = instance.GetComponent<NPCTimeOfDayPresence>();
            if (npc.Present == TimeSegmentMask.All)
            {
                Assert.That(presence, Is.Null, "always-present NPCs need no gate");
                return;
            }

            Assert.That(presence, Is.Not.Null);
            Assert.That(presence.PresentSegments, Is.EqualTo(npc.Present));

            // Scene load: binding applies the current segment at once.
            foreach (TimeSegment segment in Segments)
            {
                time.CurrentSegment = segment;
                presence.Bind(null);
                presence.Bind(time);
                AssertVisible(instance, TimeOfDayPredicateUtility.MatchesSegments(npc.Present, segment), "load " + segment);
            }

            // Runtime: the gate follows segment changes.
            foreach (TimeSegment segment in Segments.Concat(Segments))
            {
                time.ChangeTo(segment);
                AssertVisible(instance, TimeOfDayPredicateUtility.MatchesSegments(npc.Present, segment), "change " + segment);
            }

            // A hold forces a segment without a segment-changed event; the gate still follows it.
            foreach (TimeSegment segment in Segments)
            {
                time.HoldAt(segment);
                AssertVisible(instance, TimeOfDayPredicateUtility.MatchesSegments(npc.Present, segment), "hold " + segment);
            }
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(instance);
        }
    }

    [Test]
    public void GravekeepersCousin_AppearsOnlyAtNight()
    {
        TipNpc cousin = Npcs.Single(n => n.Name == "Gravekeepers_Cousin");
        NPCTimeOfDayPresence presence = LoadPrefab(cousin).GetComponent<NPCTimeOfDayPresence>();
        Assert.That(presence.IsPresentIn(TimeSegment.Night), Is.True);
        Assert.That(presence.IsPresentIn(TimeSegment.Dawn), Is.False);
        Assert.That(presence.IsPresentIn(TimeSegment.Day), Is.False);
        Assert.That(presence.IsPresentIn(TimeSegment.Dusk), Is.False);
        Assert.That(presence.ExitWaypointId, Is.Empty);
    }

    private static void AssertVisible(GameObject instance, bool expected, string label)
    {
        foreach (string childName in new[] { "Visual", "Shadow", "Silhouette", "Interactable" })
            Assert.That(instance.transform.Find(childName).gameObject.activeSelf, Is.EqualTo(expected), label + " " + childName);
        Assert.That(instance.GetComponent<CapsuleCollider>().enabled, Is.EqualTo(expected), label + " collider");
        Assert.That(instance.activeSelf, Is.True, "the host stays active so the NPC remains registered");
    }

    // ----------------------------------------------------------- rotation

    [Test]
    public void RoundRobin_WrapsAndIsSaved()
    {
        const string key = "TipNpcAuthoringTests_RoundRobin";
        DialogueRoundRobin.Reset(key);
        try
        {
            var picks = new List<int>();
            for (int i = 0; i < 7; i++)
                picks.Add(DialogueRoundRobin.PickNextIndex(3, key));
            Assert.That(picks, Is.EqualTo(new[] { 0, 1, 2, 0, 1, 2, 0 }));
            Assert.That(PlayerPrefs.HasKey(key), Is.True);

            Assert.That(DialogueRoundRobin.PickNextIndex(3, key, index => index != 1), Is.EqualTo(2));
            Assert.That(DialogueRoundRobin.PickNextIndex(3, key, index => false), Is.EqualTo(-1));
            Assert.That(DialogueRoundRobin.PickNextIndex(0, key), Is.EqualTo(-1));
        }
        finally
        {
            DialogueRoundRobin.Reset(key);
        }
    }

    [TestCaseSource(nameof(RotatingNpcs))]
    public void Rotation_PlaysEachLineInOrderThenWraps(TipNpc npc)
    {
        var interaction = LoadPrefab(npc).GetComponent<DialogueRotationInteraction>();
        Assert.That(interaction, Is.Not.Null);
        Assert.That(interaction.Rotation.StorageKey, Is.EqualTo(npc.Id), "progress is stored per NPC");

        DialogueRotationSO rotation = CloneWithTestKey(interaction.Rotation);
        var time = new FakeTimeOfDay { CurrentSegment = TimeSegment.Night };
        try
        {
            // Every authored line is eligible at Night, including Gus's Night-only line.
            var texts = new List<string>();
            for (int i = 0; i < npc.Lines.Length * 2 + 1; i++)
            {
                DialogueSequenceSO dialogue = rotation.PickNext(time);
                Assert.That(dialogue.LineCount, Is.EqualTo(1));
                Assert.That(dialogue.GetLine(0).speakerName, Is.EqualTo(npc.Speaker));
                Assert.That(dialogue.SpeakerNpcId, Is.EqualTo(npc.Id));
                texts.Add(dialogue.GetLine(0).text);
            }

            Assert.That(texts, Is.EqualTo(npc.Lines.Concat(npc.Lines).Concat(npc.Lines.Take(1))));

            // A second asset instance with the same key resumes where the first stopped.
            DialogueRotationSO reloaded = CloneWithTestKey(interaction.Rotation);
            Assert.That(reloaded.PickNext(time).GetLine(0).text, Is.EqualTo(npc.Lines[1 % npc.Lines.Length]));
            UnityEngine.Object.DestroyImmediate(reloaded);
        }
        finally
        {
            rotation.ResetProgress();
            UnityEngine.Object.DestroyImmediate(rotation);
        }
    }

    [Test]
    public void GusNightLine_IsOnlyInTheRotationAtNight()
    {
        TipNpc gus = Npcs.Single(n => n.Name == "Gus");
        DialogueRotationSO rotation = CloneWithTestKey(LoadPrefab(gus).GetComponent<DialogueRotationInteraction>().Rotation);
        var time = new FakeTimeOfDay();
        try
        {
            foreach (TimeSegment segment in new[] { TimeSegment.Dawn, TimeSegment.Day, TimeSegment.Dusk })
            {
                time.CurrentSegment = segment;
                rotation.ResetProgress();
                var texts = Enumerable.Range(0, 4).Select(_ => rotation.PickNext(time).GetLine(0).text).ToArray();
                Assert.That(texts, Is.EqualTo(new[] { gus.Lines[0], gus.Lines[1], gus.Lines[0], gus.Lines[1] }), segment.ToString());
            }

            time.CurrentSegment = TimeSegment.Night;
            rotation.ResetProgress();
            var night = Enumerable.Range(0, 4).Select(_ => rotation.PickNext(time).GetLine(0).text).ToArray();
            Assert.That(night, Is.EqualTo(new[] { gus.Lines[0], gus.Lines[1], gus.Lines[2], gus.Lines[0] }));
        }
        finally
        {
            rotation.ResetProgress();
            UnityEngine.Object.DestroyImmediate(rotation);
        }
    }

    private static DialogueRotationSO CloneWithTestKey(DialogueRotationSO source)
    {
        DialogueRotationSO clone = UnityEngine.Object.Instantiate(source);
        var serialized = new SerializedObject(clone);
        serialized.FindProperty("storageKey").stringValue = "TipNpcAuthoringTests_" + source.StorageKey;
        serialized.ApplyModifiedPropertiesWithoutUndo();
        return clone;
    }

    // -------------------------------------------------------- single line

    [TestCaseSource(nameof(SingleLineNpcs))]
    public void SingleLine_UsesTheChatterProfilePipeline(TipNpc npc)
    {
        var bridge = LoadPrefab(npc).GetComponent<QuestProgressInteractionBridge>();
        Assert.That(bridge, Is.Not.Null);
        QuestInteractionProfileSO profile = bridge.DefaultProfile;
        Assert.That(profile, Is.Not.Null);
        Assert.That(profile.InactiveDialogue, Is.Not.Null);
        Assert.That(profile.ActiveFallbackDialogue, Is.SameAs(profile.InactiveDialogue));
        Assert.That(profile.InactiveDialogue.LineCount, Is.EqualTo(1));
        Assert.That(profile.InactiveDialogue.GetLine(0).text, Is.EqualTo(npc.Lines[0]));
        Assert.That(profile.InactiveDialogue.GetLine(0).speakerName, Is.EqualTo(npc.Speaker));
        Assert.That(profile.InactiveDialogue.SpeakerNpcId, Is.EqualTo(npc.Id));
    }

    // ------------------------------------------------------- choice menus

    [TestCaseSource(nameof(ChoiceNpcs))]
    public void ChoiceMenu_LoopsBackUntilBye(TipNpc npc)
    {
        GameObject prefab = LoadPrefab(npc);
        var bridge = prefab.GetComponent<QuestProgressInteractionBridge>();
        var trigger = prefab.GetComponent<SequenceOnTrigger>();
        Assert.That(bridge, Is.Not.Null);
        Assert.That(trigger, Is.Not.Null);
        Assert.That(bridge.DefaultProfile.InactiveDialogue, Is.Null);
        Assert.That(bridge.DefaultProfile.InactiveTriggerId, Is.EqualTo(trigger.TriggerId));
        Assert.That(bridge.DefaultProfile.ActiveFallbackTriggerId, Is.EqualTo(trigger.TriggerId));
        Assert.That(trigger.TrackId, Is.Not.Empty);

        SequenceAsset sequence = trigger.Sequence;
        Assert.That(sequence, Is.Not.Null);
        var labels = new Dictionary<string, int>();
        for (int i = 0; i < sequence.StepCount; i++)
        {
            if (sequence.GetStep(i) is Step_Label label)
                labels.Add(label.GetLabelName(), i);
        }

        // The menu label is followed by the prompt and the switch on its answer.
        int menu = labels["menu"];
        var promptStep = sequence.GetStep(menu + 1) as Step_PlayDialogue;
        var switchStep = sequence.GetStep(menu + 2) as Step_Switch;
        Assert.That(promptStep, Is.Not.Null);
        Assert.That(switchStep, Is.Not.Null);

        var promptSerialized = new SerializedObject(promptStep);
        var prompt = (DialogueSequenceSO)promptSerialized.FindProperty("dialogueSequence").objectReferenceValue;
        string variable = promptSerialized.FindProperty("choiceVariableKey").stringValue;
        Assert.That(variable, Is.Not.Empty);
        Assert.That(prompt.LineCount, Is.EqualTo(1));
        Assert.That(prompt.GetLine(0).text, Is.EqualTo(npc.Prompt));
        Assert.That(prompt.GetLine(0).speakerName, Is.EqualTo(npc.Speaker));
        Assert.That(prompt.GetLine(0).choices.Select(c => c.label), Is.EqualTo(npc.ChoiceLabels));
        foreach (DialogueChoice choice in prompt.GetLine(0).choices)
            Assert.That(choice.label.Contains(" "), Is.False, "one-word button");

        var switchSerialized = new SerializedObject(switchStep);
        Assert.That(switchSerialized.FindProperty("variableKey").stringValue, Is.EqualTo(variable));
        Assert.That(switchSerialized.FindProperty("defaultLabel").stringValue, Is.EqualTo("cleanup"));
        SerializedProperty cases = switchSerialized.FindProperty("cases");
        Assert.That(cases.arraySize, Is.EqualTo(npc.ChoiceLabels.Length));

        for (int i = 0; i < npc.ChoiceLabels.Length; i++)
        {
            DialogueChoice choice = prompt.GetLine(0).choices[i];
            SerializedProperty switchCase = cases.GetArrayElementAtIndex(i);
            Assert.That(switchCase.FindPropertyRelative("value").stringValue, Is.EqualTo(choice.value));

            int replyLabel = labels[switchCase.FindPropertyRelative("label").stringValue];
            var replyStep = sequence.GetStep(replyLabel + 1) as Step_PlayDialogue;
            var jumpStep = sequence.GetStep(replyLabel + 2) as Step_JumpToLabel;
            Assert.That(replyStep, Is.Not.Null, choice.label);
            Assert.That(jumpStep, Is.Not.Null, choice.label);

            var reply = (DialogueSequenceSO)new SerializedObject(replyStep).FindProperty("dialogueSequence").objectReferenceValue;
            Assert.That(reply.LineCount, Is.EqualTo(1));
            Assert.That(reply.GetLine(0).text, Is.EqualTo(npc.Lines[i]), choice.label);
            Assert.That(reply.GetLine(0).speakerName, Is.EqualTo(npc.Speaker));

            string target = new SerializedObject(jumpStep).FindProperty("targetLabel").stringValue;
            Assert.That(target, Is.EqualTo(choice.label == "Bye" ? "cleanup" : "menu"), choice.label);
        }

        // Cleanup releases the interaction and unlocks input, then the sequence ends.
        int cleanup = labels["cleanup"];
        var release = sequence.GetStep(cleanup + 1) as Step_HoldNpcInteraction;
        Assert.That(release, Is.Not.Null);
        Assert.That(release.Mode, Is.EqualTo(Step_HoldNpcInteraction.HoldMode.Release));
        Assert.That(sequence.GetStep(cleanup + 2), Is.InstanceOf<Step_UnlockInput>());
        Assert.That(sequence.StepCount, Is.EqualTo(cleanup + 3));
        Assert.That(((Step_HoldNpcInteraction)sequence.GetStep(0)).Mode, Is.EqualTo(Step_HoldNpcInteraction.HoldMode.Retain));
    }

    private sealed class FakeTimeOfDay : ITimeOfDayService
    {
        public TimeSegment CurrentSegment { get; set; } = TimeSegment.Day;
        public float NormalizedTime => 0.5f;
        public bool IsNight => CurrentSegment == TimeSegment.Night;
        public bool IsPaused => false;
        public bool IsHeld => false;
        public string HoldReason => "";

        public event Action<float> OnTimeNormalizedChanged { add { } remove { } }
        public event Action<TimeSegment, TimeSegment> OnSegmentChanged;
        public event Action<bool> OnDayNightChanged { add { } remove { } }
        public event Action<bool> OnPausedChanged { add { } remove { } }
        public event Action<bool, string> OnHoldChanged;

        public void HoldAt(TimeSegment segment)
        {
            CurrentSegment = segment;
            OnHoldChanged?.Invoke(true, "test hold");
        }

        public void ChangeTo(TimeSegment segment)
        {
            TimeSegment previous = CurrentSegment;
            CurrentSegment = segment;
            OnSegmentChanged?.Invoke(previous, segment);
        }
    }
}
#endif
