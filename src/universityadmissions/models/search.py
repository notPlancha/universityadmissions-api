"""Models for course/programme search (`/api/sok`) and autocomplete (`/api/sok/sokforslag`)."""

from __future__ import annotations

import math
from typing import ClassVar

from pydantic import AliasChoices, Field

from universityadmissions.enums import InstructionLanguage, SortOrder, StudyPace
from universityadmissions.models.common import UAModel


class SokFilter(UAModel):
    """Filter object sent as `sokfilter` in `POST /api/sok`."""

    kurs: bool | None = Field(default=None, validation_alias=AliasChoices("kurs", "courses"))
    program: bool | None = Field(
        default=None, validation_alias=AliasChoices("program", "programmes")
    )
    larosaten: list[str] | None = Field(
        default=None, validation_alias=AliasChoices("larosaten", "universities")
    )
    amnen: list[str] | None = Field(
        default=None, validation_alias=AliasChoices("amnen", "subjects")
    )
    grundniva: bool | None = Field(
        default=None, validation_alias=AliasChoices("grundniva", "bachelor_level")
    )
    forutbildningsniva: bool | None = Field(
        default=None, validation_alias=AliasChoices("forutbildningsniva", "preparatory_level")
    )
    avanceradNiva: bool | None = Field(
        default=None, validation_alias=AliasChoices("avanceradNiva", "masters_level")
    )
    ingaForkunskapskrav: bool | None = Field(
        default=None, validation_alias=AliasChoices("ingaForkunskapskrav", "no_prerequisites")
    )
    endastOppnaForAnmalan: bool | None = Field(
        default=None,
        validation_alias=AliasChoices("endastOppnaForAnmalan", "open_for_application"),
    )
    distans: bool | None = Field(default=None, validation_alias=AliasChoices("distans", "distance"))
    distansUtanTraffar: bool | None = Field(
        default=None,
        validation_alias=AliasChoices("distansUtanTraffar", "distance_without_meetings"),
    )
    minaProgramKurser: bool | None = Field(
        default=None, validation_alias=AliasChoices("minaProgramKurser", "only_my_programmes")
    )
    allaProgramKurser: bool | None = Field(
        default=None, validation_alias=AliasChoices("allaProgramKurser", "all_programme_courses")
    )
    startPeriod1: bool | None = Field(
        default=None, validation_alias=AliasChoices("startPeriod1", "start_period_1")
    )
    startPeriod2: bool | None = Field(
        default=None, validation_alias=AliasChoices("startPeriod2", "start_period_2")
    )
    undervisningstidDag: bool | None = Field(
        default=None, validation_alias=AliasChoices("undervisningstidDag", "daytime")
    )
    undervisningstidKvall: bool | None = Field(
        default=None, validation_alias=AliasChoices("undervisningstidKvall", "evening")
    )
    undervisningstidHelg: bool | None = Field(
        default=None, validation_alias=AliasChoices("undervisningstidHelg", "weekend")
    )
    studietakt: StudyPace | str | None = Field(
        default=None, validation_alias=AliasChoices("studietakt", "study_pace")
    )
    undervisningssprak: InstructionLanguage | str | None = Field(
        default=None,
        validation_alias=AliasChoices("undervisningssprak", "language_of_instruction"),
    )
    examen: str | None = Field(default=None, validation_alias=AliasChoices("examen", "degree"))
    minPoang: float | None = Field(
        default=None, validation_alias=AliasChoices("minPoang", "min_credits")
    )
    maxPoang: float | None = Field(
        default=None, validation_alias=AliasChoices("maxPoang", "max_credits")
    )

    @classmethod
    def from_english(
        cls,
        *,
        courses: bool | None = None,
        programmes: bool | None = None,
        universities: list[str] | None = None,
        subjects: list[str] | None = None,
        bachelor_level: bool | None = None,
        preparatory_level: bool | None = None,
        masters_level: bool | None = None,
        no_prerequisites: bool | None = None,
        open_for_application: bool | None = None,
        distance: bool | None = None,
        distance_without_meetings: bool | None = None,
        only_my_programmes: bool | None = None,
        all_programme_courses: bool | None = None,
        start_period_1: bool | None = None,
        start_period_2: bool | None = None,
        daytime: bool | None = None,
        evening: bool | None = None,
        weekend: bool | None = None,
        study_pace: StudyPace | str | None = None,
        language_of_instruction: InstructionLanguage | str | None = None,
        degree: str | None = None,
        min_credits: float | None = None,
        max_credits: float | None = None,
    ) -> SokFilter:
        """Construct a `SokFilter` with typed English keyword arguments."""
        return cls(
            kurs=courses,
            program=programmes,
            larosaten=universities,
            amnen=subjects,
            grundniva=bachelor_level,
            forutbildningsniva=preparatory_level,
            avanceradNiva=masters_level,
            ingaForkunskapskrav=no_prerequisites,
            endastOppnaForAnmalan=open_for_application,
            distans=distance,
            distansUtanTraffar=distance_without_meetings,
            minaProgramKurser=only_my_programmes,
            allaProgramKurser=all_programme_courses,
            startPeriod1=start_period_1,
            startPeriod2=start_period_2,
            undervisningstidDag=daytime,
            undervisningstidKvall=evening,
            undervisningstidHelg=weekend,
            studietakt=study_pace,
            undervisningssprak=language_of_instruction,
            examen=degree,
            minPoang=min_credits,
            maxPoang=max_credits,
        )

    @property
    def courses(self) -> bool | None:
        """English alias for `kurs`."""
        return self.kurs

    @property
    def programmes(self) -> bool | None:
        """English alias for `program`."""
        return self.program

    @property
    def universities(self) -> list[str] | None:
        """English alias for `larosaten`."""
        return self.larosaten

    @property
    def subjects(self) -> list[str] | None:
        """English alias for `amnen`."""
        return self.amnen

    @property
    def bachelor_level(self) -> bool | None:
        """English alias for `grundniva`."""
        return self.grundniva

    @property
    def preparatory_level(self) -> bool | None:
        """English alias for `forutbildningsniva`."""
        return self.forutbildningsniva

    @property
    def masters_level(self) -> bool | None:
        """English alias for `avanceradNiva`."""
        return self.avanceradNiva

    @property
    def no_prerequisites(self) -> bool | None:
        """English alias for `ingaForkunskapskrav`."""
        return self.ingaForkunskapskrav

    @property
    def open_for_application(self) -> bool | None:
        """English alias for `endastOppnaForAnmalan`."""
        return self.endastOppnaForAnmalan

    @property
    def distance(self) -> bool | None:
        """English alias for `distans`."""
        return self.distans

    @property
    def distance_without_meetings(self) -> bool | None:
        """English alias for `distansUtanTraffar`."""
        return self.distansUtanTraffar

    @property
    def only_my_programmes(self) -> bool | None:
        """English alias for `minaProgramKurser`."""
        return self.minaProgramKurser

    @property
    def all_programme_courses(self) -> bool | None:
        """English alias for `allaProgramKurser`."""
        return self.allaProgramKurser

    @property
    def start_period_1(self) -> bool | None:
        """English alias for `startPeriod1`."""
        return self.startPeriod1

    @property
    def start_period_2(self) -> bool | None:
        """English alias for `startPeriod2`."""
        return self.startPeriod2

    @property
    def daytime(self) -> bool | None:
        """English alias for `undervisningstidDag`."""
        return self.undervisningstidDag

    @property
    def evening(self) -> bool | None:
        """English alias for `undervisningstidKvall`."""
        return self.undervisningstidKvall

    @property
    def weekend(self) -> bool | None:
        """English alias for `undervisningstidHelg`."""
        return self.undervisningstidHelg

    @property
    def study_pace(self) -> StudyPace | str | None:
        """English alias for `studietakt`."""
        return self.studietakt

    @property
    def language_of_instruction(self) -> InstructionLanguage | str | None:
        """English alias for `undervisningssprak`."""
        return self.undervisningssprak

    @property
    def degree(self) -> str | None:
        """English alias for `examen`."""
        return self.examen

    @property
    def min_credits(self) -> float | None:
        """English alias for `minPoang`."""
        return self.minPoang

    @property
    def max_credits(self) -> float | None:
        """English alias for `maxPoang`."""
        return self.maxPoang


