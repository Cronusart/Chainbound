namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Why the RAM shop is opening and what it shows first. The hub entry and HUD Select open it plainly; a narrative step
    /// (Rog's variant offer) passes a target so the shop lands on the pack that covers it.
    /// </summary>
    public sealed class RamShopOpenRequest
    {
        public const string SourceHub = "hub";
        public const string SourceHudSelect = "hud_select";
        public const string SourceNarrative = "narrative";

        /// <summary>Who opened the shop, for diagnostics: <see cref="SourceHub"/>, <see cref="SourceHudSelect"/>, ...</summary>
        public string Source = "";

        /// <summary>RAM the player is trying to reach (an offer's price). 0 for none.</summary>
        public int TargetRam;

        /// <summary>Catalog SKU to focus when it is on sale; wins over <see cref="TargetRam"/>.</summary>
        public string PreselectSku = "";

        /// <summary>A short banner line, e.g. "ROG'S VARIANT · 1,000 RAM".</summary>
        public string ReasonLine = "";

        /// <summary>Who asked, shown as the banner's tag (e.g. "ROG"). Empty for none.</summary>
        public string SpeakerName = "";

        public bool HasTarget => TargetRam > 0 || !string.IsNullOrWhiteSpace(PreselectSku);

        public static RamShopOpenRequest From(string source)
        {
            return new RamShopOpenRequest { Source = source ?? "" };
        }
    }
}
