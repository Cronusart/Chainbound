using System;
using System.Collections.Generic;
using System.Text;
using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Team selection shared by the arena menu. The server still decides at enqueue.</summary>
    public sealed class ArenaTeamPicker
    {
        public const string PrefsPrefix = "pvp_team_";

        public readonly List<PlayerRosterEntry> Roster = new List<PlayerRosterEntry>();
        public readonly List<string> Team = new List<string>();
        public PvpModeDefinition Mode;
        public Func<string, string> Read = id => PlayerPrefs.GetString(PrefsPrefix + id, string.Empty);
        public Action<string, string> Write = (id, value) =>
        {
            PlayerPrefs.SetString(PrefsPrefix + id, value);
            PlayerPrefs.Save();
        };

        public void Load()
        {
            Team.Clear();
            if (Mode == null)
                return;
            string saved = Read != null ? Read(Mode.modeId) : string.Empty;
            if (!string.IsNullOrEmpty(saved))
            {
                string[] ids = saved.Split(',');
                for (int i = 0; i < ids.Length; i++)
                {
                    string id = ids[i];
                    if (Team.Count >= Mode.RosterMax || Team.Contains(id))
                        continue;
                    if (Find(id) != null)
                        Team.Add(id);
                }
                return;
            }

            for (int i = 0; i < Roster.Count; i++)
            {
                PlayerRosterEntry entry = Roster[i];
                if (entry != null && entry.isPartyMember && Team.Count < Mode.RosterMax)
                    Team.Add(entry.snapshot.backendChainlingId);
            }
        }

        public string Toggle(string chainlingId)
        {
            if (Mode == null || string.IsNullOrEmpty(chainlingId))
                return "Pick a mode.";
            if (Team.Remove(chainlingId))
            {
                Save();
                return null;
            }
            if (Team.Count >= Mode.RosterMax)
                return Mode.displayName + " takes " + Mode.RosterMax + ". Remove one first.";
            Team.Add(chainlingId);
            Save();
            return null;
        }

        public void Clear()
        {
            Team.Clear();
            Save();
        }

        public void Save()
        {
            if (Mode == null || Write == null)
                return;
            Write(Mode.modeId, string.Join(",", Team));
        }

        public string Problem(PvpEligibilityCatalog catalog)
        {
            if (Mode == null)
                return "Pick a mode.";
            var members = new List<PvpEligibilityChainling>();
            for (int i = 0; i < Team.Count; i++)
            {
                PlayerRosterEntry entry = Find(Team[i]);
                if (entry == null || entry.snapshot == null)
                    continue;
                members.Add(PvpEligibilityChainling.FromSnapshot(entry.snapshot));
            }
            PvpEligibilityResult result = PvpEligibilityEvaluator.EvaluateTeam(
                Mode.eligibility, members, catalog, Mode.RosterMin, Mode.RosterMax);
            if (result.Eligible)
                return null;
            return PvpModeText.Reason(result.Reason) + ".";
        }

        public string Preview()
        {
            if (Team.Count == 0)
                return "No team picked yet.";
            var builder = new StringBuilder();
            for (int i = 0; i < Team.Count; i++)
            {
                if (builder.Length > 0)
                    builder.Append('\n');
                PlayerRosterEntry entry = Find(Team[i]);
                string name = entry != null && entry.snapshot != null && !string.IsNullOrWhiteSpace(entry.snapshot.displayName)
                    ? entry.snapshot.displayName
                    : "Chainling";
                builder.Append(i + 1).Append(". ").Append(name);
            }
            return builder.ToString();
        }

        public PlayerRosterEntry Find(string chainlingId)
        {
            for (int i = 0; i < Roster.Count; i++)
            {
                PlayerRosterEntry entry = Roster[i];
                if (entry != null && entry.snapshot != null && entry.snapshot.backendChainlingId == chainlingId)
                    return entry;
            }
            return null;
        }
    }
}
