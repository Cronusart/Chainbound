using System;

/// <summary>
/// Lifetime token for a fog presentation override. Releasing the token restores
/// the next highest-priority override or the normal time-of-day presentation.
/// </summary>
public struct FogOverrideHandle : IDisposable
{
    private readonly int id;
    private readonly Action<int> releaseCallback;
    private bool isReleased;

    public int Id => id;
    public bool IsReleased => isReleased;
    public bool IsValid => releaseCallback != null;

    internal FogOverrideHandle(int id, Action<int> releaseCallback)
    {
        this.id = id;
        this.releaseCallback = releaseCallback;
        isReleased = false;
    }

    public void Release()
    {
        if (isReleased || releaseCallback == null)
            return;

        isReleased = true;
        releaseCallback(id);
    }

    public void Dispose() => Release();
}
