"""Cross-platform 'paste text into whatever app is focused'."""
import os
import platform
import subprocess
import time

import pyperclip


def _is_wayland() -> bool:
    return os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


def paste_text(text: str, restore_clipboard: bool = True):
    """Copy text to clipboard and simulate a paste keystroke in the focused app."""
    if not text:
        return

    previous = None
    if restore_clipboard:
        try:
            previous = pyperclip.paste()
        except Exception:
            previous = None

    pyperclip.copy(text)
    time.sleep(0.05)  # small delay so the OS clipboard registers the change

    system = platform.system()

    if system == "Linux" and _is_wayland():
        # pyautogui needs X11; under Wayland use ydotool instead.
        # Requires: `ydotool` installed and the `ydotoold` daemon running.
        try:
            subprocess.run(["ydotool", "key", "ctrl+v"], check=True)
        except FileNotFoundError:
            print(
                "[paste] ydotool not found. On Wayland, install ydotool and run "
                "the ydotoold daemon (or switch to an X11 session) for paste to work."
            )
        except Exception as e:
            print(f"[paste] ydotool failed: {e}")
    else:
        import pyautogui
        combo = "command" if system == "Darwin" else "ctrl"
        pyautogui.hotkey(combo, "v")

    if restore_clipboard and previous is not None:
        time.sleep(0.3)
        try:
            pyperclip.copy(previous)
        except Exception:
            pass
