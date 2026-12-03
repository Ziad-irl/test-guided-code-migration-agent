
from dataclasses import dataclass, field
from typing import List


@dataclass
class MigrationPlan:

    source_version: str
    target_version: str

    files_to_migrate: List[str] = field(
        default_factory=list
    )

    protected_files: List[str] = field(
        default_factory=list
    )

    detected_changes: List[str] = field(
        default_factory=list
    )

    warnings: List[str] = field(
        default_factory=list
    )

    def display(self):

        print("\n========== MIGRATION PLAN ==========")

        print(
            f"Source Version: {self.source_version}"
        )

        print(
            f"Target Version: {self.target_version}"
        )

        print("\nFiles to migrate:")

        for file in self.files_to_migrate:
            print(f"  - {file}")

        print("\nProtected files:")

        for file in self.protected_files:
            print(f"  - {file}")

        print("\nDetected changes:")

        for change in self.detected_changes:
            print(f"  - {change}")

        print("\nWarnings:")

        for warning in self.warnings:
            print(f"  - {warning}")

        print("====================================\n")


class MigrationPlanner:

    def __init__(
        self,
        source_version="1",
        target_version="2"
    ):

        self.source_version = source_version
        self.target_version = target_version

    # Analyze Python code for migration patterns
    def analyze_code(self, content):

        changes = []

        migration_patterns = {
            "class Config:": (
                "Review class Config and migrate "
                "settings to model_config."
            ),

            ".dict(": (
                "Replace dict() with model_dump()."
            ),

            ".json(": (
                "Review json() and use model_dump_json() "
                "where appropriate."
            ),

            ".parse_obj(": (
                "Replace parse_obj() with model_validate()."
            ),

            ".parse_raw(": (
                "Review parse_raw() and use "
                "model_validate_json() where appropriate."
            ),

            "__fields__": (
                "Replace __fields__ with model_fields."
            ),

            "@validator(": (
                "Replace @validator with @field_validator and @classmethod."
            ),

            "@root_validator": (
                "Replace @root_validator with @model_validator(mode='after')."
            ),

            "orm_mode": (
                "Replace orm_mode in Config with model_config = ConfigDict(from_attributes=True)."
            ),
        }

        for pattern, description in migration_patterns.items():

            if pattern in content:
                changes.append(description)

        return changes

    # Create a migration plan
    def create_plan(self, repository_files):

        plan = MigrationPlan(
            source_version=self.source_version,
            target_version=self.target_version
        )

        for file in repository_files:

            if file.protected:

                plan.protected_files.append(file.path)
                continue

            plan.files_to_migrate.append(file.path)

            changes = self.analyze_code(file.content)

            for change in changes:

                if change not in plan.detected_changes:
                    plan.detected_changes.append(change)

        if not plan.detected_changes:

            plan.warnings.append(
                "No known Pydantic V1 migration patterns detected."
            )

        if not plan.files_to_migrate:

            plan.warnings.append(
                "No editable Python files were found."
            )

        return plan
