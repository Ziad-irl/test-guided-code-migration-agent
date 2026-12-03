"""Multi-difficulty Pydantic v1 -> v2 benchmark repository definitions.

Each BenchmarkCase materializes a standalone Python mini-repository with:
- src/          : legacy Pydantic v1 source code
- docs/         : migration rules guide
- tests/        : protected pytest verification suite (must pass on Pydantic v2)

Difficulty tiers:
- easy   (C01-C02): Method renames (.dict, .json, .parse_obj, .parse_raw, __fields__, orm_mode)
- medium (C03-C05): Field/root validators, multi-file models + processors
- hard   (C06-C08): Semantic v1->v2 breaking changes (pre=True root_validator, Field regex/conlist/copy,
                    Config allow_population_by_field_name / from_orm / schema / construct)
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


CONFTEST_PY = """import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
"""

MIGRATION_GUIDE_MD = """# Pydantic v1 to v2 Migration Rules
1. Replace `instance.dict(...)` with `instance.model_dump(...)`.
2. Replace `instance.json(...)` with `instance.model_dump_json(...)`.
3. Replace `Model.parse_obj(data)` with `Model.model_validate(data)`.
4. Replace `Model.parse_raw(data)` with `Model.model_validate_json(data)`.
5. Replace `Model.from_orm(obj)` with `Model.model_validate(obj)` (with `from_attributes=True`).
6. Replace `Model.__fields__` with `Model.model_fields`.
7. Replace `Model.schema()` with `Model.model_json_schema()`.
8. Replace `Model.construct(...)` with `Model.model_construct(...)`.
9. Replace `instance.copy(update=...)` with `instance.model_copy(update=...)`.
10. Replace `class Config: orm_mode = True` with `model_config = ConfigDict(from_attributes=True)`.
11. Replace `class Config: allow_population_by_field_name = True` with `model_config = ConfigDict(populate_by_name=True)`.
12. Replace `@validator("field")` with `@field_validator("field")` and `@classmethod`.
13. Replace `@root_validator` with `@model_validator(mode="after")` (using `self` and returning `self`),
    or `@root_validator(pre=True)` with `@model_validator(mode="before")` + `@classmethod`.
14. Replace `Field(..., regex=...)` with `Field(..., pattern=...)` and `min_items`/`max_items` with `min_length`/`max_length`.
"""


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    name: str
    difficulty: str  # "easy" | "medium" | "hard"
    category: str
    description: str
    files: Dict[str, str] = field(default_factory=dict)

    def materialize(self, target_dir: Path) -> Path:
        """Write this benchmark repository to target_dir."""
        repo_dir = target_dir / self.case_id
        repo_dir.mkdir(parents=True, exist_ok=True)
        for rel_path, content in self.files.items():
            full_path = repo_dir / rel_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding="utf-8")
        return repo_dir


def _build_files(src_files: Dict[str, str], test_code: str) -> Dict[str, str]:
    files: Dict[str, str] = {
        "src/__init__.py": "",
        "docs/pydantic_v2_guide.md": MIGRATION_GUIDE_MD,
        "tests/conftest.py": CONFTEST_PY,
        "tests/test_suite.py": test_code,
    }
    for name, content in src_files.items():
        files[f"src/{name}"] = content
    return files


BENCHMARK_CASES: List[BenchmarkCase] = [
    # ------------------------------------------------------------------
    # EASY 1: Core serialization & introspection methods
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C01_basic_serialization",
        name="Basic Serialization & Introspection",
        difficulty="easy",
        category="method_renames",
        description="Migrates parse_obj, parse_raw, dict, json, and __fields__.",
        files=_build_files(
            src_files={
                "models.py": """from pydantic import BaseModel


class Product(BaseModel):
    sku: str
    title: str
    price: float


def load_from_dict(payload: dict) -> dict:
    item = Product.parse_obj(payload)
    return item.dict()


def load_from_json(raw_json: str) -> str:
    item = Product.parse_raw(raw_json)
    return item.json()


def get_field_names() -> list[str]:
    return sorted(Product.__fields__.keys())
""",
            },
            test_code="""import json
import warnings
from src.models import get_field_names, load_from_dict, load_from_json


