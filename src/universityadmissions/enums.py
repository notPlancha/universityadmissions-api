"""Enumerations matching the UniversityAdmissions.se / Antagning.se API values."""

from __future__ import annotations

from enum import StrEnum


class SiteLanguage(StrEnum):
    """Supported site language/prefix configurations."""

    EN = "en"
    SV = "sv"


class SearchSite(StrEnum):
    """Target portal selection for multi-site search."""

    ANTAGNING = "antagning"
    UNIVERSITYADMISSIONS = "universityadmissions"
    BOTH = "both"

    @classmethod
    def normalize(cls, value: SearchSite | str) -> SearchSite:
        """Normalize site names and common abbreviations to a `SearchSite`."""
        if isinstance(value, cls):
            return value
        key = value.strip().lower()
        mapping = {
            "antagning": cls.ANTAGNING,
            "antagning.se": cls.ANTAGNING,
            "antign": cls.ANTAGNING,
            "sv": cls.ANTAGNING,
            "se": cls.ANTAGNING,
            "svenska": cls.ANTAGNING,
            "universityadmissions": cls.UNIVERSITYADMISSIONS,
            "universityadmissions.se": cls.UNIVERSITYADMISSIONS,
            "ua": cls.UNIVERSITYADMISSIONS,
            "en": cls.UNIVERSITYADMISSIONS,
            "intl": cls.UNIVERSITYADMISSIONS,
            "english": cls.UNIVERSITYADMISSIONS,
            "both": cls.BOTH,
            "all": cls.BOTH,
        }
        if key in mapping:
            return mapping[key]
        raise ValueError(
            f"Unsupported site {value!r}; expected antagning, universityadmissions, or both"
        )


class SortOrder(StrEnum):
    """Sort options accepted by `/api/sok` (`sortering`)."""

    RELEVANCE = "relevance"
    NAME_ASC = "nameAsc"
    NAME_DESC = "nameDesc"
    SCHOOL_ASC = "schoolAsc"
    SCHOOL_DESC = "schoolDesc"
    CREDIT_ASC = "creditAsc"
    CREDIT_DESC = "creditDesc"


class StudyPace(StrEnum):
    """Study pace filter values accepted by `/api/sok` (`studietakt`)."""

    FULL_TIME = "full_time"
    UP_TO_75 = "up_to_75"
    UP_TO_50 = "up_to_50"
    UP_TO_25 = "up_to_25"


class InstructionLanguage(StrEnum):
    """Instruction language filter values accepted by `/api/sok` (`undervisningssprak`)."""

    ENGLISH = "en"
    SWEDISH = "sv"
    OTHER = "other"


class TeachingForm(StrEnum):
    """Teaching form codes returned in `anmalningsalternativ.undervisningsform`."""

    NORMAL = "NML"
    DISTANCE = "DST"
    NONE = "ING"
    IT_DISTANCE = "ITD"


class TeachingTime(StrEnum):
    """Teaching time codes returned in `anmalningsalternativ.undervisningstid`."""

    DAY = "DAG"
    EVENING = "EFT"
    MIXED = "BLA"


class EducationLevel(StrEnum):
    """Education level codes returned in `anmalningsalternativ.utbildningsniva`."""

    PREPARATORY = "forutb"
    BACHELOR = "grund"
    MASTER = "adv"
    BACHELOR_AND_MASTER = "grundadv"
