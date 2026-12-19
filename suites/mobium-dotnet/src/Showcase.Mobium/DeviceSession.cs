using Mobium;

namespace Showcase.Mobium;

/// <summary>
/// One Mobium session on the Android emulator for one test. Every test is
/// atomic: it starts its own session (<see cref="Start"/>), finds Morpho Market
/// launched fresh, and quits the session when it ends (<see cref="Dispose"/>).
/// Each runner does this in its own per-test hook (NUnit [SetUp] and
/// [TearDown], the xUnit and MSTest Run wrappers). Morpho Market is installed once
/// per run, by <see cref="InstallApp"/>, from a short session of its own.
/// </summary>
/// <remarks>
/// Tests take turns, because one emulator runs one app in front: they are
/// independent, but not run at the same time. Every device call goes through
/// <see cref="Step{T}"/>, so it shows up as an Allure step named after the
/// Mobium method, as in the Python suite.
/// </remarks>
public sealed class DeviceSession : IDisposable
{
    public const string Package = "dev.mobium.shop";
    public const string CatalogReady = "testid=catalogList";
    const string NotRespondingWait = "testid=android:id/aerr_wait";
    static readonly TimeSpan NotRespondingTimeout = TimeSpan.FromSeconds(30);

    public Device Device { get; }
    public string ApkPath { get; }

    DeviceSession(Device device, string apkPath)
    {
        Device = device;
        ApkPath = apkPath;
    }

    static string ApkFile()
    {
        var apk = Path.GetFullPath(Environment.GetEnvironmentVariable("APP_PATH") ?? "apps/MorphoMarket-android.apk");
        if (!File.Exists(apk))
            throw new FileNotFoundException($"Morpho Market APK not found at {apk}; set APP_PATH", apk);
        return apk;
    }

    static Device Connect()
    {
        Steps.Run("Wait for the device to be online and booted", () => Adb.WaitUntilReady());
        var builder = Device.Builder()
            .Platform("android")
            // Well above the longest Until.Timeout used here; a call that runs
            // out ends the connection, so it is a backstop, not a wait.
            .CallTimeout(TimeSpan.FromMinutes(5));
        var serial = Environment.GetEnvironmentVariable("ANDROID_SERIAL");
        if (!string.IsNullOrEmpty(serial)) builder.OnDevice(serial);
        var device = StartOnce(builder);
        try
        {
            // A CI emulator sometimes raises "System UI isn't responding" over
            // the app (an ANR dialog with Close app and Wait). With this rule,
            // any Mobium action or wait that meets it presses Wait and carries
            // on. No test is retried: the dialog is answered where it appears.
            // "responding" alone, because newer Android writes "isn’t" with a
            // typographic apostrophe.
            device.ClearDialogRules();
            device.AddDialogRule("responding", "Wait");
        }
        catch
        {
            device.Quit();
            throw;
        }
        return device;
    }

    /// <summary>
    /// Starts the session. If that fails and the device is then offline or
    /// missing, waits for it and starts once more, as its own Allure step with
    /// the first error attached. A failure on a healthy device is thrown as it
    /// is, and a test's body is never retried.
    /// </summary>
    static Device StartOnce(DeviceBuilder builder)
    {
        try
        {
            return builder.Start();
        }
        catch (Exception first) when (Adb.Problem() is { } problem)
        {
            return Steps.Run($"The device was {problem} when the session started: wait for it, then try once more", () =>
            {
                Steps.Attach("first error", "text/plain", System.Text.Encoding.UTF8.GetBytes(first.ToString()), "txt");
                Adb.WaitUntilReady();
                return builder.Start();
            });
        }
    }

    /// <summary>Installs Morpho Market once per run, from a session that quits right after.</summary>
    public static void InstallApp()
    {
        var apk = ApkFile();
        var device = Connect();
        try { device.Install(apk); }
        finally { device.Quit(); }
    }

    /// <summary>Starts this test's own session.</summary>
    public static DeviceSession Start() =>
        Steps.Run("Start the test's Mobium session on Android", () => new DeviceSession(Connect(), ApkFile()));

