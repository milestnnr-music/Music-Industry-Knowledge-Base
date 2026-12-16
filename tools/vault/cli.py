from __future__ import annotations

import sys
from pathlib import Path

import click

from vault.changelog import GitError, apply_stamp, plan_stamp, render_edit, run_hook
from vault.link import LinkError, format_summary, link_note, render_diff
from vault.models import Authority
from vault.scaffold import get_placement, plan_new_note, probe_relative, write_new_note
from vault.validate import validate_vault

_DEFAULT_ROOT = Path(__file__).resolve().parents[2]
_KINDS = ["concept", "example", "edge", "source", "moc", "provision"]


@click.group()
def main() -> None:
    """Manage and validate Music Industry Knowledge Base notes."""


@main.command("validate")
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    help="Vault root directory",
)
@click.option(
    "--rules",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="Path to schema/rules.yaml",
)
@click.option("--no-refs", is_flag=True, help="Skip cross-reference id checks")
@click.option("--no-changelog", is_flag=True, help="Skip ## Changelog body check")
@click.option(
    "--warnings",
    is_flag=True,
    help="Exit with code 1 on warnings as well as errors",
)
def validate_cmd(
    root: Path,
    rules: Path | None,
    no_refs: bool,
    no_changelog: bool,
    warnings: bool,
) -> None:
    """Lint frontmatter, path placement, id references, and changelog date order."""
    result = validate_vault(
        root,
        rules_path=rules,
        check_refs=not no_refs,
        check_changelog=not no_changelog,
    )

    for issue in result.issues:
        prefix = "error" if issue.severity == "error" else "warning"
        click.echo(f"{prefix}: {issue.relative}: {issue.message}")

    if result.issues:
        err_n = len(result.errors)
        warn_n = len(result.warnings)
        click.echo(f"\n{err_n} error(s), {warn_n} warning(s), {len(result.ids)} note(s) ok")
    else:
        click.echo(f"OK — {len(result.ids)} note(s) validated")

    if not result.ok:
        sys.exit(1)
    if warnings and result.warnings:
        sys.exit(1)


@main.command("placement")
@click.argument("folder")
@click.option("--index", is_flag=True, help="Placement for folder/_index.md")
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    hidden=True,
)
def placement_cmd(folder: str, index: bool, root: Path) -> None:
    """Show allowed kinds and inferred defaults for a vault folder."""
    _ = root
    placement = get_placement(folder, index=index)
    if placement is None:
        click.echo(f"No path rule matched probe: {probe_relative(folder, index=index)}")
        sys.exit(1)
    click.echo(f"probe: {placement.relative_probe}")
    click.echo(f"allowed kinds: {', '.join(placement.allowed_kinds)}")
    click.echo(f"default kind: {placement.default_kind()}")
    if placement.first_order:
        click.echo(f"first-order: {placement.first_order}")
    if placement.second_order:
        click.echo(f"second-order: {placement.second_order}")


