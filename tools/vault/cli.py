from __future__ import annotations

import sys
from pathlib import Path

import click

from vault.link import LinkError, format_summary, link_note, render_diff
from vault.scaffold import get_placement, plan_new_note, probe_relative, write_new_note
from vault.validate import validate_vault

_DEFAULT_ROOT = Path(__file__).resolve().parents[2]
_KINDS = ["concept", "example", "edge", "source", "moc"]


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
    """Lint frontmatter, path placement, and id references."""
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
    type=str,
    default=None,
    help="Copyright subject id (required on rights notes and licenses/pays edges)",
)
@click.option(
    "--use",
    "use_id",
    type=str,
    default=None,
    help="Use note id (required with --subject on rights notes and licenses/pays edges)",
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
    type=click.Choice(["historical", "definitional", "speculative", "feed"]),
    default=None,
    help="Source authority (default definitional)",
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
    subject: str | None,
    use_id: str | None,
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