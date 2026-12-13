#if UNITY_EDITOR
using System.Text;
using Chainbound.Combat;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// Builds Assets/Prefabs/Combat/StarUpPanel.prefab and Assets/Prefabs/Combat/MoveDetailsPanel.prefab from the
/// post-battle report's own art (the rewards page plate, frame and scanlines, its Continue button, the XP row's star
/// and Cycle displays, the VICTORY title's gold text) and the Chainlings tab's type colours, then nests a hidden
/// instance of each in CombatPostBattleReport.prefab, where the report finds them by name. Everything is built in a
/// temporary scene, so the open scene is never touched.
/// Re-running rebuilds both prefabs from code and drops hand edits: once they look right, edit the prefabs instead.
/// </summary>
public static class StarUpPanelPrefabAuthoring
{
    public const string PanelPrefabPath = "Assets/Prefabs/Combat/StarUpPanel.prefab";
    public const string DetailsPrefabPath = "Assets/Prefabs/Combat/MoveDetailsPanel.prefab";
    public const string ReportPrefabPath = "Assets/Prefabs/Combat/CombatPostBattleReport.prefab";
    public const string RaysMaterialPath = "Assets/Data/Combat/VFX/Cinematics/M_StarUpRays.mat";

    private const string TypeIconsPath = "Assets/Data/Combat/Type/Icons/Type_Icons.asset";
    private const string CyclePalettePath = "Assets/Data/UI/CycleIconPalette.asset";
    private const string StarArtPath = "Assets/Data/UI/CompactStarRatingArt_Smol.asset";
    private const string FontPath = "Assets/Resources/TextMesh Pro/Fonts/PixeloidSans SDF.asset";
    private const string PresentationPath = "Assets/Data/Combat/UI/ProgressionFolioPresentation.asset";
    private const string TypeChromePath = "Assets/Data/UI/PartyTab/ChainlingPartyTypeChromePalette.asset";
    private const string CinematicsPath = "Assets/Data/Combat/VFX/Cinematics/CombatCinematicsProfile.asset";

    [MenuItem("Tools/Chainbound/Combat/Author Star-Up Panel Prefab")]
    public static void Author()
    {
        Debug.Log("[StarUpPanelPrefabAuthoring] " + AuthorPrefab());
    }

    public static string AuthorPrefab()
    {
        var log = new StringBuilder();
        Scene original = SceneManager.GetActiveScene();
        Scene temp = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
        SceneManager.SetActiveScene(temp);
        GameObject report = PrefabUtility.LoadPrefabContents(ReportPrefabPath);
        try
        {
            StarUpPanelStyle style = BuildStyle(report.transform, log);

            var holder = new GameObject("StarUpPanelHolder", typeof(RectTransform));
            ((RectTransform)holder.transform).sizeDelta = new Vector2(2966f, 1333f);
            CombatStarUpPanelView view = CombatStarUpPanelView.CreateForAuthoring(holder.transform, style);
            GameObject panel = PrefabUtility.SaveAsPrefabAsset(view.gameObject, PanelPrefabPath, out bool panelSaved);
            CombatMoveDetailsPanelView detailsView = CombatMoveDetailsPanelView.CreateForAuthoring(holder.transform, style);
            GameObject details = PrefabUtility.SaveAsPrefabAsset(detailsView.gameObject, DetailsPrefabPath, out bool detailsSaved);
            Object.DestroyImmediate(holder);
            if (!panelSaved || panel == null)
                return log.Append("could not save ").Append(PanelPrefabPath).ToString();
            if (!detailsSaved || details == null)
                return log.Append("could not save ").Append(DetailsPrefabPath).ToString();
            log.Append("saved ").Append(PanelPrefabPath).Append(" and ").Append(DetailsPrefabPath);

            Nest(report, panel, CombatStarUpPanelView.ObjectName);
            Nest(report, details, CombatMoveDetailsPanelView.ObjectName);
            PrefabUtility.SaveAsPrefabAsset(report, ReportPrefabPath, out bool reportSaved);
            log.Append(reportSaved ? "; nested, hidden, in " : "; could not save ").Append(ReportPrefabPath);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(report);
            if (original.IsValid())
                SceneManager.SetActiveScene(original);
            EditorSceneManager.CloseScene(temp, true);
        }

        return log.ToString();
    }

