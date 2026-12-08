package showcase.appium.support;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import io.qameta.allure.AttachmentOptions;
import java.io.ByteArrayInputStream;
import org.junit.jupiter.api.extension.AfterEachCallback;
import org.junit.jupiter.api.extension.AfterTestExecutionCallback;
import org.junit.jupiter.api.extension.BeforeEachCallback;
import org.junit.jupiter.api.extension.ExtensionContext;
import org.junit.jupiter.api.extension.ParameterContext;
import org.junit.jupiter.api.extension.ParameterResolver;
import org.openqa.selenium.OutputType;

/**
 * One Appium session per test, so every test is atomic: the session starts
 * before the test and quits after it. A failing test gets a screenshot and the
 * page source in Allure, taken before its session quits. Tests receive the
 * driver as an {@code AndroidDriver} parameter.
 */
public final class AppiumExtension
        implements BeforeEachCallback, AfterTestExecutionCallback, AfterEachCallback, ParameterResolver {
    private static final ExtensionContext.Namespace NS = ExtensionContext.Namespace.create(AppiumExtension.class);

    public static AndroidDriver driver(ExtensionContext context) {
        return context.getStore(NS).get(AndroidDriver.class, AndroidDriver.class);
    }

    @Override
    public void beforeEach(ExtensionContext context) {
        Allure.step("Wait for the device to be online and booted", DeviceReadiness::waitUntilReady);
        AndroidDriver driver = startSession();
        Allure.step("Answer an \"isn't responding\" dialog if one is up", () -> SystemDialogs.answerNotResponding(driver));
        context.getStore(NS).put(AndroidDriver.class, driver);
    }

    /**
     * Starts the session. If that fails and the device is then offline or
     * missing, waits for it and starts once more, as its own Allure step with
     * the first error attached. A failure on a healthy device is thrown as it
     * is, and a test's body is never retried.
     */
    private static AndroidDriver startSession() {
        try {
            return Allure.step("Start the test's Appium UiAutomator2 session", DriverFactory::create);
        } catch (Exception first) {
            String problem = DeviceReadiness.problem();
            if (problem == null) {
                throw first;
            }
            return Allure.step("The device dropped while the session started (" + problem + "): wait for it, then try once more", () -> {
                Allure.attachment("first error", first.toString());
                DeviceReadiness.waitUntilReady();
                return DriverFactory.create();
            });
        }
    }

    @Override
    public void afterEach(ExtensionContext context) {
        AndroidDriver driver = context.getStore(NS).remove(AndroidDriver.class, AndroidDriver.class);
        if (driver != null) {
            Allure.step("Quit the test's Appium session", driver::quit);
        }
    }

    /** Lets tests and lifecycle methods take this test's driver as a parameter. */
    @Override
    public boolean supportsParameter(ParameterContext parameter, ExtensionContext context) {
        return parameter.getParameter().getType() == AndroidDriver.class;
    }

    @Override
    public Object resolveParameter(ParameterContext parameter, ExtensionContext context) {
        return driver(context);
    }

    /** Runs after the test body and before afterEach, while the session is still up. */
    @Override
    public void afterTestExecution(ExtensionContext context) {
        AndroidDriver driver = driver(context);
        if (driver == null || context.getExecutionException().isEmpty()) {
            return;
        }
        try {
            byte[] png = driver.getScreenshotAs(OutputType.BYTES);
            Allure.attachment("screenshot on failure", "image/png", new ByteArrayInputStream(png),
                    AttachmentOptions.withFileExtension("png"));
            Allure.attachment("page source on failure", "text/xml", driver.getPageSource(),
                    AttachmentOptions.withFileExtension("xml"));
        } catch (RuntimeException e) {
            Allure.attachment("screenshot unavailable", e.toString());
        }
    }
}
