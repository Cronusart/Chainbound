using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    // Layout lease on a single existing dossier sheet. Never insert a sibling
    // in DossierPageStack: the detail screen uses sibling order as page state.
    internal sealed class BoundBookSpread : IDisposable
    {
        private readonly Stack<Action> undo = new Stack<Action>();
        private readonly RectTransform page;
        private readonly TMP_FontAsset font;
        private readonly HashSet<DossierRowView> formatted = new HashSet<DossierRowView>();
        private readonly TMP_Text[] keys = new TMP_Text[3], values = new TMP_Text[3];
        private readonly TMP_Text heading;
        private Transform leftLeaf, rightLeaf;
        private Selectable innerAction, lastOption;

        internal static readonly Color32 Ink = new Color32(46,34,47,255);
        private static readonly Color32 Rule = new Color32(171,148,122,255);
        private readonly Color32 Accent;

        internal BoundBookSpread(RectTransform sheet, TMP_FontAsset face, string section, Color32 accent)
        {
            page = sheet;
            font = face;
            // Compare the cover against the pale paper; reserve the darkest
            // ink for light covers rather than inventing a new shade.
            Accent = (accent.r*299+accent.g*587+accent.b*114)>112000 ? Ink : accent;
            try
            {
                Disable(page.GetComponent<LayoutGroup>());
                Disable(page.GetComponent<Graphic>());
                var paper = Rect("Bound paper",page,0,0,1,1);
                paper.SetAsFirstSibling();
                undo.Push(() => Remove(paper));
                var cream = new Color32(253,203,176,255);
                Fill(paper,cream);
                // Two facing leaves, layered fore-edges, and a shaded fold.
                for (int i=0; i<2; i++)
                {
                    float x = i*.5f;
                    Fill(Rect("Leaf",paper,x+.002f,.009f,x+.498f,1),new Color32(255,255,255,142));
                    Fill(Rect("Page edge",paper,x,.004f,x+.5f,.009f),Rule);
                    Fill(Rect("Rule",paper,x+.033f,.875f,x+.467f,.88f),Rule);
                    for (int j=0;j<5;j++)
                    {
                        float u = i == 0 ? .5f-(j+1)*.005f : .5f+j*.005f;
                        Fill(Rect("Fold",paper,u,.009f,u+.005f,1),new Color32(76,62,36,(byte)(62-j*12)));
                    }
                }
                heading = Text(paper,"Title",.036f,.89f,.46f,.975f,36,TextAlignmentOptions.MidlineLeft);
                heading.color = Accent;
                Text(paper,section,.54f,.89f,.967f,.975f,36,TextAlignmentOptions.MidlineLeft).color = Accent;
                if (section != "INDEX")
                {
                    LayoutDetails(section);
                    return;
                }
                LayoutIndex();
                for (int i=0;i<3;i++)
                {
                    float y=.292f-i*.107f;
                    Fill(Rect("Leader",paper,.038f,y,.462f,y+.0025f),Rule);
                    keys[i]=Text(paper,"",.038f,y+.003f,.215f,y+.099f,28,TextAlignmentOptions.MidlineLeft);
                    values[i]=Text(paper,"",.215f,y+.003f,.462f,y+.099f,29,TextAlignmentOptions.MidlineRight);
                    values[i].color=Accent;
                }
                Text(paper,"BOUND",.055f,.58f,.445f,.755f,54,TextAlignmentOptions.Center).color=Accent;
                Text(paper,"Encyclopedia",.055f,.477f,.445f,.594f,32,TextAlignmentOptions.Center);
                Text(paper,"Encyclopedia",.54f,.06f,.96f,.17f,26,TextAlignmentOptions.Center);
            }
            catch { Dispose(); throw; }
        }

        internal void BindIndex(string title,string key1,string val1,string key2,string val2,string key3,string val3)
        {
            heading.text = title;
            keys[0].text=key1; values[0].text=val1;
            keys[1].text=key2; values[1].text=val2;
            keys[2].text=key3; values[2].text=val3;
        }

        internal void BindSection(string title)
        {
            heading.text=title;
            // Inventory may arrive after the spread opened. Never alter
            // templates: new rows must inherit the original unbound design.
            foreach (var row in page.GetComponentsInChildren<DossierRowView>(true))
            {
                if (row.name.EndsWith("Template",StringComparison.Ordinal) || !formatted.Add(row)) continue;
                LayoutRow(row);
            }
        }

        private void LayoutIndex()
        {
            Hide("DossierHeader");
            Hide("DossierOutline");
            Hide("DossierPages");
            var tabs = (RectTransform)page.Find("DossierTabs");
            Disable(tabs.GetComponent<LayoutGroup>());
            Position(tabs,.536f,.19f,.965f,.845f);
            int index=0;
            foreach (RectTransform row in tabs)
            {
                if (!row.GetComponent<Button>()) continue;
                if (row.TryGetComponent<ChainlingIndexRow>(out var selector))
                {
                    selector.SetBinding(Accent);
                    undo.Push(()=>{ if(selector) selector.SetBinding(null); });
                }
                float top=1-index++*.2f;
                Position(row,0,top-.17f,1,top);
                Disable(row.GetComponent<LayoutGroup>());
                foreach (RectTransform part in row)
                {
                    switch (part.name)
                    {
                        case "Title": Position(part,.05f,0,.45f,1); break;
                        case "Leader":
                            Position(part,.455f,0,.745f,1);
                            if (part.TryGetComponent<TMP_Text>(out var dots))
                            {
                                var overflow=dots.overflowMode;
                                var alignment=dots.alignment;
                                string original=dots.text;
                                undo.Push(()=>
                                {
                                    if (!dots) return;
                                    dots.overflowMode=overflow;
                                    dots.alignment=alignment;
                                    dots.text=original;
                                });
                                dots.alignment=TextAlignmentOptions.Center;
                                dots.text="..................";
                                dots.overflowMode=TextOverflowModes.Truncate;
                            }
                            break;
                        case "PageNumber": Position(part,.84f,0,.96f,1); break;
                        case "Selector": Position(part,0,0,1,1); break;
                    }
                }
            }
        }

        private void LayoutDetails(string section)
        {
            Hide("PunchHoles");
            Hide("CoffeeRing");
            Hide("Content/Header");
            var content=(RectTransform)page.Find("Content");
            Disable(content.GetComponent<LayoutGroup>());
            Position(content,.032f,.045f,.968f,.85f);

            // These are the two authored columns of the active prefab, not
            // a second copy of its data. Keep the actual controls and scroll.
            switch (section)
            {
                case "SUMMARY":
                    LayoutSummary(content);
                    break;
                case "GROWTH":
                    Hide("Content/Divider");
                    Split(content,"LeftColumn","RightColumn");
                    LayoutProgress((RectTransform)content.Find("LeftColumn"));
                    var radar=content.GetComponentInChildren<PartyTab.PartyTabAttributeRadarGraphic>(true);
                    if (radar)
                    {
                        Position(radar.rectTransform,.02f,.01f,.98f,.60f);
                        undo.Push(radar.TemporarilyUseColors(Accent,Tint(55),Tint(108)));
                        if (page.TryGetComponent<ChainlingProgressionPanel>(out var progression))
                            undo.Push(progression.UseBookRadar(Accent));
                    }
                    break;
                default:
                    string column=section=="MOVES" ? "DetailColumn" :
                        section=="LEARN" ? "NoteColumn" : "PreviewColumn";
                    Split(content,column,"Viewport");
                    var scroll=content.GetComponent<ScrollRect>();
                    if (scroll && scroll.content)
                    {
                        var rows=scroll.content;
                        var pos=rows.anchoredPosition;
                        scroll.StopMovement();
                        rows.anchoredPosition=Vector2.zero;
                        undo.Push(()=>{ if(scroll) scroll.StopMovement(); if(rows) rows.anchoredPosition=pos; });
                    }
                    if (section=="LEARN")
                    {
                        Fit(content,"NoteColumn/NextRollNote",0,.624f,1,1);
                        Fit(content,"NoteColumn/MoveCard",0,.07f,1,.607f);
                    }
                    break;
            }

            foreach (var rect in content.GetComponentsInChildren<RectTransform>(true))
            {
                if (rect.GetComponentInParent<DossierRowView>(true) || rect.GetComponentInParent<DossierStamp>(true)) continue;
                if (rect.name=="Print") Flatten(rect);
                if (rect.name=="RankRow")
                {
                    Fit(rect,"StarRating",0,.15f,.67f,.85f);
                    Fit(rect,"StarRating/StarRatingRow",0,0,1,1);
                    Fit(rect,"CycleProgress",.69f,0,.99f,1);
                }
                switch (rect.name)
                {
                    case "ListHeader": case "LoadoutHeader":
                        Fit(rect,"Title",0,0,.56f,1);
                        Fit(rect,"KnownCount",.58f,0,1,1);
                        Fit(rect,"SlotSummary",.58f,0,1,1);
                        break;
                    case "Paperclip": case "Tape": case "TapeLeft": case "TapeRight":
                    case "Staple": case "CornerTL": case "CornerTR": case "CornerBL":
                    case "CornerBR": case "Vignette": case "Border":
                        HideObject(rect);
                        continue;
                    case "FieldNotesCard": case "ReportCard": case "CaptureMoveCard":
                    case "NextRollNote": case "MoveCard": case "RankRow":
                        Flatten(rect);
                        Paint(rect.GetComponent<Image>(),Tint(24));
                        break;
                    case "Outline": case "XpBarOutline":
                        if (rect.parent.name=="XpBar" || rect.name=="XpBarOutline") HideObject(rect);
                        break;
                    case "Rule": case "NameRule": case "Track": case "Leader": case "XpBar":
                        Paint(rect.GetComponent<Image>(),Tint(80));
                        break;
                    case "Fill": case "XpBarFill": case "SaveButton": case "RevertButton":
                        Paint(rect.GetComponent<Image>(),Accent);
                        break;
                }
                if (rect.parent.name=="NatureList" || rect.parent.parent?.name=="RecordGrid")
                    Paint(rect.GetComponent<Image>(),Tint(32));
                if (rect.TryGetComponent<MenuSelectableFocusVisual>(out var focus)) ThemeFocus(focus);
                if (!rect.TryGetComponent<TMP_Text>(out var text)) continue;
                bool action=rect.parent.name=="SaveButton" || rect.parent.name=="RevertButton";
                if (rect.parent.parent?.name=="Grades")
                {
                    Typeset(text,rect.name=="Grade" ? text.color : (Color)Ink,25,32);
                    continue;
                }
                if (rect.name=="Grade" || rect.name=="OverallGrade") continue;
                Typeset(text,action ? Color.white : rect.name=="Title" ? (Color)Accent : (Color)Ink);
            }
        }

        private void Split(RectTransform parent,string left,string right)
        {
            leftLeaf=parent.Find(left);
            rightLeaf=parent.Find(right);
            Fit(parent,left,0,0,.46f,1);
            Fit(parent,right,.54f,0,1,1);
        }

        // Called after the screen sets its ordinary vertical navigation,
        // including after inventory updates. The existing turn relay only
        // turns at a null horizontal target. The left actions are a strip.
        internal void ConnectLeaves(List<Selectable> controls,Selectable back)
        {
            if (!leftLeaf || !rightLeaf) return;
            var actions=controls.FindAll(c=>c.transform.IsChildOf(leftLeaf));
            var options=controls.FindAll(c=>c.transform.IsChildOf(rightLeaf));
            if (actions.Count==0 || options.Count==0) return;
            if (!options.Contains(lastOption)) lastOption=options[0];
            innerAction=actions[actions.Count-1];
            for (int i=0;i<actions.Count;i++)
            {
                actions[i].navigation=new Navigation
                {
                    mode=Navigation.Mode.Explicit,
                    selectOnLeft=i>0 ? actions[i-1] : null,
                    selectOnRight=i+1<actions.Count ? actions[i+1] : lastOption,
                    selectOnUp=lastOption,
                    selectOnDown=back
                };
            }
            for (int i=0;i<options.Count;i++)
            {
                options[i].navigation=new Navigation
                {
                    mode=Navigation.Mode.Explicit,
                    selectOnLeft=innerAction,
                    selectOnUp=i>0 ? options[i-1] : back,
                    selectOnDown=i+1<options.Count ? options[i+1] : back
                };
            }
            if (back)
            {
                var nav=back.navigation;
                nav.selectOnUp=options[options.Count-1];
                nav.selectOnDown=options[0];
                back.navigation=nav;
            }
        }

        private void RememberOption(DossierRowView row)
        {
            if (!innerAction || !row.Button || !row.transform.IsChildOf(rightLeaf)) return;
            lastOption=row.Button;
            var nav=innerAction.navigation;
            nav.selectOnRight=nav.selectOnUp=lastOption;
            innerAction.navigation=nav;
        }

        private void Fit(RectTransform root,string path,float x,float y,float right,float top)
        {
            var r=(RectTransform)root.Find(path);
            if (r) Position(r,x,y,right,top);
        }

        private void LayoutProgress(RectTransform column)
        {
            // The dossier stacks fixed-height blocks; fit all six stats
            // below the rank without making the book itself scroll.
            Disable(column.GetComponent<LayoutGroup>());
            Fit(column,"ProgressHeader",0,.945f,1,1);
            Fit(column,"XpBarParent",0,.9f,1,.935f);
            Fit(column,"RankRow",0,.787f,1,.885f);
            Fit(column,"NatureHeader",0,.714f,1,.77f);
            Fit(column,"NatureColumns",0,.66f,1,.705f);
            Fit(column,"NatureList",0,0,1,.65f);
            var list=(RectTransform)column.Find("NatureList");
            Disable(list.GetComponent<LayoutGroup>());
            int index=0;
            foreach (RectTransform stat in list)
            {
                float top=1-index++/(float)list.childCount;
                Position(stat,0,top-.94f/list.childCount,1,top);
                Disable(stat.GetComponent<LayoutGroup>());
                Fit(stat,"Name",.03f,0,.47f,1);
                Fit(stat,"Base",.49f,0,.68f,1);
                Fit(stat,"Value",.73f,0,.96f,1);
            }
            Fit(column,"NatureColumns/Stat",.03f,0,.47f,1);
            Fit(column,"NatureColumns/Base",.49f,0,.68f,1);
            Fit(column,"NatureColumns/Iv",.73f,0,.96f,1);
        }

        private void LayoutSummary(RectTransform content)
        {
            Disable(content.GetComponent<ScrollRect>());
            var body=(RectTransform)content.Find("Body");
            Position(body,0,0,1,1);
            Split(body,"PhotoColumn","RecordColumn");
            var photo=(RectTransform)body.Find("PhotoColumn");
            var record=(RectTransform)body.Find("RecordColumn");
            Disable(photo.GetComponent<LayoutGroup>());
            Disable(record.GetComponent<LayoutGroup>());
            Fit(photo,"Photo",0,.465f,1,1);
            Fit(photo,"StampSlot",0,.407f,1,.465f);
            Fit(photo,"RankRow",0,.30f,1,.40f);
            Fit(photo,"XpBar",.02f,.26f,.98f,.28f);
            Fit(photo,"XpLabel",0,.20f,1,.25f);
            Hide("Content/Body/PhotoColumn/RecoveredStamp");

            // Keep the identity fields with the portrait. The name already
            // appears above this page and the species and trait stay live.
            var fields=(RectTransform)record.Find("Fields");
            int ordinal=fields.GetSiblingIndex();
            fields.SetParent(photo,false);
            undo.Push(()=>{ if(fields && record) { fields.SetParent(record,false); fields.SetSiblingIndex(ordinal); } });
            Position(fields,0,0,1,.19f);
            Hide("Content/Body/RecordColumn/NameBlock/NameTag");
            Hide("Content/Body/RecordColumn/NameBlock/Name");
            Hide("Content/Body/RecordColumn/NameBlock/NameRule");
            Fit(record,"NameBlock",0,.92f,1,1);
            Fit(record,"NameBlock/Species",0,.06f,.66f,.94f);
            Fit(record,"Cards",0,.26f,1,.905f);
            var cards=(RectTransform)record.Find("Cards");
            Disable(cards.GetComponent<LayoutGroup>());
            Fit(cards,"ReportCard",0,.36f,1,1);
            Fit(cards,"ReportCard/Title",.035f,.84f,.51f,.98f);
            Fit(cards,"ReportCard/Subtitle",.52f,.84f,.965f,.98f);
            Fit(cards,"ReportCard/Grades",.035f,.125f,.745f,.845f);
            // Replace the dossier's 20-unit preferred line heights and narrow
            // grade cells with six equal lines. Keep the live grade colors.
            var grades=(RectTransform)cards.Find("ReportCard/Grades");
            Disable(grades.GetComponent<LayoutGroup>());
            int line=0;
            foreach (RectTransform grade in grades)
            {
                float top=1-line++/(float)grades.childCount;
                Position(grade,0,top-1f/grades.childCount,1,top);
                Disable(grade.GetComponent<LayoutGroup>());
                Fit(grade,"Stat",0,0,.68f,1);
                Fit(grade,"Leader",.69f,.47f,.86f,.53f);
                Fit(grade,"Grade",.87f,0,1,1);
            }
            Fit(cards,"ReportCard/MaxHp",.035f,.008f,.39f,.115f);
            Fit(cards,"ReportCard/Verdict",.43f,.008f,.97f,.115f);
            Fit(cards,"FieldNotesCard",0,0,1,.34f);
            Fit(cards,"FieldNotesCard/Title",.035f,.74f,.965f,.96f);
            Fit(cards,"FieldNotesCard/Notes",.035f,.045f,.965f,.735f);
            Fit(cards,"CaptureMoveCard",0,0,1,.365f);
            Fit(record,"Loadout",0,0,1,.245f);
            var grid=record.Find("Loadout/Moves").GetComponent<GridLayoutGroup>();
            if (grid)
            {
                var size=grid.cellSize;
                var count=grid.constraintCount;
                undo.Push(()=>{ if(grid) { grid.cellSize=size; grid.constraintCount=count; } });
                grid.constraintCount=2;
                grid.cellSize=new Vector2(Mathf.Max(1,(record.rect.width-grid.padding.horizontal-grid.spacing.x)*.5f),42);
            }
        }

        private Color32 Tint(byte alpha) => new Color32(Accent.r,Accent.g,Accent.b,alpha);

        private void ThemeFocus(MenuSelectableFocusVisual focus)
        {
            var original=focus.FocusTint;
            undo.Push(()=>{ if(focus) focus.FocusTint=original; });
            focus.FocusTint=Accent;
        }

        private void Flatten(RectTransform rect)
        {
            var rotation=rect.localRotation;
            undo.Push(()=>{ if(rect) rect.localRotation=rotation; });
            rect.localRotation=Quaternion.identity;
        }

        private void Paint(Image image,Color color)
        {
            if (!image) return;
            var prior=image.color;
            var sprite=image.sprite;
            var type=image.type;
            undo.Push(()=>{ if(image) { image.sprite=sprite; image.type=type; image.color=prior; } });
            if (type!=Image.Type.Filled)
            {
                image.sprite=null;
                image.type=Image.Type.Simple;
            }
            image.color=color;
        }

        private void Typeset(TMP_Text t,Color color,float minimum=16,float maximum=0)
        {
            var original=t.color;
            bool auto=t.enableAutoSizing;
            float min=t.fontSizeMin,max=t.fontSizeMax,size=t.fontSize;
            var overflow=t.overflowMode;
            undo.Push(()=>
            {
                if (!t) return;
                t.color=original;
                t.fontSize=size;
                t.fontSizeMin=min;
                t.fontSizeMax=max;
                t.enableAutoSizing=auto;
                t.overflowMode=overflow;
            });
            t.color=color;
            t.fontSizeMax=maximum>0 ? maximum : Mathf.Max(size,21);
            t.fontSizeMin=Mathf.Min(minimum,t.fontSizeMax);
            t.enableAutoSizing=true;
            t.overflowMode=TextOverflowModes.Ellipsis;
        }

        // A full-width dossier row would push its label through the gutter.
        // Give the existing children explicit lanes; the list still owns height.
        private void LayoutRow(DossierRowView row)
        {
            var root=(RectTransform)row.transform;
            row.SetBookAccent(Accent);
            row.Focused+=RememberOption;
            undo.Push(()=>
            {
                if (!row) return;
                row.Focused-=RememberOption;
                row.SetBookAccent(null);
            });
            Paint(root.GetComponent<Image>(),Tint(32));
            if (root.TryGetComponent<MenuSelectableFocusVisual>(out var focus)) ThemeFocus(focus);
            foreach (var label in root.GetComponentsInChildren<TMP_Text>(true))
                Typeset(label,label.transform.parent.name=="Chip" ? Color.white : (Color)Ink);
            if (!root.Find("Text") && !root.Find("Option")) return; // Summary loadout chip.
            Disable(root.GetComponent<HorizontalLayoutGroup>());
            if (root.TryGetComponent<LayoutElement>(out var item))
            {
                float original=item.preferredHeight;
                undo.Push(()=>{ if(item) item.preferredHeight=original; });
                item.preferredHeight=Mathf.Max(88,original);
            }
            if (root.Find("Option"))
            {
                Fit(root,"Slot",.03f,.52f,.55f,.98f);
                Fit(root,"Previous",.01f,.035f,.105f,.51f);
                Fit(root,"Option",.115f,.035f,.723f,.51f);
                Fit(root,"Next",.89f,.035f,.99f,.51f);
            }
            else
            {
                Fit(root,"TypeIcon",.035f,.28f,.106f,.77f);
                Fit(root,"RarityPip",.01f,.42f,.028f,.58f);
                bool slot=root.Find("Slot");
                Fit(root,"Slot",.11f,.54f,.245f,.96f);
                Fit(root,"Text",.11f,.035f,.702f,.975f);
                var text=(RectTransform)root.Find("Text");
                Disable(text.GetComponent<VerticalLayoutGroup>());
                Fit(text,"Title",slot ? .24f : 0,.52f,1,1);
                Fit(text,"Meta",0,0,1,.50f);
                Fit(root,"Chance",.71f,.055f,.824f,.47f);
            }
            Fit(root,"Chip",root.Find("Chance") ? .828f : .73f,.06f,
                root.Find("Option") ? .888f : .98f,.46f);
            Fit(root,"Lock",.94f,.565f,.98f,.89f);
            Fit(root,"StampSlot",.706f,.535f,.93f,.98f);
            Fit(root,"Counter",.565f,.52f,.933f,.98f);
        }

        private void HideObject(RectTransform target)
        {
            bool visible=target.gameObject.activeSelf;
            undo.Push(()=>{ if(target) target.gameObject.SetActive(visible); });
            target.gameObject.SetActive(false);
        }

        private void Hide(string path)
        {
            var target=page.Find(path);
            if (target) HideObject((RectTransform)target);
        }

        private void Disable(Behaviour target)
        {
            if (!target || !target.enabled) return;
            undo.Push(()=>{ if(target) target.enabled=true; });
            target.enabled=false;
        }

        private void Position(RectTransform r,float x,float y,float right,float top)
        {
            var lo=r.anchorMin; var hi=r.anchorMax; var pivot=r.pivot;
            var pos=r.anchoredPosition; var size=r.sizeDelta;
            undo.Push(()=>
            {
                if (!r) return;
                r.anchorMin=lo; r.anchorMax=hi; r.pivot=pivot;
                r.sizeDelta=size; r.anchoredPosition=pos;
            });
            Place(r,x,y,right,top);
        }

        private static void Place(RectTransform r,float x,float y,float right,float top)
        {
            r.anchorMin=new Vector2(x,y);
            r.anchorMax=new Vector2(right,top);
            r.offsetMin=r.offsetMax=Vector2.zero;
        }

        private static RectTransform Rect(string name,RectTransform parent,float x,float y,float right,float top)
        {
            var go=new GameObject(name,typeof(RectTransform));
            go.layer=parent.gameObject.layer;
            var r=(RectTransform)go.transform;
            r.SetParent(parent,false);
            Place(r,x,y,right,top);
            return r;
        }

        private static Image Fill(RectTransform r,Color color)
        {
            var image=r.gameObject.AddComponent<Image>();
            image.raycastTarget=false;
            image.color=color;
            return image;
        }

        private TMP_Text Text(RectTransform parent,string value,float x,float y,float right,float top,
            float size,TextAlignmentOptions alignment)
        {
            var text=Rect("Ink",parent,x,y,right,top).gameObject.AddComponent<TextMeshProUGUI>();
            if (font) text.font=font;
            text.raycastTarget=false;
            text.richText=false;
            text.color=Ink;
            text.alignment=alignment;
            text.fontSizeMax=size;
            text.fontSizeMin=17;
            text.enableAutoSizing=true;
            text.overflowMode=TextOverflowModes.Ellipsis;
            text.text=value;
            return text;
        }

        private static void Remove(RectTransform r)
        {
            if (!r) return;
            r.gameObject.SetActive(false);
            r.SetParent(null,false);
            if (Application.isPlaying) UnityEngine.Object.Destroy(r.gameObject);
            else UnityEngine.Object.DestroyImmediate(r.gameObject);
        }

        public void Dispose()
        {
            while (undo.Count>0) undo.Pop().Invoke();
        }
    }
}