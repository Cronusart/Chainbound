using System;

namespace Chainbound.Combat
{
    /// <summary>
    /// Ambient "which type caused this" tag for presentation. The resolver opens a scope around each
    /// move and chemistry opens one around each reaction; statuses built and stages written inside the
    /// scope remember that type so the HUD can tint buff and debuff arrows. Resolution never reads it.
    /// </summary>
    public static class CombatEffectSource
    {
        [ThreadStatic] private static ChainlingType _current;
        [ThreadStatic] private static int _depth;

        public static bool IsActive => _depth > 0;
        public static ChainlingType Current => _depth > 0 ? _current : ChainlingType.None;

        public static Scope Push(ChainlingType type)
        {
            var scope = new Scope(_current, _depth);
            _current = type;
            _depth++;
            return scope;
        }

        public readonly struct Scope : IDisposable
        {
            private readonly ChainlingType _previous;
            private readonly int _previousDepth;

            internal Scope(ChainlingType previous, int previousDepth)
            {
                _previous = previous;
                _previousDepth = previousDepth;
            }

            public void Dispose()
            {
                _current = _previous;
                _depth = _previousDepth;
            }
        }
    }
}
