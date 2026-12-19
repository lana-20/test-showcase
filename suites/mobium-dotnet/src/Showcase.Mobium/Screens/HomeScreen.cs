using Mobium;

namespace Showcase.Mobium;

/// <summary>MobiumApp's home: a list of demos, each opened by its key's button ("login" opens loginBtn).</summary>
public sealed class HomeScreen(DeviceSession session)
{
    /// <summary>Demos above the fold: map lists what is on the screen.</summary>
    public static readonly string[] Demos = ["Login Demo", "Form Demo", "Dialog Demo"];

    public IList<Element> Map() => session.Map(DeviceSession.HomeReady);

    /// <summary>Opens a demo by its key and waits for <paramref name="ready"/>; Mobium scrolls to a button below the fold.</summary>
    public void Open(string key, string ready)
    {
        session.Tap($"testid={key}Btn");
        session.WaitFor($"testid={ready}");
    }

    /// <summary>Taps a button MobiumApp does not have, to see how Mobium refuses it.</summary>
    public void TapMissingButton() => session.Tap("testid=noSuchButton");
}
