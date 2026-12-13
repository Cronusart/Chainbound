using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Events;
using UnityEngine.SceneManagement;

// Authors the 15 Loomville / Link1 tip NPCs: dialogue, rotations, profiles, choice sequences,
// routes, schedules, prefabs, and scene placement. Every entry point is idempotent.
// Run through: unity command run_script --file AgentScripts/AuthorTipNpcs.cs --entry AuthorTipNpcs.<Entry>
public static class AuthorTipNpcs
{
    private const string AssetRoot = "Assets/Scripts/NPC/Interaction/Ambient";
    private const string PrefabRoot = "Assets/Prefabs/NPC";
    private const string TemplatePrefab = "Assets/Prefabs/NPC/NPC.prefab";
    private const string BehaviorPath = "Assets/Scripts/NPC/Interaction/NPCInteractionBehavior.asset";
    private const string LoomvilleScene = "Assets/Scenes/Loomville.unity";
    private const string Link1Scene = "Assets/Scenes/Link1.unity";

    private const int Night = 1, Dawn = 2, Day = 4, Dusk = 8, All = 15;

    private enum Kind { Rotating, Single, Choice }

    private sealed class Wp
    {
        public string Id; public Vector3 Pos;
        public Wp(string id, float x, float y, float z) { Id = id; Pos = new Vector3(x, y, z); }
    }

    private sealed class RouteDef
    {
        public string Suffix; public int Segments; public string[] Nodes; public Vector2[] NodeWaits;
        public Vector2 Wait = new Vector2(2f, 4f); public float Speed = 1f; public float WaitMultiplier = 1f;
        public bool Wander; public float WanderRadius = 1.5f;
        public NPCFaceDirectionPreset? Face;   // facing the NPC takes on reaching each node of the route
    }

    private sealed class Line
    {
        public string Topic, Text; public int Segments;
        public Line(string topic, string text, int segments = 0) { Topic = topic; Text = text; Segments = segments; }
    }

    private sealed class Npc
    {
        public string Name, Folder, Speaker, Id, Scene; public Kind Kind; public int Present = All;
        public Line[] Lines; public string Prompt; public Line[] Choices;
        public Wp[] Waypoints = new Wp[0]; public RouteDef[] Routes = new RouteDef[0];
        public string ExitWaypoint = ""; public float ExitTimeout = 20f; public Vector3 Spawn; public float Yaw;
        public string Slug => Name.ToLowerInvariant();
        public string Dir => AssetRoot + "/" + Folder;
        public string PrefabPath => PrefabRoot + "/" + Name + ".prefab";
    }

    private static Vector2 V(float a, float b) => new Vector2(a, b);

