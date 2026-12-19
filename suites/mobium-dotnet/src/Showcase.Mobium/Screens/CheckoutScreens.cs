namespace Showcase.Mobium;

/// <summary>Delivery, then the address, then payment.</summary>
public sealed class CheckoutScreens(DeviceSession session)
{
    /// <summary>standard, express or pickup.</summary>
    public CheckoutScreens ChooseDelivery(string method)
    {
        session.Tap($"testid=ship_{method}");
        session.Tap("testid=continueDelivery");
        return this;
    }

    public void EnterAddress(Address to)
    {
        Fill("name", to.Name);
        Fill("street", to.Street);
        Fill("city", to.City);
        session.Tap("testid=statePicker");
        session.Tap($"testid=state_{to.State}");
        Fill("zip", to.Zip);
        Fill("email", to.Email);
        Continue();
    }

    public void SubmitAddressWithOnlyZip(string zip)
    {
        Fill("zip", zip);
        Continue();
    }

    /// <summary>The message the form shows under a field.</summary>
    public string FieldError(string field)
    {
        session.WaitFor($"testid=error_{field}");
        return session.Text($"testid=error_{field}");
    }

    public ReviewScreen PayWith(Card card)
    {
        Fill("cardNumber", card.Number);
        Fill("cardExpiry", card.Expiry);
        Fill("cardCvc", card.Cvc);
        Fill("cardName", card.Name);
        session.Tap("testid=continuePayment");
        session.WaitFor("testid=placeOrder");
        return new ReviewScreen(session);
    }

    void Fill(string field, string text) => session.Fill($"testid=field_{field}", text);

    /// <summary>The keyboard covers Continue on the long form, so put it away first.</summary>
    void Continue()
    {
        session.HideKeyboard();
        session.Tap("testid=continueBtn");
    }
}
