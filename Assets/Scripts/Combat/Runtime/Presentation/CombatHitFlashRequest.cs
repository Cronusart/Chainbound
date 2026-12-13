using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>Which colour the battlefield gives a Chainling's hit flash.</summary>
    public enum CombatHitFlashTone
    {
        /// <summary>The target's own flash colour (white by default).</summary>
        Neutral = 0,

        /// <summary>The attack's type tone: the move's type, else the attacker's. Typeless hits stay neutral.</summary>
        AttackType = 1,
    }

    /// <summary>
    /// What a hit asks of the target's silhouette flash. The visual snaps the tone to Resurrect 64; without a tone
    /// it uses its own flash colour. Critical hits hold the flash longer. The default value is a neutral,
    /// non-critical flash.
    /// </summary>
    public readonly struct CombatHitFlashRequest
    {
        public readonly bool HasTone;
        public readonly Color Tone;
        public readonly bool Critical;

        private CombatHitFlashRequest(bool hasTone, Color tone, bool critical)
        {
            HasTone = hasTone;
            Tone = tone;
            Critical = critical;
        }

        /// <summary>A flash in the target's own colour.</summary>
        public static CombatHitFlashRequest Neutral(bool critical = false)
        {
            return new CombatHitFlashRequest(false, Color.white, critical);
        }

        /// <summary>A flash in <paramref name="tone"/>, snapped to the palette by the visual.</summary>
        public static CombatHitFlashRequest Toned(Color tone, bool critical = false)
        {
            return new CombatHitFlashRequest(true, tone, critical);
        }

        /// <summary>
        /// The flash for a hit: the type colour of <paramref name="attackType"/> (<see cref="CombatTypeColors.GetDefault"/>)
        /// when <paramref name="tone"/> is <see cref="CombatHitFlashTone.AttackType"/> and the attack has a type,
        /// otherwise neutral.
        /// </summary>
        public static CombatHitFlashRequest ForHit(CombatHitFlashTone tone, ChainlingType attackType, bool critical)
        {
            return tone == CombatHitFlashTone.AttackType && attackType != ChainlingType.None
                ? Toned(CombatTypeColors.GetDefault(attackType), critical)
                : Neutral(critical);
        }
    }
}
