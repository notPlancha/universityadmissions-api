"""CLI tests using Typer's CliRunner and mocked HTTP transport."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from universityadmissions import UniversityAdmissionsClient, cli
from universityadmissions.enums import SiteLanguage

runner = CliRunner()
XSSI = ")]}',\n"


def _xssi(data: Any) -> str:
    return XSSI + json.dumps(data)


def _mock_cli_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    is_sv = "/se/" in path
    if path.endswith("/api/sok/terminer"):
        desc = "Hösten 2027" if is_sv else "Autumn 2027"
        return httpx.Response(
            200,
            text=_xssi(
                {
                    "terminer": [
                        {
                            "terminId": "30",
                            "beskrivning": desc,
                            "kalenderAr": 2027,
                            "period1": 4,
                            "period2": 5,
                        }
                    ],
                    "defaultTermin": "30",
                }
            ),
        )
    if path.endswith("/api/sok/larosaten"):
        jth_name = "Johannelunds teologiska högskola" if is_sv else "Johannelund School of Theology"
        lund_name = "Lunds universitet" if is_sv else "Lund University"
        return httpx.Response(
            200,
            text=_xssi(
                {
                    "larosaten": [
                        {"larosate": jth_name, "larosateKod": "jth"},
                        {"larosate": lund_name, "larosateKod": "lu"},
                    ]
                }
            ),
        )
    if path.endswith("/api/sok/examina"):
        return httpx.Response(
            200,
            text=_xssi({"examina": [{"examen": "Degree of Bachelor", "examenKod": "171"}]}),
        )
    if path.endswith("/api/sok/amnen"):
        return httpx.Response(
            200,
            text=_xssi([{"code": "500-10-", "name": "Computer Science", "level": 2}]),
        )
    if path.endswith("/api/sok/sokforslag"):
        return httpx.Response(
            200,
            text=_xssi({"ord": [{"label": "Machine", "markera": "<b>Machine</b>"}], "titlar": []}),
        )
    if path.endswith("/api/sok"):
        body = json.loads(request.content)
        assert body["termin"] == "30"
        assert body["sokfilter"]["larosaten"] == ["lu"]
        title = (
            "Kandidatprogram i ekonomi och samhälle"
            if is_sv
            else "Bachelor Programme in Economy and Society"
        )
        return httpx.Response(
            200,
            text=_xssi(
                {
                    "sokresultatItems": [
                        {
                            "status": "anmalan.oppen",
                            "valtTillstandPaAnmalan": "none",
                            "favorit": False,
                            "terminsId": "30",
                            "anmalningsalternativ": {
                                "anmalningsalternativKod": "80400",
                                "antagningsomgangKod": "IKHT27",
                                "titel": title,
                                "poang": "180.0",
                                "poangEnhet": "hp",
                                "organisationKod": "LU",
                                "organisation": "Lunds universitet" if is_sv else "Lund University",
                                "program": True,
                                "anmalningskod": "IKHT27-LU-80400",
                            },
                        }
                    ],
                    "totaltAntalTraffar": 1,
                    "termin": "30",
                    "antalValdaFilter": 1,
                }
            ),
        )
    return httpx.Response(404)


@pytest.fixture
def mock_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    def factory(language: SiteLanguage) -> UniversityAdmissionsClient:
        transport = httpx.MockTransport(_mock_cli_handler)
        raw = httpx.Client(transport=transport)
        return UniversityAdmissionsClient(language=language, http_client=raw)

    monkeypatch.setattr(cli, "_client_factory", factory)


def test_cli_reference_commands(mock_cli: None) -> None:
    res_sem = runner.invoke(cli.app, ["semesters", "--json"])
    assert res_sem.exit_code == 0
    assert json.loads(res_sem.stdout)[0]["terminId"] == "30"

    res_uni = runner.invoke(cli.app, ["universities", "--query", "lund", "--json"])
    assert res_uni.exit_code == 0
    assert json.loads(res_uni.stdout)[0]["larosateKod"] == "lu"

    res_deg = runner.invoke(cli.app, ["degrees"])
    assert res_deg.exit_code == 0
    assert "Degree of Bachelor" in res_deg.stdout

    res_sub = runner.invoke(cli.app, ["subjects", "--query", "computer"])
    assert res_sub.exit_code == 0
    assert "Computer Science" in res_sub.stdout

    res_sug = runner.invoke(cli.app, ["suggest", "machine", "--semester", "Autumn 2027"])
    assert res_sug.exit_code == 0
    assert "Machine" in res_sug.stdout


def test_cli_search_all_and_output(mock_cli: None, tmp_path: Path) -> None:
    out_file = tmp_path / "lund.json"
    # Default site is antagning, even with English semester/university names
    res = runner.invoke(
        cli.app,
        [
            "search",
            "--university",
            "Lund University",
            "--semester",
            "Autumn 2027",
            "--all",
            "--json",
            "--output",
            str(out_file),
        ],
    )
    assert res.exit_code == 0
    parsed = json.loads(res.stdout)
    assert list(parsed.keys()) == ["antagning"]
    assert parsed["antagning"]["sokresultatItems"][0]["anmalningsalternativ"]["anmalningskod"] == (
        "IKHT27-LU-80400"
    )
    assert json.loads(out_file.read_text(encoding="utf-8")) == parsed

    # --site both returns both "antagning" and "universityadmissions" top-level keys
    res_both = runner.invoke(
        cli.app,
        [
            "search",
            "--site",
            "both",
            "--university",
            "lu",
            "--semester",
            "30",
            "--json",
        ],
    )
    assert res_both.exit_code == 0
    parsed_both = json.loads(res_both.stdout)
    assert set(parsed_both.keys()) == {"antagning", "universityadmissions"}
    assert parsed_both["antagning"]["sokresultatItems"][0]["anmalningsalternativ"]["titel"] == (
        "Kandidatprogram i ekonomi och samhälle"
    )
    assert parsed_both["universityadmissions"]["sokresultatItems"][0]["anmalningsalternativ"][
        "titel"
    ] == ("Bachelor Programme in Economy and Society")


def test_cli_unknown_university_exits_nonzero(mock_cli: None) -> None:
    res = runner.invoke(cli.app, ["search", "--university", "UnknownUni"])
    assert res.exit_code == 1
