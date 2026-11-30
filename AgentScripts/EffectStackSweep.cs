using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;

/// <summary>
/// How many effect arrows does a HUD card show at once? Runs AI-vs-AI 2v2 battles (Aggressive vs
/// UtilityStatus, sides alternated) and, after every turn, counts the chips each active Chainling would show
/// (CombatEffectChipFormatter.BuildChips, the same list the HUD binds). Legacy (shipped default) and
/// Signature chemistry run on the same seeds.
/// Runs in batches so each call fits the pipeline's 5 s budget; totals accumulate in Temp/.
/// Run with: unity command run_script --file AgentScripts/EffectStackSweep.cs --entry EffectStackSweep.Batch
/// (repeat until it reports done), then --entry EffectStackSweep.Report. Reset with --entry EffectStackSweep.Reset.
/// </summary>
public static class EffectStackSweep
{
    private const int Battles = 400;
    private const int BatchSize = 25;
    private const int Stars = 3;
    private const int MaxTurns = 40;
    private const int MaxBucket = 10;
    private const string StatePath = "Temp/effect_stack_sweep_state.txt";
    private static readonly string[] Modes = { "Legacy", "Signature" };

    private sealed class ModeTally
    {
        // samples[n] = chainling-turns showing n chips (n capped at MaxBucket).
        public long[] samples = new long[MaxBucket + 1];
        // battles where some chainling reached >= 4 / >= 5 chips at least once.
        public int battles, reached4, reached5;
        // chip kinds present in 4+ stacks.
        public Dictionary<string, long> kindsIn4Plus = new Dictionary<string, long>();
    }

    public static string Reset()
    {
        if (File.Exists(StatePath))
            File.Delete(StatePath);
        return "reset";
    }

    public static string Batch()
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        int next = 0;
        var tallies = Load(ref next);
        if (next >= Battles)
            return $"done ({next}/{Battles})";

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

        var configs = new Dictionary<string, CombatResolverConfigSO>();
        foreach (string mode in Modes)
        {
            var config = UnityEngine.Object.Instantiate(baseConfig);
            config.chemistryOutputMode = mode == "Signature" ? ChemistryOutputMode.Signature : ChemistryOutputMode.Legacy;
            configs[mode] = config;
        }

        int end = Math.Min(Battles, next + BatchSize);
        try
        {
            for (int b = next; b < end; b++)
            {
                int seed = 7300 + b;
                var pick = new System.Random(seed);
                List<SpeciesDefinitionSO> party0 = Pick(roster, pick, 3);
                List<SpeciesDefinitionSO> party1 = Pick(roster, pick, 3);
                bool aggressiveFirst = (b & 1) == 0;
                foreach (string mode in Modes)
                    RunBattle(configs[mode], seed, party0, party1, aggressiveFirst, speciesDb, moveDb, catalog, matrix, modifiers, tallies[mode]);
            }
        }
        finally
        {
            AIChemistryContext.Clear();
            foreach (var config in configs.Values)
                UnityEngine.Object.DestroyImmediate(config);
        }

