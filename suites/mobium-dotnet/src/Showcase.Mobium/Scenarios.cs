using System.Collections;
using Mobium;

namespace Showcase.Mobium;

/// <summary>
/// The test scenarios, as plain methods. Each one drives MobiumApp and returns
/// what it saw, usually the line the app reports about itself; the test
/// projects decide how to assert on it, in their own runner's style. Waiting
/// is Mobium's: every action re-resolves its target and every check is a
/// WaitFor, so nothing here sleeps.
/// </summary>
public static class Scenarios
{
    public sealed record SessionFacts(string Platform, bool EmulatorListed, bool AppInstalled);

    public sealed record FormStates(string AfterSetting, string AfterUnsetting);

    public sealed record DialogOutcome(string TextWhileOpen, string Outcome);

    /// <summary>One entry of map_diff's "changed" list: the element after the change, and what changed.</summary>
    public sealed record Change(string Locator, string Label, string What)
    {
        public bool IsTheTermsCheckbox => Locator.Contains("termsCheck") || Label == "Accept terms";
    }

    /// <summary>The session is on an Android emulator, and MobiumApp is installed on it.</summary>
    public static SessionFacts SessionIsOnAnEmulator(DeviceSession s) => new(
        s.Device.Session?.Platform ?? "",
        s.Devices().Any(d => d.Platform == "android" && d.Emulator),
        Adb.Run("shell", "pm", "list", "packages", DeviceSession.Package).Contains(DeviceSession.Package));

    /// <summary>Maps the home screen of a freshly launched app.</summary>
    public static IList<Element> MapHome(DeviceSession s) => s.LaunchFresh().Map();

    /// <summary>Opens a demo from the home screen and returns the element its screen shows when ready.</summary>
    public static Element OpenDemo(DeviceSession s, string key, string ready)
    {
        s.LaunchFresh().Open(key, ready);
        return s.WaitFor($"testid={ready}")!;
    }

    /// <summary>Signs in with <paramref name="password"/> and returns the line the app shows.</summary>
    public static string SignIn(DeviceSession s, string password)
    {
        s.LaunchFresh().Open("login", "username");
        return new LoginScreen(s).SignIn(LoginScreen.User, password);
    }

    public const string FormAtStart = "notify=false terms=false plan=free theme=light";
    public const string FormSet = "notify=false terms=true plan=pro theme=dark";
    public const string FormUnset = "notify=false terms=false plan=pro theme=dark";

    /// <summary>Ticks the terms, picks Pro and turns dark on; then unticks the terms.</summary>
    public static FormStates SetAndUnsetControls(DeviceSession s)
    {
        s.LaunchFresh().Open("form", "formState");
        var form = new FormScreen(s);
        form.WaitForState(FormAtStart);
        form.Set("termsCheck");
        form.ChoosePlan("Pro");
        form.Set("darkSwitch");
        var set = form.WaitForState(FormSet);
        form.Unset("termsCheck");
        return new FormStates(set, form.WaitForState(FormUnset));
    }

    /// <summary>Maps the form, ticks the terms, then returns what map_diff says changed.</summary>
    public static IList<Change> MapDiffAfterTicking(DeviceSession s)
    {
        s.LaunchFresh().Open("form", "formState");
        s.Map("testid=formState");
        var form = new FormScreen(s);
        form.Set("termsCheck");
        form.WaitForState("terms=true");
        var diff = s.MapDiff();
        var changed = new List<Change>();
        if (diff.TryGetValue("changed", out var raw) && raw is IEnumerable entries)
        {
            foreach (var entry in entries.OfType<IDictionary<string, object?>>())
            {
                var after = entry.TryGetValue("after", out var a) ? a as IDictionary<string, object?> : null;
                var locator = after != null && after.TryGetValue("locator", out var l) && l is IDictionary<string, object?> loc
                    ? $"{Get(loc, "kind")}={Get(loc, "value")}"
                    : "";
                var label = after == null ? "" : Get(after, "label");
                var what = entry.TryGetValue("what", out var w) && w is IEnumerable list && w is not string
                    ? string.Join(",", list.Cast<object?>())
                    : w?.ToString() ?? "";
                changed.Add(new Change(locator, label, what));
            }
        }
        return changed;
    }

    public static DialogOutcome AnswerTwoButtonDialog(DeviceSession s)
    {
        s.LaunchFresh().Open("dialogs", "dialogOutcome");
        var dialogs = new DialogScreen(s);
        var text = dialogs.OpenTwoButtonDialog();
        return new DialogOutcome(text, dialogs.Press("Discard"));
    }

    /// <summary>Taps row 25, below the fold on a page not loaded yet, and returns feedState.</summary>
    public static string TapRowOnTheNextPage(DeviceSession s)
    {
        s.LaunchFresh().Open("feed", "feedRow1");
        return new FeedScreen(s).TapRow(25);
    }

    /// <summary>Taps something that is not there. Mobium refuses with NoSuchElementException.</summary>
    public static void TapMissingElement(DeviceSession s)
    {
        s.LaunchFresh().TapMissingButton();
    }

    public static byte[] Screenshot(DeviceSession s)
    {
        s.LaunchFresh();
        var png = s.Screenshot();
        Steps.Attach("home screen", "image/png", png, ".png");
        return png;
    }

    static string Get(IDictionary<string, object?> map, string key) =>
        map.TryGetValue(key, out var value) ? value?.ToString() ?? "" : "";

    public static readonly byte[] PngSignature = [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
}
