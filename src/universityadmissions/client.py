"""Synchronous and asynchronous HTTP clients for UniversityAdmissions.se / Antagning.se."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator, Iterator
from typing import Any, Self

import httpx

from universityadmissions.enums import SiteLanguage, SortOrder
from universityadmissions.exceptions import APIError, DecodeError, QueueItError
from universityadmissions.models.reference import (
    Amne,
    Antagningsomgang,
    ExaminaResponse,
    Land,
    LarosatenResponse,
    SettingsResponse,
    TerminerResponse,
)
from universityadmissions.models.search import (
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
        language: SiteLanguage | str = SiteLanguage.EN,
        base_url: str | None = None,
        prefix: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.language = SiteLanguage(language)
        self.base_url = (base_url or DEFAULT_BASE_URLS[self.language]).rstrip("/")
        self.prefix = (prefix or DEFAULT_PREFIXES[self.language]).strip("/")
        self.timeout = timeout

    def _api_url(self, path: str) -> str:
        clean = path.lstrip("/")
        return f"{self.base_url}/{self.prefix}/api/{clean}"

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
    """Synchronous client matching UniversityAdmissions.se public JSON API endpoints."""

    def __init__(
        self,
        *,
        language: SiteLanguage | str = SiteLanguage.EN,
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
    ) -> Any:
        response = self._client.request(method, self._api_url(path), json=json_body)
        return self._decode_json(response)

    def get_settings(self) -> SettingsResponse:
        """Fetch global application settings (`GET /api/settings`)."""
        return SettingsResponse.model_validate(self._request_json("GET", "settings"))

    def get_terminer(self) -> TerminerResponse:
        """Fetch available semesters and default semester (`GET /api/sok/terminer`)."""
        return TerminerResponse.model_validate(self._request_json("GET", "sok/terminer"))

    get_semesters = get_terminer

    def get_larosaten(self) -> LarosatenResponse:
        """Fetch all Swedish universities/institutions (`GET /api/sok/larosaten`)."""
        return LarosatenResponse.model_validate(self._request_json("GET", "sok/larosaten"))

    get_universities = get_larosaten

    def get_examina(self) -> ExaminaResponse:
        """Fetch all degree types (`GET /api/sok/examina`)."""
        return ExaminaResponse.model_validate(self._request_json("GET", "sok/examina"))

    get_degrees = get_examina

    def get_amnen(self) -> list[Amne]:
        """Fetch the hierarchical subject tree (`GET /api/sok/amnen`)."""
        raw = self._request_json("GET", "sok/amnen")
        return [Amne.model_validate(item) for item in raw]

    get_subjects = get_amnen

    def get_antagningsomgangar(self) -> list[Antagningsomgang]:
        """Fetch admission rounds metadata (`GET /api/data/antagningsomgangar`)."""
        raw = self._request_json("GET", "data/antagningsomgangar")
        return [Antagningsomgang.model_validate(item) for item in raw]

    get_admission_rounds = get_antagningsomgangar

    def get_lander(self) -> list[Land]:
        """Fetch ISO countries list (`GET /api/data/lander/iso`)."""
        raw = self._request_json("GET", "data/lander/iso")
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
        return SokResponse.model_validate(self._request_json("POST", "sok", json_body=payload))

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
            self._request_json("POST", "sok/publik", json_body=payload)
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
    ) -> Iterator[SokResultatItem]:
        """Yield individual `SokResultatItem` entries across all matching pages."""
        for page_resp in self.iter_search_pages(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            start_page=start_page,
            max_pages=max_pages,
        ):
            yield from page_resp.sokresultatItems


class AsyncUniversityAdmissionsClient(_BaseUAClient):
    """Asynchronous client matching UniversityAdmissions.se public JSON API endpoints."""

    def __init__(
        self,
        *,
        language: SiteLanguage | str = SiteLanguage.EN,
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
    ) -> Any:
        response = await self._client.request(method, self._api_url(path), json=json_body)
        return self._decode_json(response)

    async def get_settings(self) -> SettingsResponse:
        """Fetch global application settings (`GET /api/settings`)."""
        return SettingsResponse.model_validate(await self._request_json("GET", "settings"))

    async def get_terminer(self) -> TerminerResponse:
        """Fetch available semesters and default semester (`GET /api/sok/terminer`)."""
        return TerminerResponse.model_validate(await self._request_json("GET", "sok/terminer"))

    get_semesters = get_terminer

    async def get_larosaten(self) -> LarosatenResponse:
        """Fetch all Swedish universities/institutions (`GET /api/sok/larosaten`)."""
        return LarosatenResponse.model_validate(await self._request_json("GET", "sok/larosaten"))

    get_universities = get_larosaten

    async def get_examina(self) -> ExaminaResponse:
        """Fetch all degree types (`GET /api/sok/examina`)."""
        return ExaminaResponse.model_validate(await self._request_json("GET", "sok/examina"))

    get_degrees = get_examina

    async def get_amnen(self) -> list[Amne]:
        """Fetch the hierarchical subject tree (`GET /api/sok/amnen`)."""
        raw = await self._request_json("GET", "sok/amnen")
        return [Amne.model_validate(item) for item in raw]

    get_subjects = get_amnen

    async def get_antagningsomgangar(self) -> list[Antagningsomgang]:
        """Fetch admission rounds metadata (`GET /api/data/antagningsomgangar`)."""
        raw = await self._request_json("GET", "data/antagningsomgangar")
        return [Antagningsomgang.model_validate(item) for item in raw]

    get_admission_rounds = get_antagningsomgangar

    async def get_lander(self) -> list[Land]:
        """Fetch ISO countries list (`GET /api/data/lander/iso`)."""
        raw = await self._request_json("GET", "data/lander/iso")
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
            await self._request_json("POST", "sok", json_body=payload)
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
            await self._request_json("POST", "sok/publik", json_body=payload)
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
    ) -> AsyncIterator[SokResultatItem]:
        """Yield individual `SokResultatItem` entries across all matching pages."""
        async for page_resp in self.iter_search_pages(
            query,
            semester=semester,
            filters=filters,
            sort=sort,
            start_page=start_page,
            max_pages=max_pages,
        ):
            for item in page_resp.sokresultatItems:
                yield item