        Save(end, tallies);
        return $"battles {end}/{Battles} ({watch.ElapsedMilliseconds} ms this batch)";
    }

    public static string Report()
    {
        int next = 0;
        var tallies = Load(ref next);
        var sb = new StringBuilder();
        sb.AppendLine($"Effect arrows per active Chainling, sampled after every turn. {next} paired 2v2 battles, {Stars}-star parties, Aggressive vs UtilityStatus AI.");
        foreach (string mode in Modes)
        {
            ModeTally t = tallies[mode];
            long total = t.samples.Sum();
            if (total == 0)
                continue;
            sb.AppendLine($"[{mode}] chainling-turns: {total}");
            long atLeast4 = 0, atLeast5 = 0;
            for (int n = 0; n <= MaxBucket; n++)
            {
                if (n >= 4) atLeast4 += t.samples[n];
                if (n >= 5) atLeast5 += t.samples[n];
                if (t.samples[n] > 0)
                    sb.AppendLine($"  {(n == MaxBucket ? n + "+" : n.ToString()),3}: {Pct(t.samples[n], total),6}");
            }
            sb.AppendLine($"  >=4 chips: {Pct(atLeast4, total)} of chainling-turns; battles reaching 4+: {Pct(t.reached4, t.battles)}, 5+: {Pct(t.reached5, t.battles)}");
            long kindTotal = t.kindsIn4Plus.Values.Sum();
            if (kindTotal > 0)
                sb.AppendLine("  chips in 4+ stacks: " + string.Join(", ",
                    t.kindsIn4Plus.OrderByDescending(p => p.Value).Select(p => $"{p.Key} {Pct(p.Value, kindTotal)}")));
        }
        return sb.ToString();
    }

    private static string Pct(long part, long whole) => whole <= 0 ? "-" : (100.0 * part / whole).ToString("0.0") + "%";

    private static void RunBattle(
        CombatResolverConfigSO config, int seed,
        List<SpeciesDefinitionSO> party0, List<SpeciesDefinitionSO> party1, bool aggressiveFirst,
        SpeciesDatabaseSO speciesDb, MoveDatabaseSO moveDb, StatusCatalogSO catalog,
        TypeChemistryMatrixSO matrix, ModifierCatalogSO modifiers, ModeTally tally)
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

        int peak = 0;
        for (int t = 0; t < MaxTurns && state.isActive; t++)
        {
            resolver.ExecuteTurnWithAI(state, ai0, ai1);
            foreach (TeamState team in new[] { team0, team1 })
            {
                foreach (ChainlingInstance c in team.GetActiveChainlings())
                {
                    List<CombatEffectChip> chips = CombatEffectChipFormatter.BuildChips(c, config.chemistryOutputMode);
                    int n = chips.Count;
                    tally.samples[Math.Min(n, MaxBucket)]++;
                    peak = Math.Max(peak, n);
                    if (n < 4)
                        continue;
                    foreach (CombatEffectChip chip in chips)
                    {
                        string kind = chip.kind.ToString();
                        tally.kindsIn4Plus.TryGetValue(kind, out long count);
                        tally.kindsIn4Plus[kind] = count + 1;
                    }
                }
            }
        }

        tally.battles++;
        if (peak >= 4) tally.reached4++;
        if (peak >= 5) tally.reached5++;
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

    // State file: "next=N" then one line per mode: mode|battles|reached4|reached5|s0,s1,...|kind:count;kind:count
    private static Dictionary<string, ModeTally> Load(ref int next)
    {
        var tallies = Modes.ToDictionary(m => m, m => new ModeTally());
        if (!File.Exists(StatePath))
            return tallies;
        foreach (string line in File.ReadAllLines(StatePath))
        {
            if (line.StartsWith("next=", StringComparison.Ordinal))
            {
                next = int.Parse(line.Substring(5));
                continue;
            }
            string[] parts = line.Split('|');
            if (parts.Length < 5 || !tallies.TryGetValue(parts[0], out ModeTally t))
                continue;
            t.battles = int.Parse(parts[1]);
            t.reached4 = int.Parse(parts[2]);
            t.reached5 = int.Parse(parts[3]);
            t.samples = parts[4].Split(',').Select(long.Parse).ToArray();
            if (parts.Length > 5 && parts[5].Length > 0)
            {
                foreach (string pair in parts[5].Split(';'))
                {
                    string[] kv = pair.Split(':');
                    t.kindsIn4Plus[kv[0]] = long.Parse(kv[1]);
                }
            }
        }
        return tallies;
    }

    private static void Save(int next, Dictionary<string, ModeTally> tallies)
    {
        var lines = new List<string> { "next=" + next };
        foreach (var pair in tallies)
        {
            ModeTally t = pair.Value;
            lines.Add(string.Join("|", pair.Key, t.battles, t.reached4, t.reached5, string.Join(",", t.samples),
                string.Join(";", t.kindsIn4Plus.Select(k => k.Key + ":" + k.Value))));
        }
        File.WriteAllLines(StatePath, lines);
    }
}
