using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

/// <summary>
/// NUnit: a [SetUpFixture] in the test namespace runs its [OneTimeSetUp] once
/// before any fixture in that namespace. It installs Morpho Market once per run;
/// every test then starts and quits its own session (<see cref="MobiumTest"/>).
/// </summary>
[SetUpFixture]
public sealed class DeviceSetup
{
    [OneTimeSetUp]
    public void InstallApp() => DeviceSession.InstallApp();
}
