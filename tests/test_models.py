"""Unit tests for Pydantic models, exact website JSON names, and English aliases."""

from __future__ import annotations

from universityadmissions import (
    Amne,
    InstructionLanguage,
    SettingsResponse,
    SokFilter,
    SokRequest,
    SokResponse,
    SortOrder,
    StudyPace,
    TerminerResponse,
)


def test_sok_filter_exact_and_english_aliases() -> None:
    swedish = SokFilter(
        kurs=True,
        program=False,
        larosaten=["KTH", "LTU"],
        avanceradNiva=True,
        distans=True,
        studietakt=StudyPace.FULL_TIME,
        undervisningssprak=InstructionLanguage.ENGLISH,
        minPoang=7.5,
        maxPoang=30.0,
    )
    english = SokFilter.from_english(
        courses=True,
        programmes=False,
        universities=["KTH", "LTU"],
        masters_level=True,
        distance=True,
        study_pace=StudyPace.FULL_TIME,
        language_of_instruction=InstructionLanguage.ENGLISH,
        min_credits=7.5,
        max_credits=30.0,
    )
    dict_english = SokFilter.model_validate(
        {
            "courses": True,
            "programmes": False,
            "universities": ["KTH", "LTU"],
            "masters_level": True,
            "distance": True,
            "study_pace": "full_time",
            "language_of_instruction": "en",
            "min_credits": 7.5,
            "max_credits": 30.0,
        }
    )

    expected = {
        "kurs": True,
        "program": False,
        "larosaten": ["KTH", "LTU"],
        "avanceradNiva": True,
        "distans": True,
        "studietakt": "full_time",
        "undervisningssprak": "en",
        "minPoang": 7.5,
        "maxPoang": 30.0,
    }
    assert swedish.model_dump(exclude_none=True) == expected
    assert english.model_dump(exclude_none=True) == expected
    assert dict_english.model_dump(exclude_none=True) == expected
    assert english.courses is True
    assert english.distance is True
    assert english.universities == ["KTH", "LTU"]
    assert english.min_credits == 7.5


def test_sok_request_serialization_matches_website() -> None:
    req = SokRequest(
        fritext="machine learning",
        termin="30",
        keepPages=True,
        sortering=SortOrder.RELEVANCE,
        sokfilter=SokFilter.from_english(programmes=True, masters_level=True),
    )
    assert req.model_dump(exclude_none=True) == {
        "fritext": "machine learning",
        "termin": "30",
        "keepPages": True,
        "sortering": "relevance",
        "sokfilter": {
            "program": True,
            "avanceradNiva": True,
        },
    }
    assert req.query == "machine learning"
    assert req.semester == "30"
    assert req.filters.programmes is True


def test_sok_response_exact_fields_and_english_aliases() -> None:
    payload = {
        "sokresultatItems": [
            {
                "status": "anmalan.oppen",
                "valtTillstandPaAnmalan": "none",
                "startdatum": "2026-10-16",
                "slutdatum": "2027-01-15",
                "favorit": False,
                "terminsId": "30",
                "anmalningsalternativ": {
                    "anmalningsalternativKod": "80915",
                    "antagningsomgangKod": "MASTERHT27",
                    "titel": "Master in Computer Science",
                    "poang": "120.0",
                    "poangEnhet": "hp",
                    "organisationKod": "KAU",
                    "organisation": "Karlstad University",
                    "kursbeskrivningUrl": "https://www.kau.se/en/tamcs",
                    "studietakt": 100,
                    "undervisningstid": "DAG",
                    "utbildningsniva": "adv",
                    "studieort": "Karlstad",
                    "antalTraffar": -1,
                    "valfriaTraffarPaPlats": -1,
                    "obligatoriskaTraffarDistans": -1,
                    "valfriaTraffarDistans": -1,
                    "terminsPeriod": 1,
                    "ar": 2027,
                    "arPeriod": 4,
                    "startperiod": None,
                    "program": True,
                    "undervisningsform": "NML",
                    "anmalningskod": "MASTERHT27-KAU-80915",
                    "studieavgiftTotal": 310000,
                    "studieavgiftDelsumma": 77500,
                    "forkunskapskrav": {"beskrivning": "", "gy11": None, "gy25": None},
                    "forkunskapskravTyp": 234,
                    "undervisningssprak": "English",
                    "startvecka": 202735,
                    "slutvecka": 0,
                    "anmalanUrl": None,
                    "examinaNamn": [],
                    "valdaAmnesNamn": ["Computer Science"],
                    "oppnarForSenAnmalanDatum": None,
                    "distansBeskrivning": "",
                    "educationEventId": "e.uoh.kau.tamcs.80915.20272",
                },
            }
        ],
        "totaltAntalTraffar": 120,
        "termin": "30",
        "antalValdaFilter": 2,
    }

    resp = SokResponse.model_validate(payload)
    assert resp.totaltAntalTraffar == 120
    assert resp.total_hits == 120
    assert resp.total_pages == 3
    assert resp.active_filter_count == 2
    assert len(resp.items) == 1

    item = resp.items[0]
    assert item.terminsId == "30"
    assert item.semester_id == "30"
    assert item.selected_state == "none"
    assert item.is_favourite is False

    off = item.offering
    assert off.titel == "Master in Computer Science"
    assert off.title == "Master in Computer Science"
    assert off.organisation == "Karlstad University"
    assert off.university == "Karlstad University"
    assert off.university_code == "KAU"
    assert off.credits == "120.0"
    assert off.credits_value == 120.0
    assert off.is_programme is True
    assert off.application_code == "MASTERHT27-KAU-80915"
    assert off.tuition_fee_total == 310000
    assert off.subject_names == ["Computer Science"]


def test_reference_models_aliases() -> None:
    settings = SettingsResponse.model_validate(
        {
            "queueItUser": "antagning",
            "enableCaptcha": True,
            "defaultTerminSvenska": "28",
            "defaultTerminEngelska": "30",
            "maintenanceStart": None,
            "maintenanceEnd": None,
            "maxFilstorlek": 20,
        }
    )
    assert settings.default_semester_english == "30"
    assert settings.max_file_size == 20

    terminer = TerminerResponse.model_validate(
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
    )
    assert terminer.default_semester == "30"
    assert terminer.semesters[0].description == "Autumn 2027"
    assert terminer.semesters[0].calendar_year == 2027

    amne = Amne.model_validate(
        {
            "code": "150-",
            "name": "Agriculture",
            "subSubjects": [{"code": "150-30-", "name": "Agricultural Science"}],
            "firstLevel": True,
            "hasSubSubjects": True,
        }
    )
    assert amne.first_level is True
    assert amne.has_sub_subjects is True
    assert amne.sub_subjects[0].name == "Agricultural Science"
