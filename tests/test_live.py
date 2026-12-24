"""Live smoke tests against https://www.universityadmissions.se (run with `-m live`)."""

from __future__ import annotations

import pytest

from universityadmissions import (
    SearchSite,
    SiteLanguage,
    SokFilter,
    SortOrder,
    UniversityAdmissionsClient,
)

pytestmark = pytest.mark.live


def test_live_reference_and_search() -> None:
    with UniversityAdmissionsClient(language=SiteLanguage.EN) as client:
        settings = client.get_settings()
        assert settings.defaultTerminEngelska

        terminer = client.get_terminer()
        assert terminer.semesters
        assert terminer.default_semester

        larosaten = client.get_larosaten()
        assert len(larosaten.universities) > 20

        examina = client.get_examina()
        assert len(examina.degrees) > 10

        amnen = client.get_amnen()
        assert len(amnen) > 5

        suggestions = client.suggest("machine")
        assert suggestions.ord or suggestions.titlar

        resp = client.search(
            "machine learning",
            semester=terminer.defaultTermin,
            filters=SokFilter.from_english(masters_level=True),
            sort=SortOrder.NAME_ASC,
        )
        assert resp.total_hits > 0
        assert resp.items
        first = resp.items[0].offering
        assert first.title
        assert first.university
        assert first.application_code

        both = client.search_sites(
            "",
            site=SearchSite.BOTH,
            semester="30",
            filters=SokFilter.from_english(universities=["lu"]),
        )
        assert both.antagning is not None
        assert both.universityadmissions is not None
        assert both.antagning.total_hits > 0
        assert both.universityadmissions.total_hits > 0