class SokRequest(UAModel):
    """Request payload sent to `POST /api/sok`."""

    fritext: str = Field(default="", validation_alias=AliasChoices("fritext", "query"))
    termin: str | None = Field(default=None, validation_alias=AliasChoices("termin", "semester"))
    keepPages: bool = Field(default=True, validation_alias=AliasChoices("keepPages", "keep_pages"))
    sortering: SortOrder | str = Field(
        default=SortOrder.RELEVANCE,
        validation_alias=AliasChoices("sortering", "sort"),
    )
    sida: int | None = Field(default=None, validation_alias=AliasChoices("sida", "page"))
    antalHamtadeSidor: int | None = Field(
        default=None,
        validation_alias=AliasChoices("antalHamtadeSidor", "fetched_pages"),
    )
    sokfilter: SokFilter = Field(
        default_factory=SokFilter,
        validation_alias=AliasChoices("sokfilter", "filters"),
    )

    @property
    def query(self) -> str:
        """English alias for `fritext`."""
        return self.fritext

    @property
    def semester(self) -> str | None:
        """English alias for `termin`."""
        return self.termin

    @property
    def keep_pages(self) -> bool:
        """English alias for `keepPages`."""
        return self.keepPages

    @property
    def sort(self) -> SortOrder | str:
        """English alias for `sortering`."""
        return self.sortering

    @property
    def page(self) -> int | None:
        """English alias for `sida`."""
        return self.sida

    @property
    def fetched_pages(self) -> int | None:
        """English alias for `antalHamtadeSidor`."""
        return self.antalHamtadeSidor

    @property
    def filters(self) -> SokFilter:
        """English alias for `sokfilter`."""
        return self.sokfilter


