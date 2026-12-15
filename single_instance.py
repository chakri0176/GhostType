"""Prevent two copies of GhostType running at once (two mic streams + two hotkey
listeners would paste every transcript twice). Uses a local TCP port as a lock; the OS
releases it automatically if the process dies, so there is no stale lock file."""
import socket

_held = None  # keep a reference for the life of the process


def acquire(port: int = 47653):
    """Return True if we are the only instance, False if another is running."""
    global _held
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
    except OSError:
        s.close()
        return False
    _held = s
    return True


def release():
    global _held
    if _held is not None:
        _held.close()
        _held = None