def test_serialization_without_v1_deprecation_warnings():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        data = load_from_dict({"sku": "A1", "title": "Widget", "price": 19.5})
        assert data == {"sku": "A1", "title": "Widget", "price": 19.5}

        raw = load_from_json('{"sku": "B2", "title": "Gadget", "price": 42.0}')
        assert json.loads(raw)["sku"] == "B2"

        assert get_field_names() == ["price", "sku", "title"]

    v1_warnings = [w for w in caught if "deprecated" in str(w.message).lower()]
    assert not v1_warnings, f"Deprecated Pydantic v1 APIs still used: {[str(w.message) for w in v1_warnings]}"
""",
        ),
    ),
    # ------------------------------------------------------------------
    # EASY 2: Config orm_mode + parse_obj + dict
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C02_config_orm_mode",
        name="ConfigDict & Attribute Loading",
        difficulty="easy",
        category="config_migration",
        description="Migrates class Config orm_mode=True to ConfigDict(from_attributes=True).",
        files=_build_files(
            src_files={
                "models.py": """from pydantic import BaseModel


class UserDTO(BaseModel):
    user_id: int
    username: str
    active: bool = True

    class Config:
        orm_mode = True


def serialize_user(raw: dict) -> dict:
    user = UserDTO.parse_obj(raw)
    return user.dict()
""",
            },
            test_code="""import warnings
from types import SimpleNamespace
from src.models import UserDTO, serialize_user


def test_orm_attributes_and_no_deprecations():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert UserDTO.model_config.get("from_attributes") is True
        orm_obj = SimpleNamespace(user_id=7, username="alice", active=True)
        dto = UserDTO.model_validate(orm_obj)
        assert dto.username == "alice"
        assert serialize_user({"user_id": 8, "username": "bob"})["active"] is True

    v1_warnings = [w for w in caught if "deprecated" in str(w.message).lower() or "orm_mode" in str(w.message).lower()]
    assert not v1_warnings, f"Deprecated config still present: {[str(w.message) for w in v1_warnings]}"
""",
        ),
    ),
    # ------------------------------------------------------------------
    # MEDIUM 1: Multiple @validator decorators
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C03_field_validators",
        name="Multi-Field Validators",
        difficulty="medium",
        category="validators",
        description="Migrates multiple @validator hooks to @field_validator + @classmethod.",
        files=_build_files(
            src_files={
                "models.py": """from pydantic import BaseModel, Field, validator


class CustomerProfile(BaseModel):
    email: str
    country_code: str = Field(..., min_length=2, max_length=2)
    age: int = Field(..., ge=18)

    @validator("email")
    def normalize_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("Invalid email")
        return v.strip().lower()

    @validator("country_code")
    def uppercase_country(cls, v: str) -> str:
        return v.upper()


def register_customer(data: dict) -> dict:
    profile = CustomerProfile.parse_obj(data)
    return profile.dict()
""",
            },
            test_code="""import warnings
import pytest
from pydantic import ValidationError
from src.models import register_customer


def test_valid_customer_normalization():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = register_customer({"email": "  Ziad@Example.COM ", "country_code": "eg", "age": 24})
        assert out == {"email": "ziad@example.com", "country_code": "EG", "age": 24}
    v1_warnings = [w for w in caught if "deprecated" in str(w.message).lower()]
    assert not v1_warnings


def test_invalid_email_rejected():
    with pytest.raises(ValidationError):
        register_customer({"email": "invalid-email", "country_code": "eg", "age": 24})
""",
        ),
    ),
    # ------------------------------------------------------------------
    # MEDIUM 2: Multi-file Order checkout (@validator + @root_validator + orm_mode)
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C04_order_checkout",
        name="Multi-File Order Checkout",
        difficulty="medium",
        category="multi_file_validators",
        description="Upgrades Order/OrderItem models + processor with @validator, @root_validator, and Config.",
        files=_build_files(
            src_files={
                "models.py": """from typing import List
from pydantic import BaseModel, Field, root_validator, validator


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)

    class Config:
        orm_mode = True


