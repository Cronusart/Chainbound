using System;
using System.Collections.Generic;
using Chainbound.Combat;
using NUnit.Framework;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>
    /// The species register as authored (ChainlingRegister.prefab), bound to the real species list: wiring, every page
    /// inside the folder, stamps and rings clear of each other, the footer prompt clear of the cards and page buttons,
    /// what each page state shows, dossier type and inks, and touch targets.
    /// </summary>
    public sealed class ChainlingRegisterPrefabTests
    {
        private const string SpeciesDatabasePath = "Assets/Data/Combat/ChainlingSpecies/Database/SpeciesDatabase.asset";

        private GameObject canvasObject;
        private ChainlingRegisterView view;
        private ChainlingRegisterInputs inputs;
        private ChainlingRegisterModel model;
        private string filedId, seenId, unknownId;

        [SetUp]
        public void SetUp()
        {
            canvasObject = new GameObject("ChainlingRegisterPrefabTests", typeof(RectTransform), typeof(Canvas));
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(ChainlingDexAuthoring.RegisterPrefabPath);
            Assert.That(prefab, Is.Not.Null, ChainlingDexAuthoring.RegisterPrefabPath);
            view = Object.Instantiate(prefab, canvasObject.transform, false).GetComponent<ChainlingRegisterView>();

            var species = AssetDatabase.LoadAssetAtPath<SpeciesDatabaseSO>(SpeciesDatabasePath);
            Assert.That(species, Is.Not.Null, SpeciesDatabasePath);
            Assert.That(species.species.Count, Is.GreaterThanOrEqualTo(3));
            filedId = species.species[0].speciesId;
            seenId = species.species[1].speciesId;
            unknownId = species.species[2].speciesId;
            inputs = new ChainlingRegisterInputs
            {
                Species = species,
                Catalog = EncounterCatalogIndex.Build((EncounterCatalogSourceSO)null),
                Dex = new ChainlingDexSnapshot
                {
                    seenSpeciesIds = new List<string> { filedId, seenId },
                    caughtSpeciesIds = new List<string> { filedId },
                },
                Roster = new List<PlayerRosterEntry>(),
                IsViewed = (id, filed) => false,
            };
            model = ChainlingRegisterModelBuilder.Build(inputs);
            Show("grid");
        }

        [TearDown]
        public void TearDown()
        {
            Object.DestroyImmediate(canvasObject);
        }

        [Test]
        public void Register_IsFullyWired()
        {
            var missing = new List<string>(Unwired(view));
            for (int i = 0; i < view.CellCount; i++)
                missing.AddRange(Unwired(view.Cell(i)));
            missing.AddRange(Unwired(view.File));
            Assert.That(missing, Is.Empty, "unwired: " + string.Join(", ", missing));

            Assert.That(view.CellCount, Is.EqualTo(ChainlingDexAuthoring.Columns * ChainlingDexAuthoring.Rows));
            var so = new SerializedObject(view);
            Assert.That(so.FindProperty("filterButtons").arraySize, Is.EqualTo(Enum.GetValues(typeof(ChainlingRegisterFilter)).Length));
            Assert.That(so.FindProperty("milestones").arraySize, Is.EqualTo(ChainlingRegisterModelBuilder.MilestoneSteps.Length + 1));
            var file = new SerializedObject(view.File);
            Assert.That(file.FindProperty("statLabels").arraySize, Is.EqualTo(ChainlingRegisterCopy.StatLabels.Length));
            Assert.That(file.FindProperty("fileCaptions").arraySize, Is.EqualTo(3), "Habitat, Field notes, Base stats");
            Assert.That(view.File.transform.Find("Redaction_0"), Is.Null, "the seen page has no black bars");
        }

        [Test]
        public void EveryPage_StaysInsideTheFolder()
        {
            foreach (string page in new[] { "grid", "filed", "seen", "unknown" })
            {
                Show(page);
                Rect folder = WorldRect((RectTransform)view.transform);
                folder.xMin -= 2f;
                folder.yMin -= 2f;
                folder.xMax += 2f;
                folder.yMax += 2f;
                var outside = new List<string>();
                foreach (Graphic graphic in view.GetComponentsInChildren<Graphic>(false))
                {
                    Rect rect = WorldRect(graphic.rectTransform);
                    if (graphic.enabled && (!folder.Contains(rect.min) || !folder.Contains(rect.max)))
                        outside.Add(graphic.name);
                }

                Assert.That(outside, Is.Empty, page + " pokes off the folder: " + string.Join(", ", outside));
            }
        }

        [Test]
        public void Prompt_FitsUnderTheCardsAndBetweenThePageButtons()
        {
            TMP_Text prompt = Ref<TMP_Text>(view, "promptLine");
            RectTransform rect = prompt.rectTransform;
            float width = rect.rect.width;
            foreach (string wording in new[] { ChainlingRegisterCopy.GridPrompt, ChainlingRegisterCopy.FilePrompt(true), ChainlingRegisterCopy.FilePrompt(false) })
            {
                prompt.enableAutoSizing = false;
                prompt.fontSize = prompt.fontSizeMax;
                Assert.That(prompt.GetPreferredValues(wording).x, Is.LessThanOrEqualTo(width), "\"" + wording + "\" fits at full size");
            }

            Show("grid");
            for (int i = 0; i < view.CellCount; i++)
                Assert.That(Overlaps(rect, view.Cell(i).Rect), Is.False, "prompt vs " + view.Cell(i).name);

            Show("filed");
            foreach (Button button in new[] { view.PreviousButton, view.NextButton, view.DossierButton })
                Assert.That(Overlaps(rect, (RectTransform)button.transform), Is.False, "prompt vs " + button.name);
        }

        [Test]
        public void StampsAndRings_KeepClearOfEachOther()
        {
            // The % FILED stamp and the four milestone stamps never touch, even turned.
            var stamps = new List<RectTransform> { (RectTransform)Ref<Component>(view, "filedStamp").transform };
            foreach (Component milestone in Refs<Component>(view, "milestones"))
                stamps.Add((RectTransform)milestone.transform);
            for (int a = 0; a < stamps.Count; a++)
            {
                for (int b = a + 1; b < stamps.Count; b++)
                    Assert.That(Overlaps(stamps[a], stamps[b]), Is.False, stamps[a].name + " vs " + stamps[b].name);
            }

            // The NEW ring circles the portrait inside its card, above the name.
            for (int i = 0; i < view.CellCount; i++)
            {
                ChainlingRegisterCellView cell = view.Cell(i);
                Rect card = WorldRect(cell.Rect);
                Rect ring = WorldRect((RectTransform)Ref<Component>(cell, "newRing").transform);
                Rect name = WorldRect(Ref<TMP_Text>(cell, "nameLabel").rectTransform);
                Assert.That(card.Contains(ring.min) && card.Contains(ring.max), Is.True, cell.name + ": the ring stays on its card");
                Assert.That(ring.yMin, Is.GreaterThanOrEqualTo(name.yMax - 0.01f), cell.name + ": the ring stays above the name");
            }

            // On a file, FILED lands over the pencil ring around the photo.
            Transform slam = Ref<Component>(view.File, "filedSlam").transform;
            Transform filedRing = Ref<Component>(view.File, "filedRing").transform;
            Assert.That(slam.GetSiblingIndex(), Is.GreaterThan(filedRing.GetSiblingIndex()), "FILED draws over the ring");

            // A seen-only page's CLASSIFIED stamp is big and keeps clear of the section captions it sits under.
            Show("seen");
            var classified = Ref<DossierStamp>(view.File, "classifiedStamp");
            Assert.That(classified.Label.text, Is.EqualTo(ChainlingRegisterCopy.Classified));
            Assert.That(classified.Label.fontSizeMax, Is.GreaterThanOrEqualTo(60f), "a big stamp");
            classified.Label.ForceMeshUpdate();
            Assert.That(classified.Label.isTextTruncated, Is.False);
            foreach (GameObject caption in Refs<GameObject>(view.File, "fileCaptions"))
                Assert.That(Overlaps((RectTransform)classified.transform, (RectTransform)caption.transform), Is.False, "CLASSIFIED vs " + caption.name);
        }

        [Test]
        public void Pages_ShowWhatEachStateHas()
        {
            List<GameObject> captions = Refs<GameObject>(view.File, "fileCaptions");
            List<TMP_Text> statLabels = Refs<TMP_Text>(view.File, "statLabels");
            var habitat = Ref<TMP_Text>(view.File, "habitatLine");
            var notes = Ref<TMP_Text>(view.File, "notesLine");

            Show("unknown");
            Assert.That(captions.TrueForAll(caption => !caption.activeSelf), Is.True, "an unknown page has no section captions");
            Assert.That(view.File.ShowsClassified, Is.False);
            Assert.That(view.DossierButton.gameObject.activeSelf, Is.False);

            Show("seen");
            Assert.That(captions.TrueForAll(caption => caption.activeSelf), Is.True, "the captions stay");
            Assert.That(habitat.text, Is.Empty, "nothing under them");
            Assert.That(notes.text, Is.Empty);
            Assert.That(statLabels.TrueForAll(label => !label.gameObject.activeSelf), Is.True, "no stat rows");
            Assert.That(view.File.ShowsClassified, Is.True, "seen only: CLASSIFIED");
            Assert.That(view.File.ShowsFiledSlam, Is.False);

            Show("filed");
            Assert.That(captions.TrueForAll(caption => caption.activeSelf), Is.True);
            Assert.That(statLabels.TrueForAll(label => label.gameObject.activeSelf), Is.True);
            Assert.That(view.File.ShowsClassified, Is.False);
            Assert.That(view.File.ShowsFiledSlam, Is.True, "the first opening of a newly filed species slams FILED");
        }

        [Test]
        public void Type_IsTheDossiersStampAndTypewriter()
        {
            foreach (TMP_Text label in view.GetComponentsInChildren<TMP_Text>(true))
            {
                string font = label.font != null ? label.font.name : "";
                string material = label.fontSharedMaterial != null ? label.fontSharedMaterial.name : "";
                bool stamp = font == "PixeloidSans SDF" && material.StartsWith("PixeloidSans_Stamp", StringComparison.Ordinal);
                bool typed = font == "PixeloidMono SDF" && material.StartsWith("PixeloidMono_Typed", StringComparison.Ordinal);
                Assert.That(stamp || typed, Is.True, $"{label.name}: {font} / {material}");
            }
        }

        [Test]
        public void Inks_AreOnTheResurrect64Palette()
        {
            var offPalette = new List<string>();
            foreach (string page in new[] { "grid", "filed", "seen" })
            {
                Show(page);
                foreach (Graphic graphic in view.GetComponentsInChildren<Graphic>(true))
                {
                    Color32 ink = graphic.color;
                    ink.a = 255;
                    if (!Resurrect64Palette.Contains(ink))
                        offPalette.Add(page + " " + graphic.name + " #" + ColorUtility.ToHtmlStringRGB(graphic.color));
                }
            }

            Assert.That(offPalette, Is.Empty, string.Join(", ", offPalette));
        }

        [Test]
        public void TouchTargets_AreThumbSizedAndOnlyButtonsTakeTouches()
        {
            var buttons = new List<Button>();
            for (int i = 0; i < view.CellCount; i++)
                buttons.Add(view.Cell(i).Button);
            foreach (ChainlingRegisterFilter filter in Enum.GetValues(typeof(ChainlingRegisterFilter)))
                buttons.Add(view.FilterButton(filter));
            buttons.Add(view.PreviousButton);
            buttons.Add(view.NextButton);
            buttons.Add(view.DossierButton);

            foreach (Button button in buttons)
            {
                Assert.That(button, Is.Not.Null);
                Vector2 size = ((RectTransform)button.transform).rect.size;
                Assert.That(Mathf.Min(size.x, size.y), Is.GreaterThanOrEqualTo(84f), button.name);
                Assert.That(button.navigation.mode, Is.EqualTo(Navigation.Mode.None), button.name + " is touch only; the pad drives the screen");
            }

            foreach (Graphic graphic in view.GetComponentsInChildren<Graphic>(true))
            {
                if (graphic.raycastTarget)
                    Assert.That(graphic.GetComponent<Button>(), Is.Not.Null, graphic.name + " takes touches but isn't a button");
            }
        }

        [Test]
        public void FiledSlam_PlaysOnlyOnTheFirstOpeningEvenWhenPagingBack()
        {
            var host = new GameObject("database", typeof(RectTransform), typeof(ChainlingDatabaseScreen));
            host.transform.SetParent(canvasObject.transform, false);
            var screen = host.GetComponent<ChainlingDatabaseScreen>();
            using (ChainlingDexRecords.Isolate())
            {
                screen.BindRegisterForTests(view, inputs.Species, inputs.Dex, null);
                int filed = screen.RegisterModel.Filtered(ChainlingRegisterFilter.All).FindIndex(cell => cell.SpeciesId == filedId);
                Assert.That(filed, Is.GreaterThanOrEqualTo(0));

                CallScreen(screen, "OpenRegisterFile", filed);
                Assert.That(view.File.ShowsFiledSlam, Is.True, "the first opening of a newly filed species slams FILED");
                CallScreen(screen, "StepRegisterFile", 1);
                Assert.That(view.File.ShowsFiledSlam, Is.False, "the next page has no slam");
                CallScreen(screen, "StepRegisterFile", -1);
                Assert.That(screen.OpenSpeciesId, Is.EqualTo(filedId));
                Assert.That(view.File.ShowsFiledSlam, Is.False, "paging back to it doesn't slam again");
            }
        }

        [Test]
        public void NewEntryStamp_LoadsFromResourcesAndReadsOnItsPaperSlip()
        {
            // StarterSelectionUI, which shows the capture portrait, is built in code and loads the stamp by this path.
            var prefab = Resources.Load<DossierStamp>("UI/Dossier/RegisterNewEntryStamp");
            Assert.That(prefab, Is.Not.Null, "Resources/UI/Dossier/RegisterNewEntryStamp");
            Assert.That(AssetDatabase.GetAssetPath(prefab.gameObject), Is.EqualTo(ChainlingDexAuthoring.NewEntryStampPath));

            DossierStamp stamp = Object.Instantiate(prefab, canvasObject.transform, false);
            Assert.That(Unwired(stamp), Is.Empty);
            stamp.Show(ChainlingDexCopy.NewEntry + "\n<size=62%>" + SpeciesDexNumbers.Format(12) + "</size>", new Color32(0xB3, 0x38, 0x31, 0xFF));
            stamp.Label.ForceMeshUpdate();
            Assert.That(stamp.Label.isTextTruncated, Is.False, "both lines fit");

            Image backing = stamp.transform.GetChild(0).GetComponent<Image>();
            Assert.That(backing.name, Is.EqualTo("Backing"));
            Assert.That(backing.sprite, Is.Null, "a solid slip under the frame and the words");
            Assert.That(backing.color.a, Is.EqualTo(1f));
            foreach (Graphic graphic in stamp.GetComponentsInChildren<Graphic>(true))
            {
                Color32 ink = graphic.color;
                ink.a = 255;
                Assert.That(Resurrect64Palette.Contains(ink), Is.True, graphic.name + " #" + ColorUtility.ToHtmlStringRGB(graphic.color));
                Assert.That(graphic.raycastTarget, Is.False, graphic.name + " never takes the tap that closes the portrait");
            }

            Assert.That(stamp.Label.font.name, Is.EqualTo("PixeloidSans SDF"));
        }

        private void Show(string page)
        {
            if (page == "grid")
            {
                view.BindGrid(model, ChainlingRegisterFilter.All, model.Filtered(ChainlingRegisterFilter.All), new ChainlingRegisterArt());
                view.SetSelected(0);
                view.ShowFile(false);
                view.SetPrompt(ChainlingRegisterCopy.GridPrompt);
            }
            else
            {
                string id = page == "filed" ? filedId : page == "seen" ? seenId : unknownId;
                ChainlingSpeciesFile file = ChainlingRegisterModelBuilder.BuildFile(inputs, model, id);
                view.BindFile(file, new ChainlingRegisterArt(), true);
                view.SetPrompt(ChainlingRegisterCopy.FilePrompt(file.CanOpenDossier));
            }

            Canvas.ForceUpdateCanvases();
        }

        /// <summary>The screen's own open and page-turn steps (its pad handlers also need the menu to show it).</summary>
        private static void CallScreen(ChainlingDatabaseScreen screen, string method, int argument)
        {
            System.Reflection.MethodInfo step = typeof(ChainlingDatabaseScreen).GetMethod(method,
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
            Assert.That(step, Is.Not.Null, method);
            step.Invoke(screen, new object[] { argument });
        }

        private static List<string> Unwired(Object target)
        {
            var missing = new List<string>();
            var so = new SerializedObject(target);
            SerializedProperty property = so.GetIterator();
            for (bool more = property.NextVisible(true); more; more = property.NextVisible(false))
            {
                if (property.propertyType == SerializedPropertyType.ObjectReference && property.name != "m_Script" &&
                    property.objectReferenceValue == null)
                    missing.Add(target.name + "." + property.propertyPath);
                if (property.isArray && property.propertyType == SerializedPropertyType.Generic)
                {
                    for (int i = 0; i < property.arraySize; i++)
                    {
                        SerializedProperty element = property.GetArrayElementAtIndex(i);
                        if (element.propertyType == SerializedPropertyType.ObjectReference && element.objectReferenceValue == null)
                            missing.Add(target.name + "." + element.propertyPath);
                    }
                }
            }

            return missing;
        }

        private static T Ref<T>(Object owner, string field) where T : Object
        {
            var value = new SerializedObject(owner).FindProperty(field).objectReferenceValue as T;
            Assert.That(value, Is.Not.Null, owner.name + "." + field);
            return value;
        }

        private static List<T> Refs<T>(Object owner, string field) where T : Object
        {
            SerializedProperty array = new SerializedObject(owner).FindProperty(field);
            var values = new List<T>();
            for (int i = 0; i < array.arraySize; i++)
                values.Add(array.GetArrayElementAtIndex(i).objectReferenceValue as T);
            Assert.That(values.TrueForAll(value => value != null), Is.True, owner.name + "." + field);
            return values;
        }

        private static Rect WorldRect(RectTransform rect)
        {
            var corners = new Vector3[4];
            rect.GetWorldCorners(corners);
            float minX = Mathf.Min(corners[0].x, corners[1].x, corners[2].x, corners[3].x);
            float maxX = Mathf.Max(corners[0].x, corners[1].x, corners[2].x, corners[3].x);
            float minY = Mathf.Min(corners[0].y, corners[1].y, corners[2].y, corners[3].y);
            float maxY = Mathf.Max(corners[0].y, corners[1].y, corners[2].y, corners[3].y);
            return Rect.MinMaxRect(minX, minY, maxX, maxY);
        }

        /// <summary>Whether two (possibly turned) rects overlap, by separating axes on their world corners.</summary>
        private static bool Overlaps(RectTransform a, RectTransform b)
        {
            var cornersA = new Vector3[4];
            var cornersB = new Vector3[4];
            a.GetWorldCorners(cornersA);
            b.GetWorldCorners(cornersB);
            foreach (Vector3[] shape in new[] { cornersA, cornersB })
            {
                for (int i = 0; i < 4; i++)
                {
                    Vector2 edge = shape[(i + 1) % 4] - shape[i];
                    var axis = new Vector2(-edge.y, edge.x);
                    Project(cornersA, axis, out float minA, out float maxA);
                    Project(cornersB, axis, out float minB, out float maxB);
                    if (maxA <= minB || maxB <= minA)
                        return false;
                }
            }

            return true;
        }

        private static void Project(Vector3[] corners, Vector2 axis, out float min, out float max)
        {
            min = float.MaxValue;
            max = float.MinValue;
            foreach (Vector3 corner in corners)
            {
                float along = Vector2.Dot(corner, axis);
                min = Mathf.Min(min, along);
                max = Mathf.Max(max, along);
            }
        }
    }
}
