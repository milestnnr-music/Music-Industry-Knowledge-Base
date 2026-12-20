import subprocess
from datetime import date
from pathlib import Path

from click.testing import CliRunner

from vault.changelog import (
    HeuristicSummarizer,
    NoteChange,
    append_vault_row,
    apply_stamp,
    count_bullets,
    count_rows,
    insert_note_bullet,
    plan_stamp,
    run_hook,
    stamp_added_line,
)
from vault.cli import main
from vault.validate import check_changelog_dates

DAY = date(2026, 12, 16)
SUMMARIZER = HeuristicSummarizer()


def _note(
    *,
    title: str = "Widget",
    body: str = "## Scope\n\nText.\n",
    **fields: object,
) -> str:
    lines = ["---", f"title: {title}"]
    for key, value in fields.items():
        if isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {item}")
        else:
            lines.append(f"{key}: {value}")
    lines.extend(["---", "", f"# {title}", "", body])
    return "\n".join(lines)


def _change(
    status: str,
    old: str,
    new: str,
    *,
    path: str = "objects/digital/widget.md",
    renamed_from: str | None = None,
) -> NoteChange:
    return NoteChange(
        path=path,
        status=status,
        old_text=old,
        new_text=new,
        renamed_from=renamed_from,
    )


def test_set_fields_are_one_sentence() -> None:
    old = _note()
    new = _note(subject="concept/composition", use="concept/reproduction")
    sentence = SUMMARIZER.note_change(_change("M", old, new))
    assert sentence == "Set subject to composition and use to reproduction."


def test_changed_and_cleared_fields() -> None:
    old = _note(subject="concept/sound-recording", enforcement="concept/required")
    new = _note(subject="concept/composition")
    sentence = SUMMARIZER.note_change(_change("M", old, new))
    assert sentence == (
        "Changed subject from sound-recording to composition. Cleared enforcement."
    )


def test_untracked_field_is_named() -> None:
    old = _note()
    new = _note(aliases="concept/widget")
    assert SUMMARIZER.note_change(_change("M", old, new)) == "Updated aliases."


def test_body_headings_are_named() -> None:
    old = _note(body="## Scope\n\nOld.\n\n## Open questions\n\n- TBD\n")
    new = _note(body="## Scope\n\nNew.\n\n## Open questions\n\n- Done\n")
    assert (
        SUMMARIZER.note_change(_change("M", old, new))
        == "Updated Scope and Open questions."
    )


def test_body_without_headings() -> None:
    old = _note(body="A paragraph.\n")
    new = _note(body="A different paragraph.\n")
    assert SUMMARIZER.note_change(_change("M", old, new)) == "Updated the body."


def test_created_note_and_vault_name() -> None:
    change = _change("A", "", _note())
    assert SUMMARIZER.note_change(change) == "Created the note."
    assert SUMMARIZER.vault_batch([change]) == "Added the widget note."


def test_pure_rename() -> None:
    text = _note()
    change = _change("R", text, text, renamed_from="objects/digital/old.md")
    assert SUMMARIZER.note_change(change) == "Moved from objects/digital/old.md."
    assert SUMMARIZER.vault_batch([change]) == "Moved the widget note."


def test_rename_with_field_change_is_an_update() -> None:
    change = _change(
        "R",
        _note(),
        _note(subject="concept/composition"),
        renamed_from="objects/digital/old.md",
    )
    assert SUMMARIZER.note_change(change) == (
        "Moved from objects/digital/old.md. Set subject to composition."
    )
    assert SUMMARIZER.vault_batch([change]) == "Updated the widget note."


def test_delete_is_vault_only() -> None:
    change = _change("D", _note(), "")
    assert SUMMARIZER.note_change(change) is None
    assert SUMMARIZER.vault_batch([change]) == "Removed the widget note."


def test_vault_batch_joins_names() -> None:
    changes = []
    for name in ("Widget", "Gadget", "Other"):
        changes.append(
            _change(
                "M",
                _note(),
                _note(title=name, body="## Scope\n\nNew.\n"),
                path=f"objects/digital/{name.lower()}.md",
            )
        )
    assert SUMMARIZER.vault_batch(changes[:2]) == "Updated the widget and gadget notes."
    assert SUMMARIZER.vault_batch(changes) == "Updated the widget note and 2 other notes."