    private static List<Npc> Build()
    {
        
        var list = new List<Npc>
        {
            new Npc
            {
                Name = "Pruitt", Folder = "Pruitt", Speaker = "Old Man Pruitt", Id = "npc.loomville.pruitt", Scene = LoomvilleScene,
                Kind = Kind.Rotating, Present = Dawn | Day | Dusk, Spawn = new Vector3(116.4f, 23.9f, 42f), Yaw = 90f,
                Lines = new[]
                {
                    new Line("TallGrass", "Tall grass hides wild Chainlings. Short grass hides nothing. I've checked."),
                    new Line("FortyYears", "I've been leaning on this fence for 40 years. Fence hasn't fallen over once. You're welcome."),
                },
                Waypoints = new[] { new Wp("tip_loomville_pruitt_fence", 116.4f, 23.9f, 42f) },
                Routes = new[] { new RouteDef { Suffix = "Fence", Segments = Dawn | Day | Dusk, Nodes = new[] { "tip_loomville_pruitt_fence" }, Wait = V(30f, 60f), WaitMultiplier = 3f, Face = NPCFaceDirectionPreset.WorldEast } },
            },
            new Npc
            {
                Name = "Dot", Folder = "Dot", Speaker = "Dot", Id = "npc.loomville.dot", Scene = LoomvilleScene,
                Kind = Kind.Rotating, Present = Day, Spawn = new Vector3(47f, 0f, 68.5f), ExitWaypoint = "tip_loomville_dot_exit",
                Lines = new[]
                {
                    new Line("ApCosts", "Every move costs AP! Big moves cost lots of AP! If you spend it all, you just stand there looking silly!"),
                    new Line("TinyMoves", "My Chainling used a 1 AP move when it was almost out. Tiny moves still count!"),
                },
                Waypoints = new[]
                {
                    new Wp("tip_loomville_dot_a", 47f, 0f, 68.5f), new Wp("tip_loomville_dot_b", 58f, 0f, 68.5f),
                    new Wp("tip_loomville_dot_c", 58f, 0f, 73.5f), new Wp("tip_loomville_dot_d", 47f, 0f, 73.5f),
                    new Wp("tip_loomville_dot_exit", 66f, 0f, 70.5f),
                },
                Routes = new[] { new RouteDef { Suffix = "Loop", Segments = Day, Nodes = new[] { "tip_loomville_dot_a", "tip_loomville_dot_b", "tip_loomville_dot_c", "tip_loomville_dot_d" }, Wait = V(0.2f, 0.6f), WaitMultiplier = 0.5f, Speed = 1.3f } },
            },
            new Npc
            {
                Name = "Vessa", Folder = "Vessa", Speaker = "Clerk Vessa", Id = "npc.loomville.vessa", Scene = LoomvilleScene,
                Kind = Kind.Choice, Present = Day, Spawn = new Vector3(47.5f, 0f, 79.5f), Yaw = 180f, ExitWaypoint = "tip_loomville_vessa_exit",
                Prompt = "RAM. You want it, everyone wants it. What do you need?",
                Choices = new[]
                {
                    new Line("Earn", "Win battles. Tougher fights pay better. There's a daily limit, though. The Network frowns on overachievers."),
                    new Line("Lose", "Lose a fight in the wild and it'll cost you. Running away is free. Cowardice is very affordable these days."),
                    new Line("Spend", "Stamping moves, the Candy Machine, upgrades. It all goes somewhere. Usually somewhere else."),
                    new Line("Bye", "Most people say that. Then they come back."),
                },
                Waypoints = new[] { new Wp("tip_loomville_vessa_office", 47.5f, 0f, 79.5f), new Wp("tip_loomville_vessa_exit", 66f, 0f, 77.5f) },
                Routes = new[] { new RouteDef { Suffix = "Office", Segments = Day, Nodes = new[] { "tip_loomville_vessa_office" }, Wait = V(30f, 60f), WaitMultiplier = 3f, Face = NPCFaceDirectionPreset.WorldSouth } },
            },
            new Npc
            {
                Name = "Gus", Folder = "Gus", Speaker = "Gus", Id = "npc.loomville.gus", Scene = LoomvilleScene,
                Kind = Kind.Rotating, Present = All, Spawn = new Vector3(-14f, -1.2f, -42.5f), Yaw = 180f,
                Lines = new[]
                {
                    new Line("Types", "Types matter, kid. Bring the right type and the fight feels shorter. Bring the wrong one and it feels like a tax audit."),
                    new Line("GasMoves", "I once won a battle using only Gas moves. Nobody wanted to stand near me afterward."),
                    new Line("CantSleep", "Can't sleep. Every time I close my eyes I see a type chart.", Night),
                },
                Waypoints = new[]
                {
                    new Wp("tip_loomville_gus_dock_approach", -14f, -1.2f, -38.5f), new Wp("tip_loomville_gus_dock", -14f, -1.2f, -42.5f),
                    new Wp("tip_loomville_gus_lamp_approach", -52.5f, 0f, -27.5f), new Wp("tip_loomville_gus_lamp", -55.5f, 0f, -29.5f),
                },
                Routes = new[]
                {
                    new RouteDef { Suffix = "Dock", Segments = Day | Dusk, Nodes = new[] { "tip_loomville_gus_dock_approach", "tip_loomville_gus_dock" }, NodeWaits = new[] { V(0.5f, 1f), V(60f, 90f) }, WaitMultiplier = 2f, Speed = 0.6f, Face = NPCFaceDirectionPreset.WorldSouth },
                    new RouteDef { Suffix = "Lamp", Segments = Night | Dawn, Nodes = new[] { "tip_loomville_gus_lamp_approach", "tip_loomville_gus_lamp" }, NodeWaits = new[] { V(0.5f, 1f), V(60f, 90f) }, WaitMultiplier = 2f, Speed = 0.6f, Face = NPCFaceDirectionPreset.WorldSouth },
                },
            },
            new Npc
            {
                Name = "Thistlewick", Folder = "Thistlewick", Speaker = "Mayor Thistlewick", Id = "npc.loomville.thistlewick", Scene = LoomvilleScene,
                Kind = Kind.Rotating, Present = Day | Dusk, Spawn = new Vector3(39f, 0f, 73f), Yaw = 180f, ExitWaypoint = "tip_loomville_thistlewick_exit", ExitTimeout = 45f,
                Lines = new[]
                {
                    new Line("Welcome", "Welcome to Loomville! Population: a respectable number!"),
                    new Line("Link1North", "Link1 is just north of here. Don't go into the grass without a Chainling. The insurance paperwork is horrendous."),
                },
                Waypoints = new[]
                {
                    new Wp("tip_loomville_thistlewick_mart", 39f, 0f, 73f), new Wp("tip_loomville_thistlewick_lab", -40f, 4f, 44f),
                    new Wp("tip_loomville_thistlewick_coffee", -34f, 0f, -4f), new Wp("tip_loomville_thistlewick_harbor", 28f, 0f, -27f),
                    new Wp("tip_loomville_thistlewick_exit", 71.5f, 0f, 74f),
                },
                Routes = new[] { new RouteDef { Suffix = "Rounds", Segments = Day | Dusk, Nodes = new[] { "tip_loomville_thistlewick_mart", "tip_loomville_thistlewick_lab", "tip_loomville_thistlewick_coffee", "tip_loomville_thistlewick_harbor" }, Wait = V(6f, 10f), Speed = 0.6f, Face = NPCFaceDirectionPreset.WorldSouth } },
            },
            new Npc
            {
                Name = "Scrounge", Folder = "Scrounge", Speaker = "Scrounge", Id = "npc.loomville.scrounge", Scene = LoomvilleScene,
                Kind = Kind.Single, Present = All, Spawn = new Vector3(22f, 0f, 86f), Yaw = 90f,
                Lines = new[] { new Line("GrabItOnce", "Folks leave stuff lying around. Crates, old backpacks, the works. Grab it once, though. It's gone after that. Trust me, I checked twice.") },
                Waypoints = new[] { new Wp("tip_loomville_scrounge_crates", 22f, 0f, 86f), new Wp("tip_loomville_scrounge_harbor", 12f, 0f, -26.5f) },
                Routes = new[]
                {
                    new RouteDef { Suffix = "Crates", Segments = Day | Dusk, Nodes = new[] { "tip_loomville_scrounge_crates" }, Wait = V(20f, 40f), Wander = true, WanderRadius = 1.5f, Speed = 0.7f },
                    new RouteDef { Suffix = "Harbor", Segments = Night | Dawn, Nodes = new[] { "tip_loomville_scrounge_harbor" }, Wait = V(20f, 40f), Wander = true, WanderRadius = 2f, Speed = 0.7f },
                },
            },
            new Npc
            {
                Name = "Amberly", Folder = "Amberly", Speaker = "Sister Amberly", Id = "npc.loomville.amberly", Scene = LoomvilleScene,
                Kind = Kind.Single, Present = All, Spawn = new Vector3(154.5f, 19.3f, 75.5f), Yaw = 180f,
                Lines = new[] { new Line("LastSanctuary", "Lose everything out there and you'll wake up at the last sanctuary you passed. Walk by them often. Waking up somewhere new is less charming than it sounds.") },
                Waypoints = new[] { new Wp("tip_loomville_amberly_sanctuary", 154.5f, 19.3f, 75.5f) },
                Routes = new[] { new RouteDef { Suffix = "Sanctuary", Segments = All, Nodes = new[] { "tip_loomville_amberly_sanctuary" }, Wait = V(30f, 60f), WaitMultiplier = 3f, Face = NPCFaceDirectionPreset.WorldSouth } },
            },
            new Npc
            {
                Name = "Pip", Folder = "Pip", Speaker = "Pip", Id = "npc.link1.pip", Scene = Link1Scene,
                Kind = Kind.Rotating, Present = Dawn | Day, Spawn = new Vector3(12.5f, 0f, 104f), ExitWaypoint = "tip_link1_pip_exit",
                Lines = new[]
                {
                    new Line("ThreeJumps", "Wild Chainlings jump out of the tall grass! I counted three jumps. Then I stopped counting and ran."),
                    new Line("StrategicRetreat", "If a battle's going badly, you can run! Mom says it's 'strategic retreating.'"),
                },
                Waypoints = new[] { new Wp("tip_link1_pip_start", 12.5f, 0f, 104f), new Wp("tip_link1_pip_halfway", 12.5f, 0f, 124f), new Wp("tip_link1_pip_exit", 12.5f, 0f, 100.5f) },
                Routes = new[] { new RouteDef { Suffix = "Entrance", Segments = Dawn | Day, Nodes = new[] { "tip_link1_pip_start", "tip_link1_pip_halfway" }, Wait = V(1.5f, 3f), Speed = 0.8f } },
            },
            new Npc
            {
                Name = "Nell", Folder = "Nell", Speaker = "Nell", Id = "npc.link1.nell", Scene = Link1Scene,
                Kind = Kind.Rotating, Present = All, Spawn = new Vector3(166.3f, -16.1f, 134f), Yaw = 180f,
                Lines = new[]
                {
                    new Line("Barriers", "Some Chainlings can put up walls and barriers. Hits land softer. It's like hiding behind a rock, but smarter."),
                    new Line("ThisRock", "Don't laugh. This rock has never lost a battle."),
                },
                Waypoints = new[] { new Wp("tip_link1_nell_rock", 166.3f, -16.1f, 134f) },
                Routes = new[] { new RouteDef { Suffix = "Rock", Segments = All, Nodes = new[] { "tip_link1_nell_rock" }, Wait = V(30f, 60f), WaitMultiplier = 3f, Face = NPCFaceDirectionPreset.WorldSouth } },
            },
            new Npc
            {
                Name = "Mott", Folder = "Mott", Speaker = "Mott", Id = "npc.link1.mott", Scene = Link1Scene,
                Kind = Kind.Choice, Present = Dawn | Day, Spawn = new Vector3(105.5f, -4.1f, 172.5f), Yaw = 180f, ExitWaypoint = "tip_link1_mott_exit",
                Prompt = "Ah, a fresh face! Want to know about catching Chainlings?",
                Choices = new[]
                {
                    new Line("How", "Throw a Signal Orb, then hold it steady while it fights back. Keep it locked until the meter fills. Don't blink."),
                    new Line("Tips", "A healthy Chainling squirms like a cat at bath time. Wear it down first. Not too far down, though."),
                    new Line("Rare", "Rare and mutated ones thrash harder. Big prize, bigger tantrum."),
                    new Line("Bye", "Off you go. The clipboard and I will be here, judging."),
                },
                Waypoints = new[] { new Wp("tip_link1_mott_grass_edge", 105.5f, -4.1f, 172.5f), new Wp("tip_link1_mott_exit", 112.8f, -4.1f, 152f) },
                Routes = new[] { new RouteDef { Suffix = "GrassEdge", Segments = Dawn | Day, Nodes = new[] { "tip_link1_mott_grass_edge" }, Wait = V(30f, 60f), WaitMultiplier = 3f, Face = NPCFaceDirectionPreset.WorldSouth } },
            },
            new Npc
            {
                Name = "Hattie", Folder = "Hattie", Speaker = "Hattie", Id = "npc.link1.hattie", Scene = Link1Scene,
                Kind = Kind.Rotating, Present = Dawn | Dusk, Spawn = new Vector3(206f, -16.1f, 222f), Yaw = 90f, ExitWaypoint = "tip_link1_hattie_exit",
                Lines = new[]
                {
                    new Line("ApDrain", "Some Chainlings drain your AP. You think you've got a turn planned, then poof, you're broke."),
                    new Line("CheapMove", "Keep a cheap move in your loadout. Something that costs next to nothing. You'll thank me when you're running on fumes."),
                },
                Waypoints = new[] { new Wp("tip_link1_hattie_approach", 203.5f, -16.1f, 222f), new Wp("tip_link1_hattie_water", 206f, -16.1f, 222f), new Wp("tip_link1_hattie_exit", 198f, -16.1f, 218f) },
                Routes = new[] { new RouteDef { Suffix = "WaterEdge", Segments = Dawn | Dusk, Nodes = new[] { "tip_link1_hattie_approach", "tip_link1_hattie_water" }, NodeWaits = new[] { V(0.5f, 1f), V(60f, 90f) }, WaitMultiplier = 2f, Speed = 0.6f, Face = NPCFaceDirectionPreset.WorldEast } },
            },
            new Npc
            {
                Name = "Wren", Folder = "Wren", Speaker = "Wren", Id = "npc.link1.wren", Scene = Link1Scene,
                Kind = Kind.Rotating, Present = Day, ExitWaypoint = "tip_link1_wren_exit",
                Lines = new[]
                {
                    new Line("Priority", "Faster Chainlings usually act first! Unless someone uses a priority move. Then they go first! It's very unfair! I love it!"),
                    new Line("FastestOnTree", "I've been running around this tree since breakfast. I am the fastest person on this tree."),
                },
            },
            new Npc
            {
                Name = "Singe", Folder = "Singe", Speaker = "Singe", Id = "npc.link1.singe", Scene = Link1Scene,
                Kind = Kind.Rotating, Present = Day | Dusk, Spawn = new Vector3(206f, -16.1f, 213f), Yaw = 90f, ExitWaypoint = "tip_link1_singe_exit",
                Lines = new[]
                {
                    new Line("Kindled", "Got Kindled once. Burned me at the end of the turn, then fizzled out. Like most of my relationships."),
                    new Line("Offline", "If your Chainling goes Offline, smack it. A hit wakes it right up. Works on my brother too."),
                    new Line("Rekt", "Rekt is the worst. Sometimes you just... don't get to act. I call that Tuesday."),
                },
                Waypoints = new[] { new Wp("tip_link1_singe_water", 206f, -16.1f, 213f), new Wp("tip_link1_singe_exit", 198f, -16.1f, 210f) },
                Routes = new[] { new RouteDef { Suffix = "Water", Segments = Day | Dusk, Nodes = new[] { "tip_link1_singe_water" }, Wait = V(20f, 40f), Wander = true, WanderRadius = 1.5f, Speed = 0.6f } },
            },
            new Npc
            {
                Name = "Fern", Folder = "Fern", Speaker = "Fern", Id = "npc.link1.fern", Scene = Link1Scene,
                Kind = Kind.Single, Present = Day, Spawn = new Vector3(112f, -4.1f, 199f), Yaw = 180f,
                Lines = new[] { new Line("OwesItMoney", "A Chainling at full health fights the Orb like it owes it money. Rough it up first. Politely.") },
            },
            new Npc
            {
                Name = "Gravekeepers_Cousin", Folder = "GravekeepersCousin", Speaker = "The Gravekeeper's Cousin", Id = "npc.link1.gravekeepers_cousin", Scene = Link1Scene,
                Kind = Kind.Rotating, Present = Night, Spawn = new Vector3(351f, -16.2f, 230f), Yaw = 90f,
                Lines = new[]
                {
                    new Line("JustDigging", "Oh, don't mind me. Just digging. For the future."),
                    new Line("BeingPrepared", "Losing a battle won't send you here. Don't worry. Probably. I'm just being prepared."),
                    new Line("ZeroAp", "If you ever see a Chainling with 0 AP still causing trouble, tell me. I'd like to bury that problem early."),
                },
                Waypoints = new[] { new Wp("tip_link1_cousin_plot", 351f, -16.2f, 230f) },
                Routes = new[] { new RouteDef { Suffix = "Plot", Segments = Night, Nodes = new[] { "tip_link1_cousin_plot" }, Wait = V(30f, 60f), WaitMultiplier = 3f, Face = NPCFaceDirectionPreset.WorldEast } },
            },
        };

        // Wren: no tree in Link1 has a clear ring of NavMesh, so she runs the open arc around
        // Single_Tree (59) (30..210 degrees at radius 13) there and back.
        Npc wren = list.First(n => n.Name == "Wren");
        Vector3 trunk = new Vector3(-13.4f, 0f, 163.4f);
        var arc = new List<Wp>();
        for (int deg = 30; deg <= 210; deg += 30)
        {
            float a = deg * Mathf.Deg2Rad;
            arc.Add(new Wp("tip_link1_wren_tree_" + deg, trunk.x + Mathf.Cos(a) * 13f, 0f, trunk.z + Mathf.Sin(a) * 13f));
        }
        var order = arc.Select(w => w.Id).ToList();
        for (int i = arc.Count - 2; i >= 1; i--) order.Add(arc[i].Id);
        arc.Add(new Wp("tip_link1_wren_exit", -45f, 0f, 185f));
        wren.Waypoints = arc.ToArray();
        wren.Spawn = arc[0].Pos;
        wren.Routes = new[] { new RouteDef { Suffix = "TreeLoop", Segments = Day, Nodes = order.ToArray(), Wait = V(0.1f, 0.2f), WaitMultiplier = 0.1f, Speed = 1.4f } };
        return list;
    }

