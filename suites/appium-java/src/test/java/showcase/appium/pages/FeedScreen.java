package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import java.util.Map;
import org.openqa.selenium.Rectangle;
import org.openqa.selenium.WebElement;

/**
 * A list that loads its next page as it is scrolled; feedState says which row
 * was tapped. UiScrollable's scrollIntoView first scrolls back to the top,
 * which on this list is a pull to refresh: it restarted the load each time,
 * so the next page never came. UiAutomator's scrollGesture did not move this
 * list at all. So a finger swipes up across it, until the row is there.
 */
public final class FeedScreen extends Screen {
    public FeedScreen(AndroidDriver driver) {
        super(driver);
    }

    public FeedScreen open() {
        new HomeScreen(driver).waitShown().open("feed", "Feed Demo");
        visible(rid("feedRow1"));
        return this;
    }

    public void tapRow(int n) {
        Allure.step("Swipe down the list to row " + n + " and tap it", () -> {
            Rectangle feed = visible(rid("feed")).getRect();
            WebElement row = wait.until(d -> {
                var rows = d.findElements(rid("feedRow" + n));
                if (!rows.isEmpty() && rows.get(0).isDisplayed()) {
                    return rows.get(0);
                }
                // The middle of the list only: a swipe starting at the screen's
                // bottom edge is gesture navigation's "go home". Slowly: at the
                // default speed the list flings past the row between checks.
                driver.executeScript("mobile: swipeGesture", Map.of(
                        "left", feed.getX(), "top", feed.getY() + feed.getHeight() / 4,
                        "width", feed.getWidth(), "height", feed.getHeight() / 2,
                        "direction", "up", "percent", 0.9, "speed", 800));
                return null;
            });
            row.click();
        });
    }

    public void waitForTapped(int n) {
        waitForText(rid("feedState"), "tapped: Row " + n);
    }
}
