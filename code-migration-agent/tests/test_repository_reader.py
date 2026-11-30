
import tempfile
from pathlib import Path

from engine.repository_reader import RepositoryReader


def test_repository_reader():

    with tempfile.TemporaryDirectory() as temp:

        root = Path(temp)

        # Create sample Python files
        (root / "app.py").write_text(
            "print('Hello')",
            encoding="utf-8"
        )

        tests_folder = root / "tests"
        tests_folder.mkdir()

        (tests_folder / "test_app.py").write_text(
            "def test_app(): pass",
            encoding="utf-8"
        )

        # Create ignored virtual environment
        venv_folder = root / "venv"
        venv_folder.mkdir()

        (venv_folder / "ignored.py").write_text(
            "print('Ignored')",
            encoding="utf-8"
        )

        reader = RepositoryReader(root)

        files = reader.load_repository()

        # Check number of discovered files
        assert len(files) == 2

        # Find application file
        app_file = next(
            file for file in files
            if file.path == "app.py"
        )

        assert app_file.protected is False
        assert "Hello" in app_file.content

        # Find protected test file
        test_file = next(
            file for file in files
            if file.path == "tests/test_app.py"
        )

        assert test_file.protected is True

        print("Repository Reader Test Passed!")


if __name__ == "__main__":
    test_repository_reader()
