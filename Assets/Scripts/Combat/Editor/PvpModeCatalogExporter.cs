using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Editor
{
    /// <summary>
    /// Writes the PvP mode catalog to the edge functions (pvp_modes.generated.ts), next to the
    /// CombatServerTablesExporter tables. Deploy the pvp_* functions and get_pvp_config afterwards.
    /// </summary>
    public static class PvpModeCatalogExporter
    {
        private const string SharedRelativePath = "Supabase/functions/_shared";
        private const string NestedSharedRelativePath = "Supabase/supabase/functions/_shared";
        private const string CatalogAssetPath = "Assets/Resources/" + PvpModeCatalogSO.ResourcesPath + ".asset";
        private const string ModesFolder = "Assets/Data/Combat/PvP/Modes";
        private const string CasualModePath = ModesFolder + "/PvpMode_Casual.asset";
        private const string CasualRulesetPath = "Assets/Data/Combat/Config/Ruleset_PvP_Casual.asset";
        private const string SpeciesDatabasePath = "Assets/Data/Combat/ChainlingSpecies/Database/SpeciesDatabase.asset";
        private const string MoveDatabasePath = "Assets/Data/Combat/Moves/Database/MoveDatabase.asset";

        [MenuItem("Tools/Chainbound/PvP/Export Mode Catalog", priority = 350)]
        public static void Export()
        {
            PvpModeCatalogSO catalog = AssetDatabase.LoadAssetAtPath<PvpModeCatalogSO>(CatalogAssetPath);
            if (!TryExport(catalog, out string message))
            {
                Debug.LogError($"[PvpModeCatalogExporter] {message}");
                return;
            }
            Debug.Log($"[PvpModeCatalogExporter] {message}");
        }

        public static bool TryExport(PvpModeCatalogSO catalog, out string message)
        {
            List<string> problems = PvpModeCatalogExport.Problems(catalog);
            if (problems.Count > 0)
            {
                message = "Export stopped. Fix these first:\n- " + string.Join("\n- ", problems);
                return false;
            }

            string text = PvpModeCatalogExport.Build(catalog);
            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
            string[] roots =
            {
                Path.Combine(projectRoot, SharedRelativePath),
                Path.Combine(projectRoot, NestedSharedRelativePath),
            };
            int written = 0;
            for (int i = 0; i < roots.Length; i++)
            {
                if (i > 0 && !Directory.Exists(roots[i]))
                    continue;
                Directory.CreateDirectory(roots[i]);
                File.WriteAllText(Path.Combine(roots[i], PvpModeCatalogExport.FileName), text, new UTF8Encoding(false));
                written++;
            }

            int modeCount = catalog.modes != null ? catalog.modes.Count : 0;
            message = $"Exported {modeCount} modes to {written} {PvpModeCatalogExport.FileName} file(s). Deploy get_pvp_config and the pvp_* functions.";
            return true;
        }

        /// <summary>Creates the catalog and its Casual mode if they are missing. Leaves existing assets alone.</summary>
        [MenuItem("Tools/Chainbound/PvP/Create Mode Catalog", priority = 351)]
        public static void CreateDefaultCatalog()
        {
            EnsureFolder(ModesFolder);
            EnsureFolder(Path.GetDirectoryName(CatalogAssetPath)?.Replace('\\', '/'));

            CombatRulesetSO casualRuleset = AssetDatabase.LoadAssetAtPath<CombatRulesetSO>(CasualRulesetPath);
            PvpModeDefinitionSO casual = AssetDatabase.LoadAssetAtPath<PvpModeDefinitionSO>(CasualModePath);
            if (casual == null)
            {
                casual = ScriptableObject.CreateInstance<PvpModeDefinitionSO>();
                casual.modeId = PvpModeDefinition.CasualModeId;
                casual.displayName = "Casual";
                casual.description = "Open battles. Any one to three chainlings. No rating.";
                casual.kind = PvpModeKind.Casual;
                casual.ruleset = casualRuleset;
                AssetDatabase.CreateAsset(casual, CasualModePath);
            }

            PvpModeCatalogSO catalog = AssetDatabase.LoadAssetAtPath<PvpModeCatalogSO>(CatalogAssetPath);
            if (catalog == null)
            {
                catalog = ScriptableObject.CreateInstance<PvpModeCatalogSO>();
                catalog.modes.Add(casual);
                if (casualRuleset != null)
                    catalog.rulesets.Add(casualRuleset);
                catalog.speciesDatabase = AssetDatabase.LoadAssetAtPath<SpeciesDatabaseSO>(SpeciesDatabasePath);
                catalog.moveDatabase = AssetDatabase.LoadAssetAtPath<MoveDatabaseSO>(MoveDatabasePath);
                AssetDatabase.CreateAsset(catalog, CatalogAssetPath);
            }

            AssetDatabase.SaveAssets();
            Selection.activeObject = catalog;
            Debug.Log($"[PvpModeCatalogExporter] Mode catalog ready at {CatalogAssetPath}.");
        }

        private static void EnsureFolder(string path)
        {
            if (string.IsNullOrEmpty(path) || AssetDatabase.IsValidFolder(path))
                return;
            string parent = Path.GetDirectoryName(path)?.Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }
    }
}
