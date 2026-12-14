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
        private readonly Image portrait;
        private readonly TMP_Text[] keys = new TMP_Text[3], values = new TMP_Text[3];
        private readonly TMP_Text heading;
        private readonly Dictionary<string,TMP_Text> styleRows = new Dictionary<string,TMP_Text>();
        private static readonly Color32 Ink = new Color32(76,62,36,255);
        private static readonly Color32 Rule = new Color32(171,148,122,255);
        private static readonly Color32 Accent = new Color32(122,48,69,255);

        internal BoundBookSpread(RectTransform sheet, TMP_FontAsset face, string section)
        {
            page = sheet;
            font = face;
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
                if (section == "INDEX") LayoutIndex();
                else
                {
                    portrait = Fill(Rect("Chainling",paper,.084f,.445f,.416f,.855f),Color.white);
                    portrait.preserveAspect = true;
                    LayoutDetails();
                }
                for (int i=0;i<3;i++)
                {
                    float y=.292f-i*.107f;
                    Fill(Rect("Leader",paper,.038f,y,.462f,y+.0025f),Rule);
                    keys[i]=Text(paper,"",.038f,y+.003f,.215f,y+.099f,28,TextAlignmentOptions.MidlineLeft);
                    values[i]=Text(paper,"",.215f,y+.003f,.462f,y+.099f,29,TextAlignmentOptions.MidlineRight);
                    values[i].color=Accent;
                }
                if (!portrait)
                {
                    Text(paper,"BOUND",.055f,.58f,.445f,.755f,54,TextAlignmentOptions.Center).color=Accent;
                    Text(paper,"Encyclopedia",.055f,.477f,.445f,.594f,32,TextAlignmentOptions.Center);
                    Text(paper,"Encyclopedia",.54f,.06f,.96f,.17f,26,TextAlignmentOptions.Center);
                }
            }
            catch { Dispose(); throw; }
        }

        internal void Bind(string title, Sprite sprite, string key1,string val1,string key2,string val2,string key3,string val3)
        {
            heading.text = title;
            if (portrait)
            {
                portrait.sprite = sprite;
                portrait.enabled = sprite;
            }
            keys[0].text=key1; values[0].text=val1;
            keys[1].text=key2; values[1].text=val2;
            keys[2].text=key3; values[2].text=val3;
        }

        internal void StyleLine(string key,string value)
        {
            if (styleRows.TryGetValue(key,out var label) && label) label.text = value;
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
                float top=1-index++*.2f;
                Position(row,0,top-.17f,1,top);
                Disable(row.GetComponent<LayoutGroup>());
                foreach (RectTransform part in row)
                {
                    switch (part.name)
                    {
                        case "Title": Position(part,.05f,0,.52f,1); break;
                        case "Leader":
                            Position(part,.53f,0,.82f,1);
                            if (part.TryGetComponent<TMP_Text>(out var dots))
                            {
                                var overflow=dots.overflowMode;
                                undo.Push(()=>{ if(dots) dots.overflowMode=overflow; });
                                dots.overflowMode=TextOverflowModes.Truncate;
                            }
                            break;
                        case "PageNumber": Position(part,.84f,0,.96f,1); break;
                        case "Selector": Position(part,0,0,1,1); break;
                    }
                }
            }
        }

        private void LayoutDetails()
        {
            var content=(RectTransform)page.Find("Content");
            Position(content,.535f,.055f,.966f,.85f);
            var viewport=(RectTransform)content.Find("Viewport");
            if (content.Find("LeftColumn")) LayoutGrowth(content);
            else Position(viewport,0,0,1,1);
            if (viewport && viewport.Find("RightRows") is RectTransform look)
            {
                // The authored style wireframe is read-only. Retain its
                // real row selection but replace the example copy.
                Disable(viewport.GetComponent<LayoutGroup>());
                Hide("Content/Viewport/LeftRows");
                Position(look,0,1,1,1);
                look.pivot = new Vector2(.5f,1);
                var scroll=content.GetComponent<ScrollRect>();
                var old=scroll.content;
                undo.Push(()=>{ if (scroll) scroll.content=old; });
                scroll.content=look;
                Hide("Content/Viewport/RightRows/SaveStyle");
                foreach (RectTransform item in look)
                {
                    var t=item.Find("Label")?.GetComponent<TMP_Text>();
                    if (!t) continue;
                    styleRows[item.name]=t;
                    string original=t.text;
                    undo.Push(()=>{ if(t) t.text=original; });
                }
            }
            foreach (var t in content.GetComponentsInChildren<TMP_Text>(true))
            {
                bool auto=t.enableAutoSizing;
                float min=t.fontSizeMin, max=t.fontSizeMax, size=t.fontSize;
                undo.Push(()=>{ if(t) { t.enableAutoSizing=auto; t.fontSize=size; t.fontSizeMin=min; t.fontSizeMax=max; } });
                t.fontSizeMax=Mathf.Max(t.fontSize,24);
                t.fontSizeMin=Mathf.Min(17,t.fontSizeMax);
                t.enableAutoSizing=true;
            }
        }
        // Stack both existing growth columns in a single scrolling right leaf.
        private void LayoutGrowth(RectTransform content)
        {
            Disable(content.GetComponent<LayoutGroup>());
            Hide("Content/Divider");
            // The progression panel probes transform.Find("Content") on
            // every bind, so keep that root in place even during a refresh.
            var viewport=Rect("Growth viewport",content,0,0,1,1);
            undo.Push(()=>Remove(viewport));
            viewport.gameObject.AddComponent<RectMask2D>();
            var hit=Fill(viewport,Color.clear);
            hit.raycastTarget=true;
            var rows=Rect("Growth rows",viewport,0,1,1,1);
            rows.pivot=new Vector2(.5f,1);
            rows.sizeDelta=new Vector2(0,1660);
            rows.anchoredPosition=Vector2.zero;
            void StackColumn(string name,float bottom,float top)
            {
                var column=(RectTransform)content.Find(name);
                int sibling=column.GetSiblingIndex();
                column.SetParent(rows,false);
                undo.Push(()=>
                {
                    if (!column || !content) return;
                    column.SetParent(content,false);
                    column.SetSiblingIndex(sibling);
                });
                Position(column,0,bottom,1,top);
            }
            StackColumn("LeftColumn",.435f,1);
            StackColumn("RightColumn",0,.427f);
            var scroll=viewport.gameObject.AddComponent<ScrollRect>();
            scroll.horizontal=false;
            scroll.viewport=viewport;
            scroll.content=rows;
            scroll.scrollSensitivity=36;
            // Growth has no authored buttons. Give controller users focus
            // stops for the same sections they can swipe through on touch.
            void FocusStop(string name,float bottom,float top)
            {
                var bar=Fill(Rect(name,rows,0,bottom,.006f,top),Color.white);
                var stop=bar.gameObject.AddComponent<Selectable>();
                stop.targetGraphic=bar;
                var colors=stop.colors;
                colors.normalColor=colors.disabledColor=Color.clear;
                colors.highlightedColor=colors.selectedColor=Accent;
                colors.fadeDuration=0;
                stop.colors=colors;
            }
            FocusStop("Progress",.84f,1);
            FocusStop("Nature",.435f,.84f);
            FocusStop("Record",0,.427f);
            viewport.gameObject.AddComponent<ChainlingDossierFocusScroll>();
        }

        private void Hide(string path)
        {
            var target=page.Find(path);
            if (!target) return;
            bool visible=target.gameObject.activeSelf;
            undo.Push(()=>{ if(target) target.gameObject.SetActive(visible); });
            target.gameObject.SetActive(false);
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