namespace Showcase.Mobium;

/// <summary>The Login Demo. A sign-in takes a second, so its outcome is waited for.</summary>
public sealed class LoginScreen(DeviceSession session)
{
    public const string User = "mobium";
    public const string Password = "hunter2";
    const string Error = "testid=loginError";
    const string Welcome = "testid=welcomeText";

    /// <summary>Signs in and returns the line the app shows: the welcome, or the error.</summary>
    public string SignIn(string username, string password)
    {
        session.Fill("testid=username", username);
        session.Fill("testid=password", password);
        session.Tap("testid=loginBtn");
        var outcome = password == Password ? Welcome : Error;
        session.WaitFor(outcome);
        return session.Text(outcome);
    }
}
