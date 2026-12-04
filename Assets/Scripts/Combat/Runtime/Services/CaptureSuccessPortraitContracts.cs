using System.Collections;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Species portrait shown after a successful capture, before the dossier.
    /// Kept in Combat.Runtime so capture does not depend on the starter UI assembly.
    /// </summary>
    public sealed class CaptureSuccessPortraitRequest
    {
        public string speciesDisplayName;
        public CombatVisualProfileSO visualProfile;
        public Sprite fallbackSprite;

        /// <summary>First time this profile files the species: the portrait slams NEW ENTRY.</summary>
        public bool newSpeciesEntry;

        /// <summary>The species' register number ("NO. 012"), shown on the NEW ENTRY stamp.</summary>
        public string registerNumber = "";
    }

    public interface ICaptureSuccessPortraitPresenter
    {
        IEnumerator Present(CaptureSuccessPortraitRequest request);
    }
}
