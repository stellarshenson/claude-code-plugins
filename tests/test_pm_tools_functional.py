"""Functional end-to-end tests for the `pm-tools` CLI.

Where `test_pm_tools.py` calls `main()` in-process to pin individual contracts,
these drive the console entry point as a real subprocess and walk the workflows
an agent actually runs: file a defect and work it to closed, write a criteria doc
for a feature and audit it, upgrade a legacy document, resolve a merge, and read
the report the user is shown. Exit codes are part of the contract - `check` is a
gate, so its status is asserted, never just its output.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import textwrap

import pytest

CLI = [sys.executable, "-m", "stellars_claude_code_plugins.project_management.pm_tools"]

DEFECTS_HEADER = "# Defects - App\n\nDefects for the app.\n"
ACC_HEADER = "# Acceptance Criteria - App\n\nCriteria for the app.\n"


def pm(*args) -> subprocess.CompletedProcess:
    return subprocess.run(CLI + [str(a) for a in args], capture_output=True, text=True)


def ok(*args) -> str:
    """Run a command that must succeed, returning its stdout."""
    r = pm(*args)
    assert r.returncode == 0, f"{args} exited {r.returncode}\n{r.stdout}\n{r.stderr}"
    return r.stdout


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    d = tmp_path / "docs"
    d.mkdir()
    return d


@pytest.fixture
def defects(docs: Path) -> Path:
    f = docs / "defects-app.md"
    f.write_text(DEFECTS_HEADER, encoding="utf-8")
    ok("author", f, "--handle", "@kj", "--name", "Konrad Jelen")
    return f


@pytest.fixture
def criteria(docs: Path) -> Path:
    f = docs / "acc-crit-app.md"
    f.write_text(ACC_HEADER, encoding="utf-8")
    ok("author", f, "--handle", "@kj", "--name", "Konrad Jelen")
    return f


def file_a_defect(
    f: Path, title: str, severity: str = "MAJOR", category: str = "LNCH", code: str = "TEST"
) -> str:
    return ok(
        "add",
        f,
        "--category",
        category,
        "--code",
        code,
        "--name",
        "Launch",
        "--author",
        "@kj",
        "--severity",
        severity,
        "--description",
        "Cold start and the first turn after a fork",
        "--title",
        title,
        "--text",
        "auth token empty on the first turn; cause under investigation",
        "--repro",
        "fork under load, send a turn inside 2s",
        "--test-tags",
        "integration",
    )


def write_a_criterion(
    f: Path,
    title: str,
    text: str,
    category: str = "AUTH",
    importance: str = "HIGH",
    code: str = "TEST",
) -> str:
    return ok(
        "add",
        f,
        "--category",
        category,
        "--code",
        code,
        "--name",
        "Authentication",
        "--author",
        "@kj",
        "--importance",
        importance,
        "--description",
        "Login, session lifetime and password handling",
        "--title",
        title,
        "--text",
        text,
        "--test",
        "freeze clock, idle 31 min, assert 401",
        "--test-tags",
        "unit, integration",
    )


# --- Entry point ----------------------------------------------------------


def test_the_console_entry_point_runs(tmp_path: Path):
    """The wheel's `pm-tools` script and `python -m` reach the same main()."""
    r = pm("--help")
    assert r.returncode == 0
    assert "pm-tools" in r.stdout
    assert "report" in r.stdout and "check" in r.stdout


def test_the_plugin_docs_carry_the_lock_discipline():
    """ACC-PMLOCK-69 is a conjunction: the eight plugin docs AND --help. Without
    this, every one of them could revert to HEAD with the suite still green."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    files = [
        "README.md",
        "skills/project-management/SKILL.md",
        "skills/project-management/references/acceptance-criteria.md",
        "skills/project-management/references/defect-tracking.md",
        "skills/project-management/references/reports.md",
        # the command bodies are routers; the procedure they route into is
        # where the discipline has to be stated
        "skills/acc-crit/SKILL.md",
        "skills/defect/SKILL.md",
        "skills/report/SKILL.md",
    ]
    for name in files:
        body = (plugin / name).read_text(encoding="utf-8")
        assert "pm-tools lock" in body, name  # lock when you pick an item up
        assert "unlock" in body, name
    # the rules that only need saying where the discipline is explained in full
    skill = (plugin / "skills/project-management/SKILL.md").read_text(encoding="utf-8")
    for rule in ("never block", "currently worked on", "transfer", "expire"):
        assert rule in skill.lower(), rule
    reports = (plugin / "skills/project-management/references/reports.md").read_text(
        encoding="utf-8"
    )
    assert "--locked" in reports and "Worked on" in reports


# --- mechanism and root-cause: the registered explanation, and its history ------
#
# One field per discipline, stacked newest first. The point is a long hunt: the
# theory held on Tuesday is still readable on Friday, so nobody re-tests it.


def _causes(f: Path, ident: str) -> list[str]:
    """Every mechanism/root-cause record on the item, in file order."""
    out, seen = [], False
    for ln in f.read_text(encoding="utf-8").splitlines():
        if ln.startswith("- [") and (f"`{ident}`" in ln or f"`{ident}-" in ln):
            seen = True
            continue
        if seen:
            if not ln.startswith(" "):
                break
            m = re.match(r"\s+- (?:mechanism|root-cause):\s*(.*)$", ln)
            if m:
                out.append(m.group(1))
    return out


def test_a_second_record_overrides_and_keeps_the_first(defects: Path):
    """ACC-PMWHY-84: nothing believed earlier is lost."""
    file_a_defect(defects, "Token empty on first turn")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "the fork races")
    out = ok(
        "root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "stale timer"
    )
    assert "root-cause overridden" in out
    recs = _causes(defects, "DEF-LNCH-1")
    assert len(recs) == 2
    assert recs[0].endswith("stale timer"), "the newest record must be on top"
    assert recs[1].endswith("the fork races"), "the superseded record must survive"


def test_update_replaces_the_current_record(defects: Path):
    """ACC-PMWHY-85: a rewording of the same theory does not stack."""
    file_a_defect(defects, "Token empty on first turn")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "the fork races")
    out = ok(
        "root-cause",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--text",
        "the fork races the loader",
        "--update",
    )
    assert "root-cause updated" in out
    recs = _causes(defects, "DEF-LNCH-1")
    assert len(recs) == 1 and recs[0].endswith("the fork races the loader")
    logs = [ln for ln in defects.read_text(encoding="utf-8").splitlines() if "- log:" in ln]
    assert any(
        re.search(
            r'root-cause updated "\S+Z @kj the fork races" -> "the fork races the loader"', ln
        )
        for ln in logs
    ), "the log keeps the record the update replaced, with its stamp, author and wording"


def test_update_refuses_when_there_is_nothing_to_update(defects: Path):
    file_a_defect(defects, "Token empty on first turn")
    r = pm(
        "root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "x", "--update"
    )
    assert r.returncode != 0 and "no root-cause: record to update" in r.stderr


def test_each_record_belongs_to_one_discipline(defects: Path, criteria: Path):
    """ACC-PMWHY-82/83: mechanism is a criterion's, root-cause is a defect's."""
    file_a_defect(defects, "Token empty on first turn")
    write_a_criterion(criteria, "Session expires", "HIGH; a session expires after 30 min idle")
    wrong = pm("mechanism", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "x")
    assert wrong.returncode != 0 and "root-cause" in wrong.stderr
    wrong = pm("root-cause", criteria, "--id", "ACC-AUTH-1", "--author", "@kj", "--text", "x")
    assert wrong.returncode != 0 and "mechanism" in wrong.stderr
    ok("mechanism", criteria, "--id", "ACC-AUTH-1", "--author", "@kj", "--text", "one idle timer")
    assert len(_causes(criteria, "ACC-AUTH-1")) == 1


def test_a_record_is_written_at_filing_time(defects: Path):
    """ACC-PMWHY-87: no second call to record what is already known."""
    ok(
        "add",
        defects,
        "--category",
        "LNCH",
        "--code",
        "TEST",
        "--name",
        "Launch",
        "--author",
        "@kj",
        "--severity",
        "MAJOR",
        "--title",
        "Token empty",
        "--text",
        "empty on the first turn",
        "--repro",
        "fork under load",
        "--root-cause",
        "the fork races the loader",
    )
    recs = _causes(defects, "DEF-LNCH-1")
    assert len(recs) == 1 and recs[0].endswith("the fork races the loader")
    assert re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z @kj ", recs[0]), recs[0]


def test_the_record_carries_its_own_stamp_and_is_never_logged(defects: Path):
    """ACC-PMWHY-89: the format records nothing twice."""
    file_a_defect(defects, "Token empty on first turn")
    before = defects.read_text(encoding="utf-8").count("- log:")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "the fork races")
    assert defects.read_text(encoding="utf-8").count("- log:") == before


def test_every_query_reports_the_newest_record(defects: Path):
    """ACC-PMWHY-86/88: current is the top one; the history stays reachable."""
    file_a_defect(defects, "Token empty on first turn")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "the fork races")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "a stale timer")
    table = ok("list", defects, "--columns", "id,root-cause")
    assert "a stale timer" in table and "the fork races" not in table
    doc = json.loads(ok("list", defects, "--json"))[0]
    assert doc["cause"] == "a stale timer" and doc["cause_kind"] == "root-cause"
    assert [c["text"] for c in doc["causes"]] == ["a stale timer", "the fork races"]
    # --grep reads the superseded record too - that is what the history is for
    assert "DEF-LNCH-1" in ok("list", defects, "--grep", "fork races", "--columns", "id,cause")
    assert "DEF-LNCH-1" in ok("search", defects, "stale timer")


def test_check_guards_the_record_format(criteria: Path):
    """ACC-PMWHY-90: wrong discipline and a malformed line are errors, a wrong
    order is a warning - order is what makes one record the current one."""
    write_a_criterion(criteria, "Session expires", "HIGH; a session expires after 30 min idle")
    body = criteria.read_text(encoding="utf-8")
    criteria.write_text(
        body.replace(
            "  - test-tags:",
            "  - root-cause: 2026-08-31T10:00:00Z @kj belongs on a defect\n"
            "  - mechanism: yesterday\n"
            "  - test-tags:",
            1,
        ),
        encoding="utf-8",
    )
    r = pm("check", criteria)
    assert r.returncode != 0
    assert "`root-cause:` line in a ACC document" in r.stdout
    assert "mechanism: line is malformed" in r.stdout
    # the same file with two well-formed records in the wrong order warns, not errors
    criteria.write_text(body, encoding="utf-8")
    ok("mechanism", criteria, "--id", "ACC-AUTH-1", "--author", "@kj", "--text", "newer")
    swapped = criteria.read_text(encoding="utf-8").replace(
        "  - test-tags:",
        "  - mechanism: 2099-01-01T00:00:00Z @kj newer than the one above it\n  - test-tags:",
        1,
    )
    criteria.write_text(swapped, encoding="utf-8")
    r = pm("check", criteria)
    assert r.returncode == 0, r.stdout
    assert "records are not newest first" in r.stdout


def test_the_filing_time_flag_is_refused_on_the_wrong_discipline(defects: Path, criteria: Path):
    """ACC-PMWHY-82/83 have to reach the `add` flags too. Scoped only on the two
    record commands, a criterion's field could still be written onto a defect at
    filing time, and the discipline would be half true."""
    wrong = pm(
        "add",
        defects,
        "--category",
        "LNCH",
        "--code",
        "TEST",
        "--name",
        "Launch",
        "--author",
        "@kj",
        "--severity",
        "MAJOR",
        "--title",
        "Token empty",
        "--text",
        "empty on the first turn",
        "--repro",
        "fork under load",
        "--mechanism",
        "how it is meant to work",
    )
    assert wrong.returncode != 0 and "use --root-cause" in wrong.stderr
    both = pm(
        "add",
        criteria,
        "--category",
        "AUTH",
        "--code",
        "TEST",
        "--name",
        "Authentication",
        "--author",
        "@kj",
        "--importance",
        "HIGH",
        "--title",
        "Session expires",
        "--text",
        "a session expires after 30 min idle",
        "--mechanism",
        "one idle timer",
        "--root-cause",
        "the loader holds the lock",
    )
    assert both.returncode != 0 and "not both" in both.stderr
    # the flag that belongs to the discipline writes the record
    ok(
        "add",
        criteria,
        "--category",
        "AUTH",
        "--code",
        "TEST",
        "--name",
        "Authentication",
        "--author",
        "@kj",
        "--importance",
        "HIGH",
        "--title",
        "Session expires",
        "--text",
        "a session expires after 30 min idle",
        "--mechanism",
        "one idle timer on the gateway",
    )
    assert _causes(criteria, "ACC-AUTH-1")[0].endswith("one idle timer on the gateway")


def test_the_record_answers_to_either_name_and_to_cause(criteria: Path, defects: Path):
    """One field, three spellings. An agent that reads `mechanism` in the criteria
    reference must be able to ask for it by that name, without knowing that the
    tool stores both disciplines in one column - and the rendered header carries
    the discipline's own name, never the storage name."""
    write_a_criterion(criteria, "Session expires", "HIGH; a session expires after 30 min idle")
    ok(
        "mechanism",
        criteria,
        "--id",
        "ACC-AUTH-1",
        "--author",
        "@kj",
        "--text",
        "one idle timer on the gateway",
    )
    rendered = [
        ok("list", criteria, "--columns", f"id,{spelling}")
        for spelling in ("mechanism", "root-cause", "cause")
    ]
    assert all("one idle timer on the gateway" in table for table in rendered)
    assert rendered[0] == rendered[1] == rendered[2]
    assert "| Mechanism |" in rendered[0]
    file_a_defect(defects, "Token empty on first turn")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "a stale timer")
    assert "| Root cause |" in ok("list", defects, "--columns", "id,cause")


