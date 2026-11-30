from pathlib import Path
from typing import List


class ToolPermissionError(PermissionError):
    """Raised when the agent tries to access or modify a restricted path."""


class ConstrainedWorkspaceTools:
    def __init__(
        self,
        workspace_path: str | Path,
        allowed_read_dirs: List[str] | None = None,
        allowed_write_dirs: List[str] | None = None,
    ):
        self.workspace_path = Path(workspace_path).resolve()
        self.allowed_read_dirs = allowed_read_dirs or ["src", "docs"]
        self.allowed_write_dirs = allowed_write_dirs or ["src"]

    def _resolve_safe_path(self, rel_path: str, allowed_roots: List[str]) -> Path:
        target = (self.workspace_path / rel_path).resolve()
        if not target.is_relative_to(self.workspace_path):
            raise ToolPermissionError(f"Path traversal blocked: {rel_path}")

        relative = target.relative_to(self.workspace_path)
        top_level = relative.parts[0] if relative.parts else ""

        if top_level == "tests" or top_level not in allowed_roots:
            raise ToolPermissionError(
                f"Access denied for '{rel_path}'. Permitted roots: {allowed_roots}"
            )
        return target

    def list_permitted_files(self) -> List[str]:
        files: List[str] = []
        for folder in self.allowed_read_dirs:
            root = self.workspace_path / folder
            if root.exists():
                for path in sorted(root.rglob("*")):
                    if path.is_file() and "__pycache__" not in path.parts:
                        files.append(str(path.relative_to(self.workspace_path)).replace("\\", "/"))
        return files

    def read_file(self, rel_path: str) -> str:
        target = self._resolve_safe_path(rel_path, self.allowed_read_dirs)
        if not target.exists():
            raise FileNotFoundError(f"File not found in workspace: {rel_path}")
        return target.read_text(encoding="utf-8")

    def write_copy(self, rel_path: str, content: str) -> str:
        target = self._resolve_safe_path(rel_path, self.allowed_write_dirs)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"Updated {rel_path} ({len(content.splitlines())} lines)"