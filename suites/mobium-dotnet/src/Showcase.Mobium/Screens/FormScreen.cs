using Mobium;

namespace Showcase.Mobium;

/// <summary>The Form Demo. The app reports its controls' state on one line, formState.</summary>
public sealed class FormScreen(DeviceSession session)
{
    public const string State = "testid=formState";

    public void Set(string testId) => session.Set($"testid={testId}");

    public void Unset(string testId) => session.Unset($"testid={testId}");

    public void ChoosePlan(string plan) => session.Tap($"testid=plan{plan}");

    /// <summary>Waits for formState to read <paramref name="state"/> and returns it.</summary>
    public string WaitForState(string state)
    {
        session.WaitFor(State, Until.Text(state), $"text \"{state}\"");
        return session.Text(State);
    }
}
