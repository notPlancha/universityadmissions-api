"""Synchronous and asynchronous HTTP clients for Antagning.se / UniversityAdmissions.se."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncIterator, Iterator
from typing import Any, Self

import httpx

from universityadmissions.enums import SearchSite, SiteLanguage, SortOrder
from universityadmissions.exceptions import (
    APIError,
    DecodeError,
    QueueItError,
    ResolutionError,
)
from universityadmissions.helpers import (
    match_amnen,
    match_examina,
    match_larosaten,
    match_terminer,
    resolve_examen,
    resolve_larosate,
    resolve_termin,
)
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
    MultiSiteSokResponse,
    SokFilter,
    SokForslagRequest,
    SokForslagResponse,
    SokRequest,
    SokResponse,
    SokResultatItem,
)

_XSSI_PREFIX_RE = re.compile(r"^\)\]\}'\s*,?\s*")

DEFAULT_BASE_URLS: dict[SiteLanguage, str] = {
    SiteLanguage.EN: "https://www.universityadmissions.se",
    SiteLanguage.SV: "https://www.antagning.se",
}

DEFAULT_PREFIXES: dict[SiteLanguage, str] = {
    SiteLanguage.EN: "intl",
    SiteLanguage.SV: "se",
}


class _BaseUAClient:
    """Shared URL construction, request normalization, and XSSI JSON decoding."""

    def __init__(
        self,
        *,
        language: SiteLanguage | str = SiteLanguage.SV,
        base_url: str | None = None,
        prefix: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.language = SiteLanguage(language)
        self._custom_base_url = base_url.rstrip("/") if base_url else None
        self._custom_prefix = prefix.strip("/") if prefix else None
        self.base_url = self._custom_base_url or DEFAULT_BASE_URLS[self.language]
        self.prefix = self._custom_prefix or DEFAULT_PREFIXES[self.language]
        self.timeout = timeout

    def _api_url(self, path: str, language: SiteLanguage | None = None) -> str:
        target_lang = language or self.language
        base = self._custom_base_url or DEFAULT_BASE_URLS[target_lang]
        prefix = self._custom_prefix or DEFAULT_PREFIXES[target_lang]
        clean = path.lstrip("/")
        return f"{base}/{prefix}/api/{clean}"

    @staticmethod
    def _strip_xssi(text: str) -> str:
        return _XSSI_PREFIX_RE.sub("", text, count=1)

    def _decode_json(self, response: httpx.Response) -> Any:
        final_url = str(response.url)
        if "vanta.antagning.se" in final_url or "queue-it.net" in final_url:
            raise QueueItError(final_url)
        if response.status_code >= 400:
            raise APIError(response.status_code, final_url, response.text[:300])
        cleaned = self._strip_xssi(response.text)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise DecodeError(final_url, str(exc)) from exc

    @staticmethod
    def _target_languages(site: SearchSite | str) -> list[SiteLanguage]:
        normalized = SearchSite.normalize(site)
        if normalized == SearchSite.ANTAGNING:
            return [SiteLanguage.SV]
        if normalized == SearchSite.UNIVERSITYADMISSIONS:
            return [SiteLanguage.EN]
        return [SiteLanguage.SV, SiteLanguage.EN]

    @staticmethod
    def _sibling_language(language: SiteLanguage) -> SiteLanguage:
        return SiteLanguage.EN if language == SiteLanguage.SV else SiteLanguage.SV

    @staticmethod
    def _merge_pages(pages: list[SokResponse]) -> SokResponse:
        if not pages:
            return SokResponse()
        first = pages[0]
        all_items = [item for p in pages for item in p.sokresultatItems]
        return SokResponse(
            sokresultatItems=all_items,
            totaltAntalTraffar=first.totaltAntalTraffar,
            termin=first.termin,
            antalValdaFilter=first.antalValdaFilter,
        )

    @staticmethod
    def _build_sok_request(
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        fetched_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
    ) -> dict[str, Any]:
        if request is not None:
            return request.model_dump(exclude_none=True)
        sokfilter = (
            filters if isinstance(filters, SokFilter) else SokFilter.model_validate(filters or {})
        )
        req = SokRequest(
            fritext=query,
            termin=semester,
            keepPages=keep_pages,
            sortering=sort,
            sida=page,
            antalHamtadeSidor=fetched_pages,
            sokfilter=sokfilter,
        )
        return req.model_dump(exclude_none=True)

    @staticmethod
    def _build_sokforslag_request(
        query: str,
        *,
        semester_id: str,
        language: str,
        request: SokForslagRequest | None = None,
    ) -> dict[str, Any]:
        if request is not None:
            return request.model_dump(exclude_none=True)
        return SokForslagRequest(
            sokterm=query,
            terminsId=semester_id,
            sprak=language,
        ).model_dump(exclude_none=True)


class UniversityAdmissionsClient(_BaseUAClient):
    """Synchronous client matching Antagning.se / UniversityAdmissions.se public JSON API."""

    def __init__(
        self,
        *,
        language: SiteLanguage | str = SiteLanguage.SV,
        base_url: str | None = None,
        prefix: str | None = None,
        timeout: float = 30.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        super().__init__(language=language, base_url=base_url, prefix=prefix, timeout=timeout)
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(follow_redirects=True, timeout=timeout)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying `httpx.Client` if owned by this wrapper."""
        if self._owns_client:
            self._client.close()

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        language: SiteLanguage | None = None,
    ) -> Any:
        response = self._client.request(
            method, self._api_url(path, language=language), json=json_body
        )
        return self._decode_json(response)

    def get_settings(self, *, language: SiteLanguage | None = None) -> SettingsResponse:
        """Fetch global application settings (`GET /api/settings`)."""
        return SettingsResponse.model_validate(
            self._request_json("GET", "settings", language=language)
        )

    def get_terminer(self, *, language: SiteLanguage | None = None) -> TerminerResponse:
        """Fetch available semesters and default semester (`GET /api/sok/terminer`)."""
        return TerminerResponse.model_validate(
            self._request_json("GET", "sok/terminer", language=language)
        )

    get_semesters = get_terminer

    def get_larosaten(self, *, language: SiteLanguage | None = None) -> LarosatenResponse:
        """Fetch all Swedish universities/institutions (`GET /api/sok/larosaten`)."""
        return LarosatenResponse.model_validate(
            self._request_json("GET", "sok/larosaten", language=language)
        )

    get_universities = get_larosaten

    def get_examina(self, *, language: SiteLanguage | None = None) -> ExaminaResponse:
        """Fetch all degree types (`GET /api/sok/examina`)."""
        return ExaminaResponse.model_validate(
            self._request_json("GET", "sok/examina", language=language)
        )

    get_degrees = get_examina

    def get_amnen(self, *, language: SiteLanguage | None = None) -> list[Amne]:
        """Fetch the hierarchical subject tree (`GET /api/sok/amnen`)."""
        raw = self._request_json("GET", "sok/amnen", language=language)
        return [Amne.model_validate(item) for item in raw]

    get_subjects = get_amnen

    def get_antagningsomgangar(
        self, *, language: SiteLanguage | None = None
    ) -> list[Antagningsomgang]:
        """Fetch admission rounds metadata (`GET /api/data/antagningsomgangar`)."""
        raw = self._request_json("GET", "data/antagningsomgangar", language=language)
        return [Antagningsomgang.model_validate(item) for item in raw]

    get_admission_rounds = get_antagningsomgangar

    def get_lander(self, *, language: SiteLanguage | None = None) -> list[Land]:
        """Fetch ISO countries list (`GET /api/data/lander/iso`)."""
        raw = self._request_json("GET", "data/lander/iso", language=language)
        return [Land.model_validate(item) for item in raw]

    get_countries = get_lander

    def sokforslag(
        self,
        query: str = "",
        *,
        semester_id: str | None = None,
        language: str | None = None,
        request: SokForslagRequest | None = None,
    ) -> SokForslagResponse:
        """Fetch search autocomplete suggestions (`POST /api/sok/sokforslag`)."""
        resolved_semester = semester_id or self.get_terminer().defaultTermin
        payload = self._build_sokforslag_request(
            query,
            semester_id=resolved_semester,
            language=language or self.language.value,
            request=request,
        )
        return SokForslagResponse.model_validate(
            self._request_json("POST", "sok/sokforslag", json_body=payload)
        )

    suggest = sokforslag

    def sok(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        fetched_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
        language: SiteLanguage | None = None,
    ) -> SokResponse:
        """Search courses and programmes (`POST /api/sok`)."""
        payload = self._build_sok_request(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            page=page,
            fetched_pages=fetched_pages,
            keep_pages=keep_pages,
            request=request,
        )
        return SokResponse.model_validate(
            self._request_json("POST", "sok", json_body=payload, language=language)
        )

    search = sok

    def sok_publik(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        fetched_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
        language: SiteLanguage | None = None,
    ) -> SokResponse:
        """Call the public search variant (`POST /api/sok/publik`)."""
        payload = self._build_sok_request(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            page=page,
            fetched_pages=fetched_pages,
            keep_pages=keep_pages,
            request=request,
        )
        return SokResponse.model_validate(
            self._request_json("POST", "sok/publik", json_body=payload, language=language)
        )

    search_public = sok_publik

    def iter_search_pages(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        start_page: int = 1,
        max_pages: int | None = None,
        language: SiteLanguage | None = None,
    ) -> Iterator[SokResponse]:
        """Yield `SokResponse` pages sequentially until all results are retrieved."""
        current_page = start_page
        fetched = 0
        while True:
            resp = self.sok(
                query,
                semester=semester,
                filters=filters,
                sort=sort,
                page=current_page,
                keep_pages=False,
                language=language,
            )
            yield resp
            fetched += 1
            if not resp.sokresultatItems:
                break
            if current_page >= resp.total_pages:
                break
            if max_pages is not None and fetched >= max_pages:
                break
            current_page += 1

    def iter_search(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        start_page: int = 1,
        max_pages: int | None = None,
        language: SiteLanguage | None = None,
    ) -> Iterator[SokResultatItem]:
        """Yield individual `SokResultatItem` entries across all matching pages."""
        for page_resp in self.iter_search_pages(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            start_page=start_page,
            max_pages=max_pages,
            language=language,
        ):
            yield from page_resp.sokresultatItems

    def search_all(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        start_page: int = 1,
        max_pages: int | None = None,
        language: SiteLanguage | None = None,
    ) -> list[SokResultatItem]:
        """Fetch all matching `SokResultatItem` entries across pages into a list."""
        return list(
            self.iter_search(
                query,
                semester=semester,
                filters=filters,
                sort=sort,
                start_page=start_page,
                max_pages=max_pages,
                language=language,
            )
        )

    def search_sites(
        self,
        query: str = "",
        *,
        site: SearchSite | str = SearchSite.ANTAGNING,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        all_pages: bool = False,
        max_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
    ) -> MultiSiteSokResponse:
        """Search Antagning.se (`antagning`), UniversityAdmissions.se (`universityadmissions`), or both."""
        results: dict[str, SokResponse] = {}
        for target in self._target_languages(site):
            key = "antagning" if target == SiteLanguage.SV else "universityadmissions"
            if all_pages:
                pages = list(
                    self.iter_search_pages(
                        query,
                        semester=semester,
                        filters=filters,
                        sort=sort,
                        start_page=page or 1,
                        max_pages=max_pages,
                        language=target,
                    )
                )
                results[key] = self._merge_pages(pages)
            else:
                results[key] = self.sok(
                    query,
                    semester=semester,
                    filters=filters,
                    sort=sort,
                    page=page,
                    keep_pages=keep_pages,
                    request=request,
                    language=target,
                )
        return MultiSiteSokResponse.model_validate(results)

    sok_sites = search_sites

    def find_terminer(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Termin]:
        """Return semesters matching a semester ID or description."""
        return match_terminer(self.get_terminer(language=language).terminer, query)

    find_semesters = find_terminer

    def resolve_termin(
        self, query: str, *, language: SiteLanguage | None = None, fallback_other: bool = True
    ) -> Termin:
        """Resolve a semester by ID or description, optionally falling back to the sibling site."""
        primary = language or self.language
        try:
            return resolve_termin(self.get_terminer(language=primary).terminer, query)
        except ResolutionError:
            if not fallback_other:
                raise
            return resolve_termin(
                self.get_terminer(language=self._sibling_language(primary)).terminer, query
            )

    resolve_semester = resolve_termin

    def find_larosaten(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Larosate]:
        """Return universities matching a code (`'lu'`) or name (`'Lund University'`)."""
        return match_larosaten(self.get_larosaten(language=language).larosaten, query)

    find_universities = find_larosaten

    def resolve_larosate(
        self, query: str, *, language: SiteLanguage | None = None, fallback_other: bool = True
    ) -> Larosate:
        """Resolve a university by code or name, optionally falling back to the sibling site."""
        primary = language or self.language
        try:
            return resolve_larosate(self.get_larosaten(language=primary).larosaten, query)
        except ResolutionError:
            if not fallback_other:
                raise
            return resolve_larosate(
                self.get_larosaten(language=self._sibling_language(primary)).larosaten, query
            )

    resolve_university = resolve_larosate

    def find_examina(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Examen]:
        """Return degree types matching a code or name."""
        return match_examina(self.get_examina(language=language).examina, query)

    find_degrees = find_examina

    def resolve_examen(
        self, query: str, *, language: SiteLanguage | None = None, fallback_other: bool = True
    ) -> Examen:
        """Resolve a degree type by code or name, optionally falling back to the sibling site."""
        primary = language or self.language
        try:
            return resolve_examen(self.get_examina(language=primary).examina, query)
        except ResolutionError:
            if not fallback_other:
                raise
            return resolve_examen(
                self.get_examina(language=self._sibling_language(primary)).examina, query
            )

    resolve_degree = resolve_examen

    def find_amnen(self, query: str = "", *, language: SiteLanguage | None = None) -> list[Amne]:
        """Return flattened subject nodes matching `query`."""
        return match_amnen(self.get_amnen(language=language), query)

    find_subjects = find_amnen