class Order(BaseModel):
    order_id: str
    customer_email: str
    items: List[OrderItem]
    discount_code: str | None = None

    @validator("customer_email")
    def validate_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("Invalid email address")
        return v.lower()

    @root_validator
    def check_discount_eligibility(cls, values: dict) -> dict:
        items = values.get("items", [])
        discount = values.get("discount_code")
        total = sum(item.quantity * item.unit_price for item in items)
        if discount == "VIP50" and total < 100:
            raise ValueError("VIP50 requires a minimum order total of 100")
        return values
""",
                "processor.py": """from src.models import Order


def process_order(raw_data: dict) -> dict:
    order = Order.parse_obj(raw_data)
    subtotal = sum(item.quantity * item.unit_price for item in order.items)
    discount = 50.0 if order.discount_code == "VIP50" else 0.0

    result = order.dict()
    result["subtotal"] = subtotal
    result["final_total"] = max(0.0, subtotal - discount)
    return result
""",
            },
            test_code="""import pytest
from pydantic import ValidationError
from src.processor import process_order


def test_valid_vip_order():
    out = process_order({
        "order_id": "ORD-1",
        "customer_email": "User@Test.com",
        "items": [{"name": "GPU", "quantity": 1, "unit_price": 250.0}],
        "discount_code": "VIP50",
    })
    assert out["customer_email"] == "user@test.com"
    assert out["final_total"] == 200.0


def test_vip_below_minimum_fails():
    with pytest.raises(ValidationError):
        process_order({
            "order_id": "ORD-2",
            "customer_email": "user@test.com",
            "items": [{"name": "Cable", "quantity": 1, "unit_price": 15.0}],
            "discount_code": "VIP50",
        })
""",
        ),
    ),
    # ------------------------------------------------------------------
    # MEDIUM 3: Nested models + root_validator cross-field date range
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C05_booking_date_range",
        name="Nested Booking & Cross-Field Validation",
        difficulty="medium",
        category="cross_field_validation",
        description="Upgrades nested models and a cross-field @root_validator checking start < end.",
        files=_build_files(
            src_files={
                "models.py": """from datetime import date
from pydantic import BaseModel, root_validator


class Guest(BaseModel):
    full_name: str


class Booking(BaseModel):
    guest: Guest
    check_in: date
    check_out: date

    @root_validator
    def validate_dates(cls, values: dict) -> dict:
        start = values.get("check_in")
        end = values.get("check_out")
        if start and end and end <= start:
            raise ValueError("check_out must be after check_in")
        return values


def create_booking(payload: dict) -> dict:
    booking = Booking.parse_obj(payload)
    return booking.dict()
""",
            },
            test_code="""import pytest
from pydantic import ValidationError
from src.models import create_booking


def test_valid_booking():
    out = create_booking({
        "guest": {"full_name": "Eman Ali"},
        "check_in": "2026-05-01",
        "check_out": "2026-05-04",
    })
    assert out["guest"]["full_name"] == "Eman Ali"


def test_invalid_date_order():
    with pytest.raises(ValidationError):
        create_booking({
            "guest": {"full_name": "Eman Ali"},
            "check_in": "2026-05-10",
            "check_out": "2026-05-05",
        })
""",
        ),
    ),
    # ------------------------------------------------------------------
    # HARD 1: @root_validator(pre=True) input dictionary normalization
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C06_root_validator_pre_mode",
        name="Pre-Mode Root Validator Normalization",
        difficulty="hard",
        category="semantic_pre_validator",
        description="Requires @model_validator(mode='before') + @classmethod to normalize raw dict inputs before type parsing.",
        files=_build_files(
            src_files={
                "models.py": """from pydantic import BaseModel, root_validator


class TelemetryEvent(BaseModel):
    device_id: str
    temperature_c: float

    @root_validator(pre=True)
    def normalize_legacy_keys(cls, values: dict) -> dict:
        if isinstance(values, dict) and "temp_f" in values and "temperature_c" not in values:
            values = dict(values)
            values["temperature_c"] = round((float(values.pop("temp_f")) - 32.0) * 5.0 / 9.0, 2)
        return values


def ingest_event(payload: dict) -> dict:
    ev = TelemetryEvent.parse_obj(payload)
    return ev.dict()