    /// <summary>The store as a fresh install shows it: empty cart, no orders, no code used.</summary>
    public CatalogScreen LaunchFresh()
    {
        Step("ClearData", () => { Device.ClearData(Package); }, Package);
        Step("Launch", () => Device.Launch(Package), Package);
        return new CatalogScreen(this).WaitShown();
    }

    // -- Mobium calls, each as an Allure step ------------------------------

    public Element? WaitFor(string target) => Step("WaitFor", () => Device.WaitFor(target), target);

    public Element? WaitFor(string target, Until until, string condition) =>
        Step("WaitFor", () => Device.WaitFor(target, until), target, condition);

    public void Tap(string target) => Step("Tap", () => Device.Tap(target), target);

    public void Fill(string target, string text) => Step("Fill", () => Device.Fill(target, text), target, text);

    public void ScrollTo(string target) => Step("ScrollTo", () => { Device.ScrollTo(target); }, target);

    public void HideKeyboard() => Step("Keyboard", () => { Device.Keyboard(hide: true); }, "hide");

    /// <summary>Waits until the element reads exactly <paramref name="text"/>.</summary>
    public void ExpectText(string target, string text, int seconds = 10) =>
        WaitFor(target, Until.ExactText(text).Timeout(TimeSpan.FromSeconds(seconds)), $"text \"{text}\"");

    /// <summary>
    /// Maps the screen that shows <paramref name="ready"/>. The dialog rule
    /// answers an "isn't responding" dialog when an action or a wait meets it,
    /// but Map only reads, so a map can show the dialog alone. A wait for
    /// the app can succeed under the dialog, so this presses its Wait button
    /// and maps again. An error from the press is not the verdict, the next
    /// map is: the dialog closes by itself when the app recovers, and a tap
    /// can report failure while the app still hangs.
    /// </summary>
    public IList<Element> Map(string ready)
    {
        var waited = System.Diagnostics.Stopwatch.StartNew();
        while (true)
        {
            var elements = Step("Map", () => Device.Map());
            if (elements.All(e => e.Locator != NotRespondingWait) || waited.Elapsed > NotRespondingTimeout)
                return elements;
            Steps.Run("The map shows an \"isn't responding\" dialog: press Wait", () =>
            {
                try { Device.Tap(NotRespondingWait); } catch (MobiumException) { }
                try { Device.WaitFor(ready); } catch (MobiumException) { }
            });
        }
    }

    public IDictionary<string, object?> MapDiff() => Step("MapDiff", () => Device.MapDiff());

    public string Alert() => Step("Alert", () => Device.Alert());

    public void PressAlertButton(string button) =>
        Step("PressAlertButton", () => { Device.PressAlertButton(button); }, button);

    public string Text(string target) => Step("Text", () => Device.Text(target), target);

    public byte[] Screenshot() => Step("Screenshot", () => Device.Screenshot());

    public IList<DeviceInfo> Devices() => Step("Devices", () => Device.Devices());

    static void Step(string method, Action call, params string[] args) =>
        Steps.Run(Describe(method, args), call);

    static T Step<T>(string method, Func<T> call, params string[] args) =>
        Steps.Run(Describe(method, args), call);

    static string Describe(string method, string[] args) =>
        $"mobium {method}({string.Join(", ", args.Select(a => "\"" + a + "\""))})";

    /// <summary>
    /// Attaches a screenshot and the screen map to the current test. Called by
    /// each runner's failure hook; never throws, because it runs while a test
    /// is already failing.
    /// </summary>
    public void AttachFailureEvidence()
    {
        try
        {
            Steps.Attach("screenshot on failure", "image/png", Device.Screenshot(), ".png");
            var map = string.Join("\n", Device.Map().Select(e => e.ToString() + "  " + e.Locator));
            Steps.Attach("screen map on failure", "text/plain", System.Text.Encoding.UTF8.GetBytes(map), ".txt");
        }
        catch (Exception e)
        {
            Steps.Attach("evidence unavailable", "text/plain", System.Text.Encoding.UTF8.GetBytes(e.ToString()), ".txt");
        }
    }

    /// <summary>Quits this test's session.</summary>
    public void Dispose() => Steps.Run("Quit the test's Mobium session", Device.Quit);
}