    // ---------------------------------------------------------------- assets

    public static string AssetsA() => AuthorAssets(0, 4);
    public static string AssetsB() => AuthorAssets(4, 8);
    public static string AssetsC() => AuthorAssets(8, 12);
    public static string AssetsD() => AuthorAssets(12, 15);

    private static string AuthorAssets(int from, int to)
    {
        List<Npc> npcs = Build();
        var sb = new StringBuilder();
        for (int i = from; i < to && i < npcs.Count; i++)
        {
            Npc npc = npcs[i];
            EnsureFolder(npc.Dir);
            switch (npc.Kind)
            {
                case Kind.Rotating: AuthorRotation(npc); break;
                case Kind.Single: AuthorSingle(npc); break;
                case Kind.Choice: AuthorChoice(npc); break;
            }
            AuthorRoutes(npc);
            sb.AppendLine(npc.Name + " assets ok");
        }
        AssetDatabase.SaveAssets();
        return sb.ToString();
    }

    private static void EnsureFolder(string path)
    {
        if (AssetDatabase.IsValidFolder(path)) return;
        string parent = Path.GetDirectoryName(path).Replace('\\', '/');
        EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
    }

    private static T LoadOrCreate<T>(string path) where T : ScriptableObject
    {
        T asset = AssetDatabase.LoadAssetAtPath<T>(path);
        if (asset != null) return asset;
        asset = ScriptableObject.CreateInstance<T>();
        AssetDatabase.CreateAsset(asset, path);
        return asset;
    }