def test_ignores_last_updated_and_changelog_section() -> None:
    old = _note(**{"last-updated": "2026-12-07"})
    new = old.replace("2026-12-07", "2026-12-16", 1)
    new = new.rstrip() + "\n\n## Changelog\n\n- 2026-12-16 — Touched.\n"
    assert SUMMARIZER.note_change(_change("M", old, new)) is None


def test_insert_bullet_is_newest_first() -> None:
    original = "# Widget\n\n## Changelog\n\n- 2026-12-07 — Created the note.\n"
    updated = insert_note_bullet(original, "2026-12-16", "Updated Scope.")
    assert updated.index("2026-12-16") < updated.index("2026-12-07")
    assert count_bullets(updated, "2026-12-16", "Updated Scope.") == 1
    again = insert_note_bullet(updated, "2026-12-16", "Updated Open questions.")
    assert count_bullets(again, "2026-12-16", "Updated Scope.") == 1
    assert count_bullets(again, "2026-12-16", "Updated Open questions.") == 1


def test_insert_bullet_creates_section() -> None:
    updated = insert_note_bullet("# Widget\n", "2026-12-16", "Created the note.")
    assert "## Changelog" in updated
    assert "- 2026-12-16 — Created the note." in updated


def test_append_row_keeps_dates_in_order(tmp_path: Path) -> None:
    original = (
        "# Changelog (knowledge base)\n\n"
        "| Date | Summary |\n"
        "|------|---------|\n"
        "| 2026-12-07 | Initial. |\n"
    )
    updated = append_vault_row(original, "2026-12-16", "Updated the widget note.")
    path = tmp_path / "changelog" / "CHANGELOG.md"
    path.parent.mkdir(parents=True)
    path.write_text(updated, encoding="utf-8")
    assert check_changelog_dates(tmp_path) == []
    assert count_rows(updated, "2026-12-16", "Updated the widget note.") == 1


def test_stamp_line_adds_one_id() -> None:
    bullet = "- 2026-12-16 — Updated Scope."
    stamped = stamp_added_line(bullet, "abc1234")
    assert stamped == "- 2026-12-16 — Updated Scope. `abc1234`"
    assert stamp_added_line(stamped or "", "def5678") is None
    row = "| 2026-12-16 | Updated the widget note. |"
    assert stamp_added_line(row, "abc1234") == (
        "| 2026-12-16 | Updated the widget note. `abc1234` |"
    )


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [
            "git",
            "-c",
            "user.email=test@example.com",
            "-c",
            "user.name=Test",
            "-c",
            "core.quotepath=false",
            *args,
        ],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr or result.stdout)
    return result


def _commit_all(root: Path, message: str) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-m", message)
    return _git(root, "rev-parse", "--short=7", "HEAD").stdout.strip()


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _seed(root: Path) -> None:
    _git(root, "-c", "init.defaultBranch=main", "init")
    _write(
        root,
        "objects/digital/widget.md",
        _note(
            body="## Scope\n\nOld.\n\n## Open questions\n\n- TBD\n",
            **{"last-updated": "2026-12-07"},
        )
        + "\n## Changelog\n\n- 2026-12-07 — Created the note.\n",
    )
    _write(
        root,
        "changelog/CHANGELOG.md",
        "# Changelog (knowledge base)\n\n"
        "| Date | Summary |\n"
        "|------|---------|\n"
        "| 2026-12-07 | Initial. |\n",
    )


