using System.Text.RegularExpressions;

/// <summary>
/// Runtime text-token resolver for dialogue lines.
///
/// Looks up <c>{tokenName}</c> placeholders (case-insensitive identifier) and
/// replaces them with session-scoped values. Unknown tokens are left intact so
/// missing bindings are visible at runtime instead of silently disappearing.
///
/// Call-tags currently supported:
///   {playerName} -> GameSessionContext.DisplayName (fallback: "Trainer").
///   {starterSpecies} -> the starter's species name, e.g. "Kitsauto" (fallback: "partner").
///   {ramBalance} -> the player's RAM balance, e.g. "1,250".
///
/// Extend by adding cases to <see cref="Lookup"/>; the rest of the pipeline is
/// token-agnostic.
/// </summary>
public static class DialogueTextTokens
{
    private const string FallbackPlayerName = "Trainer";
    private const string FallbackStarterName = "partner";

    private static readonly Regex TokenPattern =
        new Regex(@"\{(?<key>[a-zA-Z_][a-zA-Z0-9_]*)\}", RegexOptions.Compiled);

    /// <summary>
    /// Replace supported <c>{token}</c> placeholders in <paramref name="raw"/>.
    /// Null/empty input is returned unchanged. Braces that don't match the
    /// identifier pattern (e.g. TMP-style rich text) are ignored.
    /// </summary>
    public static string Resolve(string raw)
    {
        if (string.IsNullOrEmpty(raw))
            return raw;

        if (raw.IndexOf('{') < 0)
            return raw;

        return TokenPattern.Replace(raw, match =>
        {
            string resolved = Lookup(match.Groups["key"].Value);
            return resolved ?? match.Value;
        });
    }

    private static string Lookup(string key)
    {
        if (string.IsNullOrEmpty(key))
            return null;

        switch (key.ToLowerInvariant())
        {
            case "playername":
                return SafeName(GameSessionContext.Instance?.DisplayName);
            case "starterspecies":
                string species = GameSessionContext.Instance != null ? GameSessionContext.Instance.StarterSpeciesId : "";
                return string.IsNullOrWhiteSpace(species) ? FallbackStarterName : Step_ResolveStarterOffer.SpeciesName(species);
            case "rambalance":
                return ConditionRamBalanceAtLeast.Balance().ToString("N0", System.Globalization.CultureInfo.InvariantCulture);
            default:
                return null;
        }
    }

    private static string SafeName(string raw)
    {
        if (string.IsNullOrWhiteSpace(raw))
            return FallbackPlayerName;

        return raw.Trim();
    }
}