class AsyncUniversityAdmissionsClient(_BaseUAClient):
    """Asynchronous client matching Antagning.se / UniversityAdmissions.se public JSON API."""

    def __init__(
        self,
        *,
        language: SiteLanguage | str = SiteLanguage.SV,
        base_url: str | None = None,
        prefix: str | None = None,
        timeout: float = 30.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(language=language, base_url=base_url, prefix=prefix, timeout=timeout)
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(follow_redirects=True, timeout=timeout)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying `httpx.AsyncClient` if owned by this wrapper."""
        if self._owns_client:
            await self._client.aclose()

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        language: SiteLanguage | None = None,
    ) -> Any:
        response = await self._client.request(
            method, self._api_url(path, language=language), json=json_body
        )
        return self._decode_json(response)

    async def get_settings(self, *, language: SiteLanguage | None = None) -> SettingsResponse:
        """Fetch global application settings (`GET /api/settings`)."""
        return SettingsResponse.model_validate(
            await self._request_json("GET", "settings", language=language)
        )

    async def get_terminer(self, *, language: SiteLanguage | None = None) -> TerminerResponse:
        """Fetch available semesters and default semester (`GET /api/sok/terminer`)."""
        return TerminerResponse.model_validate(
            await self._request_json("GET", "sok/terminer", language=language)
        )

    get_semesters = get_terminer

    async def get_larosaten(self, *, language: SiteLanguage | None = None) -> LarosatenResponse:
        """Fetch all Swedish universities/institutions (`GET /api/sok/larosaten`)."""
        return LarosatenResponse.model_validate(
            await self._request_json("GET", "sok/larosaten", language=language)
        )

    get_universities = get_larosaten

    async def get_examina(self, *, language: SiteLanguage | None = None) -> ExaminaResponse:
        """Fetch all degree types (`GET /api/sok/examina`)."""
        return ExaminaResponse.model_validate(
            await self._request_json("GET", "sok/examina", language=language)
        )

    get_degrees = get_examina

    async def get_amnen(self, *, language: SiteLanguage | None = None) -> list[Amne]:
        """Fetch the hierarchical subject tree (`GET /api/sok/amnen`)."""
        raw = await self._request_json("GET", "sok/amnen", language=language)
        return [Amne.model_validate(item) for item in raw]

    get_subjects = get_amnen

    async def get_antagningsomgangar(
        self, *, language: SiteLanguage | None = None
    ) -> list[Antagningsomgang]:
        """Fetch admission rounds metadata (`GET /api/data/antagningsomgangar`)."""
        raw = await self._request_json("GET", "data/antagningsomgangar", language=language)
        return [Antagningsomgang.model_validate(item) for item in raw]

    get_admission_rounds = get_antagningsomgangar

    async def get_lander(self, *, language: SiteLanguage | None = None) -> list[Land]:
        """Fetch ISO countries list (`GET /api/data/lander/iso`)."""
        raw = await self._request_json("GET", "data/lander/iso", language=language)
        return [Land.model_validate(item) for item in raw]

    get_countries = get_lander

    async def sokforslag(
        self,
        query: str = "",
        *,
        semester_id: str | None = None,
        language: str | None = None,
        request: SokForslagRequest | None = None,
    ) -> SokForslagResponse:
        """Fetch search autocomplete suggestions (`POST /api/sok/sokforslag`)."""
        resolved_semester = semester_id or (await self.get_terminer()).defaultTermin
        payload = self._build_sokforslag_request(
            query,
            semester_id=resolved_semester,
            language=language or self.language.value,
            request=request,
        )
        return SokForslagResponse.model_validate(
            await self._request_json("POST", "sok/sokforslag", json_body=payload)
        )

    suggest = sokforslag

    async def sok(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        fetched_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
        language: SiteLanguage | None = None,
    ) -> SokResponse:
        """Search courses and programmes (`POST /api/sok`)."""
        payload = self._build_sok_request(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            page=page,
            fetched_pages=fetched_pages,
            keep_pages=keep_pages,
            request=request,
        )
        return SokResponse.model_validate(
            await self._request_json("POST", "sok", json_body=payload, language=language)
        )

    search = sok

    async def sok_publik(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        fetched_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
        language: SiteLanguage | None = None,
    ) -> SokResponse:
        """Call the public search variant (`POST /api/sok/publik`)."""
        payload = self._build_sok_request(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            page=page,
            fetched_pages=fetched_pages,
            keep_pages=keep_pages,
            request=request,
        )
        return SokResponse.model_validate(
            await self._request_json("POST", "sok/publik", json_body=payload, language=language)
        )

    search_public = sok_publik

    async def iter_search_pages(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        start_page: int = 1,
        max_pages: int | None = None,
        language: SiteLanguage | None = None,
    ) -> AsyncIterator[SokResponse]:
        """Yield `SokResponse` pages sequentially until all results are retrieved."""
        current_page = start_page
        fetched = 0
        while True:
            resp = await self.sok(
                query,
                semester=semester,
                filters=filters,
                sort=sort,
                page=current_page,
                keep_pages=False,
                language=language,
            )
            yield resp
            fetched += 1
            if not resp.sokresultatItems:
                break
            if current_page >= resp.total_pages:
                break
            if max_pages is not None and fetched >= max_pages:
                break
            current_page += 1

    async def iter_search(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        start_page: int = 1,
        max_pages: int | None = None,
        language: SiteLanguage | None = None,
    ) -> AsyncIterator[SokResultatItem]:
        """Yield individual `SokResultatItem` entries across all matching pages."""
        async for page_resp in self.iter_search_pages(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            start_page=start_page,
            max_pages=max_pages,
            language=language,
        ):
            for item in page_resp.sokresultatItems:
                yield item

    async def search_all(
        self,
        query: str = "",
        *,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        start_page: int = 1,
        max_pages: int | None = None,
        language: SiteLanguage | None = None,
    ) -> list[SokResultatItem]:
        """Fetch all matching `SokResultatItem` entries across pages into a list."""
        return [
            item
            async for item in self.iter_search(
                query,
                semester=semester,
                filters=filters,
                sort=sort,
                start_page=start_page,
                max_pages=max_pages,
                language=language,
            )
        ]

    async def _fetch_site_response(
        self,
        target: SiteLanguage,
        *,
        query: str,
        semester: str | None,
        filters: SokFilter | dict[str, Any] | None,
        sort: SortOrder | str,
        page: int | None,
        all_pages: bool,
        max_pages: int | None,
        keep_pages: bool,
        request: SokRequest | None,
    ) -> tuple[str, SokResponse]:
        key = "antagning" if target == SiteLanguage.SV else "universityadmissions"
        if all_pages:
            pages = [
                p
                async for p in self.iter_search_pages(
                    query,
                    semester=semester,
                    filters=filters,
                    sort=sort,
                    start_page=page or 1,
                    max_pages=max_pages,
                    language=target,
                )
            ]
            return key, self._merge_pages(pages)
        resp = await self.sok(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            page=page,
            keep_pages=keep_pages,
            request=request,
            language=target,
        )
        return key, resp

    async def search_sites(
        self,
        query: str = "",
        *,
        site: SearchSite | str = SearchSite.ANTAGNING,
        semester: str | None = None,
        filters: SokFilter | dict[str, Any] | None = None,
        sort: SortOrder | str = SortOrder.RELEVANCE,
        page: int | None = None,
        all_pages: bool = False,
        max_pages: int | None = None,
        keep_pages: bool = True,
        request: SokRequest | None = None,
    ) -> MultiSiteSokResponse:
        """Search Antagning.se (`antagning`), UniversityAdmissions.se (`universityadmissions`), or both."""
        targets = self._target_languages(site)
        pairs = await asyncio.gather(
            *(
                self._fetch_site_response(
                    t,
                    query=query,
                    semester=semester,
                    filters=filters,
                    sort=sort,
                    page=page,
                    all_pages=all_pages,
                    max_pages=max_pages,
                    keep_pages=keep_pages,
                    request=request,
                )
                for t in targets
            )
        )
        return MultiSiteSokResponse.model_validate(dict(pairs))

    sok_sites = search_sites

    async def find_terminer(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Termin]:
        """Return semesters matching a semester ID or description."""
        return match_terminer((await self.get_terminer(language=language)).terminer, query)

    find_semesters = find_terminer

    async def resolve_termin(
        self, query: str, *, language: SiteLanguage | None = None, fallback_other: bool = True
    ) -> Termin:
        """Resolve a semester by ID or description, optionally falling back to the sibling site."""
        primary = language or self.language
        try:
            return resolve_termin((await self.get_terminer(language=primary)).terminer, query)
        except ResolutionError:
            if not fallback_other:
                raise
            return resolve_termin(
                (await self.get_terminer(language=self._sibling_language(primary))).terminer,
                query,
            )

    resolve_semester = resolve_termin

    async def find_larosaten(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Larosate]:
        """Return universities matching a code (`'lu'`) or name (`'Lund University'`)."""
        return match_larosaten((await self.get_larosaten(language=language)).larosaten, query)

    find_universities = find_larosaten

    async def resolve_larosate(
        self, query: str, *, language: SiteLanguage | None = None, fallback_other: bool = True
    ) -> Larosate:
        """Resolve a university by code or name, optionally falling back to the sibling site."""
        primary = language or self.language
        try:
            return resolve_larosate((await self.get_larosaten(language=primary)).larosaten, query)
        except ResolutionError:
            if not fallback_other:
                raise
            return resolve_larosate(
                (await self.get_larosaten(language=self._sibling_language(primary))).larosaten,
                query,
            )

    resolve_university = resolve_larosate

    async def find_examina(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Examen]:
        """Return degree types matching a code or name."""
        return match_examina((await self.get_examina(language=language)).examina, query)

    find_degrees = find_examina

    async def resolve_examen(
        self, query: str, *, language: SiteLanguage | None = None, fallback_other: bool = True
    ) -> Examen:
        """Resolve a degree type by code or name, optionally falling back to the sibling site."""
        primary = language or self.language
        try:
            return resolve_examen((await self.get_examina(language=primary)).examina, query)
        except ResolutionError:
            if not fallback_other:
                raise
            return resolve_examen(
                (await self.get_examina(language=self._sibling_language(primary))).examina,
                query,
            )

    resolve_degree = resolve_examen

    async def find_amnen(
        self, query: str = "", *, language: SiteLanguage | None = None
    ) -> list[Amne]:
        """Return flattened subject nodes matching `query`."""
        return match_amnen(await self.get_amnen(language=language), query)

    find_subjects = find_amnen
