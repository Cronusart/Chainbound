namespace Chainbound.Combat
{
    /// <summary>
    /// The TMP sprite asset holding one 64×64 portrait per material family, so rich text can draw a material inline:
    /// <c>&lt;sprite="MaterialIcons" name="material_gas"&gt;</c>. It lives at Resources/Sprite Assets (TMP's sprite
    /// asset path) and is rebuilt from the family portraits by the editor's MaterialIconSpriteAssetBuilder.
    /// </summary>
    public static class MaterialIconSprites
    {
        public const string Asset = "MaterialIcons";
        public const string ResourcePath = "Sprite Assets/" + Asset;

        /// <summary>"gas" → "material_gas": the family's sprite name in <see cref="Asset"/>.</summary>
        public static string Name(string affinity)
        {
            return string.IsNullOrWhiteSpace(affinity) ? string.Empty : "material_" + affinity.Trim().ToLowerInvariant();
        }
    }
}
