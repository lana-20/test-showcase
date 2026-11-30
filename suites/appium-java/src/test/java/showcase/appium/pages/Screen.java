package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import showcase.appium.support.Config;

/**
 * Shared helpers: explicit waits only, never sleeps. MobiumApp's testIDs reach
 * Android as bare resource-ids ("loginBtn"), which AppiumBy.id does not find
 * (it looks for "package:id/loginBtn"), so elements are found with
 * UiAutomator's resourceId().
 */
public abstract class Screen {
    protected final AndroidDriver driver;
    protected final WebDriverWait wait;

    protected Screen(AndroidDriver driver) {
        this.driver = driver;
        this.wait = new WebDriverWait(driver, Config.explicitWait());
    }

    protected static By rid(String resourceId) {
        return AppiumBy.androidUIAutomator("new UiSelector().resourceId(\"" + resourceId + "\")");
    }

    protected WebElement visible(By locator) {
        return wait.until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    protected WebElement clickable(By locator) {
        return wait.until(ExpectedConditions.elementToBeClickable(locator));
    }

    protected String textOf(By locator) {
        return visible(locator).getText();
    }

    /** Wait until the element's text contains {@code text}: an app reports its outcome a moment later. */
    protected void waitForText(By locator, String text) {
        wait.until(ExpectedConditions.textToBePresentInElementLocated(locator, text));
    }

    /** Scroll the list {@code listId} until the element with this resource-id is on screen, then tap it. */
    protected void scrollToAndTap(String listId, String resourceId, String what) {
        Allure.step("Tap " + what, () -> clickable(AppiumBy.androidUIAutomator(
                "new UiScrollable(new UiSelector().resourceId(\"" + listId + "\")).scrollIntoView("
                        + "new UiSelector().resourceId(\"" + resourceId + "\"))")).click());
    }
}