def test_detail_prints_the_whole_record_history(defects: Path):
    """The table shows the current record; `report --detail` is where the hunt is
    read back, so it shows every theory in the order they were held."""
    file_a_defect(defects, "Token empty on first turn")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "the fork races")
    ok("root-cause", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--text", "a stale timer")
    body = ok("report", defects, "--detail")
    assert "the fork races" in body and "a stale timer" in body
    assert body.index("a stale timer") < body.index("the fork races"), "current record first"


def test_a_state_change_never_disturbs_the_record(defects: Path):
    """Closing writes evidence and reopening files a regression; neither rewrites
    the sub-lines around them. A defect closed on a proven cause keeps that cause."""
    file_a_defect(defects, "Token empty on first turn")
    ok(
        "root-cause",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--text",
        "the fork races the loader",
    )
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "the repro no longer fires on v2",
    )
    assert len(_causes(defects, "DEF-LNCH-1")) == 1
    ok("reopen", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--event", "regressed on v3")
    assert _causes(defects, "DEF-LNCH-1")[0].endswith("the fork races the loader")
    # the regression is a fresh hunt and inherits no theory
    assert _causes(defects, "DEF-LNCH-1-TEST-1") == []


def test_the_override_rule_is_documented_where_the_agent_reads_it():
    """A record that silently replaced the previous one would lose exactly what a
    long hunt needs. The default is stated in the procedure the agent follows and in
    the reference the skill body sends it to, not only in the CLI reference it may
    never open."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    skill = (plugin / "skills/project-management/SKILL.md").read_text(encoding="utf-8")
    assert "references/mechanism-and-root-cause.md" in skill
    ref = plugin / "skills/project-management/references/mechanism-and-root-cause.md"
    section = ref.read_text(encoding="utf-8")
    assert "# Mechanism and root cause" in section
    assert "A second write overrides by default" in section
    assert "`--update` replaces instead" in section
    for name, call in (
        ("skills/acc-crit/SKILL.md", "pm-tools mechanism"),
        ("skills/defect/SKILL.md", "pm-tools root-cause"),
    ):
        body = (plugin / name).read_text(encoding="utf-8")
        assert call in body, name
        assert "OVERRIDES" in body, name
    for name, head in (
        ("skills/project-management/references/acceptance-criteria.md", "## Mechanism"),
        ("skills/project-management/references/defect-tracking.md", "## Root cause"),
    ):
        assert head in (plugin / name).read_text(encoding="utf-8"), name
    assert "root-cause:" in (plugin / "README.md").read_text(encoding="utf-8")


def test_the_laconic_rule_is_documented_where_the_agent_writes():
    """An entry sits next to the code and is read by whoever works it, so every
    word past the mechanism, the site, the numbers and the harm is a standing
    cost. The rule was permissive ("compression is welcome") and three entries
    still shipped at 60 to 170 words; the bar is stated as laconic in the skill
    that owns the wording, and both authoring checklists say it imperatively."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    skill = (plugin / "skills/project-management/SKILL.md").read_text(encoding="utf-8")
    assert "The bar is laconic" in skill
    assert "**Nothing past the minimum**" in skill
    assert "Delete it, do not shorten it" in skill
    for name in ("skills/acc-crit/SKILL.md", "skills/defect/SKILL.md"):
        body = (plugin / name).read_text(encoding="utf-8")
        assert "Write every field laconic" in body, name
        assert "nothing past the mechanism, the site, the numbers and the harm" in body, name


def test_a_statistical_components_miss_is_rejected_not_filed():
    """DEF-PMGT-75. A groundrails review filed per-input accuracy misses of a regex
    tier as defects; fixing them tuned rules on the evaluation data, and 16 were
    rejected on the author's ruling that a failure mode is not a defect. The
    definition and every statement of the reject cases now carry that case."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    ref = (plugin / "skills/project-management/references/defect-tracking.md").read_text(
        encoding="utf-8"
    )
    assert "is not a defect: it is a sample of an error rate" in ref
    assert "The three cases:" in ref and "failure mode of a statistical or heuristic" in ref
    for name in ("skills/defect/SKILL.md", "README.md"):
        body = (plugin / name).read_text(encoding="utf-8")
        assert "a failure mode measured as a rate" in body, name


def test_the_commands_point_at_their_skill_files():
    """DEF-SKILLC-76. Each command shares its name with a skill, and the Skill tool
    resolves that name to the command: 8 of 8 project-management Skill calls in a
    galaxahub session returned the command, which pointed back at the same name, and
    after 4 of them Claude wrote with no skill text loaded. Each command names its
    skill's file instead, which Claude reads directly."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    commands = sorted((plugin / "commands").glob("*.md"))
    assert [c.stem for c in commands] == ["acc-crit", "defect", "report", "review", "upgrade"]
    for c in commands:
        body = c.read_text(encoding="utf-8")
        assert f"this plugin's skill file `skills/{c.stem}/SKILL.md`" in body, c.name
        assert f"`project-management:{c.stem}` skill" not in body, c.name
        assert (plugin / "skills" / c.stem / "SKILL.md").is_file(), c.name


def test_help_lists_both_record_commands():
    """A command absent from --help is a command nobody finds."""
    out = ok("--help")
    assert "mechanism" in out and "root-cause" in out
    for name in ("mechanism", "root-cause"):
        h = ok(name, "--help")
        assert "--update" in h and "--text" in h


def test_locking_is_the_default_not_an_offer():
    """The lock surface shipped complete and nobody reached for it, because the
    docs described a feature rather than stating a default. Every procedure an
    agent follows to work on an item now says: lock before the first write,
    release when you stop - and `review`, which touches items in bulk, said
    nothing about locking at all."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    skill = (plugin / "skills/project-management/SKILL.md").read_text(encoding="utf-8")
    assert "**Default - lock what you are about to work on.**" in skill
    assert "unlock when you stop" in skill
    assert "Do this unasked" in skill
    # every procedure that writes to an item carries the default, review included
    for name in ("skills/acc-crit/SKILL.md", "skills/defect/SKILL.md", "skills/review/SKILL.md"):
        body = (plugin / name).read_text(encoding="utf-8")
        assert "pm-tools lock" in body, name
        assert "unlock" in body, name
    for name in ("skills/acc-crit/SKILL.md", "skills/defect/SKILL.md"):
        body = (plugin / name).read_text(encoding="utf-8")
        assert "release when you stop" in body, name
        assert "default, unasked" in body, name
    # the passive phrasings this replaced - a revert fails here
    for name in ("skills/acc-crit/SKILL.md", "skills/defect/SKILL.md"):
        body = (plugin / name).read_text(encoding="utf-8")
        assert "when you pick it up** -" not in body, name


def test_help_documents_the_whole_lock_surface():
    """ACC-PMLOCK-69: --help is the only lock documentation an agent reads at run time."""
    out = ok("--help")
    for token in (
        "- lock:",
        "lock   FILE",
        "unlock FILE",
        "--locked ",
        "--locked-by",
        "currently worked on",
        "TRANSFER",
        "lock reads",
    ):
        assert token in out, token


def test_the_rank_contract_is_stated_where_sort_is_read():
    """DEF-PMGT-56: no help surface said the three level fields carry a rank, so a
    reader took `--sort=-severity` for most-severe-first. argparse rewraps subcommand
    help at terminal width, so every assertion runs on whitespace-normalised text."""
    flat = " ".join(ok("list", "--help").split())
    assert "severity, importance and status are ranked, not alphabetical" in flat
    assert "--sort=-severity lists MINOR first" in flat
    top = " ".join(ok("--help").split())
    assert "severity runs CRITICAL, MAJOR, MEDIUM, MINOR" in top
    assert "importance runs CRITICAL, HIGH, MEDIUM, LOW" in top
    assert "status runs open, closed, rejected" in top
    assert "keeps its own order" in " ".join(ok("pivot", "--help").split())
    ref = Path(__file__).resolve().parents[1] / "plugins/project-management/skills"
    ref = ref / "project-management/references/reports.md"
    assert "Severity, importance and status are ranked" in ref.read_text(encoding="utf-8")


def test_an_unknown_command_fails_loudly():
    r = pm("frobnicate", "docs")
    assert r.returncode != 0


# --- Workflow: file a defect and work it to closed ------------------------


def test_defect_lifecycle_from_report_to_fix(defects: Path):
    """The whole trail a defect leaves: filed, attempted (and failed), fixed."""
    file_a_defect(defects, "token race on relaunch")
    file_a_defect(defects, "splash hang")

    ok(
        "log",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "attempted: 200ms pre-turn delay - did NOT work, the race still fires",
    )
    ok(
        "relate",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--related",
        "DEF-LNCH-2 - same subsystem",
    )
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--evidence",
        "tests/test_session.py::test_fork_token green",
        "--author",
        "@kj",
        "--event",
        "fixed: token awaited before the first turn; 79 pytest green",
    )

    body = defects.read_text(encoding="utf-8")
    assert "- [x] `DEF-LNCH-1-TEST`" in body
    assert "MAJOR;" in body, "severity survives the lifecycle as the first word of the body"
    assert body.count("  - log:") == 4, "two adds, the failed attempt, and the close"
    assert "did NOT work" in body, "the ruled-out attempt is the reason the file exists"
    assert body.index("attempted") < body.index("fixed:"), "log lines append in order"
    assert pm("check", defects).returncode == 0


def test_a_defect_that_was_never_a_defect_is_rejected_not_closed(defects: Path):
    file_a_defect(defects, "splash hang on a cold cache")
    ok(
        "reject",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "not reproduced on 3 devices over 40 cold starts",
    )

    body = defects.read_text(encoding="utf-8")
    assert "- [-] `DEF-LNCH-1-TEST`" in body
    assert "not reproduced on 3 devices" in body, "the reason stays with the item"

    out = ok("report", defects)
    assert "0 open" in out and "1 rejected" in out, "the header line carries the count"
    assert "1 rejected not listed" in out, "rejected work is never in the open fix queue"

    # Drift pinned deliberately: the skill says REJECTED "carries the reasons", but the
    # section only prints under `--status all` or `--status rejected` - the default
    # (`want` is open) is excluded by the same guard that suppresses it under `closed`.
    assert "REJECTED" not in out
    detail = ok("report", defects, "--status", "rejected")
    assert "REJECTED" in detail
    assert "not reproduced on 3 devices" in detail, "the reason is one flag away"


def test_severity_spreads_across_the_summary_columns(defects: Path):
    for title, sev in (
        ("data loss on sync", "CRITICAL"),
        ("token race", "MAJOR"),
        ("stale avatar", "MINOR"),
    ):
        file_a_defect(defects, title, severity=sev)
    out = ok("report", defects)
    assert "| Category | Open | Fixed | Rejected | Total |" in out
    assert "| Launch `LNCH` | 3 | 0 | 0 | 3 |" in out
    assert "| Category | CRITICAL | MAJOR | MEDIUM | MINOR | Open |" in out
    assert "| Launch `LNCH` | 1 | 1 | 0 | 1 | 3 |" in out, "open counts per level"


def test_items_is_a_fix_queue_worst_first(defects: Path):
    file_a_defect(defects, "stale avatar", severity="MINOR")
    file_a_defect(defects, "data loss on sync", severity="CRITICAL")
    out = ok("report", defects)
    items = out[out.index("ITEMS") :]
    assert items.index("data loss on sync") < items.index("stale avatar"), (
        "the queue is ordered by severity, not by id"
    )


# --- Workflow: write and audit a criteria document ------------------------


def test_criteria_document_from_empty_to_audited(criteria: Path):
    write_a_criterion(criteria, "Password generation", "16 chars, 3 character classes")
    write_a_criterion(criteria, "Session timeout", "session expires after 30 idle minutes")
    write_a_criterion(
        criteria,
        "Edge: token deleted mid-session",
        "the next call returns 401 and the UI routes to login",
    )
    ok(
        "close",
        criteria,
        "--id",
        "ACC-AUTH-1",
        "--author",
        "@kj",
        "--event",
        "verified in v1.3.0",
        "--evidence",
        "unit suite green",
    )

    assert pm("check", criteria).returncode == 0
    assert pm("check", criteria, "--strict").returncode == 0, (
        "a fully filled criteria doc passes the strict gate"
    )

    out = ok("report", criteria)
    assert "TEST COVERAGE" not in out, "coverage left the report; it is its own command"
    assert "Session timeout" in out, "open criteria are listed"
    assert "1 closed not listed" in out, "closed work is counted, not enumerated"

    cov = ok("coverage", criteria)
    assert "TEST COVERAGE" in cov
    assert "| Category | UNIT | INTEGRATION |" in cov, "only the tags that occur, upper-case"
    assert "| Authentication `AUTH` | 3 | 3 |" in cov, "open and closed items counted alike"


def test_detail_view_carries_every_sub_line(criteria: Path):
    write_a_criterion(criteria, "Session timeout", "session expires after 30 idle minutes")
    ok("relate", criteria, "--id", "ACC-AUTH-1", "--blocked-by", "DEF-LNCH-3")
    out = ok("report", criteria, "--detail")
    assert "freeze clock, idle 31 min" in out, "the test hint is shown verbatim"
    assert "DEF-LNCH-3" in out, "relations are shown"
    assert "@kj added" in out, "the whole log is shown"


def test_category_filter_narrows_every_section(criteria: Path):
    write_a_criterion(criteria, "Password generation", "16 chars")
    ok(
        "add",
        criteria,
        "--category",
        "BRSW",
        "--code",
        "TEST",
        "--name",
        "Branch Switching",
        "--author",
        "@kj",
        "--importance",
        "MEDIUM",
        "--description",
        "Switching between conversation branches",
        "--title",
        "Submenu",
        "--text",
        "a row with >1 branch shows the submenu",
        "--test",
        "seed 2 JSONLs, right-click",
        "--test-tags",
        "e2e",
    )
    out = ok("report", criteria, "--category", "AUTH")
    assert "Password generation" in out
    assert "Submenu" not in out


# --- Workflow: both disciplines in one directory --------------------------


def test_a_directory_reports_both_disciplines(docs: Path, defects: Path, criteria: Path):
    file_a_defect(defects, "token race on relaunch")
    write_a_criterion(criteria, "Session timeout", "session expires after 30 idle minutes")

    out = ok("report", docs)
    assert "token race on relaunch" in out
    assert "Session timeout" in out
    assert "DEFECTS" in out and "ACCEPTANCE" in out.upper()
    assert pm("check", docs).returncode == 0


def test_a_criterion_and_a_defect_cite_each_other_across_files(
    docs: Path, defects: Path, criteria: Path
):
    """Relations are cross-type, and each side is written on its own item."""
    file_a_defect(defects, "token race on relaunch")
    write_a_criterion(
        criteria, "First turn authenticates", "the first turn after a fork is authed"
    )
    ok(
        "relate",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--related",
        "ACC-AUTH-1 - the criterion this breaks",
    )
    ok(
        "relate",
        criteria,
        "--id",
        "ACC-AUTH-1",
        "--related",
        "DEF-LNCH-1 - the defect that breaks it",
    )

    assert "ACC-AUTH-1" in ok("refs", docs, "--id", "DEF-LNCH-1")
    assert "DEF-LNCH-1" in ok("refs", docs, "--id", "ACC-AUTH-1")
    assert pm("check", docs).returncode == 0


# --- The gate -------------------------------------------------------------


def test_check_is_a_gate_not_a_reporter(defects: Path):
    """Non-zero exit on errors is what makes `check` usable in a workflow."""
    file_a_defect(defects, "token race")
    assert pm("check", defects).returncode == 0

    broken = defects.read_text(encoding="utf-8").replace("MAJOR; ", "", 1)
    defects.write_text(broken, encoding="utf-8")
    r = pm("check", defects)
    assert r.returncode != 0
    assert "error" in r.stdout.lower()


def test_strict_promotes_warnings_to_failures(defects: Path):
    """A missing repro line is a warning - the doc is usable, the gate is not clean."""
    ok(
        "add",
        defects,
        "--category",
        "LNCH",
        "--code",
        "TEST",
        "--name",
        "Launch",
        "--author",
        "@kj",
        "--severity",
        "MEDIUM",
        "--description",
        "Cold start",
        "--title",
        "no repro yet",
        "--text",
        "symptom only",
    )
    assert pm("check", defects).returncode == 0, "a warning does not fail the normal gate"
    assert pm("check", defects, "--strict").returncode != 0


def test_a_duplicate_id_is_caught(defects: Path):
    file_a_defect(defects, "token race")
    body = defects.read_text(encoding="utf-8")
    dupe = [ln for ln in body.splitlines() if "`DEF-LNCH-1-" in ln][0]
    defects.write_text(body + "\n" + dupe + "\n", encoding="utf-8")
    r = pm("check", defects)
    assert r.returncode != 0
    assert "DEF-LNCH-1" in r.stdout


def test_forbidden_glyphs_are_rejected(criteria: Path):
    """The format bans em-dashes, unicode arrows and emojis in item text."""
    write_a_criterion(criteria, "Session timeout", "session expires after 30 idle minutes")
    body = criteria.read_text(encoding="utf-8").replace(
        "session expires after 30 idle minutes",
        "session expires — after 30 idle minutes",
    )
    criteria.write_text(body, encoding="utf-8")
    assert pm("check", criteria).returncode != 0


def test_remove_refuses_while_something_still_cites_the_item(docs: Path, defects: Path):
    file_a_defect(defects, "token race")
    file_a_defect(defects, "splash hang")
    ok("relate", defects, "--id", "DEF-LNCH-1", "--related", "DEF-LNCH-2 - same subsystem")

    r = pm("remove", defects, "--id", "DEF-LNCH-2")
    assert r.returncode != 0, "an item something points at cannot be silently deleted"
    assert "DEF-LNCH-2" in defects.read_text(encoding="utf-8")

    assert pm("remove", defects, "--id", "DEF-LNCH-2", "--force").returncode == 0
    r = pm("check", defects)
    assert r.returncode != 0, "a dangling id is an error to fix by hand, never state to reconcile"
    assert "DEF-LNCH-2" in r.stdout and "ERROR" in r.stdout


# --- Workflow: upgrade a legacy document ----------------------------------


LEGACY = textwrap.dedent("""\
    # Acceptance Criteria - Legacy App

    Criteria inherited from the old tracker.

    ## Contents

    - [Authentication](#authentication)

    ## Authentication

    Login and session handling

    - [x] **Password generation** - 16 chars, 3 character classes
      - 2026-06-12 implemented
    - [ ] **Session timeout** - session expires after 30 idle minutes
    """)


def test_upgrade_dry_run_writes_nothing(tmp_path: Path):
    f = tmp_path / "acc-crit-legacy.md"
    f.write_text(LEGACY, encoding="utf-8")
    before = f.read_text(encoding="utf-8")

    r = pm("upgrade", f)
    assert "ACC-" in r.stdout, "the dry run shows the ids it would assign"
    assert f.read_text(encoding="utf-8") == before, "a dry run writes nothing"


def test_upgrade_assigns_ids_signs_the_history_and_drops_the_contents_table(tmp_path: Path):
    f = tmp_path / "acc-crit-legacy.md"
    f.write_text(LEGACY, encoding="utf-8")
    ok("author", f, "--handle", "@kj", "--name", "Konrad Jelen")

    ok("upgrade", f, "--code", "Authentication=AUTH", "--author", "@kj", "--apply")
    body = f.read_text(encoding="utf-8")

    assert "## Contents" not in body, "the hand-kept index is a second store; it goes"
    assert re.search(r"`ACC-AUTH-\d+`", body), "every item carries an id"
    assert "`AUTH`" in body, "the category heading carries its code"
    assert "@kj" in body, "--author signs the inherited, unauthored history"
    assert "- [x]" in body and "- [ ]" in body, "the states survive the rebuild"


# --- Workflow: resolve a merge --------------------------------------------


def test_a_merge_that_duplicated_a_number_is_caught_by_the_gate(defects: Path):
    """Two contributors adding offline both take the same next id."""
    file_a_defect(defects, "token race")
    theirs = defects.read_text(encoding="utf-8").splitlines()
    mine = [ln.replace("token race", "splash hang") for ln in theirs if "`DEF-LNCH-1-" in ln]
    defects.write_text("\n".join(theirs + mine) + "\n", encoding="utf-8")

    r = pm("check", defects)
    assert r.returncode != 0, "the duplicate is the gate's job to catch, not the reader's"
    assert "DEF-LNCH-1" in r.stdout


def test_renumbering_is_never_the_fix_the_tool_offers(defects: Path):
    """There is no renumber command - ids are permanent, so a clash is resolved
    by re-adding one side, which takes the next free number."""
    assert "renumber" not in ok("--help").lower()


# --- Reports the user is shown --------------------------------------------


def test_report_prints_paste_ready_markdown_tables(defects: Path):
    file_a_defect(defects, "token race on relaunch")
    out = ok("report", defects)
    table_rows = [ln for ln in out.splitlines() if ln.startswith("|")]
    assert table_rows, "the report is markdown tables"
    assert any(set(ln) <= set("|-: ") for ln in table_rows), "with a header separator row"


def test_status_filter_narrows_items_but_not_the_summary(defects: Path):
    file_a_defect(defects, "token race")
    file_a_defect(defects, "splash hang")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-2",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "unit suite green",
    )

    out = ok("report", defects, "--status", "closed")
    assert "splash hang" in out, "ITEMS now lists the closed work"
    summary = out[out.index("SUMMARY") : out.index("ITEMS")]
    assert "| Launch `LNCH` | 1 | 1 | 0 | 2 |" in summary, (
        "the summary still shows the whole scope, not the filter"
    )


def restamp(f: Path, item: str, stamp: str, event: str = "added") -> None:
    """Set the stamp on one of an item's log lines. The file is the whole store, so a
    test that needs a particular date writes one into it rather than mocking a clock."""
    lines = f.read_text(encoding="utf-8").splitlines()
    start = next(
        i for i, ln in enumerate(lines) if (f"`{item}`" in ln or f"`{item}-" in ln) and "- [" in ln
    )
    for i in range(start + 1, len(lines)):
        if "- [" in lines[i]:
            break
        if lines[i].strip().startswith("- log: ") and event in lines[i]:
            lines[i] = re.sub(r"- log: \S+", f"- log: {stamp}", lines[i])
            f.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return
    raise AssertionError(f"{item} has no {event!r} log line")


def test_a_severity_ask_is_a_flag_not_a_reading_of_the_file(defects: Path):
    """ "show me the critical defects" has to be one command. The moment the agent reads
    the document and filters inside its answer, the counts stop being computed."""
    file_a_defect(defects, "token race", severity="CRITICAL")
    file_a_defect(defects, "splash flicker", severity="MINOR")

    out = ok("report", defects, "--severity", "CRITICAL")
    assert "token race" in out and "splash flicker" not in out
    assert "1 open / 0 closed" in out, "the counts follow the filter, not the file"
    assert "| Launch `LNCH` | 1 | 0 | 0 | 1 |" in out
    assert "| Launch `LNCH` | 1 | 0 | 0 | 0 | 1 |" in out, "an emptied level reads 0"


def test_the_date_window_reads_the_log_which_is_where_dates_live(defects: Path):
    """filed, closed and updated are three questions about the same item, and all three
    are answered from the log lines - nothing else records a date."""
    file_a_defect(defects, "token race")
    file_a_defect(defects, "splash flicker")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "unit suite green",
    )
    restamp(defects, "DEF-LNCH-1", "2026-05-04T09:00:00Z")
    restamp(defects, "DEF-LNCH-1", "2026-08-26T14:00:00Z", event="closed")
    restamp(defects, "DEF-LNCH-2", "2026-07-21T12:00:00Z")

    filed = ok("report", defects, "--since", "2026-07-01", "--until", "2026-07-31")
    assert "splash flicker" in filed and "token race" not in filed
    assert "filed 2026-07-01 to 2026-07-31" in filed, "the header names the window applied"

    closed = ok("report", defects, "--dates", "closed", "--since", "2026-08-01")
    assert "token race" in closed, "a closed window lists what it found without --status all"
    assert "splash flicker" not in closed, "an open item has no closed date"

    stale = ok("report", defects, "--dates", "updated", "--until", "2026-07-31", "--status", "all")
    assert "splash flicker" in stale and "token race" not in stale


def test_a_reopened_criterion_retires_the_closed_date(criteria: Path):
    write_a_criterion(criteria, "session survives a refresh", "the token is rotated in place")
    ok(
        "close",
        criteria,
        "--id",
        "ACC-AUTH-1",
        "--author",
        "@kj",
        "--event",
        "done",
        "--evidence",
        "unit suite green",
    )
    restamp(criteria, "ACC-AUTH-1", "2026-08-26T14:00:00Z", event="closed")
    ok("reopen", criteria, "--id", "ACC-AUTH-1", "--author", "@kj")

    out = ok("report", criteria, "--dates", "closed", "--since", "2026-08-01")
    assert "session survives a refresh" not in out, "it is open again, so it has no closed date"


def test_a_regressed_defect_keeps_the_closed_date_it_earned(defects: Path):
    """The closure really happened on that day; the regression is a separate item."""
    file_a_defect(defects, "token race")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "unit suite green",
    )
    restamp(defects, "DEF-LNCH-1", "2026-08-26T14:00:00Z", event="closed")
    ok("reopen", defects, "--id", "DEF-LNCH-1", "--author", "@kj")

    out = ok("report", defects, "--dates", "closed", "--since", "2026-08-01")
    assert "`DEF-LNCH-1-TEST`" in out, "the closure stands and keeps its date"
    assert "`DEF-LNCH-1-TEST-1`" not in out, "the open regression has no closed date"


def test_summary_stops_at_the_grid_and_plain_only_drops_the_chrome(defects: Path):
    """A summary and a plain report are different asks: one removes the items, the other
    removes the decoration around them."""
    file_a_defect(defects, "token race")

    brief = ok("report", defects, "--summary")
    assert "SUMMARY" in brief and "1 open / 0 closed" in brief, "the grid and its counts"
    assert "ITEMS" not in brief and "token race" not in brief
    assert "CATEGORIES" not in brief and "TEST COVERAGE" not in brief

    flat = ok("report", defects, "--plain")
    assert "ITEMS" in flat and "token race" in flat, "plain keeps the queue"
    assert "CATEGORIES" not in flat and "TEST COVERAGE" not in flat
    assert "Categories down" not in flat, "no section blurb"
    assert not any(ord(ch) > 0x2500 for ch in flat), "and no icons"


def test_severity_on_a_criteria_document_is_named_not_reported_as_zeros(criteria: Path):
    write_a_criterion(criteria, "session expiry", "idle 30 min ends the session")
    r = pm("report", criteria, "--severity", "CRITICAL")
    assert r.returncode == 0
    assert "skipped" in r.stderr, "severity is a defect attribute; say so"
    assert "SUMMARY" not in r.stdout, "and print no grid of zeros"


def test_a_malformed_date_is_refused_rather_than_guessed(defects: Path):
    file_a_defect(defects, "token race")
    r = pm("report", defects, "--since", "2026-8-1")
    assert r.returncode != 0
    assert "YYYY-MM-DD" in r.stderr + r.stdout


def test_neither_discipline_closes_without_evidence(defects: Path, criteria: Path):
    """A closure with no proof is a claim, so the CLI refuses it on both documents and
    the item is left exactly as it was."""
    file_a_defect(defects, "token race")
    write_a_criterion(criteria, "session expiry", "idle 30 min ends the session")

    for f, item in ((defects, "DEF-LNCH-1"), (criteria, "ACC-AUTH-1")):
        r = pm("close", f, "--id", item, "--author", "@kj", "--event", "done")
        assert r.returncode != 0, f"{item} closed with no evidence"
        assert "--evidence" in r.stderr
        assert f"- [ ] `{item}" in f.read_text(encoding="utf-8"), "and nothing changed"

    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "test_fork_token green on build 412",
    )
    ok(
        "close",
        criteria,
        "--id",
        "ACC-AUTH-1",
        "--author",
        "@kj",
        "--event",
        "met",
        "--evidence",
        "frozen clock, idle 31 min, 401 observed",
    )

    for f in (defects, criteria):
        assert pm("check", f, "--strict").returncode == 0, "a proven closure passes the gate"

    out = ok("report", defects, "--status", "closed")
    assert "Evidence" in out and "build 412" in out, "the proof is in the report"


def test_a_criterion_proven_then_reopened_gives_the_evidence_back_to_the_log(criteria: Path):
    write_a_criterion(criteria, "session survives a refresh", "the token is rotated in place")
    ok(
        "close",
        criteria,
        "--id",
        "ACC-AUTH-1",
        "--author",
        "@kj",
        "--event",
        "done",
        "--evidence",
        "test_refresh green on build 412",
    )
    ok("reopen", criteria, "--id", "ACC-AUTH-1", "--author", "@kj", "--event", "not done")

    body = criteria.read_text(encoding="utf-8")
    assert "- evidence:" not in body, "an open item carries no proof of being done"
    assert "evidence retired: test_refresh green on build 412" in body
    assert pm("check", criteria, "--strict").returncode == 0


def test_reopening_a_defect_files_a_numbered_regression(defects: Path):
    """A proven fix that broke again is a new open item, not a reversal of the old one."""
    file_a_defect(defects, "token race")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "test_fork_token green on build 412",
    )
    out = ok(
        "reopen", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--event", "came back on 470"
    )

    assert "DEF-LNCH-1-TEST-1" in out, "the command names the item it minted"
    body = defects.read_text(encoding="utf-8")
    assert "- [x] `DEF-LNCH-1-TEST`" in body, "the parent closure stands"
    assert "- evidence: test_fork_token green on build 412" in body, "proven when it was made"
    assert "- [ ] `DEF-LNCH-1-TEST-1`" in body, "the regression is its own open item"
    assert "regressed as DEF-LNCH-1-TEST-1" in body, "the parent records where it went"
    assert "regression of DEF-LNCH-1-TEST: came back on 470" in body, "the child names its parent"
    assert pm("check", defects).returncode == 0


def test_the_report_says_how_regressive_the_system_is(defects: Path):
    """Counting regressions is the reason the derived ids exist."""
    file_a_defect(defects, "token race")
    file_a_defect(defects, "cold start hangs")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "green on 412",
    )
    ok("reopen", defects, "--id", "DEF-LNCH-1", "--author", "@kj")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-1-TEST-1",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "green on 470",
    )
    ok("reopen", defects, "--id", "DEF-LNCH-1-TEST-1", "--author", "@kj")
    ok(
        "close",
        defects,
        "--id",
        "DEF-LNCH-2",
        "--author",
        "@kj",
        "--event",
        "fixed",
        "--evidence",
        "green on 480",
    )
    ok("reopen", defects, "--id", "DEF-LNCH-2", "--author", "@kj")

    assert "3 regressions across 2 defects" in ok("report", defects, "--status", "all")
    assert "3 regressions across 2 defects" in ok(
        "report", defects, "--summary", "--status", "all"
    )
    body = defects.read_text(encoding="utf-8")
    assert "`DEF-LNCH-1-TEST-2`" in body and "DEF-LNCH-1-TEST-1-1" not in body, (
        "ordinals stay flat"
    )


def test_upgrade_names_the_closed_items_that_carry_no_evidence(docs: Path):
    """A legacy tracker closed everything without proof. upgrade cannot invent it, so it
    says how many need one rather than fabricating a line."""
    f = docs / "defects-legacy.md"
    f.write_text(
        "# Defects - Legacy\n\n## Launch\n\nCold start\n\n"
        "- [x] **old bug** - MAJOR; fixed long ago\n"
        "  - log: 2026-01-02T00:00:00Z @kj closed: fixed\n\n"
        "## Authors\n\n- `@kj` Konrad Jelen\n",
        encoding="utf-8",
    )
    r = pm("upgrade", f)
    assert r.returncode == 0
    assert "1 closed item(s) carry no evidence" in r.stderr


@pytest.mark.parametrize(
    "name, header, why, levels, level",
    [
        (
            "defects-legacy.md",
            "# Defects - Legacy",
            "not triaged",
            "CRITICAL|MAJOR|MEDIUM|MINOR",
            "MAJOR",
        ),
        (
            "acc-crit-legacy.md",
            "# Acceptance Criteria - Legacy",
            "not rated",
            "CRITICAL|HIGH|MEDIUM|LOW",
            "HIGH",
        ),
    ],
)
def test_the_upgrade_level_hint_runs_as_printed(docs: Path, name, header, why, levels, level):
    """DEF-PMGT-85-HINT-AUTHOR: an agent runs the 'not triaged' / 'not rated' HINT as
    printed, with only the placeholders filled; edit must accept it, --author included."""
    f = docs / name
    f.write_text(
        f"{header}\n\n## Launch\n\nCold start\n\n"
        "- [ ] **token race** - symptom\n"
        "  - log: 2026-06-12T00:00:00Z @kj filed\n\n"
        "## Authors\n\n- `@kj` Konrad Jelen\n",
        encoding="utf-8",
    )
    r = pm("upgrade", f, "--author", "@kj", "--apply")
    assert r.returncode == 0, r.stderr
    # the check summary after upgrade names the same item; the HINT line is the command
    (hint,) = [ln for ln in r.stderr.splitlines() if ln.startswith("HINT") and why in ln]
    cmd = hint.split("run: pm-tools ", 1)[1].replace(levels, level).replace("@xx", "@kj")
    r = pm(*cmd.split())
    assert r.returncode == 0, r.stderr
    assert f"**token race** - {level}; symptom" in f.read_text(encoding="utf-8")
    assert pm("check", f).returncode == 0, "the hinted command clears the check error"


def test_list_categories_is_the_derived_index(defects: Path):
    file_a_defect(defects, "token race", category="LNCH")
    ok(
        "add",
        defects,
        "--category",
        "AUTH",
        "--code",
        "TEST",
        "--name",
        "Authentication",
        "--author",
        "@kj",
        "--severity",
        "MINOR",
        "--description",
        "Login",
        "--title",
        "stale avatar",
        "--text",
        "symptom",
        "--repro",
        "log in twice",
    )
    out = ok("list-categories", defects)
    assert "LNCH" in out and "AUTH" in out
    assert "Launch" in out and "Authentication" in out


# --- Ad-hoc tables --------------------------------------------------------


def test_an_open_defects_ask_is_a_filtered_report_not_a_reading(defects: Path):
    file_a_defect(defects, "token race", "MAJOR")
    file_a_defect(defects, "crash on boot", "CRITICAL")
    ok("close", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--evidence", "clean on 412")
    out = ok("report", defects, "--status", "open", "--plain")
    assert "(open)" in out
    assert "`DEF-LNCH-2-TEST`" in out and "`DEF-LNCH-1-TEST`" not in out
    assert "1 closed not listed" in out
    assert "| Launch `LNCH` | 1 | 1 | 0 | 2 |" in out  # plain counts, 0 allowed
    assert "| Launch `LNCH` | 1 | 0 | 0 | 0 | 1 |" in out
    assert "Cells are" not in out and "open/closed" not in out  # the legend is gone


def test_a_question_no_report_answers_becomes_a_pivot(defects: Path):
    ok("author", defects, "--handle", "@mb", "--name", "M B")
    file_a_defect(defects, "token race", "MAJOR")
    file_a_defect(defects, "crash on boot", "CRITICAL")
    ok(
        "add",
        defects,
        "--category",
        "LNCH",
        "--code",
        "TEST",
        "--author",
        "@mb",
        "--severity",
        "MINOR",
        "--title",
        "typo",
        "--text",
        "in the splash",
        "--repro",
        "boot",
    )
    # who owns what, by severity - not a shipped report, one pivot away
    out = ok("pivot", defects, "--rows", "author", "--cols", "severity")
    lines = [ln for ln in out.splitlines() if ln.startswith("|")]
    assert lines[0] == "| Author | CRITICAL | MAJOR | MINOR | Total |"
    assert lines[2] == "| @kj | 1 | 1 | - | 2 |"
    assert lines[3] == "| @mb | - | - | 1 | 1 |"
    assert lines[4] == "| **Total** | 1 | 1 | 1 | **3** |"


def test_the_list_table_takes_a_descending_sort_in_the_equals_form(defects: Path):
    file_a_defect(defects, "token race", "MAJOR")
    file_a_defect(defects, "crash on boot", "CRITICAL")
    out = ok("list", defects, "--columns", "id,severity", "--sort=-severity")
    ids = [ln.split("|")[1].strip() for ln in out.splitlines() if ln.startswith("| `")]
    assert ids == ["`DEF-LNCH-1-TEST`", "`DEF-LNCH-2-TEST`"]
    r = pm("list", defects, "--sort", "-severity")  # the bare form reads as a flag
    assert r.returncode != 0 and "expected one argument" in r.stderr


# --- Soft lock ------------------------------------------------------------


def test_a_soft_lock_signals_who_is_working_and_never_blocks_anyone(defects: Path):
    """ACC-PMLOCK-64..68 end to end: @kj locks, @xy logs and is warned but lands the
    line, an expired lock is swept by the next write, close clears the lock it finds,
    unlock --all clears the rest. Fails without the change on the first `ok("lock", ..)`,
    since the command does not exist."""
    import datetime as dt

    ok("author", defects, "--handle", "@xy", "--name", "X Y")
    file_a_defect(defects, "token race")  # DEF-LNCH-1
    file_a_defect(defects, "splash hang")  # DEF-LNCH-2
    file_a_defect(defects, "misaligned button", "MINOR")  # DEF-LNCH-3

    # pick it up: 24 hours, a note, no log line
    ok("lock", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--note", "bisecting the fork")
    body = defects.read_text(encoding="utf-8")
    (until,) = re.findall(r"- lock: (\S+) @kj bisecting the fork", body)
    assert body.count("  - log:") == 3, "locking is not an event"
    out = ok("report", defects, "--plain")
    assert f"wip @kj until {until}" in out and "| Worked on |" in out
    assert "| **Total** | 3 | 1 | 0 | 0 | 3 |" in out
    assert "| **Total** | 0 | 2 | 0 | 1 | 3 |" in out
    assert ok("list", defects, "--locked-by", "@kj", "--columns", "id,lock").count("`DEF-") == 1

    # a second author writes: warned on stderr, exit 0, the line lands
    r = pm("log", defects, "--id", "DEF-LNCH-1", "--author", "@xy", "--event", "attempted: retry")
    assert r.returncode == 0
    assert r.stderr.count("\n") == 1 and f"locked by @kj until {until}" in r.stderr
    assert "@xy attempted: retry" in defects.read_text(encoding="utf-8")

    # an expired lock survives reads and check, and the next write sweeps it
    past = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    ok("lock", defects, "--id", "DEF-LNCH-2", "--author", "@xy", "--until", past)
    r = pm("check", defects)
    assert r.returncode == 0
    assert f"lock by @xy expired {past} without closure, cleared on the next write" in r.stdout
    assert f"- lock: {past} @xy" in defects.read_text(encoding="utf-8"), "check is read-only"
    assert "`DEF-LNCH-2-TEST`" not in ok("list", defects, "--locked"), "expired is not active"
    r = pm("log", defects, "--id", "DEF-LNCH-3", "--author", "@kj", "--event", "looked")
    assert r.returncode == 0 and r.stderr.count("\n") == 1, "named once, before the write"
    assert f"DEF-LNCH-2-TEST lock by @xy expired {past} without closure" in r.stderr
    assert f"- lock: {past}" not in defects.read_text(encoding="utf-8")

    # close clears the lock it finds, whoever holds it
    r = pm("close", defects, "--id", "DEF-LNCH-1", "--author", "@xy", "--evidence", "green on 412")
    assert r.returncode == 0 and "locked by @kj" in r.stderr
    body = defects.read_text(encoding="utf-8")
    assert "- [x] `DEF-LNCH-1-TEST`" in body and "- lock:" not in body
    r = pm("lock", defects, "--id", "DEF-LNCH-1", "--author", "@kj")
    assert r.returncode == 1 and "closed" in r.stderr, "the one refusal: a finished item"

    # unlock --all: a foreign active lock is named once and cleared anyway
    ok("lock", defects, "--id", "DEF-LNCH-2", "--author", "@xy")
    ok("lock", defects, "--id", "DEF-LNCH-3", "--author", "@kj")
    r = pm("unlock", defects, "--author", "@kj", "--all")
    assert r.returncode == 0 and "2 lock(s) cleared" in r.stdout
    assert r.stderr.count("\n") == 1 and "DEF-LNCH-2-TEST was locked by @xy" in r.stderr
    body = defects.read_text(encoding="utf-8")
    assert "- lock:" not in body and body.count("  - log:") == 6
    assert "Worked on" not in ok("report", defects, "--plain")
    assert pm("check", defects).returncode == 0


def test_a_second_agent_is_told_who_is_on_what_and_takes_the_item_over(defects: Path):
    """ACC-PMLOCK-70 and 71 end to end: @kj picks an item up, @xy reads the queue and is
    told before choosing anything, takes the lock over and is told that is a transfer,
    and @kj reads the same queue back. Fails without the change on the first stderr
    assertion, since a read says nothing about who is working."""
    ok("author", defects, "--handle", "@xy", "--name", "X Y")
    file_a_defect(defects, "token race")  # DEF-LNCH-1
    file_a_defect(defects, "splash hang")  # DEF-LNCH-2

    r = pm("list", defects)
    assert r.returncode == 0 and r.stderr == "", "nothing locked, nothing announced"
    ok("lock", defects, "--id", "DEF-LNCH-1", "--author", "@kj", "--note", "bisecting the fork")
    (until,) = re.findall(r"- lock: (\S+) @kj", defects.read_text(encoding="utf-8"))

    # @xy reads the queue before choosing an item, and the read says who is on what
    r = pm("report", defects, "--plain")
    assert r.returncode == 0
    assert r.stderr == f"1 item(s) currently worked on: DEF-LNCH-1-TEST by @kj until {until}\n"
    assert f"wip @kj until {until}" in r.stdout, "the table itself is unchanged"

    # @xy takes it anyway: named as a transfer, and the item keeps the previous holder
    r = pm("lock", defects, "--id", "DEF-LNCH-1", "--author", "@xy")
    assert r.returncode == 0, "a transfer is never refused"
    assert r.stderr == (
        f"TRANSFER: DEF-LNCH-1-TEST was locked by @kj until {until} - "
        f"you are taking it over; ask @kj\n"
    )
    body = defects.read_text(encoding="utf-8")
    assert re.search(r"- lock: \S+ @xy taken over from @kj", body)
    assert body.count("  - log:") == 2, "neither the lock nor the transfer is an event"

    # @kj reads the same queue later and finds @xy on it
    r = pm("list", defects, "--columns", "id,lock")
    assert r.returncode == 0 and "currently worked on: DEF-LNCH-1-TEST by @xy" in r.stderr
    assert pm("check", defects).returncode == 0


# --- overrides: one link on both items, and no cycles ------------------------------


def test_an_override_runs_across_both_trackers_and_the_newest_link_holds(
    defects: Path, criteria: Path, docs: Path
):
    """The walk an agent runs when a defect shows a criterion wrong and the criterion
    is later restated: each link lands on both items, in both files, and the link that
    would close a cycle replaces the older one instead of being refused."""
    write_a_criterion(criteria, "Session timeout", "session expires after 30 idle minutes")
    file_a_defect(defects, "sessions die during an upload")
    out = ok(
        "relate", defects, "--id", "DEF-LNCH-1", "--overrides", "ACC-AUTH-1 - 30 min kills uploads"
    )
    assert "DEF-LNCH-1-TEST overrides: ACC-AUTH-1-TEST - 30 min kills uploads" in out
    assert "ACC-AUTH-1-TEST overridden-by: DEF-LNCH-1-TEST" in out, (
        "the other tracker got its line"
    )
    r = pm("check", docs)
    assert r.returncode == 0, r.stdout
    assert "warn  overridden-by DEF-LNCH-1-TEST but still open" in r.stdout
    assert pm("check", docs, "--strict").returncode != 0, "an open overridden item is a warning"

    # the criterion is restated and overrides the defect back
    before = defects.read_text(encoding="utf-8"), criteria.read_text(encoding="utf-8")
    r = pm("relate", criteria, "--id", "ACC-AUTH-1", "--overrides", "DEF-LNCH-1")
    assert r.returncode != 0 and "closes a cycle" in r.stderr and "--author" in r.stderr
    assert (defects.read_text(encoding="utf-8"), criteria.read_text(encoding="utf-8")) == before
    ok("relate", criteria, "--id", "ACC-AUTH-1", "--overrides", "DEF-LNCH-1", "--author", "@kj")

    rows = ok("list", docs, "--status", "all", "--columns", "id,overrides,overridden-by")
    assert "| `ACC-AUTH-1-TEST` | `DEF-LNCH-1-TEST` | - |" in rows
    assert "| `DEF-LNCH-1-TEST` | - | `ACC-AUTH-1-TEST` |" in rows
    body = defects.read_text(encoding="utf-8")
    assert "- overrides: ACC-AUTH-1" not in body
    assert re.search(
        r"- log: \S+ @kj overrides ACC-AUTH-1-TEST removed, line read "
        r'"ACC-AUTH-1-TEST - 30 min kills uploads" - cycle with newer link '
        r"ACC-AUTH-1-TEST overrides DEF-LNCH-1-TEST",
        body,
    ), "the removed link and its wording survive in the log"
    r = pm("check", docs)
    assert r.returncode == 0 and "ERROR" not in r.stdout
    # the shape the reports reference names for this question
    cols = "id,title,status,overridden-by"
    out = ok("list", docs, "--status", "all", "--columns", cols, "--sort=overridden-by")
    assert "Overridden by" in out


def test_the_override_link_is_documented_where_the_agent_reads_it():
    """The rule changes what an agent does with a contradicted item - file a new one
    and link it, never rewrite the old one - so it is stated in the procedures the
    agent follows, in the references, and in --help."""
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    skill = (plugin / "skills/project-management/SKILL.md").read_text(encoding="utf-8")
    assert "references/relations.md" in skill and "- overrides: <ID>" in skill
    relations = plugin / "skills/project-management/references/relations.md"
    for rule in (
        "An override is written on both items",
        "the newest link holds",
        "--overridden-by",
    ):
        assert rule in relations.read_text(encoding="utf-8"), rule
    for name in (
        "README.md",
        "skills/acc-crit/SKILL.md",
        "skills/defect/SKILL.md",
        "skills/project-management/references/acceptance-criteria.md",
        "skills/project-management/references/defect-tracking.md",
    ):
        assert "--overrides" in (plugin / name).read_text(encoding="utf-8"), name
    reports = (plugin / "skills/project-management/references/reports.md").read_text(
        encoding="utf-8"
    )
    assert "blockers overrides overridden-by lock" in reports
    helped = ok("relate", "--help")
    assert "--overrides" in helped and "--overridden-by" in helped
    assert "overrides" in ok("--help")


def test_no_plugin_skill_file_is_named_like_a_tracker():
    """DEF-PMGT-32. The defects reference was named defects.md, so pm-tools read it as
    a tracker (check failed it with 9 errors) and the edit guard treated the plugin's
    own documentation as a tracker."""
    plugins = Path(__file__).parent.parent / "plugins"
    named = [p for g in ("acc-crit*.md", "defects*.md") for p in plugins.glob(f"*/skills/**/{g}")]
    assert named == []


# --- Item codes: a base id is written in full --------------------------------------


def line_of(f: Path, text: str) -> int:
    """The 1-based number of the first line of f holding text."""
    return next(
        n for n, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if text in ln
    )


def test_check_names_the_full_id_for_a_base_id_typed_into_an_item(
    docs: Path, defects: Path, criteria: Path
):
    """The ids an agent types through add, log, attach and close: a base id in a
    criterion body and in an evidence line is named in full; one in a log event, in an
    attachment path or in a path in the text is not, nor is an id naming no item. The
    warnings leave the gate passing."""
    file_a_defect(defects, "token race on relaunch", code="TOKEN")  # DEF-LNCH-1-TOKEN
    file_a_defect(defects, "splash hang", code="SPLASH")  # DEF-LNCH-2-SPLASH
    write_a_criterion(
        criteria, "Session timeout", "expires after 30 idle minutes; DEF-LNCH-1 broke it"
    )
    ok("log", defects, "--id", "DEF-LNCH-2", "--author", "@kj", "--event", "races DEF-LNCH-1")
    shot = docs / "shots" / "DEF-LNCH-1-crash.png"
    shot.parent.mkdir()
    shot.write_bytes(b"png")
    ok("attach", defects, "--id", "DEF-LNCH-2", "--path", shot, "--author", "@kj")
    evidence = "DEF-LNCH-1 repro passes; docs/defects/DEF-LNCH-1-notes.md; DEF-NOPE-999 aside"
    ok("close", defects, "--id", "DEF-LNCH-2", "--author", "@kj", "--evidence", evidence)

    r = pm("check", docs)
    assert r.returncode == 0, r.stdout
    hint = "warn  DEF-LNCH-1 has no code; write DEF-LNCH-1-TOKEN"
    assert re.findall(r"^\S+:\d+: warn  \S+ has no code; .*$", r.stdout, re.M) == [
        f"{criteria}:{line_of(criteria, 'DEF-LNCH-1 broke it')}: {hint}",
        f"{defects}:{line_of(defects, '- evidence:')}: {hint}",
    ]
    assert pm("check", docs, "--strict").returncode != 0


def test_relate_writes_the_full_id_for_every_link_kind(docs: Path, defects: Path, criteria: Path):
    """relate given a base id writes the full id it names and says which code it added,
    across both trackers; a full id is written as typed and the mirror line of an
    override is the full id. check then has nothing to name."""
    file_a_defect(defects, "token race on relaunch", code="TOKEN")  # DEF-LNCH-1-TOKEN
    file_a_defect(defects, "splash hang", code="SPLASH")  # DEF-LNCH-2-SPLASH
    write_a_criterion(criteria, "Session timeout", "expires after 30 idle min", code="IDLE")
    write_a_criterion(criteria, "Password length", "16 characters", code="LENGTH")
    for f, item, kind, value, written, added in (
        (
            defects,
            "DEF-LNCH-1",
            "related",
            "DEF-LNCH-2 - same boot path",
            "DEF-LNCH-2-SPLASH - same boot path",
            "DEF-LNCH-2 -> DEF-LNCH-2-SPLASH, added code SPLASH",
        ),
        (
            defects,
            "DEF-LNCH-1",
            "blocked-by",
            "ACC-AUTH-1",
            "ACC-AUTH-1-IDLE",
            "ACC-AUTH-1 -> ACC-AUTH-1-IDLE, added code IDLE",
        ),
        (
            defects,
            "DEF-LNCH-2",
            "overrides",
            "ACC-AUTH-2 - 20 chars since 2.0",
            "ACC-AUTH-2-LENGTH - 20 chars since 2.0",
            "ACC-AUTH-2 -> ACC-AUTH-2-LENGTH, added code LENGTH",
        ),
        (
            criteria,
            "ACC-AUTH-1",
            "overridden-by",
            "DEF-LNCH-2",
            "DEF-LNCH-2-SPLASH",
            "DEF-LNCH-2 -> DEF-LNCH-2-SPLASH, added code SPLASH",
        ),
    ):
        out = ok("relate", f, "--id", item, f"--{kind}", value)
        assert f"- {kind}: {written}\n" in f.read_text(encoding="utf-8"), kind
        assert f"{kind}: {added}" in out, kind
    # ACC-AUTH-2 carries the mirror of the overrides call, DEF-LNCH-2 that of overridden-by
    assert criteria.read_text(encoding="utf-8").count("- overridden-by: DEF-LNCH-2-SPLASH\n") == 2
    assert "- overrides: ACC-AUTH-1-IDLE\n" in defects.read_text(encoding="utf-8")

    out = ok("relate", criteria, "--id", "ACC-AUTH-2", "--related", "DEF-LNCH-1-TOKEN - in full")
    assert "- related: DEF-LNCH-1-TOKEN - in full\n" in criteria.read_text(encoding="utf-8")
    assert "added code" not in out
    r = pm("check", docs)
    assert r.returncode == 0, r.stdout
    assert "has no code" not in r.stdout


# --- Workflow: tracker and category logs (ACC-PMLOG) ----------------------


RECORD = r"- log: \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z @kj "


def test_category_changes_land_in_the_category_log_and_describe_keeps_it(
    criteria: Path, tmp_path: Path
):
    """ACC-PMLOG-208, 209, 212-216, 219, 220: add records the category it creates, each
    describe records what it replaced, a refused describe writes nothing, and the
    prose above the category log is the description."""
    write_a_criterion(criteria, "idle timeout", "session expires after 30 idle minutes")
    write_a_criterion(criteria, "lockout", "five failures lock the account")
    assert criteria.read_text(encoding="utf-8").count("category created") == 1
    ok("describe", criteria, "--category", "AUTH", "--author", "@kj", "--text", "Login")
    before = criteria.read_text(encoding="utf-8")
    forged = tmp_path / "forged.md"
    forged.write_text("Login.\n\n- log: 2026-10-23T05:16:55Z @kj forged\n", encoding="utf-8")
    for args in (
        ("--text", "x"),
        ("--author", "@zz", "--text", "x"),
        ("--author", "@kj", "--text-file", forged),
    ):
        r = pm("describe", criteria, "--category", "AUTH", *args)
        assert r.returncode != 0, args
        assert criteria.read_text(encoding="utf-8") == before, args
    prose = tmp_path / "prose.md"
    prose.write_text("Login and sessions.\n\nPasswords are out of scope.\n", encoding="utf-8")
    ok("describe", criteria, "--category", "AUTH", "--author", "@kj", "--text-file", prose)
    body = criteria.read_text(encoding="utf-8")
    assert re.search(
        r"## Authentication `AUTH`\n\nLogin and sessions\.\n\nPasswords are out of scope\.\n\n"
        + RECORD
        + r"category created\n"
        + RECORD
        + r'description "Login, session lifetime and password handling" -> "Login"\n'
        + RECORD
        + r"prose block replaced, 1 line\(s\) -> 3 line\(s\)\n\n"
        + r"- \[ \] `ACC-AUTH-1-TEST`",
        body,
    ), body
    doc = json.loads(ok("list-categories", criteria, "--json"))
    assert doc[0]["categories"][0]["description"] == "Login and sessions."
    assert pm("check", criteria).returncode == 0


LEGACY_UNCODED = textwrap.dedent("""\
    # Defects - Legacy App

    Defects inherited from the old tracker.

    ## Launch

    Cold start

    - [ ] **token race** - MAJOR; auth token empty on the first turn
      - repro: fork under load
      - test-tags: unit
      - 2026-06-12 filed
    - [ ] **splash hang** - MINOR; splash never clears
      - repro: cold cache
      - test-tags: unit
      - 2026-06-13 filed
    """)


def test_tracker_wide_changes_land_in_the_tracker_log_once(docs: Path):
    """ACC-PMLOG-207, 217, 218, 221: upgrade and migrate-codes each append one tracker
    record in time order, and a rerun that changes nothing writes nothing."""
    f = docs / "defects-legacy.md"
    f.write_text(LEGACY_UNCODED, encoding="utf-8")
    ok("author", f, "--handle", "@kj", "--name", "Konrad Jelen")
    ok("upgrade", f, "--author", "@kj", "--apply")
    once = f.read_text(encoding="utf-8")
    ok("upgrade", f, "--author", "@kj", "--apply")
    assert f.read_text(encoding="utf-8") == once, "a current file gains no record"
    mapping = docs / "codes.map"
    mapping.write_text("DEF-LAUNCH-1 TOKEN\nDEF-LAUNCH-2 SPLASH\n", encoding="utf-8")
    ok("migrate-codes", f, "--map", mapping, "--author", "@kj")
    coded = f.read_text(encoding="utf-8")
    ok("migrate-codes", f, "--map", mapping, "--author", "@kj")
    assert f.read_text(encoding="utf-8") == coded, "nothing coded, nothing recorded"
    assert re.search(
        r"Defects inherited from the old tracker\.\n\n"
        + RECORD
        + r"upgraded\n"
        + RECORD
        + r"coded 2 item\(s\) from codes\.map\n\n## Authors",
        coded,
    ), coded
    assert coded.count("@kj coded TOKEN") == 1 and coded.count("@kj coded SPLASH") == 1
    assert pm("check", docs).returncode == 0


def test_check_fails_on_a_malformed_tracker_or_category_log_line(defects: Path):
    """ACC-PMLOG-209, 210, 211: a bad stamp or an unrostered handle on a tracker or a
    category log line is the error an item log line gets; log lines are never the
    description."""
    file_a_defect(defects, "token race")
    body = defects.read_text(encoding="utf-8")
    body = body.replace(
        "Defects for the app.\n",
        "Defects for the app.\n\n"
        "- log: 2026-10-23 @kj upgraded\n"
        "- log: 2026-10-23T05:16:55Z @zz upgraded\n",
        1,
    )
    body = body.replace(
        "Cold start and the first turn after a fork\n\n",
        "- log: soon @kj described\n- log: 2026-10-23T05:16:55Z @zz described\n",
        1,
    )
    defects.write_text(body, encoding="utf-8")
    r = pm("check", defects)
    assert r.returncode == 1
    errors = [ln.split(": ERROR ", 1)[1] for ln in r.stdout.splitlines() if ": ERROR " in ln]
    assert sorted(errors) == sorted(
        [
            "log: stamp is date only; run upgrade; use ISO 8601 UTC, YYYY-MM-DDTHH:MM:SSZ",
            "log: stamp is malformed; use ISO 8601 UTC, YYYY-MM-DDTHH:MM:SSZ",
            "@zz is not on the ## Authors roster",
            "@zz is not on the ## Authors roster",
        ]
    ), r.stdout
    assert "category LNCH has no description line" in r.stdout


def test_check_passes_a_log_prose_bullet_and_still_fails_a_bad_record(defects: Path):
    """DEF-PMGT-83-PROSE-LOG: a `- log:` prose bullet in the preamble and in a category
    note, which 1.8.24 check accepted, passes; a record with a bad stamp beside it is
    still the error (ACC-PMLOG-210)."""
    file_a_defect(defects, "token race")
    note = "- log: lines are append-only and authored"
    body = defects.read_text(encoding="utf-8")
    body = body.replace("Defects for the app.\n", f"Defects for the app.\n\n{note}\n", 1)
    desc = "Cold start and the first turn after a fork\n\n"
    body = body.replace(desc, f"{desc}{note}\n\n", 1)
    defects.write_text(body, encoding="utf-8")
    r = pm("check", defects)
    assert r.returncode == 0 and ": ERROR " not in r.stdout, r.stdout
    bad = "- log: soon @kj upgraded"
    defects.write_text(body.replace(f"{note}\n", f"{note}\n{bad}\n", 1), encoding="utf-8")
    r = pm("check", defects)
    assert r.returncode == 1
    assert [ln for ln in r.stdout.splitlines() if ": ERROR " in ln] == [
        f"{defects}:{line_of(defects, bad)}: ERROR "
        "log: stamp is malformed; use ISO 8601 UTC, YYYY-MM-DDTHH:MM:SSZ"
    ], r.stdout


def test_a_forbidden_glyph_in_describe_or_rename_category_text_is_refused(defects: Path):
    """DEF-PMGT-84-RECORD-GLYPH: an en or em dash in describe --text or rename-category
    --name would be copied into an append-only record; the CLI refuses it, names the
    glyph, writes nothing, and check still passes."""
    file_a_defect(defects, "token race")
    before = defects.read_text(encoding="utf-8")
    for argv, flag, cp in [
        (["describe", "--category", "LNCH", "--text", "Launch – faults"], "--text", 0x2013),
        (
            ["rename-category", "--category", "LNCH", "--to", "BOOT", "--name", "Boot — up"],
            "--name",
            0x2014,
        ),
    ]:
        r = pm(argv[0], defects, *argv[1:], "--author", "@kj")
        assert r.returncode == 2, (r.stdout, r.stderr)
        assert f"argument {flag}: forbidden glyph en/em dash U+{cp:04X}" in r.stderr, r.stderr
        assert defects.read_text(encoding="utf-8") == before
    r = pm("check", defects)
    assert r.returncode == 0 and ": ERROR " not in r.stdout, r.stdout


def test_relate_refuses_a_glyph_and_unrelate_writes_one_it_copies_as_an_escape(defects: Path):
    """DEF-PMGT-84-RECORD-GLYPH-1: a glyph typed into any of relate's four relation
    arguments is refused, named, with nothing written; a relation line that already
    holds one is copied into unrelate's record as U+XXXX, and check passes."""
    file_a_defect(defects, "token race")
    file_a_defect(defects, "peer race", code="PEER")
    before = defects.read_text(encoding="utf-8")
    for flag in ("--related", "--blocked-by", "--overrides", "--overridden-by"):
        r = pm("relate", defects, "--id", "DEF-LNCH-1", flag, "DEF-LNCH-2 — flaky")
        assert r.returncode == 2, (r.stdout, r.stderr)
        assert f"argument {flag}: forbidden glyph en/em dash U+2014" in r.stderr, r.stderr
        assert defects.read_text(encoding="utf-8") == before
    hand = before.replace("  - repro:", "  - related: DEF-LNCH-2-PEER — flaky\n  - repro:", 1)
    defects.write_text(hand, encoding="utf-8")
    ok("unrelate", defects, "--id", "DEF-LNCH-1", "--related", "DEF-LNCH-2", "--author", "@kj")
    body = defects.read_text(encoding="utf-8")
    assert "—" not in body
    assert 'removed, line read "DEF-LNCH-2-PEER U+2014 flaky"' in body, body
    r = pm("check", defects)
    assert r.returncode == 0 and ": ERROR " not in r.stdout, r.stdout


@pytest.mark.parametrize(
    "old, new, argv, record",
    [
        (
            "Cold start and the first turn after a fork",
            "Cold start – the first turn after a fork",
            ["describe", "--category", "LNCH", "--text", "Cold start"],
            'description "Cold start U+2013 the first turn after a fork" -> "Cold start"',
        ),
        (
            "**token race**",
            "**token – race**",
            ["edit", "--id", "DEF-LNCH-1", "--title", "token race"],
            'edited title "token U+2013 race" -> "token race"',
        ),
        (
            "## Launch `LNCH`",
            "## Launch – app `LNCH`",
            ["rename-category", "--category", "LNCH", "--to", "BOOT", "--name", "Boot"],
            'renamed category "LNCH" -> "BOOT", name "Launch U+2013 app" -> "Boot"',
        ),
    ],
    ids=["describe", "edit", "rename-category-name"],
)
def test_the_command_that_clears_a_glyph_error_leaves_check_clean(
    defects: Path, old: str, new: str, argv: list, record: str
):
    """DEF-PMGT-84-RECORD-GLYPH-1: describe, edit and rename-category --name copy the
    old value, which no oneline refused, into an append-only record; the CLI writes its
    glyph as U+XXXX, so clearing the glyph error leaves check at exit 0."""
    file_a_defect(defects, "token race")
    defects.write_text(defects.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    assert pm("check", defects).returncode == 1
    ok(argv[0], defects, *argv[1:], "--author", "@kj")
    body = defects.read_text(encoding="utf-8")
    assert "–" not in body and record in body, body
    r = pm("check", defects)
    assert r.returncode == 0 and ": ERROR " not in r.stdout, r.stdout


def test_the_preamble_log_lines_are_the_tracker_log_in_file_order(defects: Path):
    """ACC-PMLOG-207: hand-written log lines between the title prose and the first `##`
    heading are the tracker log: check validates each at its own line, in file order,
    and the next tracker record goes after the last of them."""
    file_a_defect(defects, "token race")
    first = "- log: 2026-10-01T10:00:00Z @zz upgraded"
    second = "- log: 2026-10-02T10:00:00Z @yy coded 1 item(s) from codes.map"
    body = defects.read_text(encoding="utf-8")
    body = body.replace(
        "Defects for the app.\n", f"Defects for the app.\n\n{first}\n{second}\n", 1
    )
    defects.write_text(body, encoding="utf-8")
    r = pm("check", defects)
    assert r.returncode == 1
    assert [ln for ln in r.stdout.splitlines() if ": ERROR " in ln] == [
        f"{defects}:{line_of(defects, first)}: ERROR @zz is not on the ## Authors roster",
        f"{defects}:{line_of(defects, second)}: ERROR @yy is not on the ## Authors roster",
    ], r.stdout
    ok("author", defects, "--handle", "@zz", "--name", "Zoe Zan")
    ok("author", defects, "--handle", "@yy", "--name", "Yan Yu")
    assert pm("check", defects).returncode == 0
    ok("rename-category", defects, "--category", "LNCH", "--to", "LAUNCH", "--author", "@kj")
    body = defects.read_text(encoding="utf-8")
    assert re.search(
        r"Defects for the app\.\n\n"
        + re.escape(f"{first}\n{second}\n")
        + RECORD
        + r'renamed category "LNCH" -> "LAUNCH", 1 item\(s\)\n\n## Authors',
        body,
    ), body


def test_describe_text_keeps_the_category_log_and_a_log_line_is_never_the_description(
    defects: Path,
):
    """ACC-PMLOG-209, 212: describe --text replaces the description line and keeps the
    two log lines under it in order; moved above the prose, the log lines are skipped
    and the prose line is still the description; with no prose line there is none."""
    file_a_defect(defects, "token race")
    ok("describe", defects, "--category", "LNCH", "--author", "@kj", "--text", "Launch")
    two = category_log(defects.read_text(encoding="utf-8"))
    assert len(two) == 2, two
    ok("describe", defects, "--category", "LNCH", "--author", "@kj", "--text", "Launch faults")
    body = defects.read_text(encoding="utf-8")
    assert re.search(
        r"## Launch `LNCH`\n\nLaunch faults\n\n"
        + re.escape("\n".join(two) + "\n")
        + RECORD
        + r'description "Launch" -> "Launch faults"\n\n- \[ \] `DEF-LNCH-1-TEST`',
        body,
    ), body

    def description():
        doc = json.loads(ok("list-categories", defects, "--json"))
        return doc[0]["categories"][0]["description"]

    log = "".join(ln for ln in body.splitlines(True) if ln.startswith("- log:"))
    above = body.replace(f"Launch faults\n\n{log}", f"{log}\nLaunch faults\n")
    none = body.replace("Launch faults\n\n", "", 1)
    assert body != above and body != none
    defects.write_text(above, encoding="utf-8")
    assert description() == "Launch faults"
    defects.write_text(none, encoding="utf-8")
    assert description() is None


# --- Workflow: replace a category's prose block (ACC-PMCAT-187 to 190) -----


ROUTES = "Launch routes.\n\n- `GET status` -> `{root}`\n- `POST launch` -> `{name}`\n"


def test_describe_text_file_replaces_the_prose_block_and_the_items_stay(
    defects: Path, tmp_path: Path
):
    """ACC-PMCAT-187: --text-file replaces every line between the heading and the first
    item, twice in a row; the category log and the item stay and check passes."""
    file_a_defect(defects, "token race")
    prose = tmp_path / "prose.md"
    prose.write_text(ROUTES, encoding="utf-8")
    ok("describe", defects, "--category", "LNCH", "--author", "@kj", "--text-file", prose)
    prose.write_text("Launch service.\n\n- `GET status` -> `{root}`\n", encoding="utf-8")
    ok("describe", defects, "--category", "LNCH", "--author", "@kj", "--text-file", prose)
    body = defects.read_text(encoding="utf-8")
    assert "Cold start and the first turn" not in body and "POST launch" not in body, body
    assert re.search(
        r"## Launch `LNCH`\n\nLaunch service\.\n\n- `GET status` -> `\{root\}`\n\n"
        + RECORD
        + r"category created\n"
        + RECORD
        + r"prose block replaced, 1 line\(s\) -> 4 line\(s\)\n"
        + RECORD
        + r"prose block replaced, 4 line\(s\) -> 3 line\(s\)\n\n"
        + r"- \[ \] `DEF-LNCH-1-TEST` \*\*token race\*\*",
        body,
    ), body
    assert pm("check", defects).returncode == 0


def test_describe_text_file_dash_reads_the_prose_block_from_stdin(defects: Path):
    """ACC-PMCAT-188: describe --text-file - reads the block from stdin."""
    file_a_defect(defects, "token race")
    r = subprocess.run(
        CLI
        + ["describe", str(defects), "--category", "LNCH", "--author", "@kj", "--text-file", "-"],
        input=ROUTES,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    body = defects.read_text(encoding="utf-8")
    assert "## Launch `LNCH`\n\n" + ROUTES + "\n- log:" in body, body


def test_describe_text_file_refuses_anything_but_prose_and_writes_nothing(
    defects: Path, tmp_path: Path
):
    """ACC-PMCAT-189: an empty text, a heading, a checklist item or an unclosed code fence
    exits non-zero with a --text-file reason and leaves the file byte-identical."""
    file_a_defect(defects, "token race")
    before = defects.read_text(encoding="utf-8")
    prose = tmp_path / "prose.md"
    for block in (
        "",
        "Routes\n\n## Other `OTH`\n",
        "Routes\n- [ ] `DEF-LNCH-9` **stray**\n",
        "Routes\n```\n",
    ):
        prose.write_text(block, encoding="utf-8")
        r = pm("describe", defects, "--category", "LNCH", "--author", "@kj", "--text-file", prose)
        assert r.returncode != 0 and r.stderr.startswith("--text-file "), (block, r.stderr)
        assert defects.read_text(encoding="utf-8") == before, block


def test_describe_text_replaces_the_description_line_and_the_list_under_it_stays(
    defects: Path, tmp_path: Path
):
    """ACC-PMCAT-190: after a prose block with a list, describe --text replaces the
    description line only; the list under it stays."""
    file_a_defect(defects, "token race")
    prose = tmp_path / "prose.md"
    prose.write_text(ROUTES, encoding="utf-8")
    ok("describe", defects, "--category", "LNCH", "--author", "@kj", "--text-file", prose)
    ok("describe", defects, "--category", "LNCH", "--author", "@kj", "--text", "Launch service")
    body = defects.read_text(encoding="utf-8")
    assert "## Launch `LNCH`\n\nLaunch service\n\n" + ROUTES.split("\n\n", 1)[1] in body, body
    doc = json.loads(ok("list-categories", defects, "--json"))
    assert doc[0]["categories"][0]["description"] == "Launch service"


# --- Workflow: rename a category across the store (ACC-PMCAT) --------------


RENAME_APP = textwrap.dedent("""\
    # Acceptance Criteria - App

    Criteria for the app.

    ## Authors

    - `@kj` Konrad Jelen
    - `@yy` Yan Yu

    ## Parser `OLD`

    Parsing the input

    - [ ] `ACC-OLD-5-PARSER` **parse** - HIGH; reads ACC-OLD-6-LEXER output; ACC-OLD-999 is an example
      - test: parse a file
      - test-tags: UNIT
      - overridden-by: ACC-OLD-7-MOVED
      - log: 2026-10-01T10:00:00Z @kj added
    - [x] `ACC-OLD-6-LEXER` **lex for ACC-OLD-5-PARSER** - HIGH; notes in docs/acc/ACC-OLD-5-PARSER.md
      - test: lex a file
      - test-tags: UNIT
      - related: ACC-OLD-5-PARSER
      - blocked-by: ACC-OLD-5 - the base id
      - evidence: ACC-OLD-5-PARSER passes first
      - log: 2026-10-01T10:00:00Z @kj added
      - log: 2026-10-02T10:00:00Z @kj closed: split from ACC-OLD-5-PARSER

    ## Render `RND`

    Rendering the output

    - [ ] `ACC-OLD-7-MOVED` **moved** - MEDIUM; filed under OLD, sits under RND now
      - test: render a file
      - test-tags: UNIT
      - overrides: ACC-OLD-5-PARSER
      - log: 2026-10-01T10:00:00Z @kj added
    """)

RENAME_EXTRA = textwrap.dedent("""\
    # Acceptance Criteria - Extra

    Extra criteria.

    ## Authors

    - `@kj` Konrad Jelen

    ## Parser extras `OLD`

    More parsing

    - [ ] `ACC-OLD-8-STREAM` **stream** - LOW; streams the input after ACC-OLD-5-PARSER
      - test: stream a file
      - test-tags: UNIT
      - log: 2026-10-01T10:00:00Z @kj added
    """)

RENAME_DEFECTS = textwrap.dedent("""\
    # Defects - App

    Defects for the app.

    ## Authors

    - `@kj` Konrad Jelen

    ## Parser `OLD`

    Parsing faults

    - [ ] `DEF-OLD-1-CRASH` **crash** - MAJOR; crashes on empty input
      - repro: parse an empty file
      - test-tags: UNIT
      - related: ACC-OLD-5-PARSER
      - log: 2026-10-01T10:00:00Z @kj added
      - log: 2026-10-02T10:00:00Z @kj traced to ACC-OLD-6-LEXER
    """)

RENAME_OPS = textwrap.dedent("""\
    # Defects - Ops

    Operations defects.

    ## Authors

    - `@kj` Konrad Jelen

    ## Deploy `DPL`

    Deploy faults

    - [ ] `DEF-DPL-1-SLOW` **slow** - MINOR; deploy takes ten minutes
      - repro: deploy
      - test-tags: UNIT
      - log: 2026-10-01T10:00:00Z @kj added
    """)

RENAMED = r'renamed category "OLD" -> "NEW"'


@pytest.fixture
def store(docs: Path) -> tuple[Path, Path, Path, Path]:
    """FILE holds three OLD items, one of them under the RND heading; a sibling criteria
    tracker holds a fourth under its own OLD heading; a defects tracker keeps an OLD
    category of its own and cites two renamed ids; a third tracker cites none. The
    attachment goes in through the CLI, so its line and log line are the real ones."""
    out = []
    for name, body in (
        ("acc-crit-app.md", RENAME_APP),
        ("acc-crit-extra.md", RENAME_EXTRA),
        ("defects-app.md", RENAME_DEFECTS),
        ("defects-ops.md", RENAME_OPS),
    ):
        out.append(docs / name)
        out[-1].write_text(body, encoding="utf-8")
    shot = docs / "shots" / "ACC-OLD-5-PARSER.png"
    shot.parent.mkdir()
    shot.write_bytes(b"png")
    ok("attach", out[0], "--id", "ACC-OLD-5-PARSER", "--path", shot, "--author", "@kj")
    assert pm("check", docs).returncode == 0
    return tuple(out)


def rename(f: Path, *args) -> subprocess.CompletedProcess:
    return pm("rename-category", f, "--category", "OLD", "--to", "NEW", "--author", "@kj", *args)


def read(*files: Path) -> list[str]:
    return [f.read_text(encoding="utf-8") for f in files]


def item_logs(f: Path, ident: str) -> list[str]:
    """The log lines of the item whose id is ident."""
    lines = f.read_text(encoding="utf-8").splitlines()
    at = next(n for n, ln in enumerate(lines) if ln.startswith("- [") and f"`{ident}`" in ln)
    out = []
    for ln in lines[at + 1 :]:
        if not ln.startswith("  "):
            break
        out += [ln] if ln.startswith("  - log:") else []
    return out


def test_rename_category_renames_the_headings_and_ids_of_its_prefix(store):
    """ACC-PMCAT-222, 225, 226, 241: every OLD heading in both criteria trackers carries
    NEW and keeps its name; every ACC-OLD id is renamed, the one under RND staying
    there; the defects tracker keeps its OLD heading and ids; each renamed item logs
    the rename once."""
    app, extra, dapp, _ = store
    r = rename(app)
    assert r.returncode == 0, r.stderr
    a, x, d = read(app, extra, dapp)
    assert "## Parser `NEW`\n" in a and "## Parser extras `NEW`\n" in x
    assert "`OLD`" not in a + x
    ids = [ln.split("`")[1] for ln in (a + x).splitlines() if ln.startswith("- [")]
    assert ids == ["ACC-NEW-5-PARSER", "ACC-NEW-6-LEXER", "ACC-NEW-7-MOVED", "ACC-NEW-8-STREAM"]
    assert re.search(
        r"## Render `RND`\n\nRendering the output\n\n- \[ \] `ACC-NEW-7-MOVED` \*\*moved\*\*", a
    ), "the moved item is renamed where it sits"
    assert "## Parser `OLD`\n" in d and "- [ ] `DEF-OLD-1-CRASH` **crash**" in d
    for f, ident in (
        (app, "ACC-NEW-5-PARSER"),
        (app, "ACC-NEW-6-LEXER"),
        (app, "ACC-NEW-7-MOVED"),
        (extra, "ACC-NEW-8-STREAM"),
    ):
        logs = item_logs(f, ident)
        assert [ln for ln in logs if "renamed category" in ln] == [logs[-1]], ident
        assert re.fullmatch("  " + RECORD + RENAMED, logs[-1]), logs[-1]
    assert "renamed category" not in "".join(item_logs(dapp, "DEF-OLD-1-CRASH"))


def test_rename_category_rewrites_every_mention_across_the_store(store):
    """ACC-PMCAT-227, 228, 229, 230, 231: all four relation kinds, a title, a body, an
    evidence line and log lines name the new id, in the criteria trackers and in the
    defects tracker; a base id stays a base id; an id naming no item stays."""
    app, extra, dapp, _ = store
    assert rename(app).returncode == 0
    a, x, d = read(app, extra, dapp)
    for line in (
        "  - related: ACC-NEW-5-PARSER\n",
        "  - blocked-by: ACC-NEW-5 - the base id\n",
        "  - overrides: ACC-NEW-5-PARSER\n",
        "  - overridden-by: ACC-NEW-7-MOVED\n",
        "**lex for ACC-NEW-5-PARSER**",
        "reads ACC-NEW-6-LEXER output",
        "  - evidence: ACC-NEW-5-PARSER passes first\n",
        "@kj closed: split from ACC-NEW-5-PARSER\n",
    ):
        assert line in a, line
    assert "streams the input after ACC-NEW-5-PARSER\n" in x
    assert "  - related: ACC-NEW-5-PARSER\n" in d
    assert "@kj traced to ACC-NEW-6-LEXER\n" in d
    assert "ACC-OLD-999 is an example" in a


def test_rename_category_leaves_path_and_attachment_mentions_and_lists_them(store):
    """ACC-PMCAT-232, 233, 247: an id inside a file path and the attachment line stay
    as written and are listed as file:line on stderr; a grep of every tracker for the
    old ids finds those listed lines and nothing else."""
    app, extra, dapp, ops = store
    att = next(ln for ln in app.read_text(encoding="utf-8").splitlines() if "attachment:" in ln)
    r = rename(app)
    assert r.returncode == 0, r.stderr
    a = app.read_text(encoding="utf-8")
    assert att + "\n" in a, "the attachment line is unchanged"
    assert "notes in docs/acc/ACC-OLD-5-PARSER.md\n" in a
    assert "@kj attached shots/ACC-OLD-5-PARSER.png sha256:" in a
    listed = re.findall(r"^(\S+):(\d+): (\S+) left as written in (.+)$", r.stderr, re.M)
    assert listed == [
        (str(app), str(line_of(app, att)), "ACC-OLD-5-PARSER", "an attachment line"),
        (str(app), str(line_of(app, "@kj attached shots/")), "ACC-OLD-5-PARSER", "a file path"),
        (str(app), str(line_of(app, "docs/acc/ACC-OLD-")), "ACC-OLD-5-PARSER", "a file path"),
    ], r.stderr
    grep = {
        (str(f), str(n))
        for f in (app, extra, dapp, ops)
        for n, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"\bACC-OLD-[5-8]\b", ln)
    }
    assert grep == {(f, n) for f, n, _, _ in listed}


def test_rename_category_writes_the_category_and_tracker_records(store):
    """ACC-PMCAT-242, 243, 244: one category record under each renamed heading, one
    tracker record naming the item count in each tracker holding renamed items, one
    naming the mention count in the tracker written only for mentions, and nothing in
    the tracker the rename did not write."""
    app, extra, dapp, ops = store
    before_ops = ops.read_text(encoding="utf-8")
    assert rename(app).returncode == 0
    a, x, d = read(app, extra, dapp)
    assert re.search(
        r"## Parser `NEW`\n\nParsing the input\n\n" + RECORD + RENAMED + r"\n\n- \[ \] `ACC-NEW-5",
        a,
    ), a
    assert re.search(
        r"## Parser extras `NEW`\n\nMore parsing\n\n"
        + RECORD
        + RENAMED
        + r"\n\n- \[ \] `ACC-NEW-8",
        x,
    ), x
    assert re.search(
        r"Criteria for the app\.\n\n" + RECORD + RENAMED + r", 3 item\(s\)\n\n## Authors", a
    ), a
    assert re.search(
        r"Extra criteria\.\n\n" + RECORD + RENAMED + r", 1 item\(s\)\n\n## Authors", x
    )
    assert re.search(
        r"Defects for the app\.\n\n" + RECORD + RENAMED + r", 2 mention\(s\) rewritten\n\n## ", d
    ), d
    assert a.count("@kj renamed category") == 5, "3 item logs, 1 category and 1 tracker record"
    assert x.count("@kj renamed category") == 3
    assert d.count("@kj renamed category") == 1, "no category record on the other prefix"
    assert ops.read_text(encoding="utf-8") == before_ops


def test_rename_category_reports_each_renamed_id_and_the_mention_counts(store):
    """ACC-PMCAT-245: one stdout line per renamed id at its line after the write, and
    the mention count of every file written."""
    app, extra, dapp, _ = store
    r = rename(app)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        f"{app}:{line_of(app, '`ACC-NEW-5-PARSER`')}: ACC-OLD-5-PARSER -> ACC-NEW-5-PARSER",
        f"{app}:{line_of(app, '`ACC-NEW-6-LEXER`')}: ACC-OLD-6-LEXER -> ACC-NEW-6-LEXER",
        f"{app}:{line_of(app, '`ACC-NEW-7-MOVED`')}: ACC-OLD-7-MOVED -> ACC-NEW-7-MOVED",
        f"{app}: 8 mention(s) rewritten",
        f"{extra}:{line_of(extra, '`ACC-NEW-8-STREAM`')}: ACC-OLD-8-STREAM -> ACC-NEW-8-STREAM",
        f"{extra}: 1 mention(s) rewritten",
        f"{dapp}: 2 mention(s) rewritten",
    ]


def test_every_link_resolves_after_a_category_rename(docs: Path, store):
    """ACC-PMCAT-246: check on the directory passes with no not-found link, and refs
    finds every link into the renamed item, the defects tracker's included."""
    app, *_ = store
    assert rename(app).returncode == 0
    r = pm("check", docs)
    assert r.returncode == 0, r.stdout
    assert "0 error(s)" in r.stdout and "not found" not in r.stdout
    refs = ok("refs", docs, "--id", "ACC-NEW-5-PARSER")
    assert "4 inbound, 1 outbound reference(s)" in refs, refs
    for link in (
        "ACC-NEW-6-LEXER related -> ACC-NEW-5-PARSER",
        "ACC-NEW-6-LEXER blocked-by -> ACC-NEW-5-PARSER",
        "ACC-NEW-7-MOVED overrides -> ACC-NEW-5-PARSER",
        "DEF-OLD-1-CRASH related -> ACC-NEW-5-PARSER",
        "ACC-NEW-5-PARSER overridden-by -> ACC-NEW-7-MOVED",
    ):
        assert link in refs, link


def test_rename_category_with_a_name_renames_every_heading(store):
    """ACC-PMCAT-223: --name gives each renamed heading the new name and code, and the
    category record names both changes."""
    app, extra, dapp, _ = store
    assert rename(app, "--name", "Parsing").returncode == 0
    a, x, d = read(app, extra, dapp)
    assert "## Parsing `NEW`\n" in a and "## Parsing `NEW`\n" in x
    assert "## Parser `" not in a and "## Parser extras" not in x
    assert RENAMED + ', name "Parser" -> "Parsing"\n' in a
    assert RENAMED + ', name "Parser extras" -> "Parsing"\n' in x
    assert "## Parser `OLD`\n" in d


RENAME_CORE = textwrap.dedent("""\
    # Defects - Core

    Core defects.

    ## Authors

    - `@kj` Konrad Jelen

    ## Parser `OLD`

    Parsing faults

    - [x] `DEF-OLD-5-PARSER` **crash** - MAJOR; crashes on empty input
      - repro: parse an empty file
      - test-tags: UNIT
      - evidence: fixed in 1.2
      - log: 2026-10-01T10:00:00Z @kj added
      - log: 2026-10-02T10:00:00Z @kj closed
    - [ ] `DEF-OLD-5-PARSER-1` **crash again** - MAJOR; DEF-OLD-5-1 crashes again
      - repro: parse an empty file
      - test-tags: UNIT
      - log: 2026-10-03T10:00:00Z @kj added
    - [ ] `DEF-OLD-7` **hang** - MINOR; filed before item codes
      - repro: parse a large file
      - test-tags: UNIT
      - log: 2026-10-04T10:00:00Z @kj added
    """)

RENAME_CORE_EXTRA = textwrap.dedent("""\
    # Defects - Core extra

    More core defects.

    ## Authors

    - `@kj` Konrad Jelen

    ## Parser extras `OLD`

    More parsing faults

    - [ ] `DEF-OLD-6-LEXER` **lex** - MINOR; lexes slowly
      - repro: lex a large file
      - test-tags: UNIT
      - log: 2026-10-01T10:00:00Z @kj added
    """)

RENAME_CORE_CRITERIA = textwrap.dedent("""\
    # Acceptance Criteria - Core

    Core criteria.

    ## Authors

    - `@kj` Konrad Jelen

    ## Parser `OLD`

    Parsing the input

    - [ ] `ACC-OLD-2-EMPTY` **empty input** - HIGH; an empty file parses
      - test: parse an empty file
      - test-tags: UNIT
      - related: DEF-OLD-5-PARSER-1
      - log: 2026-10-01T10:00:00Z @kj added
    """)


def test_rename_category_in_defects_keeps_number_code_and_ordinal(docs: Path):
    """ACC-PMCAT-224: the root and its regression keep their number, code and ordinal;
    an id with no code stays without one; the item in a sibling defects tracker is
    renamed; a base id plus ordinal keeps its shape; the criteria tracker keeps its
    own OLD."""
    core, crit = docs / "defects-core.md", docs / "acc-crit-core.md"
    extra = docs / "defects-core-extra.md"
    core.write_text(RENAME_CORE, encoding="utf-8")
    crit.write_text(RENAME_CORE_CRITERIA, encoding="utf-8")
    extra.write_text(RENAME_CORE_EXTRA, encoding="utf-8")
    r = rename(core)
    assert r.returncode == 0, r.stderr
    d, c, e = read(core, crit, extra)
    assert "- [x] `DEF-NEW-5-PARSER` **crash**" in d
    assert "- [ ] `DEF-NEW-5-PARSER-1` **crash again** - MAJOR; DEF-NEW-5-1 crashes again" in d
    assert "- [ ] `DEF-NEW-7` **hang**" in d
    assert "- [ ] `DEF-NEW-6-LEXER` **lex**" in e
    assert "  - related: DEF-NEW-5-PARSER-1\n" in c
    assert "## Parser `OLD`\n" in c and "`ACC-OLD-2-EMPTY`" in c
    assert r.stdout.splitlines()[:2] == [
        f"{core}:{line_of(core, '`DEF-NEW-5-PARSER`')}: DEF-OLD-5-PARSER -> DEF-NEW-5-PARSER",
        f"{core}:{line_of(core, '`DEF-NEW-5-PARSER-1`')}: DEF-OLD-5-PARSER-1 -> DEF-NEW-5-PARSER-1",
    ]
    assert pm("check", docs).returncode == 0


NEW_ITEM = (
    "- [ ] `ACC-NEW-3-X` **x** - LOW; x\n"
    "  - test: x\n  - test-tags: UNIT\n  - log: 2026-10-01T10:00:00Z @kj added\n"
)


OLD_NEW = ("--category", "OLD", "--to", "NEW")
KJ = ("--author", "@kj")


@pytest.mark.parametrize(
    "args, tracker, appended, said",
    [
        (("--category", "ABC", "--to", "NEW", *KJ), None, "", "unknown category code ABC"),
        (
            ("--category", "STR", "--to", "NEW", *KJ),
            "acc-crit-extra.md",
            "\n## Streams `STR`\n\nStreaming\n",
            "unknown category code STR",
        ),
        (("--category", "OLD", "--to", "ab", *KJ), None, "", "'ab' must be two or more"),
        (("--category", "OLD", "--to", "A", *KJ), None, "", "'A' must be two or more"),
        (("--category", "OLD", "--to", "A1", *KJ), None, "", "'A1' must be two or more"),
        (("--category", "OLD", "--to", "OLD", *KJ), None, "", "--to OLD is the code the"),
        (
            (*OLD_NEW, *KJ),
            "acc-crit-extra.md",
            "\n## New things `NEW`\n\nNew things\n",
            "NEW is already a category code",
        ),
        (
            (*OLD_NEW, *KJ),
            "acc-crit-app.md",
            "\n## New things `NEW`\n\nNew things\n",
            "NEW is already a category code",
        ),
        ((*OLD_NEW, *KJ), "acc-crit-app.md", NEW_ITEM, "ACC-NEW-3-X already exists"),
        ((*OLD_NEW, *KJ), "acc-crit-extra.md", NEW_ITEM, "ACC-NEW-3-X already exists"),
        (
            (*OLD_NEW, *KJ),
            "acc-crit-extra.md",
            NEW_ITEM.replace("ACC-NEW-3-X", "ACC-OLD-5-OTHER"),
            "duplicate base id ACC-OLD-5: roots ACC-OLD-5-PARSER",
        ),
        ((*OLD_NEW, "--author", "@zz"), None, "", "@zz is not on the authors roster"),
        (OLD_NEW, None, "", "the following arguments are required: --author"),
    ],
    ids=[
        "old",
        "old-beside",
        "lower",
        "short",
        "digit",
        "same",
        "taken",
        "taken-file",
        "id",
        "id-beside",
        "roots",
        "handle",
        "author",
    ],
)
def test_a_refused_category_rename_writes_nothing(
    docs: Path, store, args, tracker, appended, said
):
    """ACC-PMCAT-234 to 240: each refusal exits non-zero, says why, and leaves every
    tracker in the store byte for byte as it was."""
    if tracker:
        with open(docs / tracker, "a", encoding="utf-8") as fh:
            fh.write(appended)
    before = read(*store)
    r = pm("rename-category", store[0], *args)
    assert r.returncode != 0
    assert said in r.stderr, r.stderr
    assert read(*store) == before


# --- A category code longer than six letters (ACC-PMCAT-291, 292, 293) ---


def warned(r: subprocess.CompletedProcess, code: str) -> int:
    """How many long-code warnings for code stderr carries; asserts no other one."""
    said = r.stderr.count("three to five letters is the recommendation")
    mine = r.stderr.count(f"warning: category code {code} is {len(code)} letters; ")
    assert said == mine, r.stderr
    return mine


@pytest.mark.parametrize("cat, warns", [("PARSERS", 1), ("PARSER", 0)])
def test_add_writes_a_long_category_code_with_one_warning(criteria: Path, cat, warns):
    """ACC-PMCAT-291: add writes a seven-letter code and warns once; six letters is silent."""
    r = pm(
        "add",
        criteria,
        *("--category", cat, "--code", "EMPTY", "--name", "Parsers", "--description", "Parsing"),
        *("--importance", "HIGH", "--title", "empty input", "--text", "an empty file parses"),
        *("--test", "parse an empty file", *KJ),
    )
    assert r.returncode == 0, r.stderr
    assert warned(r, cat) == warns
    body = criteria.read_text(encoding="utf-8")
    assert f"## Parsers `{cat}`\n" in body and f"- [ ] `ACC-{cat}-1-EMPTY` **empty input**" in body


@pytest.mark.parametrize("new, warns", [("PARSERS", 1), ("PARSER", 0)])
def test_rename_category_writes_a_long_code_with_one_warning(store, new, warns):
    """ACC-PMCAT-291: rename-category --to a seven-letter code renames and warns once."""
    r = pm("rename-category", store[0], "--category", "OLD", "--to", new, *KJ)
    assert r.returncode == 0, r.stderr
    assert warned(r, new) == warns
    body = store[0].read_text(encoding="utf-8")
    assert f"## Parser `{new}`\n" in body and f"`ACC-{new}-5-PARSER`" in body


@pytest.mark.parametrize("code, warns", [("AUTHENTIC", 1), ("AUTHEN", 0)])
def test_upgrade_code_writes_a_long_category_code_with_one_warning(tmp_path: Path, code, warns):
    """ACC-PMCAT-291: upgrade --code Section=CODE with a nine-letter code writes it and
    warns once."""
    f = tmp_path / "acc-crit-legacy.md"
    f.write_text(LEGACY, encoding="utf-8")
    ok("author", f, "--handle", "@kj", "--name", "Konrad Jelen")
    r = pm("upgrade", f, "--code", f"Authentication={code}", *KJ, "--apply")
    assert r.returncode == 0, r.stderr
    assert warned(r, code) == warns
    body = f.read_text(encoding="utf-8")
    assert f"## Authentication `{code}`\n" in body and f"`ACC-{code}-1`" in body


@pytest.mark.parametrize("code", ["A1", "A"])
def test_upgrade_code_refuses_a_category_code_outside_the_grammar(tmp_path: Path, code):
    """DEF-PMGT-94-UPGRADE-CODE: upgrade --code Section=CODE with a code that is not two or
    more uppercase letters exits non-zero, says why and writes nothing."""
    f = tmp_path / "acc-crit-legacy.md"
    f.write_text(LEGACY, encoding="utf-8")
    ok("author", f, "--handle", "@kj", "--name", "Konrad Jelen")
    before = read(f)
    r = pm("upgrade", f, "--code", f"Authentication={code}", *KJ, "--apply")
    assert r.returncode != 0
    assert f"category code {code!r} must be two or more uppercase letters" in r.stderr, r.stderr
    assert read(f) == before


def test_check_warns_once_per_long_category_code(criteria: Path):
    """ACC-PMCAT-292: two long codes and one of six letters give two warnings; check
    exits as for any warning - 0, and non-zero under --strict."""
    for cat in ("PARSERS", "LEXERS", "RENDERER"):
        write_a_criterion(criteria, "t", "x", category=cat)
    r = pm("check", criteria)
    assert r.returncode == 0, r.stdout
    said = [ln for ln in r.stdout.splitlines() if "three to five letters" in ln]
    assert len(said) == 2, r.stdout
    assert "PARSERS is 7 letters" in said[0] and "RENDERER is 8 letters" in said[1]
    assert pm("check", criteria, "--strict").returncode != 0


def test_an_id_with_a_long_category_code_is_read_everywhere(docs: Path, defects: Path):
    """ACC-PMCAT-293: items under an eight-letter code are read; relate resolves a base
    id to the full id; refs and report name them; check finds no dangling link."""
    file_a_defect(defects, "token race", category="LAUNCHER", code="TOKEN")
    file_a_defect(defects, "splash hang", category="LAUNCHER", code="SPLASH")
    out = ok("relate", defects, "--id", "DEF-LAUNCHER-1", "--blocked-by", "DEF-LAUNCHER-2")
    assert "DEF-LAUNCHER-2 -> DEF-LAUNCHER-2-SPLASH, added code SPLASH" in out
    assert "  - blocked-by: DEF-LAUNCHER-2-SPLASH\n" in defects.read_text(encoding="utf-8")
    refs = json.loads(ok("refs", docs, "--id", "DEF-LAUNCHER-2", "--json"))
    assert refs["id"] == "DEF-LAUNCHER-2-SPLASH"
    assert [x["id"] for x in refs["inbound"]] == ["DEF-LAUNCHER-1-TOKEN"]
    report = ok("report", docs, "--plain")
    assert "`DEF-LAUNCHER-1-TOKEN`" in report and "`DEF-LAUNCHER-2-SPLASH`" in report
    r = pm("check", docs)
    assert r.returncode == 0, r.stdout


def test_a_category_rename_clears_expired_locks_and_warns_on_a_held_one(store):
    """ACC-PMCAT-248, 249: an expired lock goes from FILE and from the tracker written
    only for mentions; a tracker the rename does not write keeps its own. A lock held
    by another handle prints one warning naming the holder and the expiry, and the
    item is renamed with its lock."""
    app, _, dapp, ops = store
    out = ok("lock", app, "--id", "ACC-OLD-7-MOVED", "--author", "@yy", "--hours", "2")
    until = re.search(r"until (\S+)", out)[1]
    past = "  - lock: 2026-01-01T00:00:00Z @kj parsing\n"
    for f, under in (
        (app, "  - test: parse a file\n"),
        (dapp, "  - repro: parse an empty file\n"),
        (ops, "  - repro: deploy\n"),
    ):
        f.write_text(
            f.read_text(encoding="utf-8").replace(under, under + past, 1), encoding="utf-8"
        )
    before_ops = ops.read_text(encoding="utf-8")
    r = rename(app)
    assert r.returncode == 0, r.stderr
    a, d = read(app, dapp)
    assert "2026-01-01T00:00:00Z" not in a and "2026-01-01T00:00:00Z" not in d
    assert ops.read_text(encoding="utf-8") == before_ops
    warns = [ln for ln in r.stderr.splitlines() if "locked by" in ln]
    assert len(warns) == 1, r.stderr
    assert re.fullmatch(
        re.escape(str(app))
        + r":\d+: ACC-OLD-7-MOVED locked by @yy until "
        + re.escape(until)
        + " - someone is likely working on it; ask before continuing",
        warns[0],
    ), warns[0]
    assert "- [ ] `ACC-NEW-7-MOVED` **moved**" in a and f"  - lock: {until} @yy" in a


def test_the_category_rename_and_the_wide_logs_are_documented_where_the_agent_reads_them():
    """--help is the reference an agent reads at run time, the skill the one it reads
    first. A command or a record absent from both is one nobody uses, and the rename
    breaks the id permanence the skill states, so the skill names the exception."""
    out = ok("--help")
    assert "rename-category FILE --category OLD --to NEW [--name NAME] --author @xx" in out
    assert "describe FILE --category CODE (--text D | --text-file F) --author @xx" in out
    assert "The same line without indent records a change wider than one item" in out
    plugin = Path(__file__).parent.parent / "plugins/project-management"
    skill = (plugin / "skills/project-management/SKILL.md").read_text(encoding="utf-8")
    assert "The one exception is `rename-category`" in skill
    assert "| `rename-category` |" in skill
    assert "**Tracker and category logs**" in skill
    assert "pm-tools rename-category" in (plugin / "README.md").read_text(encoding="utf-8")


# --- Workflow: finish a category rename after a git merge (ACC-PMCAT-250) ---


MERGE_DEFECTS = textwrap.dedent("""\
    # Defects - App

    Defects for the app.

    ## Authors

    - `@kj` Konrad Jelen

    ## Parser `OLD`

    Parsing faults

    - [ ] `DEF-OLD-1-CRASH` **crash** - MAJOR; crashes on empty input
      - repro: parse an empty file
      - test-tags: UNIT
      - log: 2026-10-01T10:00:00Z @kj added
    """)

MERGE_CRITERIA = textwrap.dedent("""\
    # Acceptance Criteria - App

    Criteria for the app.

    ## Authors

    - `@kj` Konrad Jelen

    ## Input `INP`

    Reading input

    - [ ] `ACC-INP-1-EMPTY` **empty input** - HIGH; an empty file parses
      - test: parse an empty file
      - test-tags: UNIT
      - log: 2026-10-01T10:00:00Z @kj added
    """)

FINISHED = r'finished renaming category "OLD" -> "NEW"'


def merged_store(tmp_path: Path, renamed_side_files: bool = False) -> Path:
    """Branch a renames OLD to NEW, and with renamed_side_files files DEF-NEW-2-OTHER
    after it; branch b files DEF-OLD-2-HANG under OLD and links a criterion to
    DEF-OLD-1-CRASH. Each tracker is merged from base, a and b by `git merge-file
    --union`, the union resolution of references/conflicts.md."""
    trees = {k: tmp_path / k for k in ("base", "a", "b", "docs")}
    for k in ("base", "a", "b"):
        trees[k].mkdir()
        (trees[k] / "defects-app.md").write_text(MERGE_DEFECTS, encoding="utf-8")
        (trees[k] / "acc-crit-app.md").write_text(MERGE_CRITERIA, encoding="utf-8")
    a, b = trees["a"] / "defects-app.md", trees["b"] / "defects-app.md"
    assert rename(a).returncode == 0
    fault = ("--severity", "MAJOR", "--repro", "x", "--test-tags", "UNIT", *KJ)
    if renamed_side_files:
        ok("add", a, "--category", "NEW", "--code", "OTHER", "--title", "o", "--text", "o", *fault)
    ok("add", b, "--category", "OLD", "--code", "HANG", "--title", "hang", "--text", "h", *fault)
    crit = trees["b"] / "acc-crit-app.md"
    ok("relate", crit, "--id", "ACC-INP-1-EMPTY", "--related", "DEF-OLD-1-CRASH", *KJ)
    trees["docs"].mkdir()
    for name in ("defects-app.md", "acc-crit-app.md"):
        r = subprocess.run(
            ["git", "merge-file", "-p", "--union"]
            + [str(trees[k] / name) for k in ("a", "base", "b")],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0 and "<<<<<<<" not in r.stdout, r.stderr
        (trees["docs"] / name).write_text(r.stdout, encoding="utf-8")
    return trees["docs"]


def test_a_rerun_of_rename_category_finishes_the_rename_after_a_merge(tmp_path: Path):
    """ACC-PMCAT-250, DEF-PMGT-86-MERGE-RENAME: the merge keeps the NEW heading with b's
    OLD item under it and b's link to the old id, which check fails on. The same
    rename-category renames the item, rewrites the link, logs the rename on the item and
    writes the finishing category and tracker records; check then exits 0."""
    docs = merged_store(tmp_path)
    dfx, acc = docs / "defects-app.md", docs / "acc-crit-app.md"
    assert "## Parser `NEW`" in dfx.read_text(encoding="utf-8")
    assert "- [ ] `DEF-OLD-2-HANG` **hang**" in dfx.read_text(encoding="utf-8")
    assert pm("check", docs).returncode != 0, "b's link names DEF-OLD-1-CRASH"
    r = rename(dfx)
    assert r.returncode == 0, r.stderr
    d, a = read(dfx, acc)
    assert "- [ ] `DEF-NEW-2-HANG` **hang**" in d
    assert "  - related: DEF-NEW-1-CRASH\n" in a
    assert "DEF-OLD" not in d + a
    assert pm("check", docs).returncode == 0
    assert re.fullmatch("  " + RECORD + RENAMED, item_logs(dfx, "DEF-NEW-2-HANG")[-1])
    assert re.search(
        r"## Parser `NEW`\n\nParsing faults\n\n"
        + f"{RECORD}{RENAMED}\n{RECORD}{FINISHED}"
        + r"\n\n- \[ \]",
        d,
    ), d
    assert re.search("^" + RECORD + FINISHED + r", 1 item\(s\)$", d, re.M), d
    assert re.search("^" + RECORD + FINISHED + r", 1 mention\(s\) rewritten$", a, re.M), a


def test_a_rerun_without_the_earlier_rename_record_writes_nothing(tmp_path: Path):
    """ACC-PMCAT-250: with the category record of the earlier rename gone from the NEW
    heading, the rerun is refused as before and no byte is written; the same store with
    the record is finished."""
    docs = merged_store(tmp_path)
    dfx = docs / "defects-app.md"
    merged = dfx.read_text(encoding="utf-8")
    record = re.search("^" + RECORD + RENAMED + "\n", merged, re.M)[0]
    dfx.write_text(merged.replace(record, "", 1), encoding="utf-8")
    before = read(*sorted(docs.iterdir()))
    r = rename(dfx)
    assert r.returncode != 0
    assert "unknown category code OLD" in r.stderr, r.stderr
    assert read(*sorted(docs.iterdir())) == before
    dfx.write_text(merged, encoding="utf-8")
    assert rename(dfx).returncode == 0


def test_a_rerun_refuses_a_straggler_whose_number_the_other_branch_took(tmp_path: Path):
    """ACC-PMCAT-250: both branches took number 2, so DEF-OLD-2-HANG would share the base
    id DEF-NEW-2 with DEF-NEW-2-OTHER. The rerun names both ids and writes nothing."""
    docs = merged_store(tmp_path, renamed_side_files=True)
    before = read(*sorted(docs.iterdir()))
    r = rename(docs / "defects-app.md")
    assert r.returncode != 0
    assert (
        "DEF-OLD-2-HANG would become DEF-NEW-2-HANG, which collides with DEF-NEW-2-OTHER"
        in r.stderr
    ), r.stderr
    assert read(*sorted(docs.iterdir())) == before


# --- Workflow: category notes and the category report (ACC-PMCAT-251 to 258) ---


NOTED = "Cold start.\n\nfirst note\n\n```\nfenced line\n```\n\nsecond note\n\nthird note\n"
BOOT = "\n## Boot `BOOT`\n\nBoot path\n"
LNCH = ("--category", "LNCH", *KJ)


@pytest.fixture
def noted(defects: Path, tmp_path: Path) -> Path:
    """LNCH: a description, three notes with a fenced block between notes 1 and 2, the
    category log, then one item."""
    file_a_defect(defects, "token race")
    prose = tmp_path / "prose.md"
    prose.write_text(NOTED, encoding="utf-8")
    ok("describe", defects, *LNCH, "--text-file", prose)
    return defects


def category_log(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.startswith("- log:")]


def assert_wrote(f: Path, before: str, event: str, after: str) -> None:
    """The write turned `before` into `after` plus one category record `event`, placed
    after the last category log line; check exits 0."""
    body = f.read_text(encoding="utf-8")
    record = RECORD + re.escape(event) + "\n"
    assert len(re.findall(record, body)) == 1, body
    assert re.search(re.escape(category_log(before)[-1]) + "\n" + record, body), body
    assert re.sub(record, "", body) == after, body
    assert pm("check", f).returncode == 0


def test_describe_append_adds_the_last_note_above_the_category_log(noted: Path):
    """ACC-PMCAT-251-NOTE-APPEND: TEXT follows the last prose line and sits above the
    category log; the blank lines and the fenced block stay."""
    before = noted.read_text(encoding="utf-8")
    out = ok("describe", noted, *LNCH, "--append", "fourth note")
    assert out.rstrip().endswith('LNCH note 4 added "fourth note"'), out
    after = before.replace("\nthird note\n\n- log:", "\nthird note\n\nfourth note\n\n- log:")
    assert after != before
    assert_wrote(noted, before, 'added note "fourth note"', after)


def test_describe_note_text_changes_that_note_only(noted: Path):
    """ACC-PMCAT-252-NOTE-CHANGE: note 2 becomes TEXT; notes 1 and 3 and every other line
    stay."""
    before = noted.read_text(encoding="utf-8")
    out = ok("describe", noted, *LNCH, "--note", "2", "--text", "second, reworded")
    assert out.rstrip().endswith('LNCH note 2 changed "second note" -> "second, reworded"'), out
    after = before.replace("\nsecond note\n", "\nsecond, reworded\n")
    assert_wrote(noted, before, 'changed note 2 "second note" -> "second, reworded"', after)


def test_describe_note_text_keeps_the_indentation_of_the_line_it_replaces(noted: Path):
    """DEF-PMGT-87-NOTE-INDENT: an indented note, such as a sub-bullet, keeps its leading
    whitespace when TEXT replaces it."""
    indented = noted.read_text(encoding="utf-8").replace("\nsecond note\n", "\n  - second note\n")
    noted.write_text(indented, encoding="utf-8")
    ok("describe", noted, *LNCH, "--note", "2", "--text", "- second, reworded")
    after = indented.replace("\n  - second note\n", "\n  - second, reworded\n")
    assert_wrote(noted, indented, 'changed note 2 "- second note" -> "- second, reworded"', after)


def test_describe_note_remove_drops_that_line_only(noted: Path):
    """ACC-PMCAT-253-NOTE-REMOVE: only note 2's line goes; the blank lines around it, the
    fenced block and notes 1 and 3 stay."""
    before = noted.read_text(encoding="utf-8")
    out = ok("describe", noted, *LNCH, "--note", "2", "--remove")
    assert out.rstrip().endswith('LNCH note 2 removed "second note"'), out
    after = before.replace("\nsecond note\n", "\n", 1)
    assert_wrote(noted, before, 'removed note 2 "second note"', after)


def test_a_note_write_sent_with_a_stale_number_names_the_line_it_hit(noted: Path):
    """DEF-PMGT-88-NOTE-ECHO: the second --note 1 --remove, numbered before the first one
    ran, prints the text of the line it removed."""
    ok("describe", noted, *LNCH, "--note", "1", "--remove")
    out = ok("describe", noted, *LNCH, "--note", "1", "--remove")
    assert out.rstrip().endswith('LNCH note 1 removed "second note"'), out


def test_notes_are_numbered_in_file_order_past_blank_fenced_and_log_lines(noted: Path):
    """ACC-PMCAT-254-NOTE-NUMBER: with the fenced block between notes 1 and 2 and the
    category log between notes 2 and 3, the line under the log is note 3 for --note and
    for report."""
    body = noted.read_text(encoding="utf-8")
    log = "".join(ln + "\n" for ln in category_log(body))
    moved = body.replace(f"third note\n\n{log}", f"{log}\nthird note\n")
    assert moved != body
    noted.write_text(moved, encoding="utf-8")
    ok("describe", noted, *LNCH, "--note", "3", "--text", "third, below the log")
    after = moved.replace("\nthird note\n", "\nthird, below the log\n")
    assert_wrote(noted, moved, 'changed note 3 "third note" -> "third, below the log"', after)
    out = ok("report", noted, "--category", "LNCH")
    assert "1. first note\n2. second note\n3. third, below the log\n" in out, out


def test_describe_note_with_its_own_text_writes_nothing(noted: Path):
    """ACC-PMCAT-255-NOTE-SAME: no byte changes, so no record either."""
    before = noted.read_bytes()
    out = ok("describe", noted, *LNCH, "--note", "1", "--text", "first note")
    assert out.rstrip().endswith("LNCH note 1 unchanged"), out
    assert noted.read_bytes() == before


PROSE_ONLY = "holds a heading, a checklist item, a `- log:` line or an unclosed code fence"


@pytest.mark.parametrize(
    "args, edit, said",
    [
        (("--category", "NOPE", *KJ, "--append", "x"), "", "unknown category code NOPE"),
        ((*LNCH, "--append", "x"), (NOTED + "\n", ""),
         "category LNCH has no description line, which an appended note would become; "
         'set one first: pm-tools describe FILE --category LNCH --text "..." --author @xx'),
        ((*LNCH, "--append", "x"), (NOTED, "```\nfenced line\n```\n"),
         "category LNCH has no description line"),
        ((*LNCH, "--append", "x"), ("Cold start.\n", "### Detail\n\nCold start.\n"),
         "category LNCH has no description line"),
        ((*LNCH, "--note", "0", "--text", "x"), "", "no note 0 in LNCH; it has 3 note(s)"),
        ((*LNCH, "--note", "4", "--remove"), "", "no note 4 in LNCH; it has 3 note(s)"),
        ((*LNCH, "--append", "## Other `OTH`"), "", "--append " + PROSE_ONLY),
        ((*LNCH, "--append", "- [ ] `DEF-LNCH-9-X` **stray**"), "", "--append " + PROSE_ONLY),
        ((*LNCH, "--append", "- log: 2026-10-01T10:00:00Z @kj x"), "", "--append " + PROSE_ONLY),
        ((*LNCH, "--append", "- [] x"), "", "--append " + PROSE_ONLY),
        ((*LNCH, "--note", "1", "--text", "## Other `OTH`"), "", "--text " + PROSE_ONLY),
        ((*LNCH, "--note", "1", "--text", "- [ ] `DEF-LNCH-9-X` **x**"), "", "--text " + PROSE_ONLY),
        ((*LNCH, "--note", "1", "--text", "- log: 2026-10-01T10:00:00Z @kj x"), "",
         "--text " + PROSE_ONLY),
        ((*LNCH, "--append", "Cold – start"), "", "argument --append: forbidden glyph"),
        ((*LNCH, "--append", " ".join(["word"] * 51)), "", "--append is 51 words; the limit is 50"),
        ((*LNCH, "--text", "x", "--text-file", "p"), "",
         "argument --text-file: not allowed with argument --text"),
        ((*LNCH, "--text", "x", "--append", "y"), "",
         "argument --append: not allowed with argument --text"),
        ((*LNCH, "--note", "1", "--text", "x", "--remove"), "",
         "argument --remove: not allowed with argument --text"),
        ((*LNCH, "--text-file", "p", "--append", "y"), "",
         "argument --append: not allowed with argument --text-file"),
        ((*LNCH, "--text-file", "p", "--remove"), "",
         "argument --remove: not allowed with argument --text-file"),
        ((*LNCH, "--append", "y", "--remove"), "",
         "argument --remove: not allowed with argument --append"),
        ((*LNCH, "--note", "1"), "",
         "one of the arguments --text --text-file --append --remove is required"),
        ((*LNCH, "--note", "1", "--append", "y"), "", "--note N needs --text or --remove"),
        (("--category", "LNCH", "--append", "x"), "",
         "the following arguments are required: --author"),
        (("--category", "LNCH", "--author", "@zz", "--append", "x"), "",
         "@zz is not on the authors roster"),
    ],
    ids=[
        "unknown-category", "no-description", "fence-only", "prose-under-h3", "note-0",
        "note-over-count", "append-heading",
        "append-item", "append-log", "append-malformed-box", "note-heading", "note-item", "note-log", "glyph",
        "over-50-words", "text-and-text-file", "text-and-append", "text-and-remove",
        "text-file-and-append", "text-file-and-remove", "append-and-remove", "note-alone",
        "note-with-append", "no-author", "author-off-roster",
    ],
)  # fmt: skip
def test_a_refused_note_write_changes_nothing(noted: Path, args, edit, said):
    """ACC-PMCAT-256-NOTE-REFUSE: each refusal exits non-zero, names its cause and leaves
    the file byte for byte as it was. `edit` is an (old, new) replacement made before the
    call: no-description drops the whole prose block, so the category has a log and no
    prose line; fence-only leaves a fenced block and no description line; prose-under-h3
    puts the prose under a `###` heading, so no prose line sits above the category log."""
    if edit:
        text = noted.read_text(encoding="utf-8")
        assert edit[0] in text
        noted.write_text(text.replace(*edit, 1), encoding="utf-8")
    before = noted.read_bytes()
    r = pm("describe", noted, *args)
    assert r.returncode != 0
    assert said.replace("FILE", str(noted)) in r.stderr, r.stderr
    assert noted.read_bytes() == before


def test_report_category_prints_the_notes_then_the_category_log(noted: Path):
    """ACC-PMCAT-257-REPORT-NOTES: `N. <note>` lines under the name and description line,
    then the category log lines; a report without --category prints neither, though the
    file holds one category; a category with no notes and no log prints nothing for them."""
    log = "\n".join(category_log(noted.read_text(encoding="utf-8")))
    out = ok("report", noted, "--category", "LNCH")
    assert (
        "**Launch** `LNCH` - Cold start.\n\n1. first note\n2. second note\n3. third note\n\n"
        + log
        + "\n\n"
    ) in out, out
    out = ok("report", noted)
    assert "**Launch** `LNCH`" in out, out
    assert "1. first note" not in out and "- log:" not in out, out
    with open(noted, "a", encoding="utf-8") as fh:
        fh.write(BOOT)
    out = ok("report", noted, "--category", "BOOT")
    assert re.search(r"\*\*Boot\*\* `BOOT` - Boot path\n\s*## ", out), out


def test_report_json_carries_each_categorys_notes_and_log(noted: Path):
    """ACC-PMCAT-258-REPORT-JSON: notes in note order, log lines as written, and empty
    lists on a category with neither."""
    with open(noted, "a", encoding="utf-8") as fh:
        fh.write(BOOT)
    log = category_log(noted.read_text(encoding="utf-8"))
    assert len(log) == 2
    doc = json.loads(ok("report", noted, "--json"))
    cats = {c["code"]: c for c in doc[0]["categories"]}
    assert cats["LNCH"]["notes"] == ["first note", "second note", "third note"]
    assert cats["LNCH"]["log"] == log
    assert cats["BOOT"]["notes"] == [] and cats["BOOT"]["log"] == []
