using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Per-type card colours shared with the Chainlings tab: its type chrome palette implements this, so combat screens
    /// can dress a Chainling in its type colours without referencing the menu assembly.
    /// </summary>
    public interface IChainlingTypeChromePalette
    {
        /// <summary>The card background shape (a sliced sprite, tinted per type).</summary>
        Sprite BackgroundSprite { get; }

        /// <summary>The card background colour for a type.</summary>
        Color ResolveBackgroundColor(ChainlingType type);

        /// <summary>The pedestal dither colour for a type.</summary>
        Color ResolvePedestalColor(ChainlingType type);
    }
}
