using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Legacy vs Signature chemistry 2v2 sweep (STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3 §9, phase 3 gate).
/// Paired battles: the same seed, parties, and AIs run once per chart. Both runs use the
/// chemistry-aware AI so the only difference is the chart and its bodies.
/// Run with: unity command run_script --file AgentScripts/StatusStreamlineSweep.cs --entry StatusStreamlineSweep.Main
/// Results: Temp/status_streamline_sweep.txt
/// </summary>
public static class StatusStreamlineSweep
{
    private const int Battles = 1200;
    private const int Stars = 3;
    private const int MaxTurns = 40;
    private const string OutputPath = "Temp/status_streamline_sweep.txt";

    public static string Main()
    {
        EditorApplication.delayCall += Run;
        return $"queued {Battles} paired battles -> {OutputPath}";
    }

    private sealed class ModeStats
    {
        public int team0Wins, team1Wins, draws, turnsTotal, battles, earlyKoBattles, firstKoTurnTotal, firstKoCount;
        public readonly Dictionary<string, int[]> species = new Dictionary<string, int[]>();
        public readonly Dictionary<ChainlingType, int[]> types = new Dictionary<ChainlingType, int[]>();
        public readonly Dictionary<StatusId, int> reactions = new Dictionary<StatusId, int>();
        public int surges;
    }

    private static void Run()
    {
        var sb = new StringBuilder();
        try
        {
            var speciesDb = AssetDatabase.LoadAssetAtPath<SpeciesDatabaseSO>("Assets/Data/Combat/ChainlingSpecies/Database/SpeciesDatabase.asset");
            var moveDb = AssetDatabase.LoadAssetAtPath<MoveDatabaseSO>("Assets/Data/Combat/Moves/Database/MoveDatabase.asset");
            var catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>("Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset");
            var matrix = AssetDatabase.LoadAssetAtPath<TypeChemistryMatrixSO>("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset");
            var modifiers = AssetDatabase.LoadAssetAtPath<ModifierCatalogSO>("Assets/Data/Combat/Modifiers/Catalog/ModifierCatalog.asset");
            var baseConfig = AssetDatabase.LoadAssetAtPath<CombatResolverConfigSO>("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset");
            speciesDb.BuildLookup();
            moveDb.BuildLookup();
            catalog.BuildLookup();

            var roster = speciesDb.species
                .Where(s => s != null && s.learnableMoves != null && s.learnableMoves.Count > 0 && !string.IsNullOrEmpty(s.speciesId))
                .ToList();

            var legacy = UnityEngine.Object.Instantiate(baseConfig);
            legacy.chemistryOutputMode = ChemistryOutputMode.Legacy;
            var signature = UnityEngine.Object.Instantiate(baseConfig);
            signature.chemistryOutputMode = ChemistryOutputMode.Signature;

            var chain = UnityEngine.Object.Instantiate(baseConfig);
            chain.chemistryOutputMode = ChemistryOutputMode.Signature;
            chain.enableChainMarks = true;

            var runs = new List<(string label, CombatResolverConfigSO config)>
            {
                ("Legacy", legacy),
                ("Signature", signature),
                ("Signature+ChainMarks", chain),
            };
            var stats = new Dictionary<string, ModeStats>();
            foreach (var run in runs)
                stats[run.label] = new ModeStats();

            for (int b = 0; b < Battles; b++)
            {
                int seed = 9100 + b;
                var pick = new System.Random(seed);
                List<SpeciesDefinitionSO> party0 = Pick(roster, pick, 3);
                List<SpeciesDefinitionSO> party1 = Pick(roster, pick, 3);
                bool aggressiveFirst = (b & 1) == 0;
                foreach (var run in runs)
                    RunBattle(run.config, seed, party0, party1, aggressiveFirst, speciesDb, moveDb, catalog, matrix, modifiers, stats[run.label]);
            }

            AIChemistryContext.Clear();
            Report(sb, stats, roster);
            UnityEngine.Object.DestroyImmediate(legacy);
            UnityEngine.Object.DestroyImmediate(signature);
            UnityEngine.Object.DestroyImmediate(chain);
        }
        catch (Exception ex)
        {
            sb.AppendLine("SWEEP FAILED: " + ex);
        }

        File.WriteAllText(OutputPath, sb.ToString());
        Debug.Log($"[StatusStreamlineSweep] wrote {OutputPath}");
    }