def test_hook_records_staged_edit_and_second_pass_is_clean(tmp_path: Path) -> None:
    _seed(tmp_path)
    _commit_all(tmp_path, "init")
    note = tmp_path / "objects/digital/widget.md"
    note.write_text(
        note.read_text(encoding="utf-8").replace("Old.", "New.", 1),
        encoding="utf-8",
    )
    _git(tmp_path, "add", "-A")
    first = run_hook(tmp_path, today=DAY)
    assert first.changed
    assert any(message.startswith("objects/digital/widget.md: Updated Scope.") for message in first.messages)
    text = note.read_text(encoding="utf-8")
    assert count_bullets(text, "2026-12-16", "Updated Scope.") == 1
    changelog = (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8")
    assert count_rows(changelog, "2026-12-16", "Updated the widget note.") == 1

    retry = run_hook(tmp_path, today=DAY)
    assert retry.changed
    assert count_bullets(note.read_text(encoding="utf-8"), "2026-12-16", "Updated Scope.") == 1

    _git(tmp_path, "add", "-A")
    clean = run_hook(tmp_path, today=DAY)
    assert not clean.changed
    assert check_changelog_dates(tmp_path) == []


def test_hook_appends_another_row_for_a_later_commit(tmp_path: Path) -> None:
    _seed(tmp_path)
    _commit_all(tmp_path, "init")
    note = tmp_path / "objects/digital/widget.md"
    note.write_text(note.read_text(encoding="utf-8").replace("Old.", "New.", 1), encoding="utf-8")
    _git(tmp_path, "add", "-A")
    assert run_hook(tmp_path, today=DAY).changed
    _commit_all(tmp_path, "scope")

    note.write_text(note.read_text(encoding="utf-8").replace("- TBD", "- Done", 1), encoding="utf-8")
    _git(tmp_path, "add", "-A")
    second = run_hook(tmp_path, today=DAY)
    assert second.changed
    text = note.read_text(encoding="utf-8")
    assert count_bullets(text, "2026-12-16", "Updated Open questions.") == 1
    changelog = (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8")
    assert count_rows(changelog, "2026-12-16", "Updated the widget note.") == 2


def test_hook_ignores_excluded_and_last_updated_only(tmp_path: Path) -> None:
    _seed(tmp_path)
    _commit_all(tmp_path, "init")
    _write(tmp_path, "tools/ignored.md", "# Tool\n\nChanged.\n")
    note = tmp_path / "objects/digital/widget.md"
    note.write_text(
        note.read_text(encoding="utf-8").replace("2026-12-07", "2026-12-16", 1),
        encoding="utf-8",
    )
    before = note.read_text(encoding="utf-8")
    changelog_before = (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8")
    _git(tmp_path, "add", "-A")
    result = run_hook(tmp_path, today=DAY)
    assert not result.changed
    assert note.read_text(encoding="utf-8") == before
    assert (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8") == changelog_before


def test_hook_records_rename_and_delete(tmp_path: Path) -> None:
    _seed(tmp_path)
    _commit_all(tmp_path, "init")
    _git(tmp_path, "mv", "objects/digital/widget.md", "objects/digital/gadget.md")
    moved = run_hook(tmp_path, today=DAY)
    assert moved.changed
    gadget = (tmp_path / "objects/digital/gadget.md").read_text(encoding="utf-8")
    assert "Moved from objects/digital/widget.md." in gadget
    assert "Moved the widget note." in (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8")
    _commit_all(tmp_path, "rename")

    _git(tmp_path, "rm", "objects/digital/gadget.md")
    removed = run_hook(tmp_path, today=DAY)
    assert removed.changed
    assert not (tmp_path / "objects/digital/gadget.md").exists()
    assert "Removed the widget note." in (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8")


def test_stamp_writes_the_commit_that_added_the_line(tmp_path: Path) -> None:
    _seed(tmp_path)
    first = _commit_all(tmp_path, "init")
    note = tmp_path / "objects/digital/widget.md"
    note.write_text(note.read_text(encoding="utf-8").replace("Old.", "New.", 1), encoding="utf-8")
    _git(tmp_path, "add", "-A")
    assert run_hook(tmp_path, today=DAY).changed
    _git(tmp_path, "add", "-A")
    second = _commit_all(tmp_path, "scope")

    before = {
        "objects/digital/widget.md": note.read_text(encoding="utf-8"),
        "changelog/CHANGELOG.md": (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8"),
    }
    preview = plan_stamp(tmp_path)
    assert note.read_text(encoding="utf-8") == before["objects/digital/widget.md"]
    assert preview.edits
    apply_stamp(tmp_path, preview)
    stamped_note = note.read_text(encoding="utf-8")
    stamped_log = (tmp_path / "changelog/CHANGELOG.md").read_text(encoding="utf-8")
    assert f"Created the note. `{first}`" in stamped_note
    assert f"Updated Scope. `{second}`" in stamped_note
    assert f"`{first}`" not in stamped_log
    assert f"`{second}`" not in stamped_log
    assert check_changelog_dates(tmp_path) == []

    again = plan_stamp(tmp_path)
    assert again.edits == []


def test_stamp_ignores_amendment_bullets(tmp_path: Path) -> None:
    _git(tmp_path, "-c", "init.defaultBranch=main", "init")
    amendment = "- 1976-10-19 — Pub. L. 94–553, title I, § 101, 90 Stat. 2541"
    created = "- 2026-12-07 — Created the note."
    note_path = "sources/provisions/17-usc-101.md"
    _write(
        tmp_path,
        note_path,
        _note(
            title="Section 101",
            body=f"## Amendments\n\n{amendment}\n{created}\n",
        )
        + f"\n## Changelog\n\n{created}\n",
    )
    _write(
        tmp_path,
        "changelog/CHANGELOG.md",
        "# Changelog (knowledge base)\n\n"
        "| Date | Summary |\n"
        "|------|---------|\n"
        "| 2026-12-07 | Initial. |\n",
    )
    first = _commit_all(tmp_path, "init")
    note = tmp_path / note_path
    refreshed = "- 1980-12-12 — Pub. L. 96–517 inserted definition of “computer program”."
    note.write_text(
        note.read_text(encoding="utf-8").replace(
            f"{amendment}\n",
            f"{amendment}\n{refreshed}\n",
            1,
        ),
        encoding="utf-8",
    )
    _git(tmp_path, "add", "-A")
    assert run_hook(tmp_path, today=DAY).changed
    _git(tmp_path, "add", "-A")
    second = _commit_all(tmp_path, "refresh")

    apply_stamp(tmp_path, plan_stamp(tmp_path))
    stamped = note.read_text(encoding="utf-8")
    amendments, changelog = stamped.split("## Changelog", 1)
    assert amendment in amendments
    assert refreshed in amendments
    assert created in amendments
    assert "`" not in amendments
    assert f"Created the note. `{first}`" in changelog
    assert f"`{second}`" in changelog
    assert plan_stamp(tmp_path).edits == []


def test_stamp_ignores_changelog_only_edits(tmp_path: Path) -> None:
    _seed(tmp_path)
    first = _commit_all(tmp_path, "init")
    note = tmp_path / "objects/digital/widget.md"
    note.write_text(
        note.read_text(encoding="utf-8").replace(
            "- 2026-12-07 — Created the note.\n",
            "- 2026-12-07 — Created the note.\n- 2026-12-16 — Touched the log.\n",
        ),
        encoding="utf-8",
    )
    log = tmp_path / "changelog/CHANGELOG.md"
    log.write_text(
        log.read_text(encoding="utf-8") + "| 2026-12-16 | Edited the changelog. |\n",
        encoding="utf-8",
    )
    log_only = _commit_all(tmp_path, "logs only")
    apply_stamp(tmp_path, plan_stamp(tmp_path))
    stamped = note.read_text(encoding="utf-8")
    assert f"Created the note. `{first}`" in stamped
    assert f"`{log_only}`" not in stamped
    assert "Touched the log. `" not in stamped
    assert "`" not in log.read_text(encoding="utf-8")


def test_hook_cli_stages_the_lines(tmp_path: Path) -> None:
    _seed(tmp_path)
    _commit_all(tmp_path, "init")
    note = tmp_path / "objects/digital/widget.md"
    note.write_text(note.read_text(encoding="utf-8").replace("Old.", "New.", 1), encoding="utf-8")
    _git(tmp_path, "add", "-A")
    result = CliRunner().invoke(main, ["changelog", "hook", "--root", str(tmp_path)])
    assert result.exit_code == 0
    staged = _git(tmp_path, "diff", "--cached", "--", "objects/digital/widget.md", "changelog/CHANGELOG.md").stdout
    assert "Updated Scope." in staged
    assert "Updated the widget note." in staged
    assert date.today().isoformat() in note.read_text(encoding="utf-8")