class Forkunskapskrav(UAModel):
    """Entry requirements structure nested under `anmalningsalternativ.forkunskapskrav`."""

    beskrivning: str = Field(
        default="", validation_alias=AliasChoices("beskrivning", "description")
    )
    gy11: str | None = None
    gy25: str | None = None

    @property
    def description(self) -> str:
        """English alias for `beskrivning`."""
        return self.beskrivning


class Anmalningsalternativ(UAModel):
    """Course or programme offering details inside each `SokResultatItem`."""

    anmalningsalternativKod: str = Field(
        validation_alias=AliasChoices("anmalningsalternativKod", "application_option_code")
    )
    antagningsomgangKod: str = Field(
        default="",
        validation_alias=AliasChoices("antagningsomgangKod", "admission_round_code"),
    )
    titel: str = Field(validation_alias=AliasChoices("titel", "title"))
    poang: str = Field(default="", validation_alias=AliasChoices("poang", "credits"))
    poangEnhet: str = Field(
        default="hp", validation_alias=AliasChoices("poangEnhet", "credit_unit")
    )
    organisationKod: str = Field(
        validation_alias=AliasChoices("organisationKod", "university_code")
    )
    organisation: str = Field(validation_alias=AliasChoices("organisation", "university"))
    kursbeskrivningUrl: str | None = Field(
        default=None,
        validation_alias=AliasChoices("kursbeskrivningUrl", "course_url"),
    )
    studietakt: int | None = Field(
        default=None, validation_alias=AliasChoices("studietakt", "study_pace")
    )
    undervisningstid: str | None = Field(
        default=None, validation_alias=AliasChoices("undervisningstid", "teaching_time")
    )
    utbildningsniva: str | None = Field(
        default=None, validation_alias=AliasChoices("utbildningsniva", "education_level")
    )
    studieort: str | None = Field(
        default=None, validation_alias=AliasChoices("studieort", "study_location")
    )
    antalTraffar: int | None = Field(
        default=None, validation_alias=AliasChoices("antalTraffar", "meetings_count")
    )
    valfriaTraffarPaPlats: int | None = Field(
        default=None,
        validation_alias=AliasChoices("valfriaTraffarPaPlats", "optional_on_campus_meetings"),
    )
    obligatoriskaTraffarDistans: int | None = Field(
        default=None,
        validation_alias=AliasChoices("obligatoriskaTraffarDistans", "mandatory_distance_meetings"),
    )
    valfriaTraffarDistans: int | None = Field(
        default=None,
        validation_alias=AliasChoices("valfriaTraffarDistans", "optional_distance_meetings"),
    )
    terminsPeriod: int | None = Field(
        default=None, validation_alias=AliasChoices("terminsPeriod", "semester_period")
    )
    ar: int | None = Field(default=None, validation_alias=AliasChoices("ar", "year"))
    arPeriod: int | None = Field(
        default=None, validation_alias=AliasChoices("arPeriod", "year_period")
    )
    startperiod: str | None = Field(
        default=None, validation_alias=AliasChoices("startperiod", "start_period")
    )
    program: bool = Field(default=False, validation_alias=AliasChoices("program", "is_programme"))
    undervisningsform: str | None = Field(
        default=None, validation_alias=AliasChoices("undervisningsform", "teaching_form")
    )
    anmalningskod: str = Field(
        default="", validation_alias=AliasChoices("anmalningskod", "application_code")
    )
    studieavgiftTotal: int | float | None = Field(
        default=None, validation_alias=AliasChoices("studieavgiftTotal", "tuition_fee_total")
    )
    studieavgiftDelsumma: int | float | None = Field(
        default=None,
        validation_alias=AliasChoices("studieavgiftDelsumma", "tuition_fee_first_installment"),
    )
    forkunskapskrav: Forkunskapskrav | None = Field(
        default=None, validation_alias=AliasChoices("forkunskapskrav", "prerequisites")
    )
    forkunskapskravTyp: int | None = Field(
        default=None,
        validation_alias=AliasChoices("forkunskapskravTyp", "prerequisite_type"),
    )
    undervisningssprak: str | None = Field(
        default=None,
        validation_alias=AliasChoices("undervisningssprak", "language_of_instruction"),
    )
    startvecka: int | None = Field(
        default=None, validation_alias=AliasChoices("startvecka", "start_week")
    )
    slutvecka: int | None = Field(
        default=None, validation_alias=AliasChoices("slutvecka", "end_week")
    )
    anmalanUrl: str | None = Field(
        default=None, validation_alias=AliasChoices("anmalanUrl", "application_url")
    )
    examinaNamn: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("examinaNamn", "degree_names"),
    )
    valdaAmnesNamn: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("valdaAmnesNamn", "subject_names"),
    )
    oppnarForSenAnmalanDatum: str | None = Field(
        default=None,
        validation_alias=AliasChoices("oppnarForSenAnmalanDatum", "late_application_opens_at"),
    )
    distansBeskrivning: str = Field(
        default="",
        validation_alias=AliasChoices("distansBeskrivning", "distance_description"),
    )
    educationEventId: str | None = Field(
        default=None,
        validation_alias=AliasChoices("educationEventId", "education_event_id"),
    )

    @property
    def application_option_code(self) -> str:
        """English alias for `anmalningsalternativKod`."""
        return self.anmalningsalternativKod

    @property
    def admission_round_code(self) -> str:
        """English alias for `antagningsomgangKod`."""
        return self.antagningsomgangKod

    @property
    def title(self) -> str:
        """English alias for `titel`."""
        return self.titel

    @property
    def credits(self) -> str:
        """English alias for `poang`."""
        return self.poang

    @property
    def credits_value(self) -> float | None:
        """Numeric credit value parsed from `poang`, if valid."""
        try:
            return float(self.poang)
        except ValueError:
            return None

    @property
    def credit_unit(self) -> str:
        """English alias for `poangEnhet`."""
        return self.poangEnhet

    @property
    def university_code(self) -> str:
        """English alias for `organisationKod`."""
        return self.organisationKod

    @property
    def university(self) -> str:
        """English alias for `organisation`."""
        return self.organisation

    @property
    def course_url(self) -> str | None:
        """English alias for `kursbeskrivningUrl`."""
        return self.kursbeskrivningUrl

    @property
    def study_pace(self) -> int | None:
        """English alias for `studietakt`."""
        return self.studietakt

    @property
    def teaching_time(self) -> str | None:
        """English alias for `undervisningstid`."""
        return self.undervisningstid

    @property
    def education_level(self) -> str | None:
        """English alias for `utbildningsniva`."""
        return self.utbildningsniva

    @property
    def study_location(self) -> str | None:
        """English alias for `studieort`."""
        return self.studieort

    @property
    def meetings_count(self) -> int | None:
        """English alias for `antalTraffar`."""
        return self.antalTraffar

    @property
    def optional_on_campus_meetings(self) -> int | None:
        """English alias for `valfriaTraffarPaPlats`."""
        return self.valfriaTraffarPaPlats

    @property
    def mandatory_distance_meetings(self) -> int | None:
        """English alias for `obligatoriskaTraffarDistans`."""
        return self.obligatoriskaTraffarDistans

    @property
    def optional_distance_meetings(self) -> int | None:
        """English alias for `valfriaTraffarDistans`."""
        return self.valfriaTraffarDistans

    @property
    def semester_period(self) -> int | None:
        """English alias for `terminsPeriod`."""
        return self.terminsPeriod

    @property
    def year(self) -> int | None:
        """English alias for `ar`."""
        return self.ar

    @property
    def year_period(self) -> int | None:
        """English alias for `arPeriod`."""
        return self.arPeriod

    @property
    def start_period(self) -> str | None:
        """English alias for `startperiod`."""
        return self.startperiod

    @property
    def is_programme(self) -> bool:
        """English alias for `program`."""
        return self.program

    @property
    def teaching_form(self) -> str | None:
        """English alias for `undervisningsform`."""
        return self.undervisningsform

    @property
    def application_code(self) -> str:
        """English alias for `anmalningskod`."""
        return self.anmalningskod

    @property
    def tuition_fee_total(self) -> int | float | None:
        """English alias for `studieavgiftTotal`."""
        return self.studieavgiftTotal

    @property
    def tuition_fee_first_installment(self) -> int | float | None:
        """English alias for `studieavgiftDelsumma`."""
        return self.studieavgiftDelsumma

    @property
    def prerequisites(self) -> Forkunskapskrav | None:
        """English alias for `forkunskapskrav`."""
        return self.forkunskapskrav

    @property
    def prerequisite_type(self) -> int | None:
        """English alias for `forkunskapskravTyp`."""
        return self.forkunskapskravTyp

    @property
    def language_of_instruction(self) -> str | None:
        """English alias for `undervisningssprak`."""
        return self.undervisningssprak

    @property
    def start_week(self) -> int | None:
        """English alias for `startvecka`."""
        return self.startvecka

    @property
    def end_week(self) -> int | None:
        """English alias for `slutvecka`."""
        return self.slutvecka

    @property
    def application_url(self) -> str | None:
        """English alias for `anmalanUrl`."""
        return self.anmalanUrl

    @property
    def degree_names(self) -> list[str]:
        """English alias for `examinaNamn`."""
        return self.examinaNamn

    @property
    def subject_names(self) -> list[str]:
        """English alias for `valdaAmnesNamn`."""
        return self.valdaAmnesNamn

    @property
    def late_application_opens_at(self) -> str | None:
        """English alias for `oppnarForSenAnmalanDatum`."""
        return self.oppnarForSenAnmalanDatum

    @property
    def distance_description(self) -> str:
        """English alias for `distansBeskrivning`."""
        return self.distansBeskrivning

    @property
    def education_event_id(self) -> str | None:
        """English alias for `educationEventId`."""
        return self.educationEventId


