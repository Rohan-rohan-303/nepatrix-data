from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "valid"
SCHEMAS = ROOT / "schemas"

sys.path.insert(0, str(ROOT / "scripts"))
import validate_json  # noqa: E402

MANIFEST_SHA = "ab" + "0" * 62
SCHEMA_FIXTURES = {
    "manifest_entry.v1.json": "manifest_entry.json",
    "story.v1.json": "story.json",
    "sources.v1.json": "sources.json",
    "script.v1.json": "script.json",
    "transcript.v1.json": "transcript.json",
    "shotlist.v1.json": "shotlist.json",
    "edit_plan.v1.json": "edit_plan.json",
    "job.v1.json": "job.json",
    "result.v1.json": "result.json",
}


def load_fixture(name: str) -> dict:
    with open(FIXTURES / name, encoding="utf-8") as fh:
        return json.load(fh)


@pytest.mark.parametrize("schema_filename", sorted(SCHEMA_FIXTURES))
def test_schema_is_valid_json_schema(schema_filename: str):
    with open(SCHEMAS / schema_filename, encoding="utf-8") as fh:
        schema = json.load(fh)
    Draft202012Validator.check_schema(schema)


@pytest.mark.parametrize(
    ("schema_filename", "fixture_name"), sorted(SCHEMA_FIXTURES.items())
)
def test_valid_fixtures_validate(schema_filename: str, fixture_name: str):
    assert validate_json.validate_document(load_fixture(fixture_name), schema_filename) == []


def test_classify_paths():
    assert (
        validate_json.classify(f"manifest/ab/{MANIFEST_SHA}.json")
        == "manifest_entry.v1.json"
    )
    assert validate_json.classify("stories/2026-12-momo-ad/story.json") == "story.v1.json"
    assert (
        validate_json.classify("stories/2026-12-momo-ad/sources.json")
        == "sources.v1.json"
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/scripts/script.v1.json")
        == "script.v1.json"
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/scripts/script.v12.json")
        == "script.v1.json"
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/transcript.v3.json")
        == "transcript.v1.json"
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/transcript.v0.json")
        is None
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/shotlist.v2.json")
        == "shotlist.v1.json"
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/assembly/edit_plan.v4.json")
        == "edit_plan.v1.json"
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/plans/edit_plan.v1.json")
        == "edit_plan.v1.json"
    )
    assert (
        validate_json.classify("jobs/open/2026-12-26T0815_job_7f3a.json")
        == "job.v1.json"
    )
    assert validate_json.classify("results/2026-12-26T0815_job_7f3a.json") == "result.v1.json"
    assert validate_json.classify("stories/2026-12-momo-ad/notes.json") is None
    assert (
        validate_json.classify("stories/2026-12-momo-ad/scripts/script.v0.json")
        is None
    )
    assert (
        validate_json.classify("stories/2026-12-momo-ad/scripts/draft.json") is None
    )
    assert validate_json.classify("jobs/unknown/x.json") is None
    assert validate_json.classify(f"manifest/zz/{MANIFEST_SHA}.json") is None
    assert validate_json.classify(f"manifest/ab/{MANIFEST_SHA[:-1]}.json") is None


