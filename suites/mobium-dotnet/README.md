# Mobium · C# (.NET): one suite, three runners

The six tests every UI suite here runs, written once in C# and run under the three main .NET test runners:
**NUnit**, **xUnit** and **MSTest**. It drives [Morpho Market](https://github.com/mobiumdev/morpho-market) on an Android 15 emulator through
[Mobium's .NET client](https://github.com/mobiumdev/mobium/tree/v0.2.0/clients/dotnet).

```
src/Showcase.Mobium/          shared: device session helper, screen objects, the tests
tests/Showcase.Mobium.NUnit/  NUnit 4  + Allure.NUnit
tests/Showcase.Mobium.Xunit/  xUnit v2 + Allure.Xunit
tests/Showcase.Mobium.MSTest/ MSTest 4 + a small adapter on Allure.Net.Commons (see below)
fetch-client.sh               checks out the Mobium .NET client source at the pinned tag
```

`Scenarios.cs` holds the purchase as a plain method, and `StoreScenarios.cs` the five tests around it. Each test
project calls each method from one test, so the runner is the only difference between the three. On CI, NUnit's six
run as two shards (`SHOWCASE_SHARD=store ci/run-mobium-dotnet.sh` runs one of them); xUnit and MSTest run all six in
one job. The methods report the Given, When and Then steps in `suites/common/`, and
wait for each expected text themselves. Every device call is an Allure step, and nothing sleeps: Mobium re-resolves and
scrolls to each target, and every check is a `WaitFor` with an `Until` condition.

## How the runners compare

The suite uses the setup, parallelism, outcome and Allure rows. The others are for reference.

| | NUnit | xUnit | MSTest |
|---|---|---|---|
| **Run-wide setup** | `[SetUpFixture]` with `[OneTimeSetUp]` / `[OneTimeTearDown]` | `ICollectionFixture<DeviceFixture>`; the fixture is `IAsyncLifetime` | `[AssemblyInitialize]` / `[AssemblyCleanup]` (static), plus `[ClassInitialize]` per class |
| **Per-test state** | One fixture instance for the class; `[SetUp]` / `[TearDown]` | A new class instance per test: constructor and `Dispose` | A new instance per test; `[TestInitialize]` / `[TestCleanup]` and an injected `TestContext` |
| **Data-driven tests** | `[TestCase(...)]`, `[TestCaseSource]` with `TestCaseData` | `[Theory]` with `[InlineData]`, `[MemberData]` | `[DataRow(...)]`, `[DynamicData]` |
| **Categories** | `[Category("smoke")]` | `[Trait("Category", "smoke")]` | `[TestCategory("smoke")]` |
| **Filter example** | `--filter TestCategory=smoke` | `--filter Category=smoke` | `--filter TestCategory=smoke` |
| **Parallelism (default)** | Serial unless you opt in with `[Parallelizable]`; here `[NonParallelizable]` says so | Test collections run in parallel, and each class is its own collection | Serial unless you opt in with `[Parallelize]`; here `[assembly: DoNotParallelize]` |
| **Assertions** | `Assert.That(actual, Is.EqualTo(x))`, constraints such as `Has.Some`, `Is.All.Match`, `Assert.Multiple` | `Assert.Equal`, `Assert.Contains(collection, predicate)`, `Assert.All`, `Assert.Throws<T>` | `Assert.AreEqual`, `StringAssert`, `CollectionAssert`, `Assert.ThrowsExactly<T>` |
| **Knows the outcome in teardown** | Yes: `TestContext.CurrentContext.Result` | No (v2), so the test body is wrapped to attach evidence | Yes: `TestContext.CurrentTestOutcome`, but the Allure wrapper already sees the exception |
| **Allure** | Allure.NUnit (`[AllureNUnit]`) | Allure.Xunit (reporter forced in `xunit.runsettings`) | No adapter exists; `AllureMSTest.cs` writes results through Allure.Net.Commons |

**Why parallelism is off.** There is one emulator, and two tests acting on one screen at once would tap over each
other. In xUnit, which runs each class as its own collection, in parallel, by default, the two test classes would make it
possible. So parallelization is turned off for the
assembly and in `xunit.runner.json`. NUnit and MSTest are serial by default; the attributes make it explicit.

## Reporting

Each runner writes its own Allure results and status file, so each has its own report: NUnit's is `mobium-dotnet`, the
suite's result, and the other two are `mobium-dotnet-xunit` and `mobium-dotnet-mstest`. Every run also writes a TRX
file per runner (`out/trx/mobium-dotnet/`), uploaded with the CI artifact.

**MSTest and Allure.** allure-csharp 2.15 has adapters for NUnit, xUnit, Reqnroll and SpecFlow, but not MSTest.
Instead of converting TRX after the run, the MSTest project has a short adapter (`AllureMSTest.cs`) on
Allure.Net.Commons, the library the other two adapters are built on. It gives MSTest the same steps, attachments,
parameters and tags (from `[TestCategory]`) as the other two runners.

**Versions.** .NET 10 (the current LTS), NUnit 4.6, xUnit 2.9 with its 2.8 VSTest adapter, MSTest 4.5,
allure-csharp 2.15. xUnit stays on v2 because Allure.Xunit is a v2 runner reporter, and the 3.x VSTest adapter
does not load it.

## Mobium's .NET client

The client is not on NuGet yet. `fetch-client.sh` clones `mobiumdev/mobium` at `v0.2.0`, the tag of the
pinned binary, checks that the tag points to the expected commit, and the solution builds the client as a
project reference. It is the client's real API: `Device.Builder().Platform("android").Start()`, `Install`,
`Launch`, `Terminate`, `Map`, `Tap`, `Fill`, `Set`/`Unset`, `WaitFor` with `Until` and `Screenshot`. The one thing it leaves to the platform here is
waiting for the emulator to be online and booted, which uses `adb`, as the Python suites do.

## Run it locally

Needs the .NET 10 SDK, an Android emulator or device (`adb devices`), and Mobium:

```sh
ci/android/install-mobium.sh                 # pinned v0.2.0 release, checksum-verified (Linux)
ci/run-mobium-dotnet.sh                      # fetches Morpho Market and the client, builds, runs all three
```

One runner: `RUNNERS=NUnit ci/run-mobium-dotnet.sh`. Or by hand:

```sh
suites/mobium-dotnet/fetch-client.sh
export APP_PATH=$PWD/apps/MorphoMarket-android.apk  # from ci/android/fetch-apk.sh morpho-market
cd suites/mobium-dotnet
dotnet test tests/Showcase.Mobium.NUnit
dotnet test tests/Showcase.Mobium.Xunit
dotnet test tests/Showcase.Mobium.MSTest --logger "trx;LogFileName=mstest.trx"
```

View a report: `npx allure-commandline@2.46.2 serve out/allure-results/mobium-dotnet`.
