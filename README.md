# universityadmissions-api

Python API wrapper and CLI for [Antagning.se](https://www.antagning.se) and [UniversityAdmissions.se](https://www.universityadmissions.se) public course and programme endpoints.

- Supports switching between **Antagning.se** (`antagning`, default), **UniversityAdmissions.se** (`universityadmissions`), or **both** (`both`).
- Multi-site responses return JSON with `"antagning"` and `"universityadmissions"` as the top-level tree entries.
- Models preserve the **exact website JSON field names** (e.g., `sokresultatItems`, `anmalningsalternativKod`, `titel`, `studietakt`) alongside **English aliases** (e.g., `.items`, `.application_option_code`, `.title`, `.study_pace`, `SokFilter.from_english(...)`).

## CLI (`uvx`)

Run directly with `uvx` without installing globally:

```powershell
# Default: searches Antagning.se ("antagning")
uvx universityadmissions search --university "Lund University" --semester "Autumn 2027" --all --json

# Search UniversityAdmissions.se ("universityadmissions")
uvx universityadmissions search --site universityadmissions --university lu -s "Autumn 2027" --all --json

# Search both portals ("antagning" and "universityadmissions" top-level keys) and save to file
uvx universityadmissions search --site both --university lu -s "Autumn 2027" --all -o lund_ht27_both.json
```

## Installation

```powershell
uv add universityadmissions
```

## Python Usage

```python
from universityadmissions import SearchSite, SokFilter, SortOrder, UniversityAdmissionsClient

with UniversityAdmissionsClient() as client:
    semester = client.resolve_semester("Autumn 2027")
    lund = client.resolve_university("Lund University")

    # Search Antagning.se ("antagning", default), "universityadmissions", or "both"
    result = client.search_sites(
        "",
        site=SearchSite.BOTH,
        semester=semester.terminId,
        filters=SokFilter.from_english(universities=[lund.larosateKod]),
        sort=SortOrder.NAME_ASC,
        all_pages=True,
    )
    print(
        result.model_dump(exclude_none=True).keys()
    )  # dict_keys(['antagning', 'universityadmissions'])
```