class SokResultatItem(UAModel):
    """Single search hit returned inside `SokResponse.sokresultatItems`."""

    status: str
    valtTillstandPaAnmalan: str = Field(
        default="none",
        validation_alias=AliasChoices("valtTillstandPaAnmalan", "selected_state"),
    )
    startdatum: str | None = Field(
        default=None, validation_alias=AliasChoices("startdatum", "start_date")
    )
    slutdatum: str | None = Field(
        default=None, validation_alias=AliasChoices("slutdatum", "end_date")
    )
    favorit: bool = Field(default=False, validation_alias=AliasChoices("favorit", "is_favourite"))
    terminsId: str = Field(validation_alias=AliasChoices("terminsId", "semester_id"))
    anmalningsalternativ: Anmalningsalternativ = Field(
        validation_alias=AliasChoices("anmalningsalternativ", "offering")
    )

    @property
    def selected_state(self) -> str:
        """English alias for `valtTillstandPaAnmalan`."""
        return self.valtTillstandPaAnmalan

    @property
    def start_date(self) -> str | None:
        """English alias for `startdatum`."""
        return self.startdatum

    @property
    def end_date(self) -> str | None:
        """English alias for `slutdatum`."""
        return self.slutdatum

    @property
    def is_favourite(self) -> bool:
        """English alias for `favorit`."""
        return self.favorit

    @property
    def semester_id(self) -> str:
        """English alias for `terminsId`."""
        return self.terminsId

    @property
    def offering(self) -> Anmalningsalternativ:
        """English alias for `anmalningsalternativ`."""
        return self.anmalningsalternativ


