"""Models for public reference and settings endpoints (`/api/settings`, `/api/sok/*`, `/api/data/*`)."""

from __future__ import annotations

from pydantic import AliasChoices, Field

from universityadmissions.models.common import UAModel


class SettingsResponse(UAModel):
    """Global frontend settings returned by `GET /api/settings`."""

    queueItUser: str = Field(validation_alias=AliasChoices("queueItUser", "queue_it_user"))
    enableCaptcha: bool = Field(validation_alias=AliasChoices("enableCaptcha", "enable_captcha"))
    defaultTerminSvenska: str = Field(
        validation_alias=AliasChoices("defaultTerminSvenska", "default_semester_swedish")
    )
    defaultTerminEngelska: str = Field(
        validation_alias=AliasChoices("defaultTerminEngelska", "default_semester_english")
    )
    maintenanceStart: str | None = Field(
        default=None,
        validation_alias=AliasChoices("maintenanceStart", "maintenance_start"),
    )
    maintenanceEnd: str | None = Field(
        default=None,
        validation_alias=AliasChoices("maintenanceEnd", "maintenance_end"),
    )
    maxFilstorlek: int = Field(validation_alias=AliasChoices("maxFilstorlek", "max_file_size"))

    @property
    def queue_it_user(self) -> str:
        """English alias for `queueItUser`."""
        return self.queueItUser

    @property
    def enable_captcha(self) -> bool:
        """English alias for `enableCaptcha`."""
        return self.enableCaptcha

    @property
    def default_semester_swedish(self) -> str:
        """English alias for `defaultTerminSvenska`."""
        return self.defaultTerminSvenska

    @property
    def default_semester_english(self) -> str:
        """English alias for `defaultTerminEngelska`."""
        return self.defaultTerminEngelska

    @property
    def maintenance_start(self) -> str | None:
        """English alias for `maintenanceStart`."""
        return self.maintenanceStart

    @property
    def maintenance_end(self) -> str | None:
        """English alias for `maintenanceEnd`."""
        return self.maintenanceEnd

    @property
    def max_file_size(self) -> int:
        """English alias for `maxFilstorlek`."""
        return self.maxFilstorlek


class Termin(UAModel):
    """A semester entry returned in `GET /api/sok/terminer`."""

    terminId: str = Field(validation_alias=AliasChoices("terminId", "semester_id"))
    beskrivning: str = Field(validation_alias=AliasChoices("beskrivning", "description"))
    kalenderAr: int = Field(validation_alias=AliasChoices("kalenderAr", "calendar_year"))
    period1: int
    period2: int

    @property
    def semester_id(self) -> str:
        """English alias for `terminId`."""
        return self.terminId

    @property
    def description(self) -> str:
        """English alias for `beskrivning`."""
        return self.beskrivning

    @property
    def calendar_year(self) -> int:
        """English alias for `kalenderAr`."""
        return self.kalenderAr


class TerminerResponse(UAModel):
    """Response payload for `GET /api/sok/terminer`."""

    terminer: list[Termin] = Field(validation_alias=AliasChoices("terminer", "semesters"))
    defaultTermin: str = Field(validation_alias=AliasChoices("defaultTermin", "default_semester"))

    @property
    def semesters(self) -> list[Termin]:
        """English alias for `terminer`."""
        return self.terminer

    @property
    def default_semester(self) -> str:
        """English alias for `defaultTermin`."""
        return self.defaultTermin


class Larosate(UAModel):
    """A university / higher-education institution returned in `GET /api/sok/larosaten`."""

    larosate: str = Field(validation_alias=AliasChoices("larosate", "name"))
    larosateKod: str = Field(validation_alias=AliasChoices("larosateKod", "code"))

    @property
    def name(self) -> str:
        """English alias for `larosate`."""
        return self.larosate

    @property
    def code(self) -> str:
        """English alias for `larosateKod`."""
        return self.larosateKod


class LarosatenResponse(UAModel):
    """Response payload for `GET /api/sok/larosaten`."""

    larosaten: list[Larosate] = Field(validation_alias=AliasChoices("larosaten", "universities"))

    @property
    def universities(self) -> list[Larosate]:
        """English alias for `larosaten`."""
        return self.larosaten