    private static DialogueSequenceSO AuthorDialogue(Npc npc, string topic, string text, Line[] choices = null)
    {
        var dialogue = LoadOrCreate<DialogueSequenceSO>($"{npc.Dir}/Dial_{npc.Folder}_{topic}.asset");
        var so = new SerializedObject(dialogue);
        so.FindProperty("speakerNpcId").stringValue = npc.Id;
        so.FindProperty("playerFacingPolicy").enumValueIndex = (int)DialoguePlayerFacingPolicy.FaceSpeakerOnStart;
        so.FindProperty("autoAdvance").boolValue = false;
        so.FindProperty("autoAdvanceDelay").floatValue = 2f;
        so.FindProperty("allowSkip").boolValue = true;
        so.FindProperty("skipToEndOfLine").boolValue = true;
        SerializedProperty lines = so.FindProperty("lines");
        lines.arraySize = 1;
        SerializedProperty line = lines.GetArrayElementAtIndex(0);
        line.FindPropertyRelative("speakerName").stringValue = npc.Speaker;
        line.FindPropertyRelative("text").stringValue = text;
        line.FindPropertyRelative("typeSpeed").floatValue = 48f;
        line.FindPropertyRelative("soundEvent").objectReferenceValue = null;
        line.FindPropertyRelative("portraitSprite").objectReferenceValue = LoadSprite(npc, "idle_down1");
        line.FindPropertyRelative("portraitTint").colorValue = Color.white;
        SerializedProperty camera = line.FindPropertyRelative("camera");
        camera.FindPropertyRelative("shotPreset").objectReferenceValue = null;
        camera.FindPropertyRelative("targetSource").intValue = 5;
        camera.FindPropertyRelative("npcId").stringValue = "";
        camera.FindPropertyRelative("targetTag").stringValue = "";
        SerializedProperty choiceArray = line.FindPropertyRelative("choices");
        choiceArray.arraySize = choices != null ? choices.Length : 0;
        for (int i = 0; choices != null && i < choices.Length; i++)
        {
            SerializedProperty choice = choiceArray.GetArrayElementAtIndex(i);
            choice.FindPropertyRelative("label").stringValue = choices[i].Topic;
            choice.FindPropertyRelative("value").stringValue = choices[i].Topic.ToLowerInvariant();
            choice.FindPropertyRelative("endDialogue").boolValue = false;
        }
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(dialogue);
        return dialogue;
    }

    private static void AuthorRotation(Npc npc)
    {
        var rotation = LoadOrCreate<DialogueRotationSO>($"{npc.Dir}/{npc.Slug}_rotation.asset");
        var so = new SerializedObject(rotation);
        so.FindProperty("storageKey").stringValue = npc.Id;
        SerializedProperty entries = so.FindProperty("entries");
        entries.arraySize = npc.Lines.Length;
        for (int i = 0; i < npc.Lines.Length; i++)
        {
            SerializedProperty entry = entries.GetArrayElementAtIndex(i);
            entry.FindPropertyRelative("dialogue").objectReferenceValue = AuthorDialogue(npc, npc.Lines[i].Topic, npc.Lines[i].Text);
            SerializedProperty time = entry.FindPropertyRelative("timeOfDay");
            time.FindPropertyRelative("allowedSegments").intValue = npc.Lines[i].Segments;
            time.FindPropertyRelative("useNormalizedTimeRange").boolValue = false;
            time.FindPropertyRelative("minNormalizedTime").floatValue = 0f;
            time.FindPropertyRelative("maxNormalizedTime").floatValue = 1f;
        }
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(rotation);
    }

