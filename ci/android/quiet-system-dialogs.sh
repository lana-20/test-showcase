#!/usr/bin/env bash
# A cold-booted CI emulator often raises "Pixel Launcher isn't responding", and
# the dialog covers the app under test. Ask Android to hide error and ANR dialogs (the
# system then closes a stalled app instead of asking), and dismiss any already up.
# Best effort: never fails the run, and the dialog has still appeared with it set,
# so the screen objects answer it too.
adb shell settings put global hide_error_dialogs 1 || true
# Say what the device holds, so a run log shows whether the setting took.
echo "hide_error_dialogs=$(adb shell settings get global hide_error_dialogs 2>&1 | tr -d '\r')"
adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS >/dev/null 2>&1 || true
