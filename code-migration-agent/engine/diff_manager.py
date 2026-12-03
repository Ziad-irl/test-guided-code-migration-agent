import difflib
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


@dataclass
class DiffSummary:
    unified_diff: str
    files_changed: int
    changed_files: List[str] = field(default_factory=list)
    unauthorized_files: List[str] = field(default_factory=list)
    lines_added: int = 0
    lines_removed: int = 0

    @property
    def total_change_size(self) -> int:
        return self.lines_added + self.lines_removed


class DiffManager:
    """Computes unified diffs and verifies allowlisted file changes between repo and workspace."""

    IGNORED_PARTS = {
        ".git",
        "__pycache__",
        ".pytest_cache",
        "venv",
        ".venv",
        ".migration_backup",
    }

    def __init__(
        self,
        repository_path: str | Path,
        workspace_path: str | Path,
        allowed_write_dirs: List[str] | None = None,
    ):
        self.repository_path = Path(repository_path).resolve()
        self.workspace_path = Path(workspace_path).resolve()
        self.allowed_write_dirs = allowed_write_dirs or ["src"]

    def _collect_python_files(self, root: Path) -> Dict[str, Path]:
        files: Dict[str, Path] = {}
        if not root.exists():
            return files
        for path in sorted(root.rglob("*.py")):
            rel = path.relative_to(root)
            if any(part in self.IGNORED_PARTS for part in rel.parts):
                continue
            files[rel.as_posix()] = path
        return files

    def _is_allowed_path(self, rel_posix: str) -> bool:
        top = Path(rel_posix).parts[0] if Path(rel_posix).parts else ""
        return top in self.allowed_write_dirs

    def compute_diff(self) -> DiffSummary:
        orig_files = self._collect_python_files(self.repository_path)
        work_files = self._collect_python_files(self.workspace_path)

        all_rel_paths = sorted(set(orig_files.keys()) | set(work_files.keys()))

        diff_chunks: List[str] = []
        changed_files: List[str] = []
        unauthorized_files: List[str] = []
        lines_added = 0
        lines_removed = 0

        for rel in all_rel_paths:
            orig_path = orig_files.get(rel)
            work_path = work_files.get(rel)

            orig_lines = (
                orig_path.read_text(encoding="utf-8").splitlines(keepends=True)
                if orig_path is not None
                else []
            )
            work_lines = (
                work_path.read_text(encoding="utf-8").splitlines(keepends=True)
                if work_path is not None
                else []
            )

            if orig_lines == work_lines:
                continue

            if not self._is_allowed_path(rel):
                # Flag any existing repo file outside allowed_write_dirs that was modified or deleted
                if orig_path is not None:
                    unauthorized_files.append(rel)
                continue

            changed_files.append(rel)
            from_name = f"a/{rel}" if orig_path is not None else "/dev/null"
            to_name = f"b/{rel}" if work_path is not None else "/dev/null"

            diff = list(
                difflib.unified_diff(
                    orig_lines,
                    work_lines,
                    fromfile=from_name,
                    tofile=to_name,
                )
            )
            if diff and not diff[-1].endswith("\n"):
                diff[-1] += "\n"
            diff_chunks.extend(diff)
            for line in diff:
                if line.startswith("+") and not line.startswith("+++"):
                    lines_added += 1
                elif line.startswith("-") and not line.startswith("---"):
                    lines_removed += 1

        return DiffSummary(
            unified_diff="".join(diff_chunks),
            files_changed=len(changed_files),
            changed_files=changed_files,
            unauthorized_files=unauthorized_files,
            lines_added=lines_added,
            lines_removed=lines_removed,
        )

    @classmethod
    def snapshot_directory_hashes(cls, directory: str | Path) -> Dict[str, str]:
        """Return SHA-256 hashes of all tracked source/test files for source preservation checks."""
        root = Path(directory).resolve()
        hashes: Dict[str, str] = {}
        if not root.exists():
            return hashes
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part in cls.IGNORED_PARTS for part in rel.parts):
                continue
            hashes[rel.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        return hashes
