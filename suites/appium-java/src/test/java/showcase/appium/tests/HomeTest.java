package showcase.appium.tests;

import static org.junit.jupiter.api.Assertions.assertTrue;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import showcase.appium.pages.HomeScreen;
import showcase.appium.support.BaseTest;

@Epic("MobiumApp on Android")
@Feature("Home")
class HomeTest extends BaseTest {

    @ParameterizedTest
    @ValueSource(strings = {"Login Demo", "Form Demo", "Dialog Demo"})
    void home_lists_the_demo(String demo) {
        assertTrue(new HomeScreen(driver).waitShown().listsDemo(demo), demo);
    }
}
