using System.Diagnostics;

namespace Showcase.Mobium;

/// <summary>
/// adb for what Mobium leaves to the platform here: opening an activity by its
/// class name, listing installed packages in a sanity check, and waiting for
/// the device before a session.
/// </summary>
public static class Adb
{
    /// <summary>
    /// A precondition before each session, not a retry: the device is online
    /// and Android has finished booting. A CI emulator can be offline for a
    /// moment between sessions. A device that drops mid-test still fails it.
    /// </summary>
    public static void WaitUntilReady(TimeSpan? timeout = null)
    {
        var deadline = DateTime.UtcNow + (timeout ?? TimeSpan.FromMinutes(2));
        var last = "not checked yet";
        while (true)
        {
            try
            {
                if (Run("get-state").Trim() == "device" && Run("shell", "getprop", "sys.boot_completed").Trim() == "1")
                    return;
                last = "online but not finished booting";
            }
            catch (Exception e) when (e is InvalidOperationException or TimeoutException)
            {
                last = e.Message;
            }
            if (DateTime.UtcNow > deadline)
                throw new InvalidOperationException($"device not ready after {(timeout ?? TimeSpan.FromMinutes(2)).TotalSeconds:0} s: {last}");
            Thread.Sleep(500);
        }
    }

    /// <summary>
    /// What is wrong with the device right now, or null if it is online and
    /// booted. One look, no waiting: DeviceSession asks after a failed session
    /// start, to tell a dropped device from a real setup failure.
    /// </summary>
    public static string? Problem()
    {
        try
        {
            if (Run("get-state").Trim() != "device") return "offline";
            return Run("shell", "getprop", "sys.boot_completed").Trim() == "1" ? null : "booting";
        }
        catch (Exception e) when (e is InvalidOperationException or TimeoutException)
        {
            return e.Message.Contains("offline") ? "offline" : "missing";
        }
    }

    public static string Run(params string[] args)
    {
        var info = new ProcessStartInfo("adb")
        {
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
        };
        var serial = Environment.GetEnvironmentVariable("ANDROID_SERIAL");
        if (!string.IsNullOrEmpty(serial))
        {
            info.ArgumentList.Add("-s");
            info.ArgumentList.Add(serial);
        }
        foreach (var a in args) info.ArgumentList.Add(a);

        using var process = Process.Start(info) ?? throw new InvalidOperationException("could not start adb");
        var stdout = process.StandardOutput.ReadToEndAsync();
        var stderr = process.StandardError.ReadToEndAsync();
        if (!process.WaitForExit(TimeSpan.FromSeconds(60)))
        {
            process.Kill(entireProcessTree: true);
            throw new TimeoutException($"adb {string.Join(' ', args)} did not finish in 60 s");
        }
        if (process.ExitCode != 0)
            throw new InvalidOperationException($"adb {string.Join(' ', args)} exited {process.ExitCode}: {stderr.Result}");
        return stdout.Result;
    }
}
