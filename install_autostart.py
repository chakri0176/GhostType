"""Windows: make GhostType start automatically when you log in.

    python install_autostart.py          # install
    python install_autostart.py --remove # uninstall

Drops a small .bat in your Startup folder that launches main.py with
pythonw.exe (no console window) using the Python that ran this script.
Run it from the same environment you installed requirements into.
"""
import os
import sys
from pathlib import Path

NAME = "GhostType.bat"


def startup_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        sys.exit("APPDATA not set - this installer is for Windows only.")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def main():
    target = startup_dir() / NAME
    if "--remove" in sys.argv:
        if target.exists():
            target.unlink()
            print(f"Removed {target}")
        else:
            print("Nothing to remove.")
        return

    here = Path(__file__).resolve().parent
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    if not pythonw.exists():
        pythonw = exe
    target.write_text(
        f'@echo off\r\ncd /d "{here}"\r\nstart "" "{pythonw}" "{here / "main.py"}"\r\n',
        encoding="utf-8",
    )
    print(f"Installed {target}\nGhostType will start on next login.")


if __name__ == "__main__":
    main()
