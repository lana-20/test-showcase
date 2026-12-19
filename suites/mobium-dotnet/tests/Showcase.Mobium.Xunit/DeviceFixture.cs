using Xunit;

// xUnit runs test collections in parallel by default, and by default every
// test class is its own collection. There is one emulator, and two tests
// acting on one screen at once would fight over it, so parallelism is off for
// the assembly (and in xunit.runner.json), and every class joins the one
// "Device" collection below as well.
[assembly: CollectionBehavior(DisableTestParallelization = true)]

namespace Showcase.Mobium.Xunit;

/// <summary>
/// xUnit has no setup methods: shared state is a fixture object, and
/// IAsyncLifetime gives it an async start. As a collection fixture it is
/// created once for every class in the collection: it installs Morpho Market once
/// per run. Every test starts and quits its own session (<see cref="MobiumTest"/>).
/// </summary>
public sealed class DeviceFixture : IAsyncLifetime
{
    public Task InitializeAsync() => Task.Run(DeviceSession.InstallApp);

    public Task DisposeAsync() => Task.CompletedTask;
}

[CollectionDefinition(Name)]
public sealed class DeviceCollection : ICollectionFixture<DeviceFixture>
{
    public const string Name = "Device";
}

/// <summary>
/// Base class. xUnit creates a new instance for every test and hands it the
/// fixture through the constructor. <see cref="Run"/> wraps the test body: it
/// starts this test's own Mobium session, attaches evidence if the test fails
/// (xUnit v2 does not tell a test how it ended), and quits the session.
/// </summary>
[Collection(DeviceCollection.Name)]
public abstract class MobiumTest(DeviceFixture fixture)
{
    readonly DeviceFixture installed = fixture; // Morpho Market is installed before any test runs

    protected DeviceSession Device { get; private set; } = null!;

    protected void Run(Action test)
    {
        _ = installed;
        Device = DeviceSession.Start();
        try
        {
            test();
        }
        catch
        {
            Device.AttachFailureEvidence();
            throw;
        }
        finally
        {
            Device.Dispose();
        }
    }
}