    private static QuestInteractionProfileSO AuthorProfile(Npc npc, DialogueSequenceSO dialogue, string triggerId, string notes)
    {
        var profile = LoadOrCreate<QuestInteractionProfileSO>($"{npc.Dir}/{npc.Slug}_chatter_profile.asset");
        var so = new SerializedObject(profile);
        so.FindProperty("questDefinition").objectReferenceValue = null;
        so.FindProperty("questId").stringValue = "ambient_npc_" + npc.Slug;
        so.FindProperty("rules").arraySize = 0;
        so.FindProperty("inactiveDialogue").objectReferenceValue = dialogue;
        so.FindProperty("inactiveTriggerId").stringValue = triggerId;
        so.FindProperty("inactiveNpcBehavior.mode").intValue = 1;
        so.FindProperty("activeFallbackDialogue").objectReferenceValue = dialogue;
        so.FindProperty("activeFallbackTriggerId").stringValue = triggerId;
        so.FindProperty("activeFallbackNpcBehavior.mode").intValue = 1;
        so.FindProperty("designerNotes").stringValue = notes;
        so.FindProperty("activateQuestOnInactiveInteract").boolValue = false;
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(profile);
        return profile;
    }

    private static void AuthorSingle(Npc npc)
    {
        DialogueSequenceSO dialogue = AuthorDialogue(npc, npc.Lines[0].Topic, npc.Lines[0].Text);
        AuthorProfile(npc, dialogue, "", $"Repeatable tip line for {npc.Speaker}.");
    }

    private static string TipTriggerId(Npc npc) => "npc_" + npc.Slug + "_tips";

    private static T Step<T>(string dir, string name, Action<SerializedObject> configure = null) where T : SequenceStep
    {
        var step = LoadOrCreate<T>($"{dir}/{name}.asset");
        var so = new SerializedObject(step);
        so.FindProperty("stepName").stringValue = name;
        configure?.Invoke(so);
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(step);
        return step;
    }

    private static void AuthorChoice(Npc npc)
    {
        string variable = npc.Slug + "_tip_choice";
        DialogueSequenceSO prompt = AuthorDialogue(npc, "Prompt", npc.Prompt, npc.Choices);
        string stepDir = $"{npc.Dir}/{npc.Slug}_tips_Steps";
        EnsureFolder(stepDir);

        var steps = new List<SequenceStep>();
        int n = 1;
        string Next(string label) => (n++).ToString("00") + "_" + label;

        steps.Add(Step<Step_HoldNpcInteraction>(stepDir, Next("hold_retain"), so => so.FindProperty("mode").enumValueIndex = 0));
        steps.Add(Step<Step_LockInput>(stepDir, Next("lock_input"), so =>
        {
            so.FindProperty("channel").intValue = 2;
            so.FindProperty("reason").stringValue = npc.Speaker + " tips";
        }));
        steps.Add(Step<Step_Label>(stepDir, Next("label_menu"), so => so.FindProperty("labelName").stringValue = "menu"));
        steps.Add(Step<Step_PlayDialogue>(stepDir, Next("play_prompt"), so =>
        {
            so.FindProperty("dialogueSequence").objectReferenceValue = prompt;
            so.FindProperty("lockInputDuringDialogue").boolValue = true;
            so.FindProperty("choiceVariableKey").stringValue = variable;
        }));
        steps.Add(Step<Step_Switch>(stepDir, Next("switch_choice"), so =>
        {
            so.FindProperty("variableKey").stringValue = variable;
            SerializedProperty cases = so.FindProperty("cases");
            cases.arraySize = npc.Choices.Length;
            for (int i = 0; i < npc.Choices.Length; i++)
            {
                string value = npc.Choices[i].Topic.ToLowerInvariant();
                cases.GetArrayElementAtIndex(i).FindPropertyRelative("value").stringValue = value;
                cases.GetArrayElementAtIndex(i).FindPropertyRelative("label").stringValue = "reply_" + value;
            }
            so.FindProperty("defaultLabel").stringValue = "cleanup";
        }));
        foreach (Line choice in npc.Choices)
        {
            string value = choice.Topic.ToLowerInvariant();
            DialogueSequenceSO reply = AuthorDialogue(npc, choice.Topic, choice.Text);
            steps.Add(Step<Step_Label>(stepDir, Next("label_reply_" + value), so => so.FindProperty("labelName").stringValue = "reply_" + value));
            steps.Add(Step<Step_PlayDialogue>(stepDir, Next("play_" + value), so =>
            {
                so.FindProperty("dialogueSequence").objectReferenceValue = reply;
                so.FindProperty("lockInputDuringDialogue").boolValue = true;
                so.FindProperty("choiceVariableKey").stringValue = "";
            }));
            // Every reply returns to the menu except Bye, which ends the conversation.
            string target = value == "bye" ? "cleanup" : "menu";
            steps.Add(Step<Step_JumpToLabel>(stepDir, Next("jump_" + target + "_after_" + value), so => so.FindProperty("targetLabel").stringValue = target));
        }
        steps.Add(Step<Step_Label>(stepDir, Next("label_cleanup"), so => so.FindProperty("labelName").stringValue = "cleanup"));
        steps.Add(Step<Step_HoldNpcInteraction>(stepDir, Next("hold_release"), so => so.FindProperty("mode").enumValueIndex = 1));
        steps.Add(Step<Step_UnlockInput>(stepDir, Next("unlock_input")));

        var sequence = LoadOrCreate<SequenceAsset>($"{npc.Dir}/{npc.Slug}_tips_sequence.asset");
        var seq = new SerializedObject(sequence);
        seq.FindProperty("sequenceId").stringValue = TipTriggerId(npc);
        seq.FindProperty("autoStartWhenNoSequenceRunning").boolValue = false;
        SerializedProperty list = seq.FindProperty("steps");
        list.arraySize = steps.Count;
        for (int i = 0; i < steps.Count; i++)
            list.GetArrayElementAtIndex(i).objectReferenceValue = steps[i];
        seq.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(sequence);

        AuthorProfile(npc, null, TipTriggerId(npc), $"Choice menu for {npc.Speaker}. The trigger starts {npc.Slug}_tips_sequence through SequenceOnTrigger on the prefab.");
    }