    private static List<SpeciesDefinitionSO> Pick(List<SpeciesDefinitionSO> roster, System.Random rng, int count)
    {
        var pool = new List<SpeciesDefinitionSO>(roster);
        var picked = new List<SpeciesDefinitionSO>(count);
        for (int i = 0; i < count && pool.Count > 0; i++)
        {
            int index = rng.Next(pool.Count);
            picked.Add(pool[index]);
            pool.RemoveAt(index);
        }
        return picked;
    }

    private static PartySnapshot Party(string name, List<SpeciesDefinitionSO> species)
    {
        var party = new PartySnapshot { teamName = name, chainlings = new List<ChainlingSnapshot>() };
        foreach (SpeciesDefinitionSO s in species)
        {
            party.chainlings.Add(new ChainlingSnapshot
            {
                speciesId = s.speciesId,
                displayName = s.displayName,
                stars = Stars,
                rebirthCount = 1,
                ivs = new[] { 0, 0, 0, 0, 0, 0 },
                moveIds = s.learnableMoves.Where(m => m != null).Select(m => m.moveId).ToList(),
            });
        }
        return party;
    }

    private static void RunBattle(
        CombatResolverConfigSO config, int seed,
        List<SpeciesDefinitionSO> party0, List<SpeciesDefinitionSO> party1, bool aggressiveFirst,
        SpeciesDatabaseSO speciesDb, MoveDatabaseSO moveDb, StatusCatalogSO catalog,
        TypeChemistryMatrixSO matrix, ModifierCatalogSO modifiers, ModeStats stats)
    {
        var rng = new CombatRng(seed);
        TeamState team0 = RosterSlotUtility.BuildTeamFromParty(0, Party("A", party0), speciesDb, moveDb, seed, rng, modifiers);
        TeamState team1 = RosterSlotUtility.BuildTeamFromParty(1, Party("B", party1), speciesDb, moveDb, seed, rng, modifiers);
        RosterSlotUtility.ApplyFullHeal(team0);
        RosterSlotUtility.ApplyFullHeal(team1);

        var resolver = new CombatResolver(matrix, catalog, seed, true, modifiers, config);
        AIChemistryContext.Set(resolver.Chemistry);
        CombatState state = resolver.InitializeBattle(team0, team1);
        ICombatAI ai0 = aggressiveFirst ? new AggressiveAI() : (ICombatAI)new UtilityStatusAI();
        ICombatAI ai1 = aggressiveFirst ? new UtilityStatusAI() : (ICombatAI)new AggressiveAI();

        int firstKoTurn = -1;
        int turns = 0;
        int alive = CountAlive(team0) + CountAlive(team1);
        for (int t = 0; t < MaxTurns && state.isActive; t++)
        {
            resolver.ExecuteTurnWithAI(state, ai0, ai1);
            turns++;
            int nowAlive = CountAlive(team0) + CountAlive(team1);
            if (firstKoTurn < 0 && nowAlive < alive)
                firstKoTurn = turns;
            alive = nowAlive;
        }

        stats.battles++;
        stats.turnsTotal += turns;
        if (firstKoTurn > 0)
        {
            stats.firstKoTurnTotal += firstKoTurn;
            stats.firstKoCount++;
            if (firstKoTurn <= 2)
                stats.earlyKoBattles++;
        }

        int winner = state.isActive ? -1 : state.winnerTeamIndex;
        if (winner == 0) stats.team0Wins++;
        else if (winner == 1) stats.team1Wins++;
        else stats.draws++;

        Tally(stats, team0, winner == 0);
        Tally(stats, team1, winner == 1);

        foreach (CombatEvent evt in resolver.Log.Events)
        {
            if (evt.eventType == CombatEventType.SystemMessage && evt.message != null && evt.message.StartsWith("Surge!"))
                stats.surges++;
            if (evt.eventType != CombatEventType.ChemistryStatusApplied)
                continue;
            stats.reactions.TryGetValue(evt.statusId, out int count);
            stats.reactions[evt.statusId] = count + 1;
        }
    }

