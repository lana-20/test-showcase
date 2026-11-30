using Allure.NUnit;
using NUnit.Framework;
using NUnit.Framework.Interfaces;

namespace Showcase.Mobium.NUnit;

/// <summary>
/// Base fixture. [SetUp] starts this test's own Mobium session and [TearDown]
/// quits it. NUnit tells [TearDown] how the test ended
/// (TestContext.CurrentContext.Result), so failure evidence is attached there,
/// before the session quits.
/// </summary>
[AllureNUnit]
[NonParallelizable] // one emulator runs one app in front: tests take turns
public abstract class MobiumTest
{
    protected DeviceSession Device { get; private set; } = null!;

    [SetUp]
    public void StartSession() => Device = DeviceSession.Start();

    [TearDown]
    public void QuitSession()
    {
        try
        {
            if (TestContext.CurrentContext.Result.Outcome.Status == TestStatus.Failed)
                Device.AttachFailureEvidence();
        }
        finally
        {
            Device?.Dispose();
        }
    }
}
