package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;

/** MobiumApp's home: a list of demos, each opened by its key's button ("login" opens loginBtn). */
public final class HomeScreen extends Screen {
    public HomeScreen(AndroidDriver driver) {
        super(driver);
    }

    public HomeScreen waitShown() {
        visible(rid("title"));
        return this;
    }

    public boolean listsDemo(String name) {
        return visible(AppiumBy.accessibilityId(name)).isDisplayed();
    }

    public void open(String key, String name) {
        scrollToAndTap("homeList", key + "Btn", name);
    }
}