    private static void AuthorRoutes(Npc npc)
    {
        if (npc.Routes.Length == 0) return;

        var schedule = LoadOrCreate<NPCRouteScheduleSO>($"{npc.Dir}/RouteSchedule_{npc.Name}.asset");
        var scheduleSo = new SerializedObject(schedule);
        foreach (string field in new[] { "nightRoute", "dawnRoute", "dayRoute", "duskRoute" })
            scheduleSo.FindProperty(field).FindPropertyRelative("routeAsset").objectReferenceValue = null;

        foreach (RouteDef def in npc.Routes)
        {
            var route = LoadOrCreate<NPCRouteAsset>($"{npc.Dir}/Route_{npc.Name}_{def.Suffix}.asset");
            var so = new SerializedObject(route);
            SerializedProperty nodes = so.FindProperty("nodes");
            nodes.arraySize = def.Nodes.Length;
            for (int i = 0; i < def.Nodes.Length; i++)
            {
                SerializedProperty node = nodes.GetArrayElementAtIndex(i);
                node.FindPropertyRelative("nodeId").stringValue = "node_" + i;
                node.FindPropertyRelative("waypointId").stringValue = def.Nodes[i];
                node.FindPropertyRelative("waitTimeRange").vector2Value = def.NodeWaits != null ? def.NodeWaits[i] : Vector2.zero;
                node.FindPropertyRelative("useWeightedNext").boolValue = false;
                node.FindPropertyRelative("weightedNext").arraySize = 0;
                node.FindPropertyRelative("microWanderOverride").FindPropertyRelative("enabled").boolValue = false;
                node.FindPropertyRelative("faceOnArrival").boolValue = def.Face.HasValue;
                node.FindPropertyRelative("arrivalFacing").enumValueIndex = (int)(def.Face ?? NPCFaceDirectionPreset.WorldSouth);
            }
            so.FindProperty("defaultWaitTimeRange").vector2Value = def.Wait;
            so.FindProperty("loopRoute").boolValue = true;
            so.FindProperty("randomizeNextNode").boolValue = false;
            SerializedProperty wander = so.FindProperty("defaultMicroWander");
            wander.FindPropertyRelative("enabled").boolValue = def.Wander;
            wander.FindPropertyRelative("radius").floatValue = def.WanderRadius;
            wander.FindPropertyRelative("intervalRange").vector2Value = V(3f, 7f);
            wander.FindPropertyRelative("dwellRange").vector2Value = V(2f, 5f);
            wander.FindPropertyRelative("maxStepsPerWait").intValue = 5;
            so.FindProperty("speedMultiplier").floatValue = def.Speed;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(route);

            foreach (var pair in new[] { (Night, "nightRoute"), (Dawn, "dawnRoute"), (Day, "dayRoute"), (Dusk, "duskRoute") })
            {
                if ((def.Segments & pair.Item1) == 0) continue;
                SerializedProperty config = scheduleSo.FindProperty(pair.Item2);
                config.FindPropertyRelative("routeAsset").objectReferenceValue = route;
                config.FindPropertyRelative("blinkRateMultiplier").floatValue = 1f;
                config.FindPropertyRelative("waitTimeMultiplier").floatValue = def.WaitMultiplier;
                config.FindPropertyRelative("microWanderEnabled").boolValue = def.Wander;
                config.FindPropertyRelative("wanderRadiusMultiplier").floatValue = 1f;
                config.FindPropertyRelative("wanderIntervalMultiplier").floatValue = 1f;
                config.FindPropertyRelative("wanderDwellMultiplier").floatValue = 1f;
            }
        }
        scheduleSo.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(schedule);
    }

    // --------------------------------------------------------------- sprites

    private const string SpriteRoot = "Assets/Sprites/NPCs";
    private const string SpriteSettingsReference = "Assets/Sprites/NPCs/Crayon_Eater/crayoneater_idle_down1.png";
    private static readonly string[] Directions = { "down", "left", "right", "up" };

    public static string SpritesA() => ImportSprites(0, 5);
    public static string SpritesB() => ImportSprites(5, 10);
    public static string SpritesC() => ImportSprites(10, 15);

    private static string SpritePath(Npc npc, string frame) => $"{SpriteRoot}/{npc.Name}/{npc.Slug}_{frame}.png";

    private static Sprite LoadSprite(Npc npc, string frame) => AssetDatabase.LoadAssetAtPath<Sprite>(SpritePath(npc, frame));

    // Gives the generated PNGs (AgentScripts/tip_npc_sprites.py) the same import settings as the existing NPC sprites.
    private static string ImportSprites(int from, int to)
    {
        AssetDatabase.Refresh();
        var reference = (TextureImporter)AssetImporter.GetAtPath(SpriteSettingsReference);
        var settings = new TextureImporterSettings();
        reference.ReadTextureSettings(settings);
        TextureImporterPlatformSettings platform = reference.GetDefaultPlatformTextureSettings();

        List<Npc> npcs = Build();
        var sb = new StringBuilder();
        AssetDatabase.StartAssetEditing();
        try
        {
            for (int i = from; i < to && i < npcs.Count; i++)
            {
                string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { $"{SpriteRoot}/{npcs[i].Name}" });
                foreach (string guid in guids)
                {
                    var importer = (TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                    importer.SetTextureSettings(settings);
                    importer.SetPlatformTextureSettings(platform);
                    importer.SaveAndReimport();
                }
                sb.AppendLine($"{npcs[i].Name}: {guids.Length} sprites");
            }
        }
        finally
        {
            AssetDatabase.StopAssetEditing();
        }
        return sb.ToString();
    }

    private static void WireSprites(SerializedObject visual, Npc npc)
    {
        foreach (string state in new[] { "idle", "walk" })
        {
            SerializedProperty sequences = visual.FindProperty(state + "Sequences");
            foreach (string direction in Directions)
            {
                SerializedProperty sprites = sequences.FindPropertyRelative(direction).FindPropertyRelative("sprites");
                sprites.arraySize = 4;
                for (int i = 0; i < 4; i++)
                    sprites.GetArrayElementAtIndex(i).objectReferenceValue = LoadSprite(npc, $"{state}_{direction}{i + 1}");
            }
        }
        visual.FindProperty("blinkDown").objectReferenceValue = LoadSprite(npc, "blink_down");
        visual.FindProperty("blinkLeft").objectReferenceValue = LoadSprite(npc, "blink_left");
        visual.FindProperty("blinkRight").objectReferenceValue = LoadSprite(npc, "blink_right");
    }

    // --------------------------------------------------------------- prefabs

