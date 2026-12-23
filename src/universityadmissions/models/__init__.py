"""Public Pydantic models for UniversityAdmissions.se responses and requests."""

from universityadmissions.models.common import UAModel
from universityadmissions.models.reference import (
    Amne,
    Antagningsomgang,
    Examen,
    ExaminaResponse,
    Land,
    Larosate,
    LarosatenResponse,
    SettingsResponse,
    Termin,
    TerminerResponse,
)
from universityadmissions.models.search import (
    Anmalningsalternativ,
    Forkunskapskrav,
    MultiSiteSokResponse,
    SokFilter,
    SokForslagItem,
    SokForslagRequest,
    SokForslagResponse,
    SokRequest,
    SokResponse,
    SokResultatItem,
)

__all__ = [
    "Amne",
    "Anmalningsalternativ",
    "Antagningsomgang",
    "Examen",
    "ExaminaResponse",
    "Forkunskapskrav",
    "Land",
    "Larosate",
    "LarosatenResponse",
    "MultiSiteSokResponse",
    "SettingsResponse",
    "SokFilter",
    "SokForslagItem",
    "SokForslagRequest",
    "SokForslagResponse",
    "SokRequest",
    "SokResponse",
    "SokResultatItem",
    "Termin",
    "TerminerResponse",
    "UAModel",
]
