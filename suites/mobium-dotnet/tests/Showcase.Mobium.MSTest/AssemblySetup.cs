using Microsoft.VisualStudio.TestTools.UnitTesting;

// One emulator runs one app in front: no parallel test methods or classes.
[assembly: DoNotParallelize]

namespace Showcase.Mobium.MSTest;

/// <summary>
/// MSTest: [AssemblyInitialize] runs once before the first test in the
/// assembly; it must be static and live in a [TestClass]. It installs Morpho Market
/// once per run. Every test starts and quits its own session (<see cref="MobiumTest"/>).
/// </summary>
[TestClass]
public sealed class AssemblySetup
{
    [AssemblyInitialize]
    public static void InstallApp(TestContext context) => DeviceSession.InstallApp();
}
