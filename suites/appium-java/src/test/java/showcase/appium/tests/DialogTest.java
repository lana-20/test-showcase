package showcase.appium.tests;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.api.Test;
import showcase.appium.pages.DialogScreen;
import showcase.appium.support.BaseTest;

@Epic("MobiumApp on Android")
@Feature("Dialogs")
class DialogTest extends BaseTest {

    @Test
    void two_button_dialog_is_read_and_answered() {
        DialogScreen dialogs = new DialogScreen(driver).open();
        assertEquals("They will be lost.", dialogs.openTwoButtonDialog());
        dialogs.discard();
        dialogs.waitForOutcome("two-button: Discard");
    }
}
