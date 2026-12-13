using System.Collections.Generic;

namespace Chainbound.Hub
{
    /// <summary>
    /// Which berth each connected client holds. A client keeps its berth until it leaves; a new one
    /// gets the lowest free berth, so the first player always starts at the first. A full harbor declines new arrivals.
    /// </summary>
    public sealed class HubBerthBook
    {
        private readonly Dictionary<ulong, int> held = new Dictionary<ulong, int>();

        public int Claim(ulong clientId, int berthCount)
        {
            if (berthCount <= 0)
                return -1;
            if (held.TryGetValue(clientId, out int berth) && berth < berthCount)
                return berth;

            var taken = new HashSet<int>(held.Values);
            for (int i = 0; i < berthCount; i++)
            {
                if (taken.Contains(i))
                    continue;
                held[clientId] = i;
                return i;
            }

            return -1;
        }

        public int IndexOf(ulong clientId) => held.TryGetValue(clientId, out int index) ? index : -1;

        public void Release(ulong clientId) => held.Remove(clientId);

        public void Clear() => held.Clear();
    }
}