INVALID_CASES = [
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.update(state="hot")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.update(sha256="xyz")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.pop("sha256")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.update(remote="http://example.com/a")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.update(size=-1)),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d["media"].update(fps="24")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.update(added_at="yesterday")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d["rights"].update(ai_generated="no")),
    ("manifest_entry.json", "manifest_entry.v1.json", lambda d: d.update(extra=1)),
    ("story.json", "story.v1.json", lambda d: d.update(status="DRAFT")),
    ("story.json", "story.v1.json", lambda d: d.update(status="KILLED")),
    ("story.json", "story.v1.json", lambda d: d.update(status="KILLED", killed_reason="")),
    ("story.json", "story.v1.json", lambda d: d.update(slug="Bad Slug")),
    ("story.json", "story.v1.json", lambda d: d.update(platforms=["tiktok", "tiktok"])),
    ("story.json", "story.v1.json", lambda d: d.update(priority=-1)),
    ("story.json", "story.v1.json", lambda d: d.update(gates=[])),
    ("sources.json", "sources.v1.json", lambda d: d[0].update(type="blog")),
    ("sources.json", "sources.v1.json", lambda d: d[0].update(verified="yes")),
    ("sources.json", "sources.v1.json", lambda d: d[0].pop("url")),
    ("sources.json", "sources.v1.json", lambda d: d[0].update(published_at="")),
    ("sources.json", "sources.v1.json", lambda d: d[0].update(extra=1)),
    ("script.json", "script.v1.json", lambda d: d.update(platform="")),
    ("script.json", "script.v1.json", lambda d: d.update(text="")),
    ("script.json", "script.v1.json", lambda d: d.update(word_count=-1)),
    ("script.json", "script.v1.json", lambda d: d.update(est_duration="slow")),
    ("script.json", "script.v1.json", lambda d: d.update(based_on="")),
    ("script.json", "script.v1.json", lambda d: d["beats"][0].pop("text")),
    ("script.json", "script.v1.json", lambda d: d["beats"][0].update(extra="x")),
    ("script.json", "script.v1.json", lambda d: d.update(uncertain=[""])),
    ("script.json", "script.v1.json", lambda d: d.update(uncertain="maybe")),
    ("script.json", "script.v1.json", lambda d: d.update(extra="x")),
    ("transcript.json", "transcript.v1.json", lambda d: d.pop("segments")),
    ("transcript.json", "transcript.v1.json", lambda d: d.update(segments={})),
    ("transcript.json", "transcript.v1.json", lambda d: d["segments"][0].update(start=-0.5)),
    ("transcript.json", "transcript.v1.json", lambda d: d["segments"][0].update(text="")),
    ("transcript.json", "transcript.v1.json", lambda d: d["segments"][0].update(id="bad id")),
    ("transcript.json", "transcript.v1.json", lambda d: d["segments"][0].update(corrected="no")),
    ("transcript.json", "transcript.v1.json", lambda d: d["segments"][0].update(extra="x")),
    ("transcript.json", "transcript.v1.json", lambda d: d.update(extra="x")),
    ("shotlist.json", "shotlist.v1.json", lambda d: d.pop("shots")),
    ("shotlist.json", "shotlist.v1.json", lambda d: d["shots"][0].update(kind="unknown")),
    ("shotlist.json", "shotlist.v1.json", lambda d: d["shots"][0].update(in_frame=-1)),
    ("shotlist.json", "shotlist.v1.json", lambda d: d["shots"][0].update(extra="x")),
    ("edit_plan.json", "edit_plan.v1.json", lambda d: d.update(out_exclusive=False)),
    ("edit_plan.json", "edit_plan.v1.json", lambda d: d.update(fps=29)),
    ("edit_plan.json", "edit_plan.v1.json", lambda d: d["clips"][0].update(status="unknown")),
    ("edit_plan.json", "edit_plan.v1.json", lambda d: d["clips"][0].update(duration_frames=0)),
    ("edit_plan.json", "edit_plan.v1.json", lambda d: d["clips"][0].update(extra="x")),
    ("job.json", "job.v1.json", lambda d: d.update(schema="job.v2")),
    ("job.json", "job.v1.json", lambda d: d.update(type="script.unknown")),
    ("job.json", "job.v1.json", lambda d: d.update(claim={"runner": "kaggle:gpu-1", "at": "2026-12-26T09:00:00Z"})),
    ("job.json", "job.v1.json", lambda d: d.update(status="claimed", claim=None)),
    ("job.json", "job.v1.json", lambda d: d["inputs"][2].update(ref="sha256:abc")),
    ("job.json", "job.v1.json", lambda d: d["inputs"][0].update(ref="/absolute.md")),
    ("job.json", "job.v1.json", lambda d: d["constraints"].update(max_cost_npr=-5)),
    ("job.json", "job.v1.json", lambda d: d["constraints"].update(unknown=True)),
    ("job.json", "job.v1.json", lambda d: d.update(output_schema="")),
    ("result.json", "result.v1.json", lambda d: d.update(schema="result.v2")),
    ("result.json", "result.v1.json", lambda d: d.update(output="text")),
    ("result.json", "result.v1.json", lambda d: d.update(cost={"npr": -1})),
    ("result.json", "result.v1.json", lambda d: d["artifacts"][0].pop("ai_generated")),
    ("result.json", "result.v1.json", lambda d: d.update(job_id="bad/id")),
    ("result.json", "result.v1.json", lambda d: d.update(extra="nope")),
    ("result.json", "result.v1.json", lambda d: d.update(review={"status": "pending", "reviewed_at": "2026-12-26T09:05:00Z"})),
    ("result.json", "result.v1.json", lambda d: d.update(review={"status": "accepted"})),
    ("result.json", "result.v1.json", lambda d: d.update(review={"status": "accepted", "reviewed_at": "2026-12-26T09:05:00Z", "extra": 1})),
    ("result.json", "result.v1.json", lambda d: d.update(claims=[{"id": "c1", "text": "claim", "status": "pending"}])),
    ("result.json", "result.v1.json", lambda d: d.update(claims=[{"id": "bad id", "text": "claim", "status": "unverified"}])),
    ("result.json", "result.v1.json", lambda d: d.update(claims=[{"id": "c1", "text": "", "status": "unverified"}])),
]


@pytest.mark.parametrize(
    ("fixture_name", "schema_filename", "mutate"),
    INVALID_CASES,
    ids=[f"{i}-{c[0]}" for i, c in enumerate(INVALID_CASES)],
)
def test_invalid_documents_are_rejected(fixture_name, schema_filename, mutate):
    data = copy.deepcopy(load_fixture(fixture_name))
    mutate(data)
    assert validate_json.validate_document(data, schema_filename) != []


