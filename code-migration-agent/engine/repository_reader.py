
from pathlib import Path
from dataclasses import dataclass


# Information about each Python file
@dataclass
class RepositoryFile:
    path: str
    content: str
    protected: bool


class RepositoryReader:

    # Directories that should not be scanned
    IGNORED_DIRS = {
        ".git",
        "venv",
        ".venv",
        "__pycache__",
        "node_modules",
        ".idea",
        ".vscode",
        "workspace",
        "reports"
    }

    MAX_FILE_SIZE = 1024 * 1024  # 1 MB

    def __init__(self, repository_path):

        self.repository_path = Path(repository_path).resolve()

        if not self.repository_path.exists():
            raise FileNotFoundError(
                f"Repository not found: {repository_path}"
            )

        if not self.repository_path.is_dir():
            raise NotADirectoryError(
                "The provided path must be a directory."
            )

    # Check whether a directory should be ignored
    def _is_ignored(self, file_path):

        relative_path = file_path.relative_to(
            self.repository_path
        )

        return any(
            part in self.IGNORED_DIRS
            for part in relative_path.parts
        )

    # Identify protected test files
    def _is_protected(self, file_path):

        relative_path = file_path.relative_to(
            self.repository_path
        )

        parts = [part.lower() for part in relative_path.parts]
        filename = file_path.name.lower()

        if any(part in {"test", "tests", "protected"}
               for part in parts[:-1]):
            return True

        if filename.startswith("test_"):
            return True

        if filename.endswith("_test.py"):
            return True

        return False

    # Find all Python files
    def list_python_files(self):

        python_files = []

        for file_path in self.repository_path.rglob("*.py"):

            if file_path.is_symlink():
                continue

            if self._is_ignored(file_path):
                continue

            python_files.append(file_path)

        return sorted(python_files)

    # Read one Python file safely
    def read_file(self, relative_path):

        file_path = (
            self.repository_path / relative_path
        ).resolve()

        # Prevent reading files outside the repository
        try:
            file_path.relative_to(self.repository_path)
        except ValueError:
            raise PermissionError(
                "Access outside repository is not allowed."
            )

        if not file_path.is_file():
            raise FileNotFoundError(
                f"File not found: {relative_path}"
            )

        if file_path.suffix != ".py":
            raise ValueError(
                "Only Python files can be read."
            )

        if self._is_ignored(file_path):
            raise PermissionError(
                "This directory is excluded from scanning."
            )

        if file_path.stat().st_size > self.MAX_FILE_SIZE:
            raise ValueError(
                "File exceeds the maximum allowed size."
            )

        content = file_path.read_text(
            encoding="utf-8"
        )

        return RepositoryFile(
            path=file_path.relative_to(
               self.repository_path
            ).as_posix(),
            content=content,
            protected=self._is_protected(file_path)
        )

    # Read the entire repository
    def load_repository(self):

        repository_files = []

        for file_path in self.list_python_files():

            relative_path = file_path.relative_to(
                self.repository_path
            )

            try:
                file_data = self.read_file(relative_path)
                repository_files.append(file_data)

            except (OSError, ValueError, PermissionError) as error:
                print(f"Skipped {relative_path}: {error}")

        return repository_files
 