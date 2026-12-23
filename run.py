"""Start everything: installs what is missing, runs the server, opens the browser."""
import importlib.util
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
VENV = FOLDER / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def is_installed():
    return all(importlib.util.find_spec(name) for name in ["fastapi", "uvicorn"])


def install_and_restart():
    """Put the packages in a private .venv folder, then run again from there."""
    print("First run: installing FastAPI and Uvicorn. This needs internet.")
    try:
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        subprocess.check_call([str(VENV_PYTHON), "-m", "pip", "install", "-q", "fastapi", "uvicorn"])
    except subprocess.CalledProcessError:
        print("\nInstall failed. Check your internet connection and try again.")
        print("On Ubuntu, first run: sudo apt install python3-venv")
        sys.exit(1)
    sys.exit(subprocess.call([str(VENV_PYTHON), str(FOLDER / "run.py")]))


def find_free_port():
    for port in range(8000, 8020):
        with socket.socket() as test:
            if test.connect_ex(("127.0.0.1", port)) != 0:
                return port
    sys.exit("Ports 8000 to 8019 are all busy.")


def open_when_ready(port):
    """Wait until the server answers before opening the page."""
    for _ in range(100):
        with socket.socket() as test:
            if test.connect_ex(("127.0.0.1", port)) == 0:
                webbrowser.open(f"http://127.0.0.1:{port}")
                return
        time.sleep(0.2)


def main():
    if sys.version_info < (3, 9):
        sys.exit("This needs Python 3.9 or newer. You have " + sys.version.split()[0])
    os.chdir(FOLDER)
    if not is_installed():
        if Path(sys.prefix).resolve() == VENV.resolve():
            sys.exit("Packages are still missing. Delete the .venv folder and run this again.")
        install_and_restart()

    import uvicorn
    port = find_free_port()
    print(f"\nPage:          http://127.0.0.1:{port}")
    print(f"API docs:      http://127.0.0.1:{port}/docs")
    print("Keep this window open. Press Ctrl+C to stop.\n")
    threading.Thread(target=open_when_ready, args=(port,), daemon=True).start()
    uvicorn.run("main:app", host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
