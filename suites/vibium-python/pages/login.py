from __future__ import annotations

import allure

from .base import BasePage

DEMO_USER = ("demo", "tide-pass")


class LoginPage(BasePage):
    def open(self, path: str = "index.html") -> "LoginPage":
        with allure.step(f"Open {path}"):
            self.go(path)
        return self

    def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            self.page.find(label="Username").fill(username)
            self.page.find(label="Password").fill(password)
            self.page.find(role="button", text="Sign in").click()

    def follow_link_to(self, path: str) -> None:
        """Leave the page the way a link does. Not page.go(): a protected page
        redirects with location.replace() while it loads, and Vibium 26.11.16
        reports that as "navigation canceled by concurrent navigation" on go()."""
        with allure.step(f"Follow a link to {path}"):
            self.page.evaluate(f"location.assign({path!r})")

    def wait_redirected(self, next_path: str) -> "LoginPage":
        with allure.step(f"Wait for the sign-in page to ask for {next_path}"):
            self.page.wait_for_url(f"index.html?next={next_path}")
        return self

    def is_shown(self) -> bool:
        return self.page.url().endswith("index.html")

    def error_text(self) -> str:
        err = self.page.find(testid="login-error")
        err.wait_until("visible")
        return err.text().strip()
