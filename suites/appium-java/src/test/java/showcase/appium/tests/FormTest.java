package showcase.appium.tests;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.api.Test;
import showcase.appium.pages.FormScreen;
import showcase.appium.support.BaseTest;

@Epic("MobiumApp on Android")
@Feature("Form controls")
class FormTest extends BaseTest {

    @Test
    void controls_report_their_state() {
        FormScreen form = new FormScreen(driver).open();
        form.waitForState("notify=false terms=false plan=free theme=light");
        form.tap("termsCheck");
        form.tap("planPro");
        form.tap("darkSwitch");
        form.waitForState("notify=false terms=true plan=pro theme=dark");
        form.tap("termsCheck");
        form.waitForState("notify=false terms=false plan=pro theme=dark");
    }
}
