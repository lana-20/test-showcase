using Mobium;

namespace Showcase.Mobium;

/// <summary>The Dialog Demo. The app says which button answered a dialog, on dialogOutcome.</summary>
public sealed class DialogScreen(DeviceSession session)
{
    const string Outcome = "testid=dialogOutcome";

    /// <summary>Opens the two-button dialog and returns its text, as app_alert reads it.</summary>
    public string OpenTwoButtonDialog()
    {
        session.Tap("testid=twoButtonBtn");
        session.WaitFor("text=\"Discard\"");
        return session.Alert();
    }

    /// <summary>Presses a button by its caption and returns the outcome the app reports.</summary>
    public string Press(string caption)
    {
        session.Tap($"text=\"{caption}\"");
        var outcome = $"two-button: {caption}";
        session.WaitFor(Outcome, Until.Text(outcome), $"text \"{outcome}\"");
        return session.Text(Outcome);
    }
}
