"""Unit tests for reference lookup and resolution helpers."""

from __future__ import annotations

import pytest

from universityadmissions import (
    Amne,
    Examen,
    Larosate,
    ResolutionError,
    Termin,
    flatten_amnen,
    match_amnen,
    match_larosaten,
    resolve_examen,
    resolve_larosate,
    resolve_termin,
)


def test_resolve_larosate_prefers_word_boundary_over_substring() -> None:
    universities = [
        Larosate(larosate="Johannelund School of Theology", larosateKod="jth"),
        Larosate(larosate="Lund University", larosateKod="lu"),
        Larosate(larosate="Luleå University of Technology", larosateKod="ltu"),
    ]
    assert resolve_larosate(universities, "lund").larosateKod == "lu"
    assert resolve_larosate(universities, "LU").larosateKod == "lu"
    assert resolve_larosate(universities, "Lund University").larosateKod == "lu"
    assert [u.larosateKod for u in match_larosaten(universities, "lund")] == ["lu", "jth"]

    with pytest.raises(ResolutionError):
        resolve_larosate(universities, "university")

    with pytest.raises(ResolutionError):
        resolve_larosate(universities, "nonexistent")


def test_resolve_termin_and_examen() -> None:
    semesters = [
        Termin(terminId="28", beskrivning="Spring 2027", kalenderAr=2027, period1=1, period2=2),
        Termin(terminId="30", beskrivning="Autumn 2027", kalenderAr=2027, period1=4, period2=5),
    ]
    assert resolve_termin(semesters, "30").beskrivning == "Autumn 2027"
    assert resolve_termin(semesters, "autumn 2027").terminId == "30"
    with pytest.raises(ResolutionError):
        resolve_termin(semesters, "2027")

    degrees = [
        Examen(examen="Degree of Bachelor", examenKod="171"),
        Examen(examen="Engineering (Master of Science)", examenKod="211"),
    ]
    assert resolve_examen(degrees, "171").examen == "Degree of Bachelor"
    assert resolve_examen(degrees, "Degree of Bachelor").examenKod == "171"


def test_flatten_and_match_amnen() -> None:
    tree = [
        Amne(
            code="500-",
            name="Technology",
            level=1,
            subSubjects=[
                Amne(code="500-10-", name="Computer Science", level=2, webName="computer_science")
            ],
        )
    ]
    flat = flatten_amnen(tree)
    assert [s.code for s in flat] == ["500-", "500-10-"]
    matches = match_amnen(tree, "computer")
    assert len(matches) == 1
    assert matches[0].code == "500-10-"
