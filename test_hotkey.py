"""Diagnostic: press any keys and see what pynput reports.
Run this, then try a normal letter key, then F9 (try with and without
holding Fn if you're on a laptop). Ctrl+C to quit.
"""
from pynput import keyboard


def on_press(key):
    print(f"PRESS:   {key!r}")


def on_release(key):
    print(f"RELEASE: {key!r}")
    if key == keyboard.Key.esc:
        return False  # stop listener on Esc


print("Listening for ANY key... press some letters, then try F9, then Esc to quit.")
with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
    listener.join()
