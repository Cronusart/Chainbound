using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Chainbound.Combat.Editor
{
    /// <summary>
    /// Derives <see cref="PvpBuildStamp"/> from content instead of a hand-typed constant (M0.3 B1).
    /// The hash covers every serialized gameplay field of the casual ruleset and the databases the
    /// battle scene reads, following references between them, plus the resolver source text.
    /// Art references are recorded only as present or absent, so swapping a sprite or VFX does
    /// not split pairing. The Editor uses the live value; player builds ship a Resources copy.
    /// </summary>
    [InitializeOnLoad]
    public static class PvpBuildStampGenerator
    {
        public const string ResourceAssetPath = "Assets/Resources/Combat/PvpBuildStamp.txt";
        private const int StampVersion = 1;

        // Ruleset_PvP_Casual, then the databases on the Combat2_TestHarness CombatBattleController.
        private static readonly string[] RootGuids =
        {
            "e7b21c94a0d64f5bb3e8c1a7d6094f52", // Data/Combat/Config/Ruleset_PvP_Casual.asset
            "d112e1ae5104c074285be2f6993c1978", // Data/Combat/Moves/Database/MoveDatabase.asset
            "30d36b2ab437f37498a64868dc46ed1c", // Data/Combat/ChainlingSpecies/Database/SpeciesDatabase.asset
            "55cb3a889f16cf04ab896f1443e68fc9", // Data/Combat/StatusDef/Catalog/StatusCatalog.asset
            "4454047a7d6059443a032ad59311138f", // Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset
            "f8475b9d2d5a7414cb9f13e13066f135", // Data/Combat/Modifiers/Catalog/ModifierCatalog 1.asset (PvP parties carry modifiers)
        };

        // Resolver build: the code that decides a battle. Normalized to LF before hashing.
        private static readonly string[] ResolverSourceRoots =
        {
            "Assets/Scripts/Combat/Core",
            "Assets/Scripts/Combat/Runtime/Data",
            "Assets/Scripts/Combat/Runtime/Engine",
            "Assets/Scripts/Combat/Runtime/ScriptableObjects",
            "Assets/Scripts/Combat/Runtime/Services",
        };

        private static readonly Type[] DataTypes =
        {
            typeof(CombatRulesetSO),
            typeof(CombatResolverConfigSO),
            typeof(ModifierBalanceOverlaySO),
            typeof(TypeChemistryMatrixSO),
            typeof(StatusCatalogSO),
            typeof(StatusDefinitionSO),
            typeof(MoveDatabaseSO),
            typeof(MoveDefinitionSO),
            typeof(SpeciesDatabaseSO),
            typeof(SpeciesDefinitionSO),
            typeof(ModifierCatalogSO),
            typeof(ModifierDefinitionSO),
        };

        private static readonly HashSet<string> SkippedRootFields = new HashSet<string>(StringComparer.Ordinal)
        {
            "m_ObjectHideFlags",
            "m_CorrespondingSourceObject",
            "m_PrefabInstance",
            "m_PrefabAsset",
            "m_GameObject",
            "m_Enabled",
            "m_EditorHideFlags",
            "m_Script",
            "m_Name",
            "m_EditorClassIdentifier",
        };

        private static string cached;

        static PvpBuildStampGenerator()
        {
            PvpBuildStamp.EditorContentHash = GetCached;
        }

        /// <summary>Live stamp, cached until a combat data or script asset changes.</summary>
        public static string GetCached()
        {
            if (cached == null)
                cached = Compute();
            return cached;
        }

        public static void Invalidate()
        {
            cached = null;
        }

        /// <summary>Uncached content hash of the current tree.</summary>
        public static string Compute()
        {
            var sb = new StringBuilder(64 * 1024);
            sb.Append("pvpstamp|v=").Append(StampVersion);
            sb.Append("|unity=").Append(Application.unityVersion);
            AppendData(sb);
            AppendResolverSource(sb);
            return BalanceConfigHashUtility.HashUtf8(sb.ToString());
        }

        /// <summary>Writes the Resources copy a player build ships. Returns the stamp.</summary>
        public static string WriteResource()
        {
            Invalidate();
            string stamp = GetCached();
            string fullPath = Path.GetFullPath(ResourceAssetPath);
            string existing = File.Exists(fullPath) ? File.ReadAllText(fullPath).Trim() : string.Empty;
            if (!string.Equals(existing, stamp, StringComparison.Ordinal))
            {
                Directory.CreateDirectory(Path.GetDirectoryName(fullPath));
                File.WriteAllText(fullPath, stamp + "\n", new UTF8Encoding(false));
                AssetDatabase.ImportAsset(ResourceAssetPath, ImportAssetOptions.ForceUpdate);
            }

            return stamp;
        }

        [MenuItem("Chainbound/PvP/Refresh Build Stamp")]
        private static void RefreshFromMenu()
        {
            Debug.Log("[PvPMatch] Build stamp " + WriteResource());
        }

        private static void AppendData(StringBuilder sb)
        {
            var found = new Dictionary<string, UnityEngine.Object>(StringComparer.Ordinal);
            var pending = new Queue<UnityEngine.Object>();
            for (int i = 0; i < RootGuids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(RootGuids[i]);
                UnityEngine.Object root = string.IsNullOrEmpty(path) ? null : AssetDatabase.LoadMainAssetAtPath(path);
                if (root == null || !IsDataType(root))
                {
                    sb.Append("|missing=").Append(RootGuids[i]);
                    continue;
                }

                Enqueue(root, found, pending);
            }

            while (pending.Count > 0)
            {
                UnityEngine.Object current = pending.Dequeue();
                using (var so = new SerializedObject(current))
                {
                    SerializedProperty it = so.GetIterator();
                    while (it.Next(true))
                    {
                        if (it.propertyType != SerializedPropertyType.ObjectReference)
                            continue;
                        UnityEngine.Object target = it.objectReferenceValue;
                        if (target != null && IsDataType(target))
                            Enqueue(target, found, pending);
                    }
                }
            }

            var keys = new List<string>(found.Keys);
            keys.Sort(StringComparer.Ordinal);
            for (int i = 0; i < keys.Count; i++)
            {
                UnityEngine.Object asset = found[keys[i]];
                sb.Append("|asset=").Append(keys[i])
                    .Append(':').Append(asset.GetType().Name)
                    .Append(':').Append(HashFields(asset));
            }
        }

        private static void Enqueue(
            UnityEngine.Object asset,
            Dictionary<string, UnityEngine.Object> found,
            Queue<UnityEngine.Object> pending)
        {
            string key = AssetKey(asset);
            if (key == null || found.ContainsKey(key))
                return;
            found.Add(key, asset);
            pending.Enqueue(asset);
        }

        private static string HashFields(UnityEngine.Object asset)
        {
            var sb = new StringBuilder(2048);
            using (var so = new SerializedObject(asset))
            {
                SerializedProperty it = so.GetIterator();
                bool enterChildren = true;
                while (it.Next(enterChildren))
                {
                    enterChildren = true;
                    if (it.depth == 0 && SkippedRootFields.Contains(it.name))
                    {
                        enterChildren = false;
                        continue;
                    }

                    sb.Append('|').Append(it.propertyPath).Append('=');
                    switch (it.propertyType)
                    {
                        case SerializedPropertyType.Integer:
                        case SerializedPropertyType.LayerMask:
                        case SerializedPropertyType.Character:
                            sb.Append(it.longValue.ToString(CultureInfo.InvariantCulture));
                            break;
                        case SerializedPropertyType.Enum:
                        case SerializedPropertyType.ArraySize:
                            sb.Append(it.intValue.ToString(CultureInfo.InvariantCulture));
                            break;
                        case SerializedPropertyType.Boolean:
                            sb.Append(it.boolValue ? '1' : '0');
                            break;
                        case SerializedPropertyType.Float:
                            sb.Append(it.doubleValue.ToString("R", CultureInfo.InvariantCulture));
                            break;
                        case SerializedPropertyType.String:
                            sb.Append(it.stringValue ?? string.Empty);
                            enterChildren = false;
                            break;
                        case SerializedPropertyType.ObjectReference:
                            sb.Append(ReferenceToken(it.objectReferenceValue));
                            enterChildren = false;
                            break;
                        case SerializedPropertyType.ManagedReference:
                            sb.Append(it.managedReferenceFullTypename ?? string.Empty);
                            break;
                        case SerializedPropertyType.AnimationCurve:
                            AppendCurve(sb, it.animationCurveValue);
                            enterChildren = false;
                            break;
                        case SerializedPropertyType.Hash128:
                            sb.Append(it.hash128Value.ToString());
                            break;
                        default:
                            // Generic, vector and color types: their children carry the values.
                            sb.Append(it.propertyType);
                            break;
                    }
                }
            }

            return BalanceConfigHashUtility.HashUtf8(sb.ToString());
        }

        private static string ReferenceToken(UnityEngine.Object target)
        {
            if (target == null)
                return "null";
            if (!IsDataType(target))
                return "ref";
            return AssetKey(target) ?? "ref";
        }

        private static void AppendCurve(StringBuilder sb, AnimationCurve curve)
        {
            if (curve == null)
            {
                sb.Append("null");
                return;
            }

            Keyframe[] keys = curve.keys;
            for (int i = 0; i < keys.Length; i++)
            {
                sb.Append(i == 0 ? "" : ";")
                    .Append(keys[i].time.ToString("R", CultureInfo.InvariantCulture)).Append(',')
                    .Append(keys[i].value.ToString("R", CultureInfo.InvariantCulture)).Append(',')
                    .Append(keys[i].inTangent.ToString("R", CultureInfo.InvariantCulture)).Append(',')
                    .Append(keys[i].outTangent.ToString("R", CultureInfo.InvariantCulture));
            }
        }

        private static void AppendResolverSource(StringBuilder sb)
        {
            var files = new List<string>();
            for (int i = 0; i < ResolverSourceRoots.Length; i++)
            {
                if (!Directory.Exists(ResolverSourceRoots[i]))
                {
                    sb.Append("|nosrc=").Append(ResolverSourceRoots[i]);
                    continue;
                }

                string[] found = Directory.GetFiles(ResolverSourceRoots[i], "*.cs", SearchOption.AllDirectories);
                for (int f = 0; f < found.Length; f++)
                    files.Add(found[f].Replace('\\', '/'));
            }

            files.Sort(StringComparer.Ordinal);
            for (int i = 0; i < files.Count; i++)
            {
                // ReadAllText drops a BOM; LF-normalize so a CRLF checkout hashes the same.
                string text = File.ReadAllText(files[i]).Replace("\r\n", "\n");
                sb.Append("|src=").Append(files[i]).Append(':').Append(BalanceConfigHashUtility.HashUtf8(text));
            }
        }

        private static bool IsDataType(UnityEngine.Object target)
        {
            Type type = target.GetType();
            for (int i = 0; i < DataTypes.Length; i++)
            {
                if (DataTypes[i].IsAssignableFrom(type))
                    return true;
            }

            return false;
        }

        private static string AssetKey(UnityEngine.Object asset)
        {
            if (!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(asset, out string guid, out long localId))
                return null;
            return guid + ":" + localId.ToString(CultureInfo.InvariantCulture);
        }
    }

    /// <summary>Writes the stamp a player build ships, from the tree being built.</summary>
    internal sealed class PvpBuildStampBuildStep : IPreprocessBuildWithReport
    {
        public int callbackOrder => -900;

        public void OnPreprocessBuild(BuildReport report)
        {
            string stamp = PvpBuildStampGenerator.WriteResource();
            Debug.Log($"[PvPMatch] Build stamp {stamp} for {report.summary.platform}.");
        }
    }

    /// <summary>Drops the cached live stamp when combat data or combat scripts change on disk.</summary>
    internal sealed class PvpBuildStampInvalidator : AssetPostprocessor
    {
        private static void OnPostprocessAllAssets(
            string[] importedAssets,
            string[] deletedAssets,
            string[] movedAssets,
            string[] movedFromAssetPaths)
        {
            if (Touches(importedAssets) || Touches(deletedAssets) || Touches(movedAssets) || Touches(movedFromAssetPaths))
                PvpBuildStampGenerator.Invalidate();
        }

        private static bool Touches(string[] paths)
        {
            if (paths == null)
                return false;
            for (int i = 0; i < paths.Length; i++)
            {
                string path = paths[i];
                if (path.StartsWith("Assets/Data/Combat/", StringComparison.Ordinal) ||
                    path.StartsWith("Assets/Scripts/Combat/", StringComparison.Ordinal))
                    return true;
            }

            return false;
        }
    }
}
