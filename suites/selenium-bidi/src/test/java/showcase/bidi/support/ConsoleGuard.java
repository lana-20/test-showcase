package showcase.bidi.support;

import io.qameta.allure.Allure;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.stream.Collectors;
import org.openqa.selenium.bidi.log.BaseLogEntry;
import org.openqa.selenium.bidi.log.LogLevel;
import org.openqa.selenium.bidi.log.StackFrame;
import org.openqa.selenium.bidi.log.StackTrace;
import org.openqa.selenium.bidi.module.LogInspector;
import org.openqa.selenium.remote.RemoteWebDriver;

/**
 * What the page reported through BiDi {@code log.entryAdded} during one test:
 * uncaught JavaScript errors and console.error calls. {@link ConsoleGuardExtension}
 * starts one before each test (before the first navigation) and calls
 * {@link #verify()} after it, so any such problem fails the test.
 */
public final class ConsoleGuard implements AutoCloseable {

    /** One thing the page did that a healthy app should not. */
    public record Problem(String kind, String text, String where) {
        @Override
        public String toString() {
            return kind + ": " + text + (where == null ? "" : " (" + where + ")");
        }
    }

    private final List<Problem> problems = new CopyOnWriteArrayList<>();
    private final LogInspector inspector;

    ConsoleGuard(RemoteWebDriver driver) {
        inspector = new LogInspector(driver);
        inspector.onJavaScriptException(e -> problems.add(new Problem("uncaught error", e.getText(), where(e))));
        inspector.onConsoleEntry(e -> {
            if (e.getLevel() == LogLevel.ERROR) {
                problems.add(new Problem("console.error", e.getText(), where(e)));
            }
        });
    }

    /** Throws if the page has reported any problem. */
    public void verify() {
        if (problems.isEmpty()) {
            return;
        }
        String report = problems.stream().map(Problem::toString).collect(Collectors.joining("\n  "));
        Allure.addAttachment("console problems", report);
        throw new AssertionError("The page reported " + problems.size() + " JavaScript problem(s):\n  " + report);
    }

    @Override
    public void close() {
        inspector.close();
    }

    /** The top stack frame, when the browser sends one. */
    private static String where(BaseLogEntry e) {
        StackTrace trace = e.getStackTrace();
        if (trace == null || trace.getCallFrames() == null || trace.getCallFrames().isEmpty()) {
            return null;
        }
        StackFrame top = trace.getCallFrames().get(0);
        return top.getUrl() + ":" + (top.getLineNumber() + 1);
    }
}
