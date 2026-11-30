# Pydantic v1 to v2 Migration Rules
1. Replace `@validator("field")` with `@field_validator("field")` and `@classmethod`.
2. Replace `@root_validator` with `@model_validator(mode="after")` (access attributes via `self.field` instead of `values.get("field")` and return `self`).
3. Replace `class Config: orm_mode = True` with `model_config = ConfigDict(from_attributes=True)`.
4. Replace `Model.parse_obj(data)` with `Model.model_validate(data)`.
5. Replace `instance.dict()` with `instance.model_dump()`.