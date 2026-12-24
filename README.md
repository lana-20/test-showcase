# test-showcase

**Live site: https://lana-20.github.io/test-showcase** · [All reports](https://lana-20.github.io/test-showcase/reports/) · [Web store](https://lana-20.github.io/test-showcase/demo/shop/)

Seventeen suites that run the same six UI tests with different tools, so the tools can be compared, and three
that run the same API tests in three languages. Each one runs from one script and publishes an Allure report with history to GitHub Pages.

## Six tests, every UI suite

Every UI suite shops in Morpho Market. Web suites use the store's web version, [`demo-app/shop/`](demo-app/shop/); Android
suites use [the app](https://github.com/mobiumdev/morpho-market). The tests are the same everywhere, written as Given,
When and Then:

| Test | What it shows |
| --- | --- |
| two tees and a mug are bought with a discount code | The purchase, end to end: 15 steps and a receipt that is right to the cent |
| an unknown discount code says it isn't valid | A refused code changes nothing |
| a declined card says so and keeps the cart | A failed payment loses nothing |
| the quantity stops at 10 | The limit holds on the product and in the cart |
| removing the last item empties the cart | The empty cart says so |
| a one-time code is refused on a second order | A code can't be used twice |

- [`suites/common/purchase.json`](suites/common/purchase.json) and
  [`suites/common/store-cases.json`](suites/common/store-cases.json) hold the steps, the inputs and the expected texts.
  Every UI suite reads them.
- [`ci/lib/check_suite.py`](ci/lib/check_suite.py) reads each UI suite's Allure results after the run. It fails the
  suite if a test or a step is missing, renamed or out of order, or if anything else runs. It also fails a test whose
  steps don't go Given, When, Then.
- The time the site compares is the purchase's alone.

So what differs is the tool. Two suites run the tests more than once. Selenium BiDi counts
Chrome, since the other web suites use Chrome or Chromium, and lists Firefox and Edge separately. Mobium .NET counts
NUnit and lists xUnit and MSTest separately.

The suites follow the AI-enhanced testing pyramid, with deterministic and agentic layers:

| Layer | Kind | Question | Here |
| --- | --- | --- | --- |
| Human QA | Human | Is this actually good? | Root-caused issues filed against [Vibium](https://github.com/VibiumDev/vibium) |
| Vibe checks (AI and MCP) | Agentic, AI | Does the app still feel sane after changes? | The six MCP suites here, and [Mobium's agent evals](https://github.com/mobiumdev/mobium-evals) |
| Traditional automation | Deterministic | Did the workflow behave exactly as expected? | The other eleven UI suites here, through APIs and CLIs, and the three [API suites](#the-stores-api) |
| Unit and integration | Deterministic | Did the code behave correctly? | Each tool's own repo |

Deterministic tests guard correctness, AI guards sanity, and humans guard intent. See [the article](https://medium.com/womenintechnology/ai-testing-isnt-replacing-deterministic-tests-it-s-replacing-manual-eyeballing-512c9c1274ee).

| # | Suite | Stack | Target | CI |
|---|---|---|---|---|
| 1 | Playwright · TypeScript | TypeScript, `@playwright/test`, allure-playwright | Web store (Chromium) | GitHub Actions, plus a Kubernetes Job on kind |
| 2 | Vibium · Python | Python, pytest, `vibium`, allure-pytest | Web store (Chrome over WebDriver BiDi) | GitLab CI |
| 3 | Appium · Java | Java 21, JUnit 6, Appium java-client, allure-jupiter, Gradle (Kotlin DSL) | Morpho Market on an Android 15 emulator | Jenkins (declarative Jenkinsfile in Jenkinsfile Runner) |
| 4 | Vibium · MCP | Python, MCP SDK, pytest-asyncio, allure-pytest | `vibium mcp` over stdio, driving the web store | Azure Pipelines |
| 5 | Mobium · Python | Python, Mobium client, pytest, allure-pytest | Morpho Market on an Android 15 emulator | CircleCI |
| 6 | Selenium WebDriver BiDi · Java | Java 21, Selenium 4.54, JUnit 5, allure-junit5, Maven | Web store (Chrome, then Firefox and Edge) | Selenium Grid on Kubernetes (kind), from GitHub Actions |
| 7 | Mobium · C# (.NET) | C#, .NET 10, Mobium .NET client, NUnit, xUnit and MSTest, Allure | Morpho Market on an Android 15 emulator | GitHub Actions, one job and emulator per runner |
| 8 | Playwright · CLI | TypeScript, `@playwright/test`, playwright-cli, allure-playwright | Web store (Chromium) | GitHub Actions |
| 9 | Vibium · CLI | TypeScript, `@playwright/test`, vibium CLI, allure-playwright | Web store (Chrome for Testing) | GitHub Actions |
| 10 | Playwright · MCP | Python, MCP SDK, pytest-asyncio, allure-pytest | `@playwright/mcp` over stdio, driving the web store (Chromium) | GitHub Actions |
| 11 | Selenium · MCP | Python, MCP SDK, pytest-asyncio, allure-pytest | `@angiejones/mcp-selenium` over stdio, driving the web store (Chrome) | GitHub Actions |
| 12 | Appium · MCP | Python, MCP SDK, pytest-asyncio, allure-pytest | `appium-mcp` over stdio, Morpho Market on an Android 15 emulator | GitHub Actions |
| 13 | Mobium · MCP | Python, MCP SDK, pytest-asyncio, allure-pytest | `mobium mcp` over stdio, Morpho Market on an Android 15 emulator | GitHub Actions |
| 14 | Mobium · CLI | Python, pytest, allure-pytest | `mobium --json` commands, Morpho Market on an Android 15 emulator | GitHub Actions |
| 15 | Mobilewright · TypeScript | TypeScript, `@mobilewright/test`, allure-playwright | Morpho Market on an Android 15 emulator | GitHub Actions |
| 16 | Mobilewright · MCP | Python, MCP SDK, pytest-asyncio, allure-pytest | `@mobilewright/mcp` over stdio, Morpho Market on an Android 15 emulator | GitHub Actions |
| 17 | Mobilewright · CLI | Python, pytest, allure-pytest | `mobilewright-cli --json` commands, Morpho Market on an Android 15 emulator | GitHub Actions |

Until an external CI account is connected, that suite runs on GitHub Actions from the same script and image. The page says so ("Ran on: GitHub Actions · GitLab CI pipeline ready") and never shows a CI that did not produce the report. [SETUP.md](SETUP.md) covers connecting each account.

Extra legs:

- **Kubernetes (kind):** the Playwright image runs as a Job against the demo app's in-cluster Service on every run ([k8s/](k8s/)).
  The Selenium BiDi suite runs the same way, as a Job, against a Selenium Grid (hub plus Chrome, Firefox and Edge
  nodes) deployed in its own kind cluster.
- **Kernel cloud browsers** (nightly): Playwright over CDP and Vibium over WebDriver BiDi, against the [public copy of the web store](https://lana-20.github.io/test-showcase/demo/shop/).
- **Firebase Test Lab** (nightly): a Robo crawl of [MobiumApp](https://github.com/mobiumdev/mobium-app) on one real physical phone and one virtual device. Google is shutting Test Lab down on 2027-09-30; see SETUP.md.

The Kernel and Firebase legs show "ready, pending account" until their keys exist. Free open-source programs from
device clouds are written up, but not applied for, in [docs/cloud-oss-programs.md](docs/cloud-oss-programs.md).

## Two shards

Three of these suites split their six tests into two shards on CI: Playwright, Selenium MCP and Mobium .NET (NUnit).
The shards run at the same time, each in a job of its own. The other suites run all six in one job.

| Shard | Runs |
| --- | --- |
| `purchase` | The purchase |
| `store` | The other five tests |

[`ci/lib/merge_shards.py`](ci/lib/merge_shards.py) makes the two results one. A shard that reports nothing makes the
suite an error. `SHOWCASE_SHARD=store ci/run-playwright.sh` runs one shard; without it, a run script runs all six tests.

## How it fits together

```
suites/<suite>/          the tests (page/screen objects, fixtures, Allure steps)
suites/common/           the six tests every UI suite runs, and the API suites' cases
suites/android-common/   the five tests around the purchase, for the Android suites in Python
demo-app/shop/           Morpho Market's web store, which the web suites test (public copy at /demo/shop/ on the live site)
ci/run-<suite>.sh        the one entry point every CI calls
suites/mcp-common/       the MCP client every MCP server suite uses, and the browser MCP suites' tests
ci/lib/status.py         writes out/status/<suite>.json (counts, time, where it ran, run URL)
docker/                  one image per container-friendly suite, published to GHCR
Jenkinsfile              Appium Java pipeline (runs in ci/jenkins/Dockerfile)
.gitlab-ci.yml           Vibium Python on GitLab CI
azure-pipelines.yml      Vibium MCP on Azure Pipelines
.circleci/config.yml     Mobium on CircleCI's Android machine image
k8s/                     kind cluster config, demo app, Selenium Grid, and the Playwright and Selenium BiDi Jobs
ci/fetch_external.py     downloads results from GitLab, Azure DevOps and CircleCI
ci/build_site.py         generates one Allure report per suite (with history) and the site
site/                    the page, the banner and the reports index
docs/                    notes, e.g. when to choose WebDriver BiDi, CDP or Playwright
```

Every run writes `out/allure-results/<suite>/` and `out/status/<suite>.json`. The GitHub Actions workflow
([.github/workflows/showcase.yml](.github/workflows/showcase.yml)) gathers them from every CI. It restores
each report's `history/` from the live site, so trends carry across runs, then generates the reports and
deploys to Pages. A red suite still gets its report, and it never blocks the deploy.

The workflow runs on every push to `main`, nightly at 06:00 UTC, and on demand (**Actions → Showcase → Run workflow**).

## Run a suite locally

Every suite runs from the repo root with `ci/run-<suite>.sh`. Results go to `out/`.

### With Docker Compose (web suites, no local toolchain)

```sh
mkdir -p out && chmod 777 out          # the containers run as non-root users
docker compose up -d demo-app
docker compose run --rm playwright      # or vibium-python, vibium-mcp
docker compose down
```

This pulls `ghcr.io/lana-20/test-showcase-<suite>:latest`, the same images CI uses. To build them from your
checkout, add `--build`.

### Playwright

```sh
cd suites/playwright && npm ci && npx playwright install chromium && cd ../..
ci/run-playwright.sh                    # serves demo-app itself; set DEMO_URL to use another server
```

### Vibium (Python client) and Vibium MCP

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r suites/vibium-python/requirements.txt -r suites/vibium-mcp/requirements.txt
vibium install                          # downloads Chrome for Testing
ci/run-vibium-python.sh
ci/run-vibium-mcp.sh
```

`HEADED=1` shows the browser. The scripts unset `VIBIUM_BIN_PATH` so the pinned binary from the wheel is
used, not a local development build.

### Playwright MCP

```sh
(cd suites/playwright-mcp && npm ci && npx playwright install chromium)
pip install -r suites/playwright-mcp/requirements.txt
ci/run-playwright-mcp.sh
```

It uses the same MCP client as Vibium MCP (`suites/mcp-common/`). Playwright MCP finds elements by ref from
`browser_snapshot`, so the page objects take a fresh snapshot and pick the element by role and accessible name.

### Selenium MCP

```sh
(cd suites/selenium-mcp && npm ci)
pip install -r suites/selenium-mcp/requirements.txt
ci/run-selenium-mcp.sh                  # Selenium Manager finds Chrome and its driver
```

`@angiejones/mcp-selenium` is a community server; the Selenium project publishes none. Selenium and Appium have no
command line that acts on a page or an app (Selenium Manager and `appium` set up browsers, drivers and servers), so
their MCP servers are their only agent-facing surface here.

### The web store

`demo-app/shop/` is a web version of [Morpho Market](https://github.com/mobiumdev/morpho-market) (Apache-2.0): the
same products, prices, discount codes and test IDs as the app. It is plain HTML, CSS and JavaScript, with no build
and needs no backend: it keeps the cart and the orders in the browser's `localStorage`. Its arithmetic is checked against
the app's own pricing cases.

```sh
node --test 'demo-app/shop/*.test.mjs'  # the store's unit tests
node demo-app/serve.mjs                 # http://127.0.0.1:8080/shop/
```

It can also carry bugs on purpose. `/shop/?bugs=tax-before-discount` charges too much tax; `store.js` lists them all.
`SHOP_BUGS=tax-before-discount ci/run-playwright.sh` runs a suite on a broken store, where it must fail.

### The store's API

`node demo-app/serve.mjs` also serves a REST API at `/api/`: products, accounts, sessions, a cart and orders. Its
rules are the web store's own `store.js`, so both price an order the same way. It keeps everything in memory. The web
store doesn't call it, and the public copy on GitHub Pages doesn't include it.

Three API suites run the same 77 tests against it, with no browser:

| Suite | Stack | Language of |
|---|---|---|
| [`playwright-api`](suites/playwright-api/) | TypeScript, Playwright's request context | Playwright · TypeScript |
| [`requests-api`](suites/requests-api/) | Python, Requests, pytest | Vibium · Python |
| [`rest-assured-api`](suites/rest-assured-api/) | Java 21, REST Assured 7, JUnit 5, Maven | Selenium WebDriver BiDi · Java |

Vibium and Selenium drive browsers and have no API client, so their languages' own HTTP tools are used. The tests are
the UI suites' purchase, the store's pricing cases, who may see what, refused carts and cards, and an order sent twice.
[`suites/common/api-cases.json`](suites/common/api-cases.json) holds their names and shared requests, and
[`ci/lib/check_api.py`](ci/lib/check_api.py) fails a suite that skips one or adds one. They aren't among the seventeen
UI suites. GitHub Actions runs them on every push to main and nightly.

```sh
ci/run-playwright-api.sh      # each starts the store itself; set DEMO_URL to use another server
pip install -r suites/requests-api/requirements.txt && ci/run-requests-api.sh
ci/run-rest-assured-api.sh    # needs a JDK 21; the Maven wrapper fetches Maven
SHOP_BUGS=declined-succeeds ci/run-playwright-api.sh   # a broken store: the tests must fail
```

### The Android app under test

Every Android suite drives [Morpho Market](https://github.com/mobiumdev/morpho-market), pinned at v1.0.0:
`ci/android/fetch-apk.sh morpho-market` downloads `MorphoMarket-android.apk` and checks its SHA-256 against the
release's `SHA256SUMS`.

### Appium MCP, Mobium MCP and Mobium CLI (Android)

Each needs a booted Android emulator. Every command and server targets `ANDROID_SERIAL` (default `emulator-5554`),
never another device. Run one suite at a time on an emulator: Appium's UiAutomator2 server is newer than the one the
pinned Mobium installs, so after an Appium run, remove it (`adb uninstall io.appium.uiautomator2.server` and
`io.appium.uiautomator2.server.test`) before a Mobium run. CI gives each suite its own emulator.

On CI, `ci/android/run_suite.py` runs each suite over `adb` on TCP, because the emulator's own `adb` link breaks now and
then under load. If TCP is not up within a minute, the suite uses that link, and the run shows a warning. If the device
still drops, or the suite fails, the results artifact has `device-logs/`: every state change, the device log, the `adb`
server log and the runner's load. A drop in a passing run shows as a warning.

```sh
(cd suites/appium-mcp && npm ci)        # appium-mcp needs Node 24.22 or later (NODE_BIN can point at one)
pip install -r suites/appium-mcp/requirements.txt -r suites/mobium-mcp/requirements.txt -r suites/mobium-cli/requirements.txt
ci/run-appium-mcp.sh
ci/android/install-mobium.sh            # the pinned Mobium release, checksum-verified
ci/run-mobium-mcp.sh
ci/run-mobium-cli.sh
```

### Mobilewright, Mobilewright MCP and Mobilewright CLI (Android)

Each needs Node 22.12 or later and a booted emulator, `ANDROID_SERIAL`. Mobilewright names an emulator by its AVD, so
the scripts look that name up. Run one at a time: they share a local server on port 12000.

```sh
(cd suites/mobilewright && npm ci)
(cd suites/mobilewright-cli && npm ci)
(cd suites/mobilewright-mcp && npm ci)
pip install -r suites/mobilewright-cli/requirements.txt -r suites/mobilewright-mcp/requirements.txt
ci/run-mobilewright.sh
ci/run-mobilewright-cli.sh
ci/run-mobilewright-mcp.sh
```

### Appium Java

Needs JDK 21, an Android emulator or device (`adb devices`), and Appium. The build is Gradle (Kotlin DSL,
`suites/appium-java/build.gradle.kts`, versions in `gradle/libs.versions.toml`); the Gradle Wrapper downloads
the pinned Gradle and checks its SHA-256, so no local Gradle install is needed:

```sh
npm install -g appium@4.0.1 && appium driver install uiautomator2@10.4.0
appium &                                # http://127.0.0.1:4723
ci/run-appium-java.sh                   # downloads Morpho Market v1.0.0 and checks its SHA-256, then ./gradlew test
```

Single test: `cd suites/appium-java && ./gradlew test --tests '*PurchaseTest'`.

To run it as CI does, through Jenkins: `JENKINS_IMAGE=ghcr.io/lana-20/test-showcase-jenkins-runner:latest ci/jenkins/run-on-host.sh`.
The Jenkins runner image already holds Gradle and every test dependency, so the pipeline's `./gradlew test --no-daemon` downloads nothing.

### Mobium

All four Mobium suites use one release, set in [`ci/android/mobium-version.sh`](ci/android/mobium-version.sh), so their
results compare Mobium's clients, MCP server and CLI, not its versions.

Needs an Android emulator or device and Python 3.9+:

```sh
ci/android/install-mobium.sh            # pinned v0.2.0 release, checksum-verified
pip install -r suites/mobium/requirements.txt
ci/run-mobium.sh
```

### Mobium · C# (.NET)

The same six tests under NUnit, xUnit and MSTest, one runner after the other. Needs the .NET 10 SDK, an
Android emulator or device, and Mobium (see above). Runner comparison: [suites/mobium-dotnet](suites/mobium-dotnet/README.md).

```sh
ci/run-mobium-dotnet.sh                 # fetches the Mobium .NET client at the pinned tag, builds, runs all three
```

### Selenium WebDriver BiDi

Needs JDK 21. The build is Maven, through the Maven Wrapper (`./mvnw`). Without a Grid it starts Chrome, Firefox and Edge on your machine (Selenium Manager fetches the
drivers, and Firefox if it is missing) and serves the demo app itself:

```sh
ci/run-selenium-bidi.sh                       # Chrome, then Firefox, then Edge, headless
BROWSERS=chrome,firefox HEADLESS=0 ci/run-selenium-bidi.sh
```

Against a Selenium Grid in Docker, as in CI (Edge images are amd64 only; on Apple silicon leave out `edge` and
set `BROWSERS=chrome,firefox`):

```sh
mkdir -p out && chmod 777 out
docker compose up -d demo-app selenium-hub chrome firefox edge
docker compose run --rm selenium-bidi
docker compose down
```

On kind, exactly as CI runs it (Grid manifests in [k8s/selenium-grid.yaml](k8s/selenium-grid.yaml)):

```sh
mkdir -p /tmp/k8s-out && chmod 777 /tmp/k8s-out
kind create cluster --name showcase --config k8s/kind-config.yaml
for img in demo-app selenium-bidi; do
  docker pull ghcr.io/lana-20/test-showcase-$img:latest
  docker tag ghcr.io/lana-20/test-showcase-$img:latest ghcr.io/lana-20/test-showcase-$img:ci
done
ci/k8s-selenium-bidi.sh                 # results in /tmp/k8s-out
```

When to pick BiDi over CDP or Playwright: [docs/bidi-cdp-playwright.md](docs/bidi-cdp-playwright.md).

### Playwright on Kubernetes (kind)

```sh
mkdir -p /tmp/k8s-out && chmod 777 /tmp/k8s-out
kind create cluster --name showcase --config k8s/kind-config.yaml
docker pull ghcr.io/lana-20/test-showcase-demo-app:latest && docker tag ghcr.io/lana-20/test-showcase-demo-app:latest ghcr.io/lana-20/test-showcase-demo-app:ci
docker pull ghcr.io/lana-20/test-showcase-playwright:latest && docker tag ghcr.io/lana-20/test-showcase-playwright:latest ghcr.io/lana-20/test-showcase-playwright:ci
ci/k8s-run.sh                           # results in /tmp/k8s-out
```

### Playwright · CLI and Vibium · CLI

Test code drives the web store through each CLI, with no model involved. They are two suites that share one test
folder, `suites/browser-cli`, where both CLIs are pinned in `package.json`. `BROWSER_CLI` picks the CLI; each run
script sets it and reports under its own suite name.

```sh
cd suites/browser-cli && npm ci && npx playwright-cli install-browser chromium && npx vibium install && cd ../..
ci/run-playwright-cli.sh
ci/run-vibium-cli.sh   # serves the demo app on port 4181, never sharing a server
```

Each test has a clear start and quit (`tests/fixtures.ts`). The `browserSession` fixture starts the test's own CLI
session before the test, quits it after, and fails if anything of it is still running.

### See a suite fail

The store has bugs that can be switched on by name; `demo-app/shop/store.js` lists them. `SHOP_BUGS` plants them for a
web suite that serves the store itself, so you can check that the tests catch one:

```sh
SHOP_BUGS=tax-before-discount ci/run-playwright.sh    # fails: the tax is wrong
```

### View a report

```sh
npx allure-commandline@2.46.2 serve out/allure-results/playwright
```

## Good practice the suites show

- Page or screen objects own every locator and action: roles, labels, test ids and resource ids. No brittle XPath, and
  no raw locator in a test.
- No sleeps. Playwright uses web-first assertions. Vibium uses its own actionability waits plus `wait_for_function`. Appium uses explicit `WebDriverWait`s. Mobium uses `wait_for`. Selenium BiDi uses explicit `WebDriverWait`s. The MCP and CLI suites wait the way each tool offers: Mobium's `wait`, Playwright MCP's
  `browser_wait_for`, a promise WebDriver awaits for Selenium MCP. `appium_find_element` does not wait, so Appium MCP's
  screen objects ask again until a deadline, like WebDriverWait.
- A clear session start and quit for every test. Web: a new browser context (Playwright, Vibium), a new WebDriver
  session (Selenium BiDi), a new CLI session, or a new MCP server and its browser (the MCP suites). Android: a new
  Appium, Mobium or Mobilewright session (through a client, an MCP server or the CLI) with the store launched fresh; the app is
  installed once per run. The start and the quit are steps in each Allure test.
- Allure steps on every action, plus a screenshot (and page source or screen map) on failure.
- Pinned versions everywhere: npm and pip packages, Maven and Gradle artifacts, the Maven and Gradle Wrappers (Gradle's distribution checksum-verified), Docker base images (the Jenkins runner by digest), GitHub Actions, the emulator image, and the Morpho Market and Mobium downloads (both checksum-verified).
- No retries, so a flaky test shows up as flaky.
- Atomic tests: each owns its session, data, workspace and output folder, and depends on no other run.

## License

[MIT](LICENSE)