    public static string PrefabsA() => AuthorPrefabs(0, 5);
    public static string PrefabsB() => AuthorPrefabs(5, 10);
    public static string PrefabsC() => AuthorPrefabs(10, 15);

    private static string AuthorPrefabs(int from, int to)
    {
        List<Npc> npcs = Build();
        var sb = new StringBuilder();
        var behavior = AssetDatabase.LoadAssetAtPath<NPCInteractionBehaviorSO>(BehaviorPath);
        for (int i = from; i < to && i < npcs.Count; i++)
        {
            Npc npc = npcs[i];
            if (AssetDatabase.LoadAssetAtPath<GameObject>(npc.PrefabPath) == null)
                AssetDatabase.CopyAsset(TemplatePrefab, npc.PrefabPath);

            GameObject root = PrefabUtility.LoadPrefabContents(npc.PrefabPath);
            try
            {
                root.name = npc.Name;
                root.transform.localPosition = Vector3.zero;
                root.transform.localRotation = Quaternion.identity;

                var controller = root.GetComponent<NPCController>();
                var controllerSo = new SerializedObject(controller);
                controllerSo.FindProperty("npcId").stringValue = npc.Id;
                controllerSo.FindProperty("routeSchedule").objectReferenceValue =
                    npc.Routes.Length > 0 ? AssetDatabase.LoadAssetAtPath<NPCRouteScheduleSO>($"{npc.Dir}/RouteSchedule_{npc.Name}.asset") : null;
                controllerSo.FindProperty("interactionBehavior").objectReferenceValue = behavior;
                controllerSo.FindProperty("movementAgent").objectReferenceValue = root.GetComponent<NPCMovementAgent>();
                controllerSo.FindProperty("blackboard").objectReferenceValue = root.GetComponent<NPCStateBlackboard>();
                controllerSo.FindProperty("visual").objectReferenceValue = root.GetComponentInChildren<MeshRendererNPCVisual>(true);
                controllerSo.ApplyModifiedPropertiesWithoutUndo();

                var visualSo = new SerializedObject(root.GetComponentInChildren<MeshRendererNPCVisual>(true));
                visualSo.FindProperty("enableDebugLogs").boolValue = false;
                WireSprites(visualSo, npc);
                visualSo.ApplyModifiedPropertiesWithoutUndo();

                foreach (var old in root.GetComponents<DialogueRotationInteraction>()) UnityEngine.Object.DestroyImmediate(old);
                foreach (var old in root.GetComponents<QuestProgressInteractionBridge>()) UnityEngine.Object.DestroyImmediate(old);
                foreach (var old in root.GetComponents<SequenceOnTrigger>()) UnityEngine.Object.DestroyImmediate(old);
                foreach (var old in root.GetComponents<NPCTimeOfDayPresence>()) UnityEngine.Object.DestroyImmediate(old);

                UnityAction onInteract;
                if (npc.Kind == Kind.Rotating)
                {
                    var interaction = root.AddComponent<DialogueRotationInteraction>();
                    var so = new SerializedObject(interaction);
                    so.FindProperty("rotation").objectReferenceValue = AssetDatabase.LoadAssetAtPath<DialogueRotationSO>($"{npc.Dir}/{npc.Slug}_rotation.asset");
                    so.ApplyModifiedPropertiesWithoutUndo();
                    onInteract = interaction.OnInteract;
                }
                else
                {
                    var bridge = root.AddComponent<QuestProgressInteractionBridge>();
                    var so = new SerializedObject(bridge);
                    so.FindProperty("defaultProfile").objectReferenceValue = AssetDatabase.LoadAssetAtPath<QuestInteractionProfileSO>($"{npc.Dir}/{npc.Slug}_chatter_profile.asset");
                    so.ApplyModifiedPropertiesWithoutUndo();
                    onInteract = bridge.OnInteract;
                }

                if (npc.Kind == Kind.Choice)
                {
                    var trigger = root.AddComponent<SequenceOnTrigger>();
                    var so = new SerializedObject(trigger);
                    so.FindProperty("triggerId").stringValue = TipTriggerId(npc);
                    so.FindProperty("sequence").objectReferenceValue = AssetDatabase.LoadAssetAtPath<SequenceAsset>($"{npc.Dir}/{npc.Slug}_tips_sequence.asset");
                    so.FindProperty("trackId").stringValue = TipTriggerId(npc);
                    so.FindProperty("trackType").intValue = 2;
                    so.FindProperty("contextMode").intValue = 1;
                    so.FindProperty("cancelPolicy").intValue = 2;
                    so.ApplyModifiedPropertiesWithoutUndo();
                }

                Transform interactable = root.transform.Find("Interactable");
                var interactableObject = interactable.GetComponent<InteractableObject>();
                var interactableSo = new SerializedObject(interactableObject);
                interactableSo.FindProperty("onInteracted.m_PersistentCalls.m_Calls").ClearArray();
                interactableSo.ApplyModifiedPropertiesWithoutUndo();
                var eventField = typeof(InteractableObject).GetField("onInteracted", BindingFlags.NonPublic | BindingFlags.Instance);
                var unityEvent = (UnityEvent)eventField.GetValue(interactableObject);
                if (unityEvent == null) { unityEvent = new UnityEvent(); eventField.SetValue(interactableObject, unityEvent); }
                UnityEventTools.AddVoidPersistentListener(unityEvent, onInteract);
                EditorUtility.SetDirty(interactableObject);

                if (npc.Present != All)
                {
                    var presence = root.AddComponent<NPCTimeOfDayPresence>();
                    var so = new SerializedObject(presence);
                    so.FindProperty("presentSegments").intValue = npc.Present;
                    SetObjects(so.FindProperty("interactionObjects"), interactable.gameObject);
                    SetObjects(so.FindProperty("visualObjects"),
                        root.transform.Find("Visual").gameObject, root.transform.Find("Silhouette").gameObject, root.transform.Find("Shadow").gameObject);
                    SetObjects(so.FindProperty("solidColliders"), root.GetComponent<CapsuleCollider>());
                    so.FindProperty("exitWaypointId").stringValue = npc.ExitWaypoint;
                    so.FindProperty("exitTimeoutSeconds").floatValue = npc.ExitTimeout;
                    so.ApplyModifiedPropertiesWithoutUndo();
                }

                PrefabUtility.SaveAsPrefabAsset(root, npc.PrefabPath);
                sb.AppendLine(npc.Name + " prefab ok");
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }
        AssetDatabase.SaveAssets();
        return sb.ToString();
    }

    private static void SetObjects(SerializedProperty array, params UnityEngine.Object[] objects)
    {
        array.arraySize = objects.Length;
        for (int i = 0; i < objects.Length; i++)
            array.GetArrayElementAtIndex(i).objectReferenceValue = objects[i];
    }

    // ---------------------------------------------------------------- scenes

    public static string PlaceLoomville() => Place(LoomvilleScene);
    public static string PlaceLink1() => Place(Link1Scene);

    private static string Place(string scenePath)
    {
        Scene scene = SceneManager.GetActiveScene();
        if (scene.path != scenePath)
            return "Open " + scenePath + " first (active scene is '" + scene.path + "').";

        var sb = new StringBuilder();
        List<Npc> npcs = Build().Where(n => n.Scene == scenePath).ToList();

        GameObject npcRoot = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "NPCs");
        if (npcRoot == null)
        {
            npcRoot = new GameObject("NPCs");
            SceneManager.MoveGameObjectToScene(npcRoot, scene);
            sb.AppendLine("created root NPCs");
        }
        Transform waypointRoot = npcRoot.transform.Find("Waypoints");
        if (waypointRoot == null)
        {
            waypointRoot = new GameObject("Waypoints").transform;
            waypointRoot.SetParent(npcRoot.transform, false);
            sb.AppendLine("created NPCs/Waypoints");
        }

        // Remove earlier output of this script.
        foreach (var marker in waypointRoot.GetComponentsInChildren<NPCWaypointMarker>(true))
            if (marker.WaypointId.StartsWith("tip_")) UnityEngine.Object.DestroyImmediate(marker.gameObject);
        foreach (var controller in npcRoot.GetComponentsInChildren<NPCController>(true))
            if (npcs.Any(n => n.Id == controller.NPCId)) UnityEngine.Object.DestroyImmediate(controller.gameObject);
        Transform oldDig = npcRoot.transform.Find("DigSpot_GravekeepersCousin");
        if (oldDig != null) UnityEngine.Object.DestroyImmediate(oldDig.gameObject);

        var positions = new Dictionary<string, Vector3>();
        foreach (Npc npc in npcs)
        {
            foreach (Wp wp in npc.Waypoints)
            {
                if (positions.ContainsKey(wp.Id)) continue;
                Vector3 pos = Snap(wp.Pos, wp.Id, sb, out float edge);
                positions[wp.Id] = pos;
                var go = new GameObject("waypoint_" + wp.Id);
                go.transform.SetParent(waypointRoot, false);
                go.transform.position = pos;
                var marker = go.AddComponent<NPCWaypointMarker>();
                var so = new SerializedObject(marker);
                so.FindProperty("waypointId").stringValue = wp.Id;
                so.ApplyModifiedPropertiesWithoutUndo();
                sb.AppendLine($"  wp {wp.Id} {pos:F2} edge={edge:F1}");
            }
        }

        foreach (Npc npc in npcs)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(npc.PrefabPath);
            var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, npcRoot.transform);
            Vector3 spawn = Snap(npc.Spawn, npc.Name + " spawn", sb, out float spawnEdge);
            instance.transform.position = spawn;
            instance.transform.rotation = Quaternion.Euler(0f, npc.Yaw, 0f);
            sb.AppendLine($"{npc.Name} at {spawn:F2} yaw={npc.Yaw} edge={spawnEdge:F1} solids=[{string.Join(",", Solids(spawn))}]");

