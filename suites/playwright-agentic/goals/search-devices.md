---
feature: Catalog
bug: search-case
---
# Searching the catalog ignores case

1. Sign in as demo / tide-pass.
2. Open the device catalog and wait for the devices to load.
3. Search for `pixel`, typed in lowercase.

Expected:
- Exactly two devices are listed, the Pixel 8 and the Pixel 7 emulator.
- The status line says "2 devices".
