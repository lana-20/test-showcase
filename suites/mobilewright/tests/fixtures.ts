// Every test is atomic: Mobilewright's device fixture connects to the emulator
// before the test and disconnects after it, and each test finds Morpho Market
// launched with its data cleared.
import { test as base } from "@mobilewright/test";
import { CatalogScreen } from "../screens/morphomarket";

export const test = base.extend<{ store: CatalogScreen; catalog: CatalogScreen }>({
  /** The store's screen objects, before the store is launched. */
  store: async ({ screen, device }, use) => {
    // A CI emulator sometimes raises "<app> isn't responding" (Close app / Wait)
    // over the app. Actions and expects that meet the dialog press Wait and
    // carry on; any other dialog is left to the test. No test is retried.
    screen.on("dialog", async (dialog) => {
      if (/responding/.test(dialog.title() + dialog.message())) await dialog.tap("Wait");
    });
    await use(new CatalogScreen(screen, device));
  },
  /** Morpho Market's catalog, launched with its data cleared. */
  catalog: async ({ store }, use) => { await use(await store.launchFresh()); },
});

export { expect } from "@mobilewright/test";
