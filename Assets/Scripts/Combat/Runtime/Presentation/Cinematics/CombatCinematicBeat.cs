using System;

namespace Chainbound.Combat
{
    /// <summary>The moments of a move the battlefield presenter reports to <see cref="CombatCinematicsDirector"/>.</summary>
    public enum CombatCinematicBeatKind
    {
        /// <summary>The user starts its move (wind-up, cast or approach).</summary>
        MoveStart,
        /// <summary>A ranged move's projectile leaves the user.</summary>
        Release,
        /// <summary>A melee strike reaches its contact frame.</summary>
        Contact,
        /// <summary>A hit lands (impact VFX, hit flash and damage number play now).</summary>
        Hit,
        /// <summary>The move missed or was dodged.</summary>
        Miss,
        /// <summary>A barrier or wall took the hit.</summary>
        Blocked,
        /// <summary>A support move's effect lands on a recipient.</summary>
        Support,
        /// <summary>A Chainling is knocked out.</summary>
        KnockOut,
        /// <summary>The battle ended.</summary>
        BattleEnded,
    }

    /// <summary>One cinematic beat: what happened, to whom, and how hard.</summary>
    public struct CombatCinematicBeat
    {
        public CombatCinematicBeatKind kind;
        public CombatCinematicWeight weight;
        public ChainlingType type;
        public Combat2ChainlingView source;
        public Combat2ChainlingView target;
        /// <summary>MoveStart: the move deals damage (melee or ranged).</summary>
        public bool damaging;
        public bool critical;
        /// <summary>Hit: this hit knocks the target out.</summary>
        public bool knockOut;
        public bool targetsWall;
        /// <summary>Hit: damage divided by the target's max HP.</summary>
        public float damageShare;
        /// <summary>BattleEnded: winning team, -1 for none.</summary>
        public int winnerTeam;
    }

    /// <summary>
    /// Resolves a move's cinematic weight from its library entry: an explicit setting wins; Auto treats signature
    /// strips (prefab names with "_Sig_") as Signature and heavy or blast impacts as Heavy; everything else is Light.
    /// </summary>
    public static class CombatCinematicWeightResolver
    {
        public static CombatCinematicWeight Resolve(CombatVFXLibrary.VFXEntry entry)
        {
            if (entry == null)
                return CombatCinematicWeight.Light;

            switch (entry.cinematicWeight)
            {
                case CombatCinematicWeightSetting.Light:
                    return CombatCinematicWeight.Light;
                case CombatCinematicWeightSetting.Heavy:
                    return CombatCinematicWeight.Heavy;
                case CombatCinematicWeightSetting.Signature:
                    return CombatCinematicWeight.Signature;
            }

            if (HasPrefabName(entry, "_Sig_"))
                return CombatCinematicWeight.Signature;
            if (HasPrefabName(entry, "Heavy") || HasPrefabName(entry, "ImpactBlast"))
                return CombatCinematicWeight.Heavy;
            return CombatCinematicWeight.Light;
        }

        private static bool HasPrefabName(CombatVFXLibrary.VFXEntry entry, string fragment)
        {
            return Contains(entry.castVfx, fragment) ||
                   Contains(entry.strikeVfx, fragment) ||
                   Contains(entry.projectileVfx, fragment) ||
                   Contains(entry.impactVfx, fragment);
        }

        private static bool Contains(CombatVFXLibrary.VFXPhaseConfig config, string fragment)
        {
            return config != null && config.enabled && config.vfxPrefab != null &&
                   config.vfxPrefab.name.IndexOf(fragment, StringComparison.Ordinal) >= 0;
        }
    }
}
