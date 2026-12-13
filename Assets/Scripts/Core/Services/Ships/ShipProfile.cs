using System;
using System.Linq;
using System.Threading.Tasks;
using Chainbound.Combat;
using UnityEngine;

namespace Chainbound.Hub
{
    [Serializable] public class ShipLook
    {
        public string hull = "cutter", sail = "linen", pennant = "bare";
        public int revision;
        public ShipLook Copy() => (ShipLook)MemberwiseClone();
    }

    [Serializable] public class ShipIngredient
    {
        public string recipe, affinity, grade;
        public int quantity, owned;
        public string Label => affinity switch {
            "sewer_wood" => "Waterlogged planks", "bent_brackets" => "Bent brackets", "frayed_rope" => "Frayed rope", "torn_tarp" => "Torn tarp",
            "mined" => "Ore Flakes Â· Link 1", "glitched" => "Frayed Filaments Â· Loomville",
            "staked" => "Anchor Fibers Â· Jungle", "gas" => "Float Membranes Â· Loomville", _ => affinity };
    }

    [Serializable] public class ShipState : ShipLook
    {
        public bool success, repaired, shoalrunner, surveyed;
        public int stage;
        public string player_profile_id, error, tracked, port;
        public string[] recovered;
        public ShipIngredient[] ingredients;
        public bool Has(string id) => Array.IndexOf(recovered ?? Array.Empty<string>(),id)>=0;
        public ShipIngredient[] Bill(string id) => (ingredients ?? Array.Empty<ShipIngredient>()).Where(r=>r.recipe==id).ToArray();
        public bool CanPay(string id) { var bill=Bill(id); return bill.Length>0 && bill.All(i=>i.owned>=i.quantity); }
    }

    public static class ShipProfile
    {
        [Serializable] private class Command
        {
            public string player_profile_id, request_id, action, target, hull, sail, pennant;
            public int revision;
        }

        public static string ProfileId => AccountSessionService.Instance?.CurrentSession?.PlayerProfileId;
        private static ShipState snapshot;
        public static ShipState Current => snapshot!=null && snapshot.player_profile_id==ProfileId ? snapshot : null;
        public static event Action Changed;
        public static Task<ShipState> Read() => Send("state");
        public static async Task<ShipState> Send(string action, string target="", ShipLook look=null)
        {
            string profile=ProfileId;
            if (string.IsNullOrEmpty(profile)) throw new InvalidOperationException("Sign in to use your ship.");
            var command=new Command { player_profile_id=profile, action=action, request_id=Guid.NewGuid().ToString(),
                revision=Current?.revision ?? 0, target=target, hull=look?.hull, sail=look?.sail, pennant=look?.pennant };
            var config=PlatformContext.ResolveSupabaseConfig();
            if (config==null) throw new InvalidOperationException("Ship service is unavailable.");
            string json=JsonUtility.ToJson(command);
            var response=await SupabaseClient.PostJsonAsync(config,"profile_ship",json);
            if (string.IsNullOrEmpty(response.body) && action!="state" && ProfileId==profile)
                response=await SupabaseClient.PostJsonAsync(config,"profile_ship",json);
            if (profile!=ProfileId) throw new InvalidOperationException("The active player changed.");
            ShipState state=string.IsNullOrEmpty(response.body)?null:JsonUtility.FromJson<ShipState>(response.body);
            if (state==null || !state.success || state.player_profile_id!=profile)
                throw new InvalidOperationException((state?.error ?? "Ship service unavailable").Replace("ship_","").Replace('_',' '));
            if (Current==null || state.revision>=Current.revision) {
                snapshot=state;
                Changed?.Invoke();
            }
            if (action=="collect" || action=="deliver" || action=="build") _=EquipmentWorkbench.RefreshAsync();
            return Current;
        }
    }
}