@main.command("new")
@click.argument("slug")
@click.option(
    "--folder",
    "-f",
    type=str,
    default=None,
    help="Target folder relative to vault root (e.g. rights/monetary)",
)
@click.option(
    "--path",
    "-p",
    type=str,
    default=None,
    help="Full relative path (e.g. rights/monetary/my-topic.md)",
)
@click.option(
    "--kind",
    "-k",
    type=click.Choice(_KINDS, case_sensitive=False),
    default=None,
    help="Note kind; inferred from folder when omitted",
)
@click.option("--index", is_flag=True, help="Create folder/_index.md (moc)")
@click.option("--id", "note_id", type=str, default=None, help="Stable id override")
@click.option("--title", type=str, default="", show_default=True, help="Title (empty default)")
@click.option("--territory", type=str, default=None, help="Territory override")
@click.option("--edge-type", type=str, default=None, help="Required for edge notes")
@click.option("--from", "from_id", type=str, default=None, help="Edge from id")
@click.option("--to", "to_id", type=str, default=None, help="Edge to id")
@click.option(
    "--subject",
    multiple=True,
    help=(
        "Copyright subject id. Required on rights notes, musical license notes, "
        "and licenses/pays edges. Repeat on a rights note to name more than one."
    ),
)
@click.option(
    "--use",
    "use_id",
    multiple=True,
    help=(
        "Use note id. Required with --subject on rights notes, musical license "
        "notes, and licenses/pays edges. Repeat on a rights note to name more than one."
    ),
)
@click.option(
    "--sides",
    multiple=True,
    help=(
        "Subject id a use can attach to. Repeat for each. "
        "Uses notes default to concept/composition and concept/sound-recording."
    ),
)
@click.option(
    "--authority",
    type=click.Choice([item.value for item in Authority]),
    default=None,
    help="Source authority, most authoritative first (default definition)",
)
@click.option(
    "--inbox",
    is_flag=True,
    help="Inbox capture note (status inbox, confidence low)",
)
@click.option(
    "--no-changelog",
    is_flag=True,
    help="Write frontmatter only (no template body; vault validate will warn until ## Changelog is added)",
)
@click.option("--dry-run", is_flag=True, help="Print file contents without writing")
@click.option("--force", is_flag=True, help="Overwrite existing file")
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    help="Vault root directory",
)
def new_cmd(
    slug: str,
    folder: str | None,
    path: str | None,
    kind: str | None,
    index: bool,
    note_id: str | None,
    title: str,
    territory: str | None,
    edge_type: str | None,
    from_id: str | None,
    to_id: str | None,
    subject: tuple[str, ...],
    use_id: tuple[str, ...],
    sides: tuple[str, ...],
    authority: str | None,
    inbox: bool,
    no_changelog: bool,
    dry_run: bool,
    force: bool,
    root: Path,
) -> None:
    """Create a note with valid frontmatter and the body from templates/{kind}.md."""
    try:
        plan = plan_new_note(
            root,
            slug=slug,
            folder=folder,
            relative_path=path,
            index=index,
            kind=kind,
            note_id=note_id,
            title=title,
            territory=territory,
            edge_type=edge_type,
            from_id=from_id,
            to_id=to_id,
            subject=subject,
            use=use_id,
            sides=sides,
            authority=authority,
            inbox_capture=inbox,
            bare_body=no_changelog,
        )
    except (ValueError, FileExistsError) as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)

    if dry_run:
        click.echo(f"# would write: {plan.relative}")
        click.echo(plan.content, nl=False)
        return

    try:
        write_new_note(plan, force=force)
    except FileExistsError as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)

    click.echo(f"created {plan.relative} ({plan.meta['id']})")


@main.command("link")
@click.argument("path")
@click.option(
    "--write",
    "do_write",
    is_flag=True,
    help="Apply body and related edits in place",
)
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    help="Vault root directory",
)
def link_cmd(path: str, do_write: bool, root: Path) -> None:
    """Turn plaintext titles, aliases, and ids into Obsidian wikilinks.

    Preview is the default. PATH is a note that vault validate already checks
    and that currently has no errors.
    """
    try:
        outcome = link_note(root, path)
    except LinkError as exc:
        click.echo(f"error: {exc}", err=True)
        for detail in exc.details:
            click.echo(f"  {detail}", err=True)
        sys.exit(1)

    if outcome.changed:
        echo_diff(render_diff(outcome))
        click.echo()
    else:
        click.echo("no changes")
    click.echo(format_summary(outcome))

    if do_write and outcome.changed:
        outcome.path.write_text(outcome.updated, encoding="utf-8")
        click.echo(f"updated {outcome.relative}")


