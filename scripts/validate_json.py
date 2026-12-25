#!/usr/bin/env python3
"""Validate every JSON data file in nepatrix-data against its schema.

Path mapping:
  manifest/<first2>/<sha256>.json            -> schemas/manifest_entry.v1.json
  stories/<slug>/story.json                  -> schemas/story.v1.json
  stories/<slug>/sources.json                -> schemas/sources.v1.json
  stories/<slug>/scripts/script.vN.json      -> schemas/script.v1.json
  stories/<slug>/transcript.vN.json          -> schemas/transcript.v1.json
  stories/<slug>/shotlist.vN.json            -> schemas/shotlist.v1.json
  stories/<slug>/assembly/edit_plan.vN.json  -> schemas/edit_plan.v1.json
  stories/<slug>/plans/edit_plan.vN.json     -> schemas/edit_plan.v1.json
  jobs/{open,claimed,done,failed}/<id>.json  -> schemas/job.v1.json
  results/<job_id>.json                      -> schemas/result.v1.json

`schemas/` and `tests/` are not data and are skipped. Any other .json file
without a schema mapping is reported as an error.
"""

from __future__ import annotations

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS_DIR = ROOT / "schemas"

MANIFEST_PATH = re.compile(
    r"^manifest/(?P<prefix>[0-9a-f]{2})/(?P<sha256>[0-9a-f]{64})\.json$"
)
STORY_PATH = re.compile(r"^stories/[A-Za-z0-9][A-Za-z0-9._-]*/story\.json$")
SOURCES_PATH = re.compile(r"^stories/[A-Za-z0-9][A-Za-z0-9._-]*/sources\.json$")
SCRIPT_PATH = re.compile(
    r"^stories/[A-Za-z0-9][A-Za-z0-9._-]*/scripts/script\.v[1-9][0-9]*\.json$"
)
TRANSCRIPT_PATH = re.compile(
    r"^stories/[A-Za-z0-9][A-Za-z0-9._-]*/transcript\.v[1-9][0-9]*\.json$"
)
SHOTLIST_PATH = re.compile(
    r"^stories/[A-Za-z0-9][A-Za-z0-9._-]*/shotlist\.v[1-9][0-9]*\.json$"
)
EDIT_PLAN_PATH = re.compile(
    r"^stories/[A-Za-z0-9][A-Za-z0-9._-]*/(?:assembly|plans)/edit_plan\.v[1-9][0-9]*\.json$"
)
JOB_PATH = re.compile(r"^jobs/(?:open|claimed|done|failed)/[^/]+\.json$")
RESULT_PATH = re.compile(r"^results/[^/]+\.json$")

SKIP_DIRS = {".git", "schemas", "tests", ".venv", "node_modules", "__pycache__", ".pytest_cache"}


def classify(rel_path: str) -> str | None:
    """Return the schema filename for a repo-relative POSIX path, or None."""
    if MANIFEST_PATH.match(rel_path):
        return "manifest_entry.v1.json"
    if STORY_PATH.match(rel_path):
        return "story.v1.json"
    if SOURCES_PATH.match(rel_path):
        return "sources.v1.json"
    if SCRIPT_PATH.match(rel_path):
        return "script.v1.json"
    if TRANSCRIPT_PATH.match(rel_path):
        return "transcript.v1.json"
    if SHOTLIST_PATH.match(rel_path):
        return "shotlist.v1.json"
    if EDIT_PLAN_PATH.match(rel_path):
        return "edit_plan.v1.json"
    if JOB_PATH.match(rel_path):
        return "job.v1.json"
    if RESULT_PATH.match(rel_path):
        return "result.v1.json"
    return None


@lru_cache(maxsize=None)
def _validator(schema_path: str) -> Draft202012Validator:
    with open(schema_path, encoding="utf-8") as fh:
        schema = json.load(fh)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _format_error(error: Any) -> str:
    return f"{error.json_path}: {error.message}"


def validate_document(
    instance: Any, schema_filename: str, schemas_dir: Path = SCHEMAS_DIR
) -> list[str]:
    """Validate an already-parsed JSON value against a named schema."""
    validator = _validator(str((schemas_dir / schema_filename).resolve()))
    errors = sorted(validator.iter_errors(instance), key=lambda e: (e.json_path, e.message))
    return [_format_error(e) for e in errors]


def validate_file(
    path: Path, rel_path: str, schemas_dir: Path = SCHEMAS_DIR
) -> list[str]:
    """Validate one JSON file by its repo-relative path."""
    schema_filename = classify(rel_path)
    if schema_filename is None:
        return [f"{rel_path}: unmapped JSON file (no schema mapping for this path)"]

    try:
        with open(path, encoding="utf-8") as fh:
            instance = json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return [f"{rel_path}: invalid JSON: {exc}"]

    errors = [
        f"{rel_path}: {msg}"
        for msg in validate_document(instance, schema_filename, schemas_dir)
    ]

    if schema_filename == "manifest_entry.v1.json" and isinstance(instance, dict):
        match = MANIFEST_PATH.match(rel_path)
        sha256 = instance.get("sha256")
        if match and isinstance(sha256, str):
            if match.group("sha256") != sha256:
                errors.append(
                    f"{rel_path}: filename hash does not match sha256 field"
                )
            if match.group("prefix") != sha256[:2]:
                errors.append(
                    f"{rel_path}: directory prefix does not match sha256 prefix"
                )

    return errors


def iter_json_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            if filename.endswith(".json"):
                path = Path(dirpath) / filename
                yield path, path.relative_to(root).as_posix()


def validate_repo(root: Path = ROOT, schemas_dir: Path | None = None) -> list[str]:
    """Validate all JSON data files under root. Returns a list of error strings."""
    schemas_dir = schemas_dir or (root / "schemas")
    errors: list[str] = []
    for path, rel_path in iter_json_files(root):
        errors.extend(validate_file(path, rel_path, schemas_dir))
    return errors


def main() -> int:
    errors = validate_repo(ROOT)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"\n{len(errors)} validation error(s).", file=sys.stderr)
        return 1
    print("All mapped JSON files validated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
