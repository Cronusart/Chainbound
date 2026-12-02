namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// What a screen asks of the tab it switches to with <see cref="PlayerMenuController.SwitchToTab"/>, for example
    /// "show the hat the player just put on".
    /// </summary>
    public sealed class PlayerMenuTabRequest
    {
        public const string ReasonEquipped = "equipped";

        /// <summary>Why the switch happened (<see cref="ReasonEquipped"/>, ...).</summary>
        public string Reason = "";

        /// <summary>A player-facing line the target screen shows, such as "Now wearing Apprentice's Cap."</summary>
        public string FocusLine = "";

        /// <summary>What the request is about: a wearable definition id or a bag item id.</summary>
        public string ItemId = "";

        /// <summary>The gear slot involved (head or body); empty when not about gear.</summary>
        public string Slot = "";
    }

    /// <summary>A tab screen that accepts a <see cref="PlayerMenuTabRequest"/>. It arrives before the screen shows.</summary>
    public interface IPlayerMenuTabRequestReceiver
    {
        void ReceiveTabRequest(PlayerMenuTabRequest request);
    }
}
