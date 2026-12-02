using System.Collections.Generic;
using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Everything the Academy ID card shows, already worded: front (header, photo gear, name, title, hero stats,
    /// partner, achievement strip) and back (career record). Built by <see cref="ProfileCardModelBuilder"/>; the card
    /// view and the share renderer bind the same model, so the shared image always matches the screen.
    /// </summary>
    public sealed class ProfileCardModel
    {
        public string StudentNumber = "";
        public string EnrolledLine = "";
        public string DisplayName = "";
        public string Title = "";
        public bool Guest = true;
        public string StatusStamp = "";

        public string Captures = "0";
        public string Wins = "0";
        public int SpeciesFiled;
        public int SpeciesTotal;
        public string SpeciesLine = "";
        public float SpeciesFill;

        public ProfileGearChip Head = ProfileGearChip.Empty("head");
        public ProfileGearChip Body = ProfileGearChip.Empty("body");

        /// <summary>The party lead, or null before the player has one.</summary>
        public ProfilePartner Partner;

        public readonly List<ProfileAchievementStamp> Achievements = new List<ProfileAchievementStamp>();
        public readonly List<ProfileCareerLine> Career = new List<ProfileCareerLine>();
        public readonly List<string> CaptureRecord = new List<string>();

        /// <summary>The worn slot the equip jump points at ("head" or "body"), or "" for none.</summary>
        public string HighlightSlot = "";

        public int EarnedAchievements
        {
            get
            {
                int earned = 0;
                foreach (ProfileAchievementStamp stamp in Achievements)
                    if (stamp.Earned)
                        earned++;
                return earned;
            }
        }
    }

    /// <summary>A head or body slot on the card: the worn wearable or utility gear, or nothing on file.</summary>
    public sealed class ProfileGearChip
    {
        public const string NothingOnFile = "Nothing on file";

        public string Slot = "";
        public bool IsEmpty = true;
        public string Name = NothingOnFile;
        public string Rarity = "";
        public string Effect = "";

        /// <summary>Wearable definition id (for its baked icon), or empty for utility gear.</summary>
        public string WearableId = "";

        /// <summary>Bag item id of worn utility gear (for its inventory icon), or empty for a wearable.</summary>
        public string ItemId = "";

        public string SlotLabel => Slot == "body" ? "Body" : "Head";

        public static ProfileGearChip Empty(string slot)
        {
            return new ProfileGearChip { Slot = slot };
        }
    }

    /// <summary>The party lead: shown as a small taped photo with its type backdrop and stars.</summary>
    public sealed class ProfilePartner
    {
        public string Name = "";
        public string Species = "";
        public int Stars;
        public ChainlingSnapshot Snapshot;
    }

    /// <summary>One stamp in the achievement strip: inked when earned, a dashed "?" when not.</summary>
    public sealed class ProfileAchievementStamp
    {
        public string Id = "";
        public string Label = "";
        public string Detail = "";
        public bool Earned;
        public bool IsDexMilestone;
    }

    /// <summary>A label and value on the card's back.</summary>
    public readonly struct ProfileCareerLine
    {
        public readonly string Label;
        public readonly string Value;

        public ProfileCareerLine(string label, string value)
        {
            Label = label;
            Value = value;
        }
    }
}
