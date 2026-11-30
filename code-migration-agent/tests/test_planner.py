
from agent.planner import MigrationPlanner
from engine.repository_reader import RepositoryFile


def test_migration_planner():

    planner = MigrationPlanner(
        source_version="1",
        target_version="2"
    )

    files = [

        RepositoryFile(
            path="app.py",
            content="""
class User:
    def get_data(self):
        return self.model.dict()
""",
            protected=False
        ),

        RepositoryFile(
            path="tests/test_app.py",
            content="def test_app(): pass",
            protected=True
        )

    ]

    plan = planner.create_plan(files)

    # Check versions
    assert plan.source_version == "1"
    assert plan.target_version == "2"

    # Check editable files
    assert "app.py" in plan.files_to_migrate

    # Check protected files
    assert "tests/test_app.py" in plan.protected_files

    # Check detected migration patterns
    assert any(
        "model_dump" in change
        for change in plan.detected_changes
    )

    print("Migration Planner Test Passed!")


if __name__ == "__main__":
    test_migration_planner()
