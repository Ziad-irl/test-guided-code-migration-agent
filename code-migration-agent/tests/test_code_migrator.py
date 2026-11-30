
import tempfile

from pathlib import Path

from engine.code_migrator import CodeMigrator


def test_code_migrator():

    with tempfile.TemporaryDirectory() as temp:

        root = Path(temp)

        repository = root / "repository"
        workspace = root / "workspace"

        repository.mkdir()

        # Create original Python file
        original_code = """
from pydantic import BaseModel

class User(BaseModel):

    def get_data(self):
        return self.dict()

    def get_fields(self):
        return self.__fields__
"""

        source_file = repository / "app.py"

        source_file.write_text(
            original_code,
            encoding="utf-8"
        )

        # Create protected test file
        tests_folder = repository / "tests"
        tests_folder.mkdir()

        protected_file = tests_folder / "test_app.py"

        protected_file.write_text(
            "def test_app(): pass",
            encoding="utf-8"
        )

        # Initialize migrator
        migrator = CodeMigrator(
            repository,
            workspace
        )

        # Migrate application file
        result = migrator.migrate_file(
            "app.py"
        )

        assert result.success is True

        assert result.changes_count == 2

        # Check migrated output
        output_file = workspace / "app.py"

        migrated_code = output_file.read_text(
            encoding="utf-8"
        )

        assert ".model_dump()" in migrated_code

        assert "model_fields" in migrated_code

        # Check original file remains unchanged
        assert source_file.read_text(
            encoding="utf-8"
        ) == original_code

        # Check protected file cannot be migrated
        try:

            migrator.migrate_file(
                "tests/test_app.py"
            )

            assert False, "Protected file was modified!"

        except PermissionError:
            pass

        print("Code Migrator Test Passed!")


def test_migration_rules():

    migrator = CodeMigrator

    code = """
user.dict()
user.json()
User.parse_obj(data)
User.parse_raw(data)
User.__fields__

# user.dict() should remain in comments
"""

    # Create temporary instance
    with tempfile.TemporaryDirectory() as temp:

        root = Path(temp)

        instance = migrator(
            root,
            root / "workspace"
        )

        migrated, changes = instance.migrate_code(
            code
        )

        assert "model_dump()" in migrated

        assert "model_dump_json()" in migrated

        assert "model_validate(" in migrated

        assert "model_validate_json(" in migrated

        assert "model_fields" in migrated

        assert "user.dict()" in migrated

        assert changes == 5


if __name__ == "__main__":
    test_code_migrator()
    test_migration_rules()
