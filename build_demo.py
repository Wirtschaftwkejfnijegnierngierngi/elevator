"""Build docs/, the demo that GitHub Pages serves. Run this after changing static/ or the Python files."""
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
PAGE_FILES = ["style.css", "scene.js", "sounds.js", "api_browser.js", "worker.js", "app.js", "tradeoff.json", "jersey10.woff2"]
PYTHON_FILES = ["elevator.py", "scheduler.py", "building.py", "traffic.py", "main.py"]


def build(target):
    shutil.rmtree(target, ignore_errors=True)
    (target / "python").mkdir(parents=True)
    for name in PAGE_FILES:
        shutil.copy(ROOT / "static" / name, target / name)
    for name in PYTHON_FILES:
        shutil.copy(ROOT / name, target / "python" / name)
    page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    page = page.replace(
        '<script src="static/api_server.js"></script>',
        '<script src="api_browser.js"></script>',
    )
    (target / ".nojekyll").touch()  # tells GitHub Pages to serve the files as they are
    (target / "index.html").write_text(page.replace('"static/', '"'), encoding="utf-8")


if __name__ == "__main__":
    build(ROOT / "docs")
    print("Built docs/")
