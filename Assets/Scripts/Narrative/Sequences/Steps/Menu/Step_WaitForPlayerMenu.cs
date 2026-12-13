using System;
using System.Collections;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

/// <summary>
/// Waits for the player to open the Player Menu, close it, or reach a menu screen (e.g. the RAM shop). Every wait can
/// time out to a label (a nudge), and a screen wait can branch when the menu closes first, so a tutorial never hangs.
/// </summary>
[CreateAssetMenu(fileName = "Step_WaitForPlayerMenu", menuName = "Chainbound/Narrative/Steps/Menu/Wait For Player Menu")]
public sealed class Step_WaitForPlayerMenu : SequenceStep
{
    public enum Until
    {
        Opened = 0,
        Closed = 1,
        ScreenShown = 2,
    }

    [SerializeField] private Until until = Until.Opened;
    [Tooltip("ScreenShown: the menu screen id, e.g. ram_shop.")]
    [SerializeField] private string screenId = "";
    [Tooltip("Seconds before giving up; 0 waits until it happens.")]
    [SerializeField] private float timeoutSeconds;
    [Tooltip("Label to jump to on timeout. Empty: the step fails on timeout.")]
    [SerializeField] private string timeoutLabel = "";
    [Tooltip("ScreenShown only: label to jump to when the menu closes before the screen shows. Empty: keep waiting.")]
    [SerializeField] private string closedLabel = "";

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        if (until == Until.ScreenShown && string.IsNullOrWhiteSpace(screenId))
        {
            onComplete?.Invoke(StepOutcome.Failed("Step_WaitForPlayerMenu: no screen id."));
            yield break;
        }

        bool opened = false;
        bool closed = false;
        bool screenShown = false;
        void OnOpenState(PlayerMenuController menu, bool open)
        {
            if (open) opened = true;
            else closed = true;
        }

        void OnScreen(MenuScreen screen)
        {
            if (screen != null && string.Equals(screen.ScreenId, screenId.Trim(), StringComparison.OrdinalIgnoreCase))
                screenShown = true;
        }

        PlayerMenuController.OpenStateChanged += OnOpenState;
        MenuScreen.AnyShown += OnScreen;
        try
        {
            float elapsed = 0f;
            while (true)
            {
                bool open = PlayerMenuSteps.IsMenuOpen();
                switch (until)
                {
                    case Until.Opened:
                        if (opened || open)
                        {
                            onComplete?.Invoke(StepOutcome.Success("Player menu open."));
                            yield break;
                        }

                        break;
                    case Until.Closed:
                        if (closed || !open)
                        {
                            onComplete?.Invoke(StepOutcome.Success("Player menu closed."));
                            yield break;
                        }

                        break;
                    default:
                        if (screenShown || PlayerMenuSteps.IsScreenShowing(screenId))
                        {
                            onComplete?.Invoke(StepOutcome.Success(screenId + " shown."));
                            yield break;
                        }

                        if (closed && !open && PlayerMenuSteps.Jump(context, closedLabel))
                        {
                            onComplete?.Invoke(StepOutcome.Success("Player menu closed before " + screenId + "."));
                            yield break;
                        }

                        closed = false;
                        break;
                }

                elapsed += Time.unscaledDeltaTime;
                if (timeoutSeconds > 0f && elapsed >= timeoutSeconds)
                {
                    if (PlayerMenuSteps.Jump(context, timeoutLabel))
                        onComplete?.Invoke(StepOutcome.Success("Timed out; jumped to " + timeoutLabel + "."));
                    else
                        onComplete?.Invoke(StepOutcome.Failed("Timed out waiting for the player menu (" + until + ")."));
                    yield break;
                }

                yield return null;
            }
        }
        finally
        {
            PlayerMenuController.OpenStateChanged -= OnOpenState;
            MenuScreen.AnyShown -= OnScreen;
        }
    }

    public override bool Validate()
    {
        if (until == Until.ScreenShown && string.IsNullOrWhiteSpace(screenId))
        {
            Debug.LogWarning($"[Step_WaitForPlayerMenu] Step '{GetStepName()}' waits for a screen but names none.");
            return false;
        }

        return base.Validate();
    }
}
