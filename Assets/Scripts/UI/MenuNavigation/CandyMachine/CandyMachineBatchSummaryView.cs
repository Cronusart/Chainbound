using System.Collections.Generic;
using Chainbound.Combat;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Multi-roll results grid shown after the headline card reveal. Tiles are cloned from an
    /// authored inactive template so layout and art stay in the prefab.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CandyMachineBatchSummaryView : MonoBehaviour
    {
        private const float TileStaggerSeconds = 0.05f;

        [SerializeField] private CanvasGroup canvasGroup;
        [SerializeField] private TMP_Text titleLabel;
        [SerializeField] private TMP_Text noteLabel;
        [SerializeField] private RectTransform grid;
        [SerializeField] private RectTransform tileTemplate;

        private readonly List<GameObject> tiles = new List<GameObject>();

        public int TileCount => tiles.Count;

        public void Bind(CanvasGroup group, TMP_Text title, TMP_Text note, RectTransform tileGrid, RectTransform template)
        {
            canvasGroup = group;
            titleLabel = title;
            noteLabel = note;
            grid = tileGrid;
            tileTemplate = template;
            if (tileTemplate != null)
                tileTemplate.gameObject.SetActive(false);
        }

        /// <summary>Picks the pull to feature on the card: highest rarity, earliest pull on ties.</summary>
        public static int ResolveHeadlineIndex(IReadOnlyList<CandyMachineRevealData> results)
        {
            int best = -1;
            for (int i = 0; i < (results?.Count ?? 0); i++)
            {
                if (results[i] == null)
                    continue;
                if (best < 0 || results[i].MoveRarity > results[best].MoveRarity)
                    best = i;
            }

            return best;
        }

        public void Show(IReadOnlyList<CandyMachineRevealData> results, int requestedPulls, string note)
        {
            Clear();
            int count = results?.Count ?? 0;
            if (titleLabel != null)
            {
                titleLabel.text = count < requestedPulls
                    ? $"ROLL RESULTS | {count} OF {requestedPulls} MOVES"
                    : $"ROLL RESULTS | {count} MOVES";
            }
            if (noteLabel != null)
            {
                noteLabel.text = note ?? string.Empty;
                noteLabel.gameObject.SetActive(!string.IsNullOrWhiteSpace(note));
            }

            int headline = ResolveHeadlineIndex(results);
            for (int i = 0; i < count; i++)
                SpawnTile(results[i], i, i == headline);

            gameObject.SetActive(true);
            if (canvasGroup != null)
            {
                canvasGroup.alpha = 1f;
                canvasGroup.interactable = false;
                canvasGroup.blocksRaycasts = false;
            }
        }

        public void Hide()
        {
            DOTween.Kill(this);
            Clear();
            gameObject.SetActive(false);
        }

        private void SpawnTile(CandyMachineRevealData data, int index, bool headline)
        {
            if (data == null || grid == null || tileTemplate == null)
                return;

            GameObject tile = Instantiate(tileTemplate.gameObject, grid);
            tile.name = $"Tile_{index + 1}";
            tile.SetActive(true);
            tiles.Add(tile);

            Color rarityColor = LibraryCardRarityColors.For(data.MoveRarity);
            Image bar = tile.transform.Find("RarityBar")?.GetComponent<Image>();
            if (bar != null)
                bar.color = rarityColor;
            Image icon = tile.transform.Find("TypeIcon")?.GetComponent<Image>();
            if (icon != null)
            {
                icon.sprite = data.TypeIcon;
                icon.enabled = data.TypeIcon != null;
            }
            SetTileText(tile, "Name", data.MoveName.ToUpperInvariant());
            SetTileText(tile, "Meta", $"{data.StepOneValue} | {data.StepTwoValue}".ToUpperInvariant());
            Transform best = tile.transform.Find("BestMarker");
            if (best != null)
                best.gameObject.SetActive(headline);

            if (!Application.isPlaying)
                return;
            Transform rect = tile.transform;
            rect.localScale = Vector3.zero;
            rect.DOScale(1f, 0.24f)
                .SetDelay(index * TileStaggerSeconds)
                .SetEase(Ease.OutBack, 1.6f)
                .SetUpdate(true)
                .SetTarget(this);
        }

        private static void SetTileText(GameObject tile, string childName, string value)
        {
            TMP_Text text = tile.transform.Find(childName)?.GetComponent<TMP_Text>();
            if (text != null)
                text.text = value ?? string.Empty;
        }

        private void Clear()
        {
            for (int i = 0; i < tiles.Count; i++)
            {
                if (tiles[i] == null)
                    continue;
                if (Application.isPlaying)
                    Destroy(tiles[i]);
                else
                    DestroyImmediate(tiles[i]);
            }

            tiles.Clear();
        }

        private void OnDisable()
        {
            DOTween.Kill(this);
        }
    }
}
