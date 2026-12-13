using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Resolves the authoritative player root when the Player tag is also present on
/// child colliders or presentation objects. Camera, spawn, and trigger systems
/// should use this instead of assuming FindGameObjectWithTag returns the root.
/// </summary>
public static class PlayerRootResolver
{
    public static GameObject ResolveActivePlayer(string playerTag = "Player")
    {
        SpawnService spawnService = Object.FindFirstObjectByType<SpawnService>();
        GameObject spawnRoot = spawnService != null ? spawnService.GetResolvedPlayerRoot() : null;
        if (spawnRoot != null && spawnRoot.activeInHierarchy)
            return spawnRoot;

        PlayerMovement3D[] movements = Object.FindObjectsByType<PlayerMovement3D>(
            FindObjectsInactive.Exclude,
            FindObjectsSortMode.None);
        GameObject chosen = ChooseActivePlayer(spawnRoot, movements);
        if (chosen != null)
            return chosen;

        if (string.IsNullOrEmpty(playerTag))
            return null;

        GameObject[] taggedObjects = GameObject.FindGameObjectsWithTag(playerTag);
        GameObject fallback = null;
        for (int i = 0; i < taggedObjects.Length; i++)
        {
            GameObject candidate = ResolveCandidate(taggedObjects[i], playerTag);
            if (candidate == null)
                continue;

            if (candidate.GetComponent<PlayerMovement3D>() != null)
                return candidate;

            fallback ??= candidate;
        }

        return fallback;
    }

    public static GameObject ResolveCandidate(GameObject candidate, string playerTag = "Player")
    {
        if (candidate == null)
            return null;

        PlayerMovement3D movement = candidate.GetComponentInParent<PlayerMovement3D>(true);
        if (movement != null)
            return movement.gameObject;

        GameObject topmostTagged = null;
        Transform current = candidate.transform;
        while (current != null)
        {
            if (!string.IsNullOrEmpty(playerTag) && current.CompareTag(playerTag))
                topmostTagged = current.gameObject;

            current = current.parent;
        }

        return topmostTagged ?? candidate.transform.root.gameObject;
    }

    /// <summary>
    /// The player among the spawn service's root and the active movers. A spawn root that is
    /// parked (inactive, as the overworld player is through a hub visit) gives way to an active
    /// mover. Movers whose PlayerMovement3D is enabled come first: other players' hub avatars
    /// carry a disabled one, so they are taken only when no mover is enabled (combat disables
    /// the player's own movement).
    /// </summary>
    public static GameObject ChooseActivePlayer(GameObject spawnRoot, PlayerMovement3D[] movements)
    {
        if (spawnRoot != null && spawnRoot.activeInHierarchy)
            return spawnRoot;

        GameObject movementRoot = ChoosePreferredRoot(movements, enabledOnly: true);
        if (movementRoot == null)
            movementRoot = ChoosePreferredRoot(movements, enabledOnly: false);
        if (movementRoot != null)
            return movementRoot;

        return spawnRoot != null ? spawnRoot : null;
    }

    private static GameObject ChoosePreferredRoot(PlayerMovement3D[] movements, bool enabledOnly)
    {
        if (movements == null || movements.Length == 0)
            return null;

        Scene activeScene = SceneManager.GetActiveScene();
        GameObject activeSceneRoot = null;
        GameObject firstRoot = null;

        for (int i = 0; i < movements.Length; i++)
        {
            PlayerMovement3D movement = movements[i];
            if (movement == null || (enabledOnly && !movement.enabled))
                continue;

            GameObject root = movement.gameObject;
            firstRoot ??= root;

            if (root.scene.name == "DontDestroyOnLoad")
                return root;

            if (root.scene == activeScene)
                activeSceneRoot ??= root;
        }

        return activeSceneRoot ?? firstRoot;
    }
}
