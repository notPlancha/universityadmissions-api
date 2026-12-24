"""Typer CLI for searching Antagning.se and UniversityAdmissions.se."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.table import Table

from universityadmissions.client import UniversityAdmissionsClient
from universityadmissions.enums import (
    InstructionLanguage,
    SearchSite,
    SiteLanguage,
    SortOrder,
    StudyPace,
)
from universityadmissions.exceptions import UniversityAdmissionsError
from universityadmissions.models.search import SokFilter, SokResponse

app = typer.Typer(
    name="universityadmissions",
    help="Search courses and programmes on Antagning.se and UniversityAdmissions.se.",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)

ClientFactory = Callable[[SiteLanguage], UniversityAdmissionsClient]


def _default_client_factory(language: SiteLanguage) -> UniversityAdmissionsClient:
    return UniversityAdmissionsClient(language=language)


_client_factory: ClientFactory = _default_client_factory


def _print_json(data: Any) -> None:
    typer.echo(json.dumps(data, indent=2, ensure_ascii=False))


def _write_json_file(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _primary_language_for_site(site: SearchSite) -> SiteLanguage:
    return SiteLanguage.EN if site == SearchSite.UNIVERSITYADMISSIONS else SiteLanguage.SV


def _render_results_table(label: str, resp: SokResponse) -> None:
    items = resp.sokresultatItems
    table = Table(title=f"{label} ({len(items)} shown / {resp.totaltAntalTraffar} total)")
    table.add_column("Code", style="cyan", no_wrap=True)
    table.add_column("Type", no_wrap=True)
    table.add_column("Credits", justify="right", no_wrap=True)
    table.add_column("University")
    table.add_column("Title", style="bold")
    table.add_column("Status", no_wrap=True)

    for item in items:
        off = item.anmalningsalternativ
        code = off.anmalningskod or off.anmalningsalternativKod
        kind = "Programme" if off.program else "Course"
        credits_str = f"{off.poang} {off.poangEnhet}".strip()
        table.add_row(code, kind, credits_str, off.organisation, off.titel, item.status)

    console.print(table)


@app.command()
def semesters(
    query: Annotated[str, typer.Option("--query", "-q", help="Filter by ID or name.")] = "",
    lang: Annotated[SiteLanguage, typer.Option("--lang", help="Site language (sv/en).")] = (
        SiteLanguage.SV
    ),
    as_json: Annotated[bool, typer.Option("--json", help="Output exact website JSON.")] = False,
) -> None:
    """List available semesters."""
    try:
        with _client_factory(lang) as client:
            resp = client.get_terminer()
            items = client.find_terminer(query) if query else resp.terminer
    except UniversityAdmissionsError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        _print_json([item.model_dump() for item in items])
        return

    table = Table(title=f"Semesters (default: {resp.defaultTermin})")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Description", style="bold")
    table.add_column("Year")
    table.add_column("Default")
    for t in items:
        is_def = "yes" if t.terminId == resp.defaultTermin else ""
        table.add_row(t.terminId, t.beskrivning, str(t.kalenderAr), is_def)
    console.print(table)


@app.command()
def universities(
    query: Annotated[str, typer.Option("--query", "-q", help="Filter by code or name.")] = "",
    lang: Annotated[SiteLanguage, typer.Option("--lang", help="Site language (sv/en).")] = (
        SiteLanguage.SV
    ),
    as_json: Annotated[bool, typer.Option("--json", help="Output exact website JSON.")] = False,
) -> None:
    """List universities and institution codes."""
    try:
        with _client_factory(lang) as client:
            items = client.find_larosaten(query)
    except UniversityAdmissionsError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        _print_json([item.model_dump() for item in items])
        return

    table = Table(title=f"Universities ({len(items)})")
    table.add_column("Code", style="cyan", no_wrap=True)
    table.add_column("Name", style="bold")
    for u in items:
        if u.larosate.strip():
            table.add_row(u.larosateKod, u.larosate.strip())
    console.print(table)


@app.command()
def degrees(
    query: Annotated[str, typer.Option("--query", "-q", help="Filter by code or name.")] = "",
    lang: Annotated[SiteLanguage, typer.Option("--lang", help="Site language (sv/en).")] = (
        SiteLanguage.SV
    ),
    as_json: Annotated[bool, typer.Option("--json", help="Output exact website JSON.")] = False,
) -> None:
    """List degree types and codes."""
    try:
        with _client_factory(lang) as client:
            items = client.find_examina(query)
    except UniversityAdmissionsError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        _print_json([item.model_dump() for item in items])
        return

    table = Table(title=f"Degrees ({len(items)})")
    table.add_column("Code", style="cyan", no_wrap=True)
    table.add_column("Name", style="bold")
    for d in items:
        table.add_row(d.examenKod, d.examen)
    console.print(table)


@app.command()
def subjects(
    query: Annotated[str, typer.Option("--query", "-q", help="Filter by code or name.")] = "",
    lang: Annotated[SiteLanguage, typer.Option("--lang", help="Site language (sv/en).")] = (
        SiteLanguage.SV
    ),
    as_json: Annotated[bool, typer.Option("--json", help="Output exact website JSON.")] = False,
) -> None:
    """List subject codes from the hierarchical subject catalog."""
    try:
        with _client_factory(lang) as client:
            items = client.find_amnen(query)
    except UniversityAdmissionsError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        _print_json([item.model_dump() for item in items])
        return

    table = Table(title=f"Subjects ({len(items)})")
    table.add_column("Code", style="cyan", no_wrap=True)
    table.add_column("Level")
    table.add_column("Name", style="bold")
    for s in items:
        indent = "  " * max(0, (s.level or 1) - 1)
        table.add_row(s.code, str(s.level or ""), f"{indent}{s.name}")
    console.print(table)


@app.command()
def suggest(
    query: Annotated[str, typer.Argument(help="Search term to autocomplete.")],
    semester: Annotated[
        str | None, typer.Option("--semester", "-s", help="Semester ID or name.")
    ] = None,
    lang: Annotated[SiteLanguage, typer.Option("--lang", help="Site language (sv/en).")] = (
        SiteLanguage.SV
    ),
    as_json: Annotated[bool, typer.Option("--json", help="Output exact website JSON.")] = False,
) -> None:
    """Get search autocomplete suggestions (`sokforslag`)."""
    try:
        with _client_factory(lang) as client:
            resolved_sem = client.resolve_semester(semester).terminId if semester else None
            resp = client.suggest(query, semester_id=resolved_sem)
    except UniversityAdmissionsError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        _print_json(resp.model_dump())
        return

    if resp.ord:
        console.print("[bold]Keywords:[/bold] " + ", ".join(item.label for item in resp.ord))
    if resp.titlar:
        console.print("[bold]Titles:[/bold]")
        for item in resp.titlar:
            console.print(f"  - {item.label}")


@app.command()
def search(
    query: Annotated[str, typer.Argument(help="Free-text search query.")] = "",
    site: Annotated[
        SearchSite,
        typer.Option(
            "--site",
            help="Portal to search: antagning, universityadmissions, or both.",
        ),
    ] = SearchSite.ANTAGNING,
    semester: Annotated[
        str | None, typer.Option("--semester", "-s", help="Semester ID ('30') or name.")
    ] = None,
    university: Annotated[
        list[str] | None,
        typer.Option("--university", "-u", help="University code ('lu') or name (repeatable)."),
    ] = None,
    subject: Annotated[
        list[str] | None,
        typer.Option("--subject", help="Subject code (repeatable)."),
    ] = None,
    courses: Annotated[bool, typer.Option("--courses", help="Include courses only.")] = False,
    programmes: Annotated[
        bool, typer.Option("--programmes", help="Include programmes only.")
    ] = False,
    bachelor: Annotated[bool, typer.Option("--bachelor", help="Bachelor's level.")] = False,
    masters: Annotated[bool, typer.Option("--masters", help="Master's level.")] = False,
    preparatory: Annotated[bool, typer.Option("--preparatory", help="Preparatory level.")] = False,
    distance: Annotated[bool, typer.Option("--distance", help="Distance courses only.")] = False,
    distance_no_meetings: Annotated[
        bool, typer.Option("--distance-no-meetings", help="Distance without campus meetings.")
    ] = False,
    open_only: Annotated[
        bool, typer.Option("--open-only", help="Open for application only.")
    ] = False,
    no_prerequisites: Annotated[
        bool, typer.Option("--no-prerequisites", help="No entry requirements.")
    ] = False,
    pace: Annotated[StudyPace | None, typer.Option("--pace", help="Study pace filter.")] = None,
    instruction_language: Annotated[
        InstructionLanguage | None,
        typer.Option("--instruction-language", help="Instruction language (en/sv/other)."),
    ] = None,
    degree: Annotated[str | None, typer.Option("--degree", help="Degree code or name.")] = None,
    min_credits: Annotated[
        float | None, typer.Option("--min-credits", help="Minimum credits (hp).")
    ] = None,
    max_credits: Annotated[
        float | None, typer.Option("--max-credits", help="Maximum credits (hp).")
    ] = None,
    sort: Annotated[SortOrder, typer.Option("--sort", help="Sort order.")] = SortOrder.RELEVANCE,
    page: Annotated[int, typer.Option("--page", help="Page number (when not using --all).")] = 1,
    fetch_all: Annotated[bool, typer.Option("--all", help="Fetch all pages sequentially.")] = False,
    max_pages: Annotated[
        int | None, typer.Option("--max-pages", help="Maximum pages when using --all.")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Output exact website JSON.")] = False,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write exact JSON results to file.")
    ] = None,
) -> None:
    """Search courses and programmes across Antagning.se, UniversityAdmissions.se, or both."""
    primary_lang = _primary_language_for_site(site)
    try:
        with _client_factory(primary_lang) as client:
            resolved_sem = client.resolve_semester(semester).terminId if semester else None
            resolved_unis = (
                [client.resolve_university(u).larosateKod for u in university]
                if university
                else None
            )
            resolved_degree = client.resolve_degree(degree).examenKod if degree else None

            sokfilter = SokFilter.from_english(
                courses=True if courses else None,
                programmes=True if programmes else None,
                universities=resolved_unis,
                subjects=subject,
                bachelor_level=True if bachelor else None,
                masters_level=True if masters else None,
                preparatory_level=True if preparatory else None,
                distance=True if distance else None,
                distance_without_meetings=True if distance_no_meetings else None,
                open_for_application=True if open_only else None,
                no_prerequisites=True if no_prerequisites else None,
                study_pace=pace,
                language_of_instruction=instruction_language,
                degree=resolved_degree,
                min_credits=min_credits,
                max_credits=max_credits,
            )

            multi_resp = client.search_sites(
                query,
                site=site,
                semester=resolved_sem,
                filters=sokfilter,
                sort=sort,
                page=None if fetch_all else page,
                all_pages=fetch_all,
                max_pages=max_pages,
                keep_pages=False,
            )
    except UniversityAdmissionsError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    payload_out = multi_resp.model_dump(exclude_none=True)

    if output is not None:
        _write_json_file(output, payload_out)
        if not as_json:
            total_items = sum(
                len(resp.sokresultatItems)
                for resp in (multi_resp.antagning, multi_resp.universityadmissions)
                if resp is not None
            )
            console.print(f"Wrote {total_items} items across {list(payload_out)} to {output}")

    if as_json:
        _print_json(payload_out)
        return

    if multi_resp.antagning is not None:
        _render_results_table("antagning (Antagning.se)", multi_resp.antagning)
    if multi_resp.universityadmissions is not None:
        _render_results_table(
            "universityadmissions (UniversityAdmissions.se)", multi_resp.universityadmissions
        )


def main() -> None:
    """Console script entry point."""
    app()