    private static int CountAlive(TeamState team)
    {
        int alive = 0;
        foreach (ChainlingInstance c in team.chainlings)
            if (c != null && c.isAlive) alive++;
        return alive;
    }

    private static void Tally(ModeStats stats, TeamState team, bool won)
    {
        foreach (ChainlingInstance c in team.chainlings)
        {
            if (c == null)
                continue;
            if (!stats.species.TryGetValue(c.speciesId, out int[] s))
                stats.species[c.speciesId] = s = new int[2];
            s[0]++;
            if (won) s[1]++;
            if (!stats.types.TryGetValue(c.primaryType, out int[] t))
                stats.types[c.primaryType] = t = new int[2];
            t[0]++;
            if (won) t[1]++;
        }
    }

    private static void Report(StringBuilder sb, Dictionary<string, ModeStats> stats, List<SpeciesDefinitionSO> roster)
    {
        ModeStats l = stats["Legacy"];
        ModeStats s = stats["Signature"];
        sb.AppendLine($"battles per mode {Battles}, stars {Stars}, rebirth 1 (full 5-move pools), Aggressive vs Utility alternating seats");
        foreach (var pair in stats)
        {
            ModeStats m = pair.Value;
            sb.AppendLine($"{pair.Key}: team0 {m.team0Wins} team1 {m.team1Wins} draws {m.draws} | avg turns {m.turnsTotal / (float)Math.Max(1, m.battles):0.00} " +
                          $"| first KO avg turn {m.firstKoTurnTotal / (float)Math.Max(1, m.firstKoCount):0.00} | KO by turn 2 in {100f * m.earlyKoBattles / Math.Max(1, m.battles):0.0}% of battles | surges {m.surges}");
        }

        sb.AppendLine();
        sb.AppendLine("type | legacy win% | signature win% | delta");
        foreach (ChainlingType type in l.types.Keys.Union(s.types.Keys).OrderBy(t => t.ToString()))
        {
            float lw = Rate(l.types, type), sw = Rate(s.types, type);
            sb.AppendLine($"{type} | {lw:0.0} | {sw:0.0} | {sw - lw:+0.0;-0.0;0.0}");
        }

        sb.AppendLine();
        sb.AppendLine("species | type | legacy win% | signature win% | delta | appearances");
        foreach (SpeciesDefinitionSO sp in roster.OrderBy(x => x.speciesId))
        {
            float lw = Rate(l.species, sp.speciesId), sw = Rate(s.species, sp.speciesId);
            int n = l.species.TryGetValue(sp.speciesId, out int[] a) ? a[0] : 0;
            sb.AppendLine($"{sp.speciesId} | {sp.primaryType} | {lw:0.0} | {sw:0.0} | {sw - lw:+0.0;-0.0;0.0} | {n}");
        }

        sb.AppendLine();
        sb.AppendLine("reaction applications (legacy / signature)");
        foreach (StatusId id in l.reactions.Keys.Union(s.reactions.Keys).OrderBy(x => x.ToString()))
        {
            l.reactions.TryGetValue(id, out int lc);
            s.reactions.TryGetValue(id, out int sc);
            sb.AppendLine($"{id} | {lc} | {sc}");
        }
    }

    private static float Rate<T>(Dictionary<T, int[]> table, T key)
    {
        return table.TryGetValue(key, out int[] v) && v[0] > 0 ? 100f * v[1] / v[0] : 0f;
    }
}