class SokResponse(UAModel):
    """Search response payload returned by `POST /api/sok`."""

    PAGE_SIZE: ClassVar[int] = 50

    sokresultatItems: list[SokResultatItem] = Field(
        default_factory=list,
        validation_alias=AliasChoices("sokresultatItems", "items"),
    )
    totaltAntalTraffar: int = Field(
        default=0,
        validation_alias=AliasChoices("totaltAntalTraffar", "total_hits"),
    )
    termin: str = Field(default="", validation_alias=AliasChoices("termin", "semester"))
    antalValdaFilter: int = Field(
        default=0,
        validation_alias=AliasChoices("antalValdaFilter", "active_filter_count"),
    )

    @property
    def items(self) -> list[SokResultatItem]:
        """English alias for `sokresultatItems`."""
        return self.sokresultatItems

    @property
    def total_hits(self) -> int:
        """English alias for `totaltAntalTraffar`."""
        return self.totaltAntalTraffar

    @property
    def semester(self) -> str:
        """English alias for `termin`."""
        return self.termin

    @property
    def active_filter_count(self) -> int:
        """English alias for `antalValdaFilter`."""
        return self.antalValdaFilter

    @property
    def total_pages(self) -> int:
        """Total number of 50-item pages for `totaltAntalTraffar`."""
        if self.totaltAntalTraffar <= 0:
            return 0
        return math.ceil(self.totaltAntalTraffar / self.PAGE_SIZE)


