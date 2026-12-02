using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    public sealed class EquipmentWorkbenchPanel : MonoBehaviour
    {
        private enum Page { Recipes, Equipment, Materials, Modify }
        private Page page, entryPage;
        private TMP_Text heading, details, status;
        private RectTransform controls;
        private Action closed;
        private readonly List<Button> buttons = new List<Button>();
        private int cursor, pageIndex, socket = 1, pool;
        private bool busy;
        private EquipmentCommand confirmation;
        private string confirmCopy;
        private string displayedProfile;
        private static EquipmentState State => EquipmentWorkbench.Current;
        private static EquipmentCatalog Catalog => EquipmentWorkbench.Catalog;

        private void OnEnable() => EquipmentWorkbench.Changed += OnWorkbenchChanged;
        private void OnDisable() => EquipmentWorkbench.Changed -= OnWorkbenchChanged;
        private void OnWorkbenchChanged()
        {
            string active = GameSessionContext.Instance?.PlayerProfileId;
            if (active != displayedProfile)
            {
                displayedProfile = active;
                confirmation = null;
                page = entryPage;
                pageIndex = cursor = 0;
                if (status != null) status.text = "";
            }
            if (heading != null && !busy) Render();
        }

        public static EquipmentWorkbenchPanel Create(Transform parent, Action closed)
        {
            var backdrop = PlayerMenuUiFactory.CreateImage("EquipmentWorkbench", parent, new Color(.04f, .06f, .10f, .98f));
            backdrop.raycastTarget = true;
            PlayerMenuUiFactory.Stretch(backdrop.rectTransform);
            var panel = backdrop.gameObject.AddComponent<EquipmentWorkbenchPanel>();
            panel.closed = closed;
            var content = PlayerMenuUiFactory.CreateRect("Content", backdrop.transform);
            Place(content, .21f, .055f, .79f, .94f);
            panel.heading = Label(content, "Title", .86f, 1, 40);
            panel.details = Label(content, "Details", .33f, .86f, 29);
            panel.status = Label(content, "Status", .22f, .33f, 22);
            panel.controls = PlayerMenuUiFactory.CreateRect("Actions", content);
            Place(panel.controls, 0, 0, 1, .22f);
            return panel;
        }
        private static TMP_Text Label(Transform parent, string name, float bottom, float top, float size)
        {
            var label = PlayerMenuUiFactory.CreateText(name, parent, "", size, TextAlignmentOptions.MidlineLeft);
            label.enableAutoSizing = true;
            label.fontSizeMin = size * .56f;
            label.fontSizeMax = size;
            label.richText = false;
            Place(label.rectTransform, 0, bottom, 1, top);
            return label;
        }
        private static void Place(RectTransform rect, float left, float bottom, float right, float top)
        {
            rect.anchorMin = new Vector2(left, bottom);
            rect.anchorMax = new Vector2(right, top);
            rect.offsetMin = rect.offsetMax = Vector2.zero;
        }
        public void Open(string category)
        {
            entryPage = category switch
            {
                "materials" => Page.Materials,
                PlayerItemCategoryKeys.Cosmetic => Page.Equipment,
                _ => Page.Recipes,
            };
            gameObject.SetActive(true);
            transform.SetAsLastSibling();
            confirmation = null;
            page = entryPage;
            pageIndex = cursor = 0;
            _ = Run(null, entryPage == Page.Recipes);
        }
        public void Back()
        {
            if (confirmation != null) { confirmation = null; Render(); return; }
            if (busy) return;
            if (page == Page.Modify) { page = Page.Equipment; Render(); return; }
            gameObject.SetActive(false);
            closed?.Invoke();
        }
        public void Move(Vector2 direction)
        {
            if (buttons.Count == 0 || busy || direction.sqrMagnitude < .04f) return;
            if (Mathf.Abs(direction.y) > Mathf.Abs(direction.x))
            {
                int row = direction.y < 0 ? 1 : 0;
                if (row * 3 < buttons.Count)
                    cursor = Math.Min(row * 3 + cursor % 3, buttons.Count - 1);
            }
            else
            {
                int rowStart = cursor / 3 * 3;
                int rowSize = Math.Min(3, buttons.Count - rowStart);
                cursor = rowStart + (cursor % 3 + (direction.x > 0 ? 1 : -1) + rowSize) % rowSize;
            }
            Focus();
        }
        public void Submit()
        {
            if (!busy && cursor < buttons.Count) buttons[cursor].onClick.Invoke();
        }
        private void Focus()
        {
            if (buttons.Count == 0) return;
            cursor = Mathf.Clamp(cursor, 0, buttons.Count - 1);
            EventSystem.current?.SetSelectedGameObject(buttons[cursor].gameObject);
        }
        private void ActionButton(string label, Action activate)
        {
            int i = buttons.Count;
            var button = PlayerMenuUiFactory.CreateButton(label, controls, label, PlayerMenuUiFactory.PanelAlt);
            button.GetComponentInChildren<TMP_Text>().enableAutoSizing = true;
            Place((RectTransform)button.transform, (i % 3) / 3f + .006f, i < 3 ? .52f : .02f,
                (i % 3 + 1) / 3f - .006f, i < 3 ? .98f : .48f);
            button.onClick.AddListener(() => { if (!busy) activate(); });
            buttons.Add(button);
        }
        private void Render()
        {
            foreach (var b in buttons) { b.gameObject.SetActive(false); Destroy(b.gameObject); }
            buttons.Clear();
            heading.text = page == Page.Materials ? "Materials" : page == Page.Equipment ? "Cosmetics" : "Workbench";
            if (busy) { details.text = "Syncing with your profile…"; return; }
            if (confirmation != null)
            {
                details.text = confirmCopy;
                ActionButton("Go back", Back);
                ActionButton("Confirm", () => { var cmd = confirmation; confirmation = null; _ = Run(cmd); });
            }
            else if (page == Page.Materials && State != null) RenderMaterials();
            else if (EquipmentWorkbench.Pending != null)
            {
                details.text = "A previous action is awaiting its result. Resume to check it with the same request.";
                ActionButton("Resume", () => _ = Run(EquipmentWorkbench.Pending));
                ActionButton("Close", Back);
            }
            else if (State == null)
            {
                details.text = "Connect to your profile to load cosmetics and materials.";
                ActionButton("Retry", () => _ = Run(null));
                ActionButton("Close", Back);
            }
            else if (page == Page.Recipes && !State.workbench_unlocked)
            {
                details.text = "Workbench locked\nRepair the Luminarian after clearing the sewer drain to unlock crafting. Manage owned gear and drops from Cosmetics and Materials.";
                ActionButton("Close", Back);
            }
            else if (page == Page.Recipes) RenderRecipe();
            else RenderItem();
            Focus();
        }
        private async Task Run(EquipmentCommand cmd, bool findPin = false)
        {
            if (busy) return;
            busy = true;
            status.text = "";
            Render();
            try
            {
                if (cmd == null) await EquipmentWorkbench.RefreshAsync();
                else await EquipmentWorkbench.SendAsync(cmd);
                if (this == null) return;
                status.text = cmd?.action switch
                {
                    "craft" => "Cosmetic crafted.",
                    "equip" => "Cosmetic equipped.",
                    "unequip" => "Cosmetic removed.",
                    "pin_recipe" => string.IsNullOrEmpty(cmd.definition_id) ? "Recipe unpinned." : "Recipe pinned.",
                    "modify" or "clear" => "Modifiers updated.",
                    _ => "",
                };
                if (findPin && State?.recipes != null)
                    pageIndex = Math.Max(0, Array.FindIndex(State.recipes, r => r.definition_id == State.pinned_recipe_id));
            }
            catch (Exception e)
            {
                if (this != null) status.text = e.Message;
                if (cmd != null && (cmd.action == "modify" || cmd.action == "clear"))
                {
                    // The server may have reserved the roll before the connection was interrupted.
                    try { await EquipmentWorkbench.RefreshAsync(); }
                    catch (Exception) { /* Opening the workbench reloads the same profile record. */ }
                }
            }
            finally
            {
                busy = false;
                if (this != null && isActiveAndEnabled) Render();
            }
        }
        private void Confirm(EquipmentCommand cmd, string copy)
        {
            cmd.player_profile_id = State?.player_profile_id;
            confirmation = cmd; confirmCopy = copy; cursor = 0; Render();
        }
        private static string Words(string id) => string.IsNullOrEmpty(id) ? "" : id.Replace('_', ' ');
        private static string Range(string id)
        {
            var effect = EquipmentWorkbench.FindEffect(id);
            return effect == null ? Words(id) : $"{effect.name} +{effect.min}–{effect.max}{effect.unit}";
        }
        private static string Family(string id) => Catalog?.families?.FirstOrDefault(f => f.id == id)?.name ?? Words(id);
        private static string Sources(string id)
        {
            var f = Catalog?.families?.FirstOrDefault(x => x.id == id);
            return f == null ? Words(id) : $"{string.Join(", ", f.species ?? Array.Empty<string>())} • {f.source}";
        }
        private void Browse(int count, int delta)
        {
            if (count > 0) pageIndex = (pageIndex + delta + count) % count;
            Render();
        }
        private void RenderMaterials()
        {
            heading.text = "Materials";
            var families = Catalog?.families ?? Array.Empty<EquipmentFamily>();
            var grades = Catalog?.grades ?? Array.Empty<EquipmentGrade>();
            if (families.Length > 0)
            {
                int pages = families.Length + 1;
                pageIndex = Mathf.Clamp(pageIndex, 0, pages - 1);
                if (pageIndex == families.Length)
                {
                    details.text = $"Ferryman’s salvage\nWaterlogged planks   {State.Owned("sewer_wood","raw")}\nBent brackets   {State.Owned("bent_brackets","raw")}\nFrayed rope   {State.Owned("frayed_rope","raw")}\nTorn tarp   {State.Owned("torn_tarp","raw")}\nCollected from sewer debris and encounters.";
                    ActionButton("Previous", () => Browse(pages, -1));
                    ActionButton("Next", () => Browse(pages, 1));
                    ActionButton("Close", Back);
                    return;
                }
                var family = families[pageIndex];
                var counts = grades.Select(g => $"{char.ToUpperInvariant(g.id[0])}{g.id.Substring(1)}   {State.Owned(family.id, g.id)}");
                details.text = $"{family.name}  •  {pageIndex + 1}/{pages}\n{string.Join("\n", counts)}\n{Sources(family.id)}\nUnstitching Picks   {State.picks}";
                if (!State.workbench_unlocked)
                    details.text += "\nRepair the Luminarian after clearing the sewer drain to unlock crafting.";
                ActionButton("Previous", () => Browse(pages, -1));
                ActionButton("Next", () => Browse(pages, 1));
            }
            else details.text = "Material catalog unavailable.";
            ActionButton("Close", Back);
        }
        private void RenderRecipe()
        {
            var recipes = State.recipes;
            if (recipes.Length == 0) { details.text = "No recipes available."; ActionButton("Close", Back); return; }
            pageIndex = Mathf.Clamp(pageIndex, 0, recipes.Length - 1);
            var r = recipes[pageIndex];
            bool pinned = r.definition_id == State.pinned_recipe_id;
            heading.text = $"{r.display_name}  •  {r.slot}  •  {r.rarity}";
            var text = new StringBuilder().AppendLine($"Recipe {pageIndex + 1}/{recipes.Length}{(pinned ? "  •  Pinned" : "")}")
                .AppendLine($"65% {Range(r.effect_a)}   /   35% {Range(r.effect_b)}");
            bool affordable = r.cost != null && r.cost.Length > 0;
            foreach (var c in r.cost ?? Array.Empty<EquipmentMaterial>())
            {
                int count = State.Owned(c.affinity, c.grade);
                affordable &= count >= c.quantity;
                float chance = (Catalog?.grades?.FirstOrDefault(g => g.id == c.grade)?.chance_bps ?? 0)
                    * (1 + EquipmentWorkbench.Bonus("material_find") * .01f) / 100f;
                text.AppendLine($"{Words(c.grade)} {Family(c.affinity)}   {count}/{c.quantity}   ({Math.Min(100f, chance):0.##}% per defeat)");
            }
            text.AppendLine(Sources(r.primary_affinity)).AppendLine(Sources(r.secondary_affinity));
            int craftsmanship = EquipmentWorkbench.Bonus("craftsmanship");
            if (craftsmanship > 0)
                text.Append($"Craftsmanship {craftsmanship}% · chance to keep the better of two strength rolls.");
            details.text = text.ToString();
            ActionButton("Previous", () => Browse(recipes.Length, -1));
            ActionButton("Next", () => Browse(recipes.Length, 1));
            if (affordable) ActionButton("Craft", () => Confirm(new EquipmentCommand { action = "craft", definition_id = r.definition_id },
                $"Spend the listed materials to craft {r.display_name}?\n65% {Range(r.effect_a)}\n35% {Range(r.effect_b)}" +
                (craftsmanship > 0 ? $"\n{craftsmanship}% chance to keep the higher of two strength rolls." : "")));
            ActionButton(pinned ? "Unpin" : "Pin recipe", () => _ = Run(new EquipmentCommand
            {
                action = "pin_recipe", definition_id = pinned ? "" : r.definition_id, player_profile_id = State.player_profile_id
            }));
            ActionButton("Close", Back);
        }
        private void RenderItem()
        {
            var items = State.items;
            if (items.Length == 0)
            {
                details.text = "Cosmetics earned from quest rewards, events, and crafting appear here.";
                ActionButton("Close", Back);
                return;
            }
            pageIndex = Mathf.Clamp(pageIndex, 0, items.Length - 1);
            var i = items[pageIndex];
            var recipe = State.Recipe(i.definition_id);
            heading.text = (recipe?.display_name ?? Words(i.definition_id)) + (i.equipped ? "  •  Equipped" : "");
            if (page == Page.Modify) { RenderSocket(i, recipe?.primary_affinity); return; }
            var effect = EquipmentWorkbench.FindEffect(i.effect_id);
            var description = new StringBuilder($"{i.slot}   •   {recipe?.rarity}   •   {pageIndex + 1}/{items.Length}")
                .AppendLine().Append($"Innate   {EquipmentWorkbench.DisplayEffect(i.effect_id, i.strength)}");
            if (effect != null)
                description.AppendLine().Append($"{effect.category} · {effect.description}");
            for (int s = 1; s <= 2; s++)
            {
                var m = i.Modifier(s);
                description.AppendLine().Append($"Slot {s}   {(m == null ? "Empty" : EquipmentWorkbench.DisplayEffect(m.effect_id, m.strength))}");
            }
            bool locked = DateTimeOffset.TryParse(State.body_locked_until, out var until)
                && i.slot == "body" && until > DateTimeOffset.UtcNow;
            if (locked) description.AppendLine().Append($"Body slot locked until {until.ToLocalTime():g}");
            if (!string.IsNullOrEmpty(i.asset_address)) description.AppendLine().Append(i.eligible ? "Linked wallet NFT" : "Reconnect this NFT’s linked wallet to wear it.");
            if (i.effect_id == "daily_ram_capacity")
                description.AppendLine().Append($"Daily RAM earned  {State.daily_earned}/{State.daily_capacity}");
            details.text = description.ToString();
            ActionButton("Previous", () => Browse(items.Length, -1));
            ActionButton("Next", () => Browse(items.Length, 1));
            bool bank = i.effect_id == "daily_ram_capacity";
            if (!locked && i.eligible)
            {
                if (!i.equipped || bank)
                    ActionButton(bank && i.equipped ? "Renew 24h" : "Equip", () => Confirm(new EquipmentCommand { action = "equip", instance_id = i.instance_id, slot = i.slot, confirm_lock = bank },
                        bank ? $"Lock Body for 24 hours to earn up to {100 + i.strength} RAM per UTC day (currently {State.daily_capacity}).\nEstimated unlock: {DateTimeOffset.Now.AddHours(24):g zzz}. Commitment begins at server confirmation." : $"Equip {heading.text} in the {i.slot} slot?"));
                if (i.equipped && !bank) ActionButton("Unequip", () => Confirm(new EquipmentCommand { action = "unequip", slot = i.slot, instance_id = i.instance_id }, $"Unequip {heading.text}?"));
                // After expiry, banking gear can be removed or renewed independently.
                if (i.equipped && bank) ActionButton("Unequip", () => Confirm(new EquipmentCommand { action = "unequip", slot = i.slot, instance_id = i.instance_id }, "Remove the expired RAM item?"));
            }
            bool pending = State.pending_edits?.Any(edit => edit.instance_id == i.instance_id) == true;
            if (i.eligible && (State.workbench_unlocked || pending))
                ActionButton(pending ? "Resume upgrade" : "Modifiers", () => { page = Page.Modify; socket = 1; pool = cursor = 0; Render(); });
            ActionButton("Close", Back);
        }
        private void RenderSocket(EquipmentInstance i, string affinity)
        {
            var pending = State.pending_edits?.FirstOrDefault(edit => edit.instance_id == i.instance_id);
            if (pending != null)
            {
                details.text = "This item has a reserved craft. Resume with the wallet that started it to keep the same roll and material spend.";
                if (State.core_enabled) ActionButton("Resume craft", () => _ = Run(pending));
                ActionButton("Back", Back);
                return;
            }
            var m = i.Modifier(socket);
            var availablePools = Catalog?.pools ?? Array.Empty<EquipmentPool>();
            if (availablePools.Length == 0) { details.text = "Modifier recipes unavailable."; ActionButton("Back", Back); return; }
            var p = availablePools[pool % availablePools.Length];
            string[] candidates = (p.effects ?? Array.Empty<string>()).Where(id => id != i.effect_id && i.modifiers?.Any(x => x.effect_id == id) != true).ToArray();
            string cost = m != null ? $"One Unstitching Pick ({State.picks} owned) + 15 RAM ({State.ram_balance} owned)"
                : socket == 1 ? $"4 Refined + 1 Pristine {Family(affinity)}" : $"8 Refined + 2 Pristine + 1 Resonant {Family(affinity)}";
            string text = m != null ? $"Clear slot {socket} · {EquipmentWorkbench.DisplayEffect(m.effect_id, m.strength)}\n{cost}"
                : $"Fill slot {socket}  •  {Words(p.id)}\n{cost}\n{string.Join("\n", candidates.Select(id => $"{100d / candidates.Length:0.#}%   {Range(id)}"))}\nThe first modifier mints an NFT held on your linked wallet. Transfers are disabled in the Devnet pilot.";
            int craftsmanship = EquipmentWorkbench.Bonus("craftsmanship");
            if (m == null && craftsmanship > 0)
                text += $"\nCraftsmanship {craftsmanship}% · chance to keep the better of two strength rolls.";
            details.text = text;
            ActionButton("Other slot", () => { socket = 3 - socket; Render(); });
            if (m == null) ActionButton("Change pool", () => { pool = (pool + 1) % availablePools.Length; Render(); });
            if (!State.workbench_unlocked) details.text += "\nRepair the Luminarian to unlock new upgrades.";
            else if (!State.core_enabled) details.text += "\nNFT crafting is currently unavailable.";
            else if (i.equipped) details.text += "\nUnequip this item to change its modifiers.";
            else if (socket == 2 && string.IsNullOrEmpty(i.asset_address)) details.text += "\nAdd the first modifier in slot 1.";
            else if (m != null || candidates.Length > 0)
                ActionButton(m == null ? "Add modifier" : "Clear modifier", () => Confirm(new EquipmentCommand {
                    action = m == null ? "modify" : "clear", instance_id = i.instance_id, modifier_slot = socket, pool = p.id }, text));
            ActionButton("Back", Back);
        }
    }
}