class Examen(UAModel):
    """A degree type returned in `GET /api/sok/examina`."""

    examen: str = Field(validation_alias=AliasChoices("examen", "name"))
    examenKod: str = Field(validation_alias=AliasChoices("examenKod", "code"))

    @property
    def name(self) -> str:
        """English alias for `examen`."""
        return self.examen

    @property
    def code(self) -> str:
        """English alias for `examenKod`."""
        return self.examenKod


class ExaminaResponse(UAModel):
    """Response payload for `GET /api/sok/examina`."""

    examina: list[Examen] = Field(validation_alias=AliasChoices("examina", "degrees"))

    @property
    def degrees(self) -> list[Examen]:
        """English alias for `examina`."""
        return self.examina


class Amne(UAModel):
    """A hierarchical subject node returned in `GET /api/sok/amnen`."""

    code: str
    name: str
    subSubjects: list[Amne] = Field(
        default_factory=list,
        validation_alias=AliasChoices("subSubjects", "sub_subjects"),
    )
    firstLevel: bool = Field(
        default=False,
        validation_alias=AliasChoices("firstLevel", "first_level"),
    )
    secondLevel: bool = Field(
        default=False,
        validation_alias=AliasChoices("secondLevel", "second_level"),
    )
    thirdLevel: bool = Field(
        default=False,
        validation_alias=AliasChoices("thirdLevel", "third_level"),
    )
    hasSubSubjects: bool = Field(
        default=False,
        validation_alias=AliasChoices("hasSubSubjects", "has_sub_subjects"),
    )
    levelCode: str | None = Field(
        default=None,
        validation_alias=AliasChoices("levelCode", "level_code"),
    )
    webName: str | None = Field(
        default=None,
        validation_alias=AliasChoices("webName", "web_name"),
    )
    level: int | None = None

    @property
    def sub_subjects(self) -> list[Amne]:
        """English snake_case alias for `subSubjects`."""
        return self.subSubjects

    @property
    def first_level(self) -> bool:
        """English snake_case alias for `firstLevel`."""
        return self.firstLevel

    @property
    def second_level(self) -> bool:
        """English snake_case alias for `secondLevel`."""
        return self.secondLevel

    @property
    def third_level(self) -> bool:
        """English snake_case alias for `thirdLevel`."""
        return self.thirdLevel

    @property
    def has_sub_subjects(self) -> bool:
        """English snake_case alias for `hasSubSubjects`."""
        return self.hasSubSubjects

    @property
    def level_code(self) -> str | None:
        """English snake_case alias for `levelCode`."""
        return self.levelCode

    @property
    def web_name(self) -> str | None:
        """English snake_case alias for `webName`."""
        return self.webName


class Antagningsomgang(UAModel):
    """An admission round entry returned by `GET /api/data/antagningsomgangar`."""

    antagningsomgangskod: str = Field(
        validation_alias=AliasChoices("antagningsomgangskod", "round_code")
    )
    benamning: str = Field(validation_alias=AliasChoices("benamning", "name"))
    status: str

    @property
    def round_code(self) -> str:
        """English alias for `antagningsomgangskod`."""
        return self.antagningsomgangskod

    @property
    def name(self) -> str:
        """English alias for `benamning`."""
        return self.benamning


class Land(UAModel):
    """A country entry returned by `GET /api/data/lander/iso`."""

    landskod: str = Field(validation_alias=AliasChoices("landskod", "country_code"))
    namn: str = Field(validation_alias=AliasChoices("namn", "name"))
    landsnummer: str | None = Field(
        default=None,
        validation_alias=AliasChoices("landsnummer", "dial_code"),
    )
    isoLand: bool = Field(
        default=True,
        validation_alias=AliasChoices("isoLand", "is_iso_country"),
    )
    valbartForMeriter: bool = Field(
        default=False,
        validation_alias=AliasChoices("valbartForMeriter", "selectable_for_qualifications"),
    )

    @property
    def country_code(self) -> str:
        """English alias for `landskod`."""
        return self.landskod

    @property
    def name(self) -> str:
        """English alias for `namn`."""
        return self.namn

    @property
    def dial_code(self) -> str | None:
        """English alias for `landsnummer`."""
        return self.landsnummer

    @property
    def is_iso_country(self) -> bool:
        """English alias for `isoLand`."""
        return self.isoLand

    @property
    def selectable_for_qualifications(self) -> bool:
        """English alias for `valbartForMeriter`."""
        return self.valbartForMeriter
