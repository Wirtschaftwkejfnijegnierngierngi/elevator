"""docs/ is a built copy of the page and the Python files. This checks that it is up to date."""
from build_demo import PAGE_FILES, PYTHON_FILES, ROOT


def test_demo_is_up_to_date():
    """If this fails, run: python build_demo.py"""
    for name in PYTHON_FILES:
        assert (ROOT / "docs" / "python" / name).read_bytes() == (ROOT / name).read_bytes()
    for name in PAGE_FILES:
        assert (ROOT / "docs" / name).read_bytes() == (ROOT / "static" / name).read_bytes()