""",
            },
            test_code="""import warnings
from src.models import ingest_event


def test_legacy_fahrenheit_key_converted_before_validation():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = ingest_event({"device_id": "sensor-9", "temp_f": 212})
        assert out == {"device_id": "sensor-9", "temperature_c": 100.0}

    v1_warnings = [w for w in caught if "deprecated" in str(w.message).lower()]
    assert not v1_warnings, f"Deprecated APIs remain: {[str(w.message) for w in v1_warnings]}"
""",
        ),
    ),
    # ------------------------------------------------------------------
    # HARD 2: Field(regex=...), min_items, and .copy(update=...)
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C07_field_regex_and_copy",
        name="Field Pattern, Length Constraints & Model Copy",
        difficulty="hard",
        category="removed_field_kwargs",
        description="Migrates removed Field(regex=...) -> pattern=..., min_items -> min_length, and .copy(update=...) -> .model_copy(update=...).",
        files=_build_files(
            src_files={
                "models.py": """from typing import List
from pydantic import BaseModel, Field


class DeploymentJob(BaseModel):
    job_id: str = Field(..., regex=r"^job-[0-9]{4}$")
    tags: List[str] = Field(..., min_items=1, max_items=5)
    retries: int = 1


def create_and_bump_retries(payload: dict) -> dict:
    job = DeploymentJob.parse_obj(payload)
    bumped = job.copy(update={"retries": job.retries + 1})
    return bumped.dict()
""",
            },
            test_code="""import warnings
import pytest
from pydantic import ValidationError
from src.models import create_and_bump_retries


def test_job_creation_and_model_copy():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = create_and_bump_retries({"job_id": "job-1024", "tags": ["prod"]})
        assert out == {"job_id": "job-1024", "tags": ["prod"], "retries": 2}

    v1_warnings = [w for w in caught if "deprecated" in str(w.message).lower()]
    assert not v1_warnings


def test_invalid_job_id_pattern_rejected():
    with pytest.raises(ValidationError):
        create_and_bump_retries({"job_id": "bad-id", "tags": ["prod"]})
""",
        ),
    ),
    # ------------------------------------------------------------------
    # HARD 3: allow_population_by_field_name, from_orm, schema(), construct()
    # ------------------------------------------------------------------
    BenchmarkCase(
        case_id="C08_schema_construct_alias",
        name="Schema, Construct, Alias & ORM Migration",
        difficulty="hard",
        category="advanced_api_surface",
        description="Migrates allow_population_by_field_name, from_orm(), schema(), and construct() to Pydantic v2.",
        files=_build_files(
            src_files={
                "models.py": """from pydantic import BaseModel, Field


class MetricRecord(BaseModel):
    metric_name: str = Field(..., alias="metricName")
    metric_value: float = Field(..., alias="metricValue")

    class Config:
        orm_mode = True
        allow_population_by_field_name = True


def from_orm_record(obj) -> dict:
    rec = MetricRecord.from_orm(obj)
    return rec.dict()


def fast_construct(name: str, value: float) -> dict:
    rec = MetricRecord.construct(metric_name=name, metric_value=value)
    return rec.dict()


def export_schema() -> dict:
    return MetricRecord.schema()
""",
            },
            test_code="""import warnings
from types import SimpleNamespace
from src.models import MetricRecord, export_schema, fast_construct, from_orm_record


def test_alias_orm_construct_and_schema_v2():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        by_name = MetricRecord(metric_name="latency", metric_value=12.5)
        assert by_name.metric_name == "latency"

        orm_obj = SimpleNamespace(metric_name="accuracy", metric_value=0.98)
        assert from_orm_record(orm_obj) == {"metric_name": "accuracy", "metric_value": 0.98}

        assert fast_construct("f1", 0.91) == {"metric_name": "f1", "metric_value": 0.91}

        schema = export_schema()
        assert "properties" in schema and "metricName" in schema["properties"]

    v1_warnings = [w for w in caught if "deprecated" in str(w.message).lower()]
    assert not v1_warnings, f"Deprecated APIs remain: {[str(w.message) for w in v1_warnings]}"
""",
        ),
    ),
]
