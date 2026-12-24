"""Unit tests for sync and async clients using `httpx.MockTransport`."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
import pytest

from universityadmissions import (
    APIError,
    AsyncUniversityAdmissionsClient,
    DecodeError,
    MultiSiteSokResponse,
    QueueItError,
    SearchSite,
    SiteLanguage,
    SokFilter,
    UniversityAdmissionsClient,
)

XSSI = ")]}',\n"


def _xssi_json(data: Any) -> str:
    return XSSI + json.dumps(data)


def _sample_item(code: str, title: str) -> dict[str, Any]:
    return {
        "status": "anmalan.oppen",
        "valtTillstandPaAnmalan": "none",
        "startdatum": "2026-10-16",
        "slutdatum": "2027-01-15",
        "favorit": False,
        "terminsId": "30",
        "anmalningsalternativ": {
            "anmalningsalternativKod": code,
            "antagningsomgangKod": "IKHT27",
            "titel": title,
            "poang": "7.5",
            "poangEnhet": "hp",
            "organisationKod": "LTU",
            "organisation": "Luleå University of Technology",
            "program": False,
            "anmalningskod": f"IKHT27-LTU-{code}",
        },
    }


def _mock_handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/api/settings"):
        return httpx.Response(
            200,
            text=_xssi_json(
                {
                    "queueItUser": "antagning",
                    "enableCaptcha": True,
                    "defaultTerminSvenska": "28",
                    "defaultTerminEngelska": "30",
                    "maxFilstorlek": 20,
                }
            ),
        )
    if path.endswith("/api/sok/terminer"):
        return httpx.Response(
            200,
            text=_xssi_json(
                {
                    "terminer": [
                        {
                            "terminId": "30",
                            "beskrivning": "Autumn 2027",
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
        return httpx.Response(
            200,
            text=_xssi_json(
                {
                    "larosaten": [
                        {"larosate": "Luleå University of Technology", "larosateKod": "ltu"}
                    ]
                }
            ),
        )
    if path.endswith("/api/sok/examina"):
        return httpx.Response(
            200,
            text=_xssi_json({"examina": [{"examen": "Degree of Bachelor", "examenKod": "171"}]}),
        )
    if path.endswith("/api/sok/amnen"):
        return httpx.Response(
            200,
            text=_xssi_json([{"code": "500-", "name": "Technology", "subSubjects": []}]),
        )
    if path.endswith("/api/data/antagningsomgangar"):
        return httpx.Response(
            200,
            text=_xssi_json(
                [{"antagningsomgangskod": "HT2027", "benamning": "Autumn 2027", "status": "open"}]
            ),
        )
    if path.endswith("/api/data/lander/iso"):
        return httpx.Response(
            200,
            text=_xssi_json(
                [{"landskod": "SE", "namn": "SWEDEN", "landsnummer": "46", "isoLand": True}]
            ),
        )
    if path.endswith("/api/sok/sokforslag"):
        body = json.loads(request.content)
        assert body["terminsId"] == "30"
        return httpx.Response(
            200,
            text=_xssi_json(
                {
                    "ord": [{"label": "Python", "markera": "<b>Python</b>"}],
                    "titlar": [
                        {"label": "Python Programming", "markera": "<b>Python</b> Programming"}
                    ],
                }
            ),
        )
    if path.endswith(("/api/sok", "/api/sok/publik")):
        body = json.loads(request.content)
        page = body.get("sida") or 1
        if page == 1:
            items = [_sample_item("10001", "Course Page 1")] * 50
        elif page == 2:
            items = [_sample_item("10002", "Course Page 2")]
        else:
            items = []
        return httpx.Response(
            200,
            text=_xssi_json(
                {
                    "sokresultatItems": items,
                    "totaltAntalTraffar": 51,
                    "termin": body.get("termin", "30"),
                    "antalValdaFilter": len(body.get("sokfilter", {})),
                }
            ),
        )
    return httpx.Response(404, text="not found")


def test_sync_client_endpoints_and_pagination() -> None:
    transport = httpx.MockTransport(_mock_handler)
    with (
        httpx.Client(transport=transport) as raw_client,
        UniversityAdmissionsClient(http_client=raw_client) as client,
    ):
        assert client.get_settings().default_semester_english == "30"
        assert client.get_semesters().default_semester == "30"
        assert client.get_universities().universities[0].code == "ltu"
        assert client.get_degrees().degrees[0].code == "171"
        assert client.get_subjects()[0].name == "Technology"
        assert client.get_admission_rounds()[0].round_code == "HT2027"
        assert client.get_countries()[0].country_code == "SE"

        suggestions = client.suggest("py")
        assert suggestions.words[0].label == "Python"
        assert suggestions.titles[0].label == "Python Programming"

        resp = client.search("python", filters=SokFilter.from_english(distance=True))
        assert resp.total_hits == 51
        assert resp.active_filter_count == 1
        assert resp.items[0].offering.title == "Course Page 1"

        all_items = list(client.iter_search("python"))
        assert len(all_items) == 51
        assert all_items[0].offering.application_option_code == "10001"
        assert all_items[-1].offering.application_option_code == "10002"

        pub = client.search_public("python")
        assert pub.total_hits == 51


def test_async_client_endpoints_and_pagination() -> None:
    async def run() -> None:
        transport = httpx.MockTransport(_mock_handler)
        async with (
            httpx.AsyncClient(transport=transport) as raw_client,
            AsyncUniversityAdmissionsClient(
                language=SiteLanguage.SV, http_client=raw_client
            ) as client,
        ):
            assert client._api_url("sok").startswith("https://www.antagning.se/se/api/")
            terminer = await client.get_terminer()
            assert terminer.defaultTermin == "30"
            items = [item async for item in client.iter_search("python")]
            assert len(items) == 51

    asyncio.run(run())


def test_error_handling() -> None:
    def error_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/api/settings"):
            return httpx.Response(503, text="Service Unavailable")
        if request.url.path.endswith("/api/sok/terminer"):
            return httpx.Response(200, text="not-json")
        if request.url.path.endswith("/api/sok/examina"):
            return httpx.Response(
                302,
                headers={"location": "https://vanta.antagning.se/?c=antagning"},
            )
        if "vanta.antagning.se" in str(request.url):
            return httpx.Response(200, text="<html>Queue</html>")
        return httpx.Response(404)

    transport = httpx.MockTransport(error_handler)
    with (
        httpx.Client(transport=transport, follow_redirects=True) as raw_client,
        UniversityAdmissionsClient(http_client=raw_client) as client,
    ):
        with pytest.raises(APIError) as exc_api:
            client.get_settings()
        assert exc_api.value.status_code == 503

        with pytest.raises(DecodeError):
            client.get_terminer()

        with pytest.raises(QueueItError):
            client.get_examina()


def test_multi_site_search_default_and_both() -> None:
    seen_urls: list[str] = []

    def multi_handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        if request.url.path.endswith("/api/sok"):
            is_sv = "/se/" in request.url.path
            title = "Svensk kurs" if is_sv else "English course"
            return httpx.Response(
                200,
                text=_xssi_json(
                    {
                        "sokresultatItems": [_sample_item("10001", title)],
                        "totaltAntalTraffar": 1,
                        "termin": "30",
                        "antalValdaFilter": 0,
                    }
                ),
            )
        return httpx.Response(404)

    assert SearchSite.normalize("antign") == SearchSite.ANTAGNING
    assert SearchSite.normalize("universityadmissions") == SearchSite.UNIVERSITYADMISSIONS
    assert SearchSite.normalize("both") == SearchSite.BOTH

    transport = httpx.MockTransport(multi_handler)
    with (
        httpx.Client(transport=transport) as raw_client,
        UniversityAdmissionsClient(http_client=raw_client) as client,
    ):
        assert client.language == SiteLanguage.SV

        # Default site = Antagning ("antagning")
        default_res = client.search_sites("python")
        assert isinstance(default_res, MultiSiteSokResponse)
        dumped_default = default_res.model_dump(exclude_none=True)
        assert list(dumped_default.keys()) == ["antagning"]
        assert dumped_default["antagning"]["sokresultatItems"][0]["anmalningsalternativ"][
            "titel"
        ] == ("Svensk kurs")

        # UniversityAdmissions only
        en_res = client.search_sites("python", site=SearchSite.UNIVERSITYADMISSIONS)
        dumped_en = en_res.model_dump(exclude_none=True)
        assert list(dumped_en.keys()) == ["universityadmissions"]
        assert dumped_en["universityadmissions"]["sokresultatItems"][0]["anmalningsalternativ"][
            "titel"
        ] == ("English course")

        # Both sites with all_pages=True
        both_res = client.search_sites("python", site="both", all_pages=True)
        dumped_both = both_res.model_dump(exclude_none=True)
        assert set(dumped_both.keys()) == {"antagning", "universityadmissions"}

    async def run_async() -> None:
        async_transport = httpx.MockTransport(multi_handler)
        async with (
            httpx.AsyncClient(transport=async_transport) as raw_async,
            AsyncUniversityAdmissionsClient(http_client=raw_async) as aclient,
        ):
            res = await aclient.search_sites("python", site=SearchSite.BOTH, all_pages=True)
            assert res.antagning is not None
            assert res.universityadmissions is not None
            assert res.antagning.items[0].offering.title == "Svensk kurs"
            assert res.universityadmissions.items[0].offering.title == "English course"

    asyncio.run(run_async())