    /// <summary>Replaces any earlier copy with a hidden instance of <paramref name="prefab"/>, last in the report.</summary>
    private static void Nest(GameObject report, GameObject prefab, string name)
    {
        Transform previous = report.transform.Find(name);
        if (previous != null)
            Object.DestroyImmediate(previous.gameObject);
        var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, report.transform);
        instance.name = name;
        instance.transform.SetAsLastSibling();
        instance.SetActive(false);
    }

    private static StarUpPanelStyle BuildStyle(Transform report, StringBuilder log)
    {
        Transform rewards = report.Find("RewardsSurface");
        Transform rowTemplate = rewards != null ? FindDeep(rewards, "XpRowTemplate") : null;
        Transform bannerTitle = FindDeep(report, "BannerTitle");
        var cinematics = AssetDatabase.LoadAssetAtPath<CombatCinematicsProfileSO>(CinematicsPath);
        var style = new StarUpPanelStyle
        {
            font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath),
            titleTemplate = Get<TextMeshProUGUI>(bannerTitle),
            plateTemplate = Get<Image>(rewards),
            frameTemplate = rewards != null ? rewards.Find("Frame") as RectTransform : null,
            scanlineTemplate = rewards != null ? rewards.Find("ScanlineWindow") as RectTransform : null,
            rowPlateTemplate = Get<Image>(rewards != null ? rewards.Find("RewardsBody") : null),
            continueTemplate = Get<Button>(rewards != null ? rewards.Find("RewardsContinueButton") : null),
            starsTemplate = Get<CompactStarRatingDisplay>(rowTemplate != null ? rowTemplate.Find("StarRating") : null),
            cycleTemplate = Get<CycleIconDisplay>(rowTemplate != null ? rowTemplate.Find("CycleIcon") : null),
            starArt = AssetDatabase.LoadAssetAtPath<CompactStarRatingArtSO>(StarArtPath),
            cyclePalette = AssetDatabase.LoadAssetAtPath<CycleIconPaletteSO>(CyclePalettePath),
            typePalette = AssetDatabase.LoadAssetAtPath<TypeIconPaletteSO>(TypeIconsPath),
            typeChromePalette = AssetDatabase.LoadAssetAtPath<ScriptableObject>(TypeChromePath),
            raysMaterial = EnsureRaysMaterial(cinematics),
            raysShader = cinematics != null ? cinematics.victoryRaysShader : null,
            sparkleTexture = cinematics != null ? cinematics.glintsTexture : null,
            artPixelRows = cinematics != null ? cinematics.artPixelRows : 180f,
            presentation = AssetDatabase.LoadAssetAtPath<ProgressionFolioPresentationSO>(PresentationPath),
        };

        Note(log, style.titleTemplate, "VICTORY title");
        Note(log, style.plateTemplate, "rewards plate");
        Note(log, style.frameTemplate, "rewards frame");
        Note(log, style.rowPlateTemplate, "rewards header plate");
        Note(log, style.continueTemplate, "rewards Continue");
        Note(log, style.starsTemplate, "XP row stars");
        Note(log, style.cycleTemplate, "XP row Cycle icon");
        Note(log, style.typeChromePalette as IChainlingTypeChromePalette as Object, "type chrome palette");
        Note(log, style.raysMaterial, "rays material");
        return style;
    }

    private static Material EnsureRaysMaterial(CombatCinematicsProfileSO cinematics)
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(RaysMaterialPath);
        if (material != null)
            return material;

        Shader shader = cinematics != null && cinematics.victoryRaysShader != null
            ? cinematics.victoryRaysShader
            : Shader.Find("Hidden/Chainbound/UI/VictoryRays");
        if (shader == null)
            return null;

        material = new Material(shader) { name = "M_StarUpRays" };
        Color gold = new Color(1f, 0.83f, 0.25f, 1f);
        material.SetColor("_ColorA", gold);
        material.SetColor("_ColorB", Color.Lerp(gold, Color.white, 0.55f));
        material.SetFloat("_Rays", 14f);
        material.SetFloat("_Spin", 0.05f);
        material.SetFloat("_Fade", 0.85f);
        material.SetFloat("_Intensity", 1f);
        material.SetFloat("_Opacity", 1f);
        material.SetFloat("_CoreOpacity", 0.6f);
        material.SetFloat("_OpacityFalloff", 0.75f);
        material.SetFloat("_Duty", 0.32f);
        material.SetFloat("_Density", 0.95f);
        material.SetVector("_Center", new Vector4(0.5f, 0.5f, 0f, 0f));
        material.SetVector("_Grid", new Vector4(81f, 54f, 0f, 0f));
        material.SetVector("_Card", Vector4.zero);
        AssetDatabase.CreateAsset(material, RaysMaterialPath);
        return material;
    }

    private static T Get<T>(Transform target) where T : Component
    {
        return target != null && target.TryGetComponent(out T component) ? component : null;
    }

    private static void Note(StringBuilder log, Object found, string what)
    {
        if (found == null)
            log.Append("[missing ").Append(what).Append("] ");
    }

    private static Transform FindDeep(Transform root, string name)
    {
        if (root == null)
            return null;
        if (root.name == name)
            return root;
        for (int i = 0; i < root.childCount; i++)
        {
            Transform found = FindDeep(root.GetChild(i), name);
            if (found != null)
                return found;
        }

        return null;
    }
}
#endif
