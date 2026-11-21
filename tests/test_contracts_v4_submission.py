"""Run the same submission examples against the public schema and the Zod consumer."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads(
    (ROOT / "frontend/src/contracts/submission-cases.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_submission_view(case):
    schemas = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in (ROOT / "contracts").glob("v*/*.schema.json")
    ]
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in schemas
    )
    validator = Draft202012Validator(
        {"$ref": "https://ai-buddy.invalid/contracts/v4/public.schema.json#/$defs/SubmissionView"},
        registry=registry,
        format_checker=FormatChecker(),
    )
    assert validator.is_valid(case["payload"]) == case["valid"]
