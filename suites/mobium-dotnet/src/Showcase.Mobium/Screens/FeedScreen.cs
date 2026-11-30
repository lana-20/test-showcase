using Mobium;

namespace Showcase.Mobium;

/// <summary>The Feed Demo: a list that loads its next page as it is scrolled.</summary>
public sealed class FeedScreen(DeviceSession session)
{
    const string State = "testid=feedState";

    /// <summary>Taps a row below the fold, on a page not loaded yet (Mobium scrolls to it), and returns feedState.</summary>
    public string TapRow(int n)
    {
        session.Tap($"testid=feedRow{n}");
        var tapped = $"tapped: Row {n}";
        session.WaitFor(State, Until.Text(tapped), $"text \"{tapped}\"");
        return session.Text(State);
    }
}
