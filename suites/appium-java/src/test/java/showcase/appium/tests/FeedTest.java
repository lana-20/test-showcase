package showcase.appium.tests;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.api.Test;
import showcase.appium.pages.FeedScreen;
import showcase.appium.support.BaseTest;

@Epic("MobiumApp on Android")
@Feature("Scrolling")
class FeedTest extends BaseTest {

    @Test
    void scrolling_reaches_a_row_on_the_next_page() {
        FeedScreen feed = new FeedScreen(driver).open();
        feed.tapRow(25);
        feed.waitForTapped(25);
    }
}