class SokForslagRequest(UAModel):
    """Request payload sent to `POST /api/sok/sokforslag`."""

    sokterm: str = Field(validation_alias=AliasChoices("sokterm", "query"))
    terminsId: str = Field(validation_alias=AliasChoices("terminsId", "semester_id"))
    sprak: str = Field(default="en", validation_alias=AliasChoices("sprak", "language"))

    @property
    def query(self) -> str:
        """English alias for `sokterm`."""
        return self.sokterm

    @property
    def semester_id(self) -> str:
        """English alias for `terminsId`."""
        return self.terminsId

    @property
    def language(self) -> str:
        """English alias for `sprak`."""
        return self.sprak


class SokForslagItem(UAModel):
    """Autocomplete suggestion entry returned in `SokForslagResponse`."""

    label: str
    markera: str = Field(validation_alias=AliasChoices("markera", "highlighted"))

    @property
    def highlighted(self) -> str:
        """English alias for `markera`."""
        return self.markera


class SokForslagResponse(UAModel):
    """Response payload returned by `POST /api/sok/sokforslag`."""

    ord: list[SokForslagItem] = Field(
        default_factory=list,
        validation_alias=AliasChoices("ord", "words"),
    )
    titlar: list[SokForslagItem] = Field(
        default_factory=list,
        validation_alias=AliasChoices("titlar", "titles"),
    )

    @property
    def words(self) -> list[SokForslagItem]:
        """English alias for `ord`."""
        return self.ord

    @property
    def titles(self) -> list[SokForslagItem]:
        """English alias for `titlar`."""
        return self.titlar


class MultiSiteSokResponse(UAModel):
    """Combined search response keyed by `'svenska'` and `'english'`."""

    svenska: SokResponse | None = Field(
        default=None,
        validation_alias=AliasChoices("svenska", "svenksa", "swedish", "antagning"),
    )
    english: SokResponse | None = Field(
        default=None,
        validation_alias=AliasChoices("english", "universityadmissions"),
    )

    @property
    def swedish(self) -> SokResponse | None:
        """English alias for `svenska`."""
        return self.svenska
