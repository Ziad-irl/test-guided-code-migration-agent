
import io
import re
import tokenize

from pathlib import Path
from dataclasses import dataclass


@dataclass
class MigrationResult:
    file_path: str
    output_path: str
    changes_count: int
    success: bool
    message: str


class CodeMigrator:

    # Pydantic V1 to V2 replacements
    MIGRATION_RULES = {
        "dict": "model_dump",
        "json": "model_dump_json",
        "parse_obj": "model_validate",
        "parse_raw": "model_validate_json",
        "__fields__": "model_fields"
    }

    def __init__(self, repository_path, workspace_path):

        self.repository_path = Path(
            repository_path
        ).resolve()

        self.workspace_path = Path(
            workspace_path
        ).resolve()

        if not self.repository_path.is_dir():
            raise NotADirectoryError(
                "Repository directory does not exist."
            )

        if self.workspace_path == self.repository_path:
            raise ValueError(
                "Workspace must be separate from repository."
            )

        self.workspace_path.mkdir(
            parents=True,
            exist_ok=True
        )

    # Check protected files
    def _is_protected(self, relative_path):

        parts = [
            part.lower()
            for part in relative_path.parts
        ]

        filename = relative_path.name.lower()

        if any(
            part in {"test", "tests", "protected"}
            for part in parts[:-1]
        ):
            return True

        if filename.startswith("test_"):
            return True

        if filename.endswith("_test.py"):
            return True

        return False

    # Convert line and column positions to string offsets
    def _get_offset(self, source, position):

        lines = source.splitlines(keepends=True)

        row, column = position

        return (
            sum(len(line) for line in lines[:row - 1])
            + column
        )

    # Apply migration rules to Python code
    def migrate_code(self, source_code):

        tokens = list(
            tokenize.generate_tokens(
                io.StringIO(source_code).readline
            )
        )

        edits = []

        changes = 0

        for index, token in enumerate(tokens):

            if token.type != tokenize.NAME:
                continue

            replacement = None

            # Replace __fields__ with model_fields
            if token.string == "__fields__":

                replacement = "model_fields"

            # Replace method calls only
            elif token.string in self.MIGRATION_RULES:

                previous_token = (
                    tokens[index - 1]
                    if index > 0
                    else None
                )

                next_token = (
                    tokens[index + 1]
                    if index + 1 < len(tokens)
                    else None
                )

                if (
                    previous_token
                    and previous_token.type == tokenize.OP
                    and previous_token.string == "."
                    and next_token
                    and next_token.type == tokenize.OP
                    and next_token.string == "("
                ):

                    replacement = self.MIGRATION_RULES[
                        token.string
                    ]

            if replacement:

                start = self._get_offset(
                    source_code,
                    token.start
                )

                end = self._get_offset(
                    source_code,
                    token.end
                )

                edits.append(
                    (start, end, replacement)
                )

                changes += 1

        # Apply edits from end to beginning
        migrated_code = source_code

        for start, end, replacement in reversed(edits):

            migrated_code = (
                migrated_code[:start]
                + replacement
                + migrated_code[end:]
            )

        # Apply Pydantic v1 -> v2 structural rules (decorators & Config)
        migrated_code, structural_changes = self._apply_structural_rules(
            migrated_code
        )
        changes += structural_changes

        return migrated_code, changes

    def _apply_structural_rules(self, code: str) -> tuple[str, int]:
        """Upgrade Pydantic v1 decorators and Config class to v2 syntax."""
        changes = 0

        # 1. Update pydantic imports for validator / root_validator / ConfigDict
        import_pattern = re.compile(r"^(from pydantic import )([^\n]+)$", re.MULTILINE)
        if import_pattern.search(code):
            def _rewrite_import(match: re.Match) -> str:
                nonlocal changes
                prefix, names_str = match.group(1), match.group(2)
                names = [n.strip() for n in names_str.split(",") if n.strip()]
                updated = []
                modified = False
                for name in names:
                    if name == "validator":
                        updated.append("field_validator")
                        modified = True
                    elif name == "root_validator":
                        updated.append("model_validator")
                        modified = True
                    else:
                        updated.append(name)
                if "orm_mode" in code and "ConfigDict" not in updated:
                    updated.append("ConfigDict")
                    modified = True
                if modified:
                    changes += 1
                    deduped = list(dict.fromkeys(updated))
                    return f"{prefix}{', '.join(deduped)}"
                return match.group(0)

            code = import_pattern.sub(_rewrite_import, code, count=1)

        # 2. class Config: orm_mode = True -> model_config = ConfigDict(from_attributes=True)
        code, count = re.subn(
            r"class Config:\s*\n\s*orm_mode\s*=\s*True",
            "model_config = ConfigDict(from_attributes=True)",
            code,
        )
        changes += count

        # 3. @validator(...) -> @field_validator(...) + @classmethod
        code, count = re.subn(
            r"(@)validator(\([^\)]+\))\s*\n(\s*)def ",
            r"\1field_validator\2\n\3@classmethod\n\3def ",
            code,
        )
        changes += count

        # 4. @root_validator -> @model_validator(mode="after") with self attribute access
        def _rewrite_root_validator(match: re.Match) -> str:
            nonlocal changes
            indent = match.group(1)
            fn_name = match.group(2)
            body = match.group(3)
            # Rewrite values.get("field", default) or values.get("field") -> self.field
            body = re.sub(
                r'\bvalues\.get\(\s*["\'](\w+)["\'](?:\s*,\s*[^)]+)?\s*\)',
                r"self.\1",
                body,
            )
            body = re.sub(r"\breturn values\b", "return self", body)
            changes += 1
            return f'{indent}@model_validator(mode="after")\n{indent}def {fn_name}(self):\n{body}'

        root_val_pattern = re.compile(
            r'([ \t]*)@root_validator(?:\([^\)]*\))?\s*\n'
            r'\1def (\w+)\(cls,\s*values(?:\s*:\s*dict)?\)(?:\s*->\s*dict)?:\s*\n'
            r'((?:\1[ \t]+[^\n]*\n?)+)'
        )
        code = root_val_pattern.sub(_rewrite_root_validator, code)

        return code, changes

    # Migrate one Python file
    def migrate_file(self, relative_path):

        relative_path = Path(relative_path)

        source_file = (
            self.repository_path / relative_path
        ).resolve()

        # Prevent accessing files outside repository
        try:
            source_file.relative_to(
                self.repository_path
            )
        except ValueError:
            raise PermissionError(
                "File is outside the repository."
            )

        if source_file.is_symlink():
            raise PermissionError(
                "Symbolic links are not allowed."
            )

        if not source_file.is_file():
            raise FileNotFoundError(
                f"File not found: {relative_path}"
            )

        if source_file.suffix != ".py":
            raise ValueError(
                "Only Python files can be migrated."
            )

        if self._is_protected(relative_path):
            raise PermissionError(
                "Protected test files cannot be modified."
            )

        if source_file.stat().st_size > 1024 * 1024:
            raise ValueError(
                "File exceeds the maximum allowed size."
            )

        original_code = source_file.read_text(
            encoding="utf-8"
        )

        migrated_code, changes = self.migrate_code(
            original_code
        )

        output_file = (
            self.workspace_path / relative_path
        ).resolve()

        # Prevent writing outside workspace
        try:
            output_file.relative_to(
                self.workspace_path
            )
        except ValueError:
            raise PermissionError(
                "Output path is outside workspace."
            )

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        output_file.write_text(
            migrated_code,
            encoding="utf-8"
        )

        return MigrationResult(
            file_path=relative_path.as_posix(),
            output_path=str(output_file),
            changes_count=changes,
            success=True,
            message="Migration completed successfully."
        )

    # Migrate all editable files in a plan
    def migrate_plan(self, migration_plan):

        results = []

        for file_path in migration_plan.files_to_migrate:

            try:

                result = self.migrate_file(
                    file_path
                )

                results.append(result)

            except (OSError, ValueError, PermissionError) as error:

                results.append(
                    MigrationResult(
                        file_path=str(file_path),
                        output_path="",
                        changes_count=0,
                        success=False,
                        message=str(error)
                    )
                )

        return results
