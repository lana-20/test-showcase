package showcase.appium.support;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;

/**
 * A precondition before each Appium session, not a retry: the adb server
 * answers, the device is online, and Android has finished booting. A device
 * that drops during a test still fails that test.
 *
 * <p>It speaks adb's host protocol over TCP rather than running the adb
 * binary. On CI the tests run inside the Jenkins runner container, which has
 * no adb but shares the host network, where the emulator's adb server
 * listens on port 5037 (ANDROID_ADB_SERVER_PORT).
 */
public final class DeviceReadiness {
    private static final Duration TIMEOUT = Duration.ofSeconds(120);
    private static final Duration POLL = Duration.ofMillis(500);

    private DeviceReadiness() {}

    public static void waitUntilReady() {
        Instant deadline = Instant.now().plus(TIMEOUT);
        String last = "not checked yet";
        while (true) {
            try {
                String serial = onlineDevice();
                if (serial == null) {
                    last = Config.udid() != null ? Config.udid() + " is not online" : "no single online device";
                } else if ("1".equals(shell(serial, "getprop sys.boot_completed").trim())) {
                    return;
                } else {
                    last = serial + " is online but has not finished booting";
                }
            } catch (IOException e) {
                last = "adb server did not answer: " + e.getMessage();
            }
            if (Instant.now().isAfter(deadline)) {
                throw new IllegalStateException("device not ready after " + TIMEOUT.toSeconds() + "s: " + last);
            }
            try {
                Thread.sleep(POLL.toMillis());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException("interrupted while waiting for the device", e);
            }
        }
    }

    /**
     * What is wrong with the device right now, or null if it is online and
     * booted. One look, no waiting: AppiumExtension asks after a failed
     * session start, to tell a dropped device from a real setup failure.
     */
    public static String problem() {
        try {
            String serial = onlineDevice();
            if (serial == null) {
                return Config.udid() != null ? Config.udid() + " is offline or missing" : "no single online device";
            }
            return "1".equals(shell(serial, "getprop sys.boot_completed").trim()) ? null : serial + " has not finished booting";
        } catch (IOException e) {
            return "adb server did not answer: " + e.getMessage();
        }
    }

    /** The serial of the configured device (ANDROID_SERIAL) if it is online, or of the only online device. */
    private static String onlineDevice() throws IOException {
        String wanted = Config.udid();
        String found = null;
        int online = 0;
        for (String line : request("host:devices").split("\n")) {
            String[] parts = line.trim().split("\\s+");
            if (parts.length == 2 && parts[1].equals("device")) {
                online++;
                if (wanted == null || parts[0].equals(wanted)) {
                    found = parts[0];
                }
            }
        }
        return wanted == null && online != 1 ? null : found;
    }

    private static String request(String service) throws IOException {
        try (Socket s = connect()) {
            send(s.getOutputStream(), service);
            expectOkay(s.getInputStream());
            int length = Integer.parseInt(new String(s.getInputStream().readNBytes(4), StandardCharsets.US_ASCII), 16);
            return new String(s.getInputStream().readNBytes(length), StandardCharsets.UTF_8);
        }
    }

    private static String shell(String serial, String command) throws IOException {
        try (Socket s = connect()) {
            send(s.getOutputStream(), "host:transport:" + serial);
            expectOkay(s.getInputStream());
            send(s.getOutputStream(), "shell:" + command);
            expectOkay(s.getInputStream());
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            s.getInputStream().transferTo(out);
            return out.toString(StandardCharsets.UTF_8);
        }
    }

    private static Socket connect() throws IOException {
        int port = Integer.parseInt(System.getenv().getOrDefault("ANDROID_ADB_SERVER_PORT", "5037"));
        Socket s = new Socket();
        s.connect(new InetSocketAddress("127.0.0.1", port), 2_000);
        s.setSoTimeout(10_000);
        return s;
    }

    private static void send(OutputStream out, String service) throws IOException {
        byte[] body = service.getBytes(StandardCharsets.UTF_8);
        out.write(String.format("%04x", body.length).getBytes(StandardCharsets.US_ASCII));
        out.write(body);
        out.flush();
    }

    private static void expectOkay(InputStream in) throws IOException {
        String status = new String(in.readNBytes(4), StandardCharsets.US_ASCII);
        if (!status.equals("OKAY")) {
            throw new IOException("adb answered " + status);
        }
    }
}
