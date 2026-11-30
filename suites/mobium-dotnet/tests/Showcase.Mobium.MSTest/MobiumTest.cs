using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Showcase.Mobium.MSTest;

/// <summary>
/// Base class. MSTest injects TestContext through this property before each
/// test. <see cref="Run"/> reports the test to Allure. Inside it, the test
/// starts its own Mobium session, attaches a screenshot and the screen map if
/// it fails, and quits the session.
/// </summary>
public abstract class MobiumTest
{
    public TestContext TestContext { get; set; } = null!;

    protected DeviceSession Device { get; private set; } = null!;

    protected void Run(Action test, params object?[] arguments) =>
        AllureMSTest.Run(TestContext, GetType(), () =>
        {
            Device = DeviceSession.Start();
            try { test(); }
            catch { Device.AttachFailureEvidence(); throw; }
            finally { Device.Dispose(); }
        }, () => { }, arguments);
}