def test_killed_story_with_reason_is_valid():
    data = load_fixture("story.json")
    data.update(status="KILLED", killed_reason="Not newsworthy")
    assert validate_json.validate_document(data, "story.v1.json") == []


def test_claimed_job_with_claim_is_valid():
    data = load_fixture("job.json")
    data.update(
        status="claimed",
        claim={"runner": "kaggle:gpu-1", "at": "2026-12-26T09:00:00Z"},
    )
    assert validate_json.validate_document(data, "job.v1.json") == []


def test_script_uncertain_and_result_claims_are_valid():
    script = load_fixture("script.json")
    script["uncertain"] = ["The exact opening year is unconfirmed."]
    assert validate_json.validate_document(script, "script.v1.json") == []

    result = load_fixture("result.json")
    result["claims"] = [
        {
            "id": "claim_abc12345",
            "text": "The shop opened in 2024.",
            "status": "unverified",
        },
        {
            "id": "claim_def67890",
            "text": "It is in Kathmandu.",
            "status": "verified",
            "verified_at": "2026-12-26T10:00:00Z",
        },
    ]
    assert validate_json.validate_document(result, "result.v1.json") == []


def test_result_review_states_are_valid():
    data = load_fixture("result.json")
    data["review"] = {
        "status": "rejected",
        "reason": "Needs a stronger hook",
        "reviewed_at": "2026-12-26T09:05:00Z",
    }
    assert validate_json.validate_document(data, "result.v1.json") == []

    data["review"] = {
        "status": "rejected:schema",
        "errors": ["$: 'platform' is a required property"],
        "reviewed_at": "2026-12-26T09:05:00Z",
    }
    assert validate_json.validate_document(data, "result.v1.json") == []

    data["review"] = {
        "status": "accepted",
        "reviewed_at": "2026-12-26T09:05:00Z",
        "accepted_path": "stories/2026-12-momo-ad/scripts/script.v2.json",
    }
    assert validate_json.validate_document(data, "result.v1.json") == []


def write_valid_repo(repo: Path) -> None:
    manifest = load_fixture("manifest_entry.json")
    story = load_fixture("story.json")
    sources = load_fixture("sources.json")
    script = load_fixture("script.json")
    job = load_fixture("job.json")
    result = load_fixture("result.json")

    targets = {
        f"manifest/{manifest['sha256'][:2]}/{manifest['sha256']}.json": manifest,
        f"stories/{story['slug']}/story.json": story,
        f"stories/{story['slug']}/sources.json": sources,
        f"stories/{story['slug']}/scripts/script.v1.json": script,
        f"jobs/open/{job['id']}.json": job,
        f"results/{result['job_id']}.json": result,
    }
    for rel_path, payload in targets.items():
        path = repo / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")


def test_valid_repo_passes(tmp_path: Path):
    write_valid_repo(tmp_path)
    assert validate_json.validate_repo(tmp_path, SCHEMAS) == []


def test_invalid_data_in_repo_fails(tmp_path: Path):
    write_valid_repo(tmp_path)
    story_path = tmp_path / "stories" / "2026-12-momo-ad" / "story.json"
    story = json.loads(story_path.read_text(encoding="utf-8"))
    story["status"] = "BOGUS"
    story_path.write_text(json.dumps(story), encoding="utf-8")
    errors = validate_json.validate_repo(tmp_path, SCHEMAS)
    assert any("stories/2026-12-momo-ad/story.json" in e for e in errors)


def test_unmapped_json_in_repo_fails(tmp_path: Path):
    write_valid_repo(tmp_path)
    (tmp_path / "stories" / "2026-12-momo-ad" / "notes.json").write_text("{}", encoding="utf-8")
    errors = validate_json.validate_repo(tmp_path, SCHEMAS)
    assert any("unmapped JSON file" in e for e in errors)


def test_manifest_filename_must_match_sha(tmp_path: Path):
    manifest = load_fixture("manifest_entry.json")
    wrong_prefix = "cd" + "2" * 62
    target = tmp_path / "manifest" / "cd" / f"{wrong_prefix}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest), encoding="utf-8")
    errors = validate_json.validate_file(
        target, f"manifest/cd/{wrong_prefix}.json", SCHEMAS
    )
    assert any("filename hash does not match sha256 field" in e for e in errors)


def test_malformed_json_file_fails(tmp_path: Path):
    target = tmp_path / "stories" / "bad" / "story.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{not json", encoding="utf-8")
    errors = validate_json.validate_file(target, "stories/bad/story.json", SCHEMAS)
    assert any("invalid JSON" in e for e in errors)


def test_schemas_and_fixtures_dirs_are_skipped(tmp_path: Path):
    (tmp_path / "schemas").mkdir()
    (tmp_path / "schemas" / "x.json").write_text("{}", encoding="utf-8")
    (tmp_path / "tests" / "fixtures").mkdir(parents=True)
    (tmp_path / "tests" / "fixtures" / "x.json").write_text("{}", encoding="utf-8")
    assert validate_json.validate_repo(tmp_path, SCHEMAS) == []