            foreach (RouteDef route in npc.Routes)
            {
                Vector3 previous = spawn;
                for (int i = 0; i <= route.Nodes.Length; i++)
                {
                    Vector3 next = positions[route.Nodes[i % route.Nodes.Length]];
                    CheckPath(previous, next, $"{npc.Name} {route.Suffix} leg {i}", sb);
                    previous = next;
                }
            }
            if (!string.IsNullOrEmpty(npc.ExitWaypoint))
            {
                foreach (Wp wp in npc.Waypoints.Where(w => w.Id != npc.ExitWaypoint))
                    CheckPath(positions[wp.Id], positions[npc.ExitWaypoint], $"{npc.Name} exit from {wp.Id}", sb);
                CheckPath(spawn, positions[npc.ExitWaypoint], $"{npc.Name} exit from spawn", sb);
            }
        }

        if (scenePath == Link1Scene)
        {
            var dig = new GameObject("DigSpot_GravekeepersCousin");
            dig.transform.SetParent(npcRoot.transform, false);
            dig.transform.position = Snap(new Vector3(354.5f, -16.2f, 230f), "dig spot", sb, out _);
            sb.AppendLine($"dig spot marker at {dig.transform.position:F2}");
        }

        EditorSceneManager.MarkSceneDirty(scene);
        bool saved = EditorSceneManager.SaveScene(scene);
        sb.AppendLine("saved=" + saved);
        File.WriteAllText("Temp/tipnpc_place_" + scene.name + ".txt", sb.ToString());
        return sb.ToString();
    }

    private static Vector3 Snap(Vector3 pos, string label, StringBuilder sb, out float edge)
    {
        edge = -1f;
        if (!NavMesh.SamplePosition(pos, out NavMeshHit hit, 1.5f, NavMesh.AllAreas))
        {
            sb.AppendLine($"!! NO NAVMESH for {label} at {pos:F1}");
            return pos;
        }
        if (NavMesh.FindClosestEdge(hit.position, out NavMeshHit edgeHit, NavMesh.AllAreas))
            edge = edgeHit.distance;
        if (new Vector2(hit.position.x - pos.x, hit.position.z - pos.z).magnitude > 0.5f)
            sb.AppendLine($"!! {label} snapped {pos:F1} -> {hit.position:F1}");
        return hit.position;
    }

    private static void CheckPath(Vector3 from, Vector3 to, string label, StringBuilder sb)
    {
        var path = new NavMeshPath();
        NavMesh.CalculatePath(from, to, NavMesh.AllAreas, path);
        float length = 0f;
        for (int i = 1; i < path.corners.Length; i++) length += Vector3.Distance(path.corners[i - 1], path.corners[i]);
        float direct = Vector3.Distance(from, to);
        if (path.status != NavMeshPathStatus.PathComplete)
            sb.AppendLine($"!! {label}: {path.status}");
        else if (direct > 0.5f && length > direct * 1.8f)
            sb.AppendLine($"?? {label}: detour {length:F0} vs {direct:F0}");
    }

    private static IEnumerable<string> Solids(Vector3 pos)
    {
        return Physics.OverlapCapsule(pos + Vector3.up * 1.4f, pos + Vector3.up * 2f, 1.35f, ~0, QueryTriggerInteraction.Ignore)
            .Select(c => c.name).Distinct();
    }
}