@main.command("sync")
@click.argument("instrument_id")
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    help="Vault root directory",
)
@click.option(
    "--cache",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Directory for the downloaded U.S. Code XML (default .vault/usc)",
)
def sync_cmd(instrument_id: str, root: Path, cache: Path | None) -> None:
    """Write or refresh the provision notes listed on an instrument source note.

    The note's provisions list holds ids such as provision/17-usc-115. The code
    token in the id selects the fetcher. Only usc is implemented.
    """
    from datetime import date

    from vault.parse import parse_note
    from vault.provision import (
        ProvisionError,
        fetch_title_xml,
        parse_provision_id,
        write_provision,
    )
    from vault.validate import validate_vault

    result = validate_vault(root, check_refs=False, check_changelog=False)
    relative = result.ids.get(instrument_id)
    if relative is None:
        click.echo(f"error: unknown instrument {instrument_id}", err=True)
        sys.exit(1)

    parsed = parse_note(root / relative, root)
    if parsed is None:
        click.echo(f"error: {relative} has no frontmatter", err=True)
        sys.exit(1)
    raw = parsed.metadata.get("provisions") or []
    provisions = raw if isinstance(raw, list) else [raw]
    provisions = [str(item) for item in provisions if str(item).strip()]
    if not provisions:
        click.echo(f"error: {instrument_id} has no provisions list", err=True)
        sys.exit(1)

    parsed_ids: list[tuple[str, str, int, str]] = []
    for provision_id in provisions:
        try:
            code, title, section = parse_provision_id(provision_id)
        except (ValueError, ProvisionError) as exc:
            click.echo(f"error: {provision_id}: {exc}", err=True)
            sys.exit(1)
        if code != "usc":
            click.echo(
                f"error: {provision_id}: no fetcher for code {code!r}",
                err=True,
            )
            sys.exit(1)
        parsed_ids.append((provision_id, code, title, section))

    cache_dir = cache or (root / ".vault" / "usc")
    today = date.today().isoformat()
    xml_by_title: dict[int, Path] = {}
    for title in sorted({item[2] for item in parsed_ids}):
        try:
            xml_by_title[title] = fetch_title_xml(title, cache_dir=cache_dir)
        except (ProvisionError, OSError) as exc:
            click.echo(f"error: title {title}: {exc}", err=True)
            sys.exit(1)

    for provision_id, _code, title, _section in parsed_ids:
        try:
            outcome = write_provision(
                root,
                xml_by_title[title],
                provision_id,
                instrument_id,
                today,
            )
        except (ProvisionError, ValueError) as exc:
            click.echo(f"error: {provision_id}: {exc}", err=True)
            sys.exit(1)
        label = getattr(outcome, "status", None) or getattr(outcome, "action", "wrote")
        dest = getattr(outcome, "relative", None) or getattr(outcome, "path", provision_id)
        click.echo(f"{label} {dest}")


@main.group("changelog")
def changelog_group() -> None:
    """Record staged note edits in note logs and the vault changelog."""


@changelog_group.command("hook")
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    help="Vault root directory",
)
def changelog_hook_cmd(root: Path) -> None:
    """Append factual changelog lines for the staged diff.

    Pre-commit runs this. The commit stops when the lines are not staged yet.
    """
    try:
        result = run_hook(root)
    except GitError as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)
    for message in result.messages:
        click.echo(message)
    if result.changed:
        click.echo("stage the changelog edits and commit again")
        sys.exit(1)


@changelog_group.command("stamp")
@click.option(
    "--write",
    "do_write",
    is_flag=True,
    help="Write commit ids into changelog lines",
)
@click.option(
    "--root",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=_DEFAULT_ROOT,
    help="Vault root directory",
)
def changelog_stamp_cmd(root: Path, do_write: bool) -> None:
    """Add the commit id to changelog lines that commit introduced.

    Preview is the default. The id is the commit that added the line, so
    `git show <id> -- <path>` is that version.
    """
    try:
        result = plan_stamp(root)
    except GitError as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)
    if result.edits:
        for edit in result.edits:
            echo_diff(render_edit(edit))
            click.echo()
    else:
        click.echo("no changes")
    if do_write:
        apply_stamp(root, result)
        for edit in result.edits:
            click.echo(f"updated {edit.relative}")


def echo_diff(diff: str) -> None:
    """Print a unified diff, coloring removals red and additions green on a terminal."""
    for line in diff.splitlines():
        if line.startswith(("---", "+++", "@@")):
            click.secho(line, fg="cyan")
        elif line.startswith("-"):
            click.secho(line, fg="red")
        elif line.startswith("+"):
            click.secho(line, fg="green")
        else:
            click.echo(line)


if __name__ == "__main__":
    main()