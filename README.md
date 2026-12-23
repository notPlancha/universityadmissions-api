# universityadmissions-api

Python API wrapper and CLI for [UniversityAdmissions.se](https://www.universityadmissions.se) / [Antagning.se](https://www.antagning.se) public course and programme endpoints.

Models preserve the **exact website JSON field names** (e.g., `sokresultatItems`, `anmalningsalternativKod`, `titel`, `studietakt`) alongside **English aliases** (e.g., `.items`, `.application_option_code`, `.title`, `.study_pace`, `SokFilter.from_english(...)`).

## CLI (`uvx`)

Run directly with `uvx` without installing globally:

```powershell
# Search all Lund University courses and programmes for Autumn 2027
uvx --from C:\Users\monica\universityadmissions-api universityadmissions search --university "Lund University" --semester "Autumn 2027" --all

# Output exact website JSON or save to file
uvx --from C:\Users\monica\universityadmissions-api universityadmissions search "machine learning" --masters --json
uvx --from C:\Users\monica\universityadmissions-api universityadmissions search -u lu -s "Autumn 2027" --all -o lund_ht27.json

# List reference catalogs
uvx --from C:\Users\monica\universityadmissions-api universityadmissions semesters
uvx --from C:\Users\monica\universityadmissions-api universityadmissions universities --query lund
uvx --from C:\Users\monica\universityadmissions-api universityadmissions subjects --query computer
```

## Python Usage

```python
from universityadmissions import (
    InstructionLanguage,
    SokFilter,
    SortOrder,
    UniversityAdmissionsClient,
)

with UniversityAdmissionsClient() as client:
    semester = client.resolve_semester("Autumn 2027")
    lund = client.resolve_university("Lund University")

    items = client.search_all(
        "",
        semester=semester.terminId,
        filters=SokFilter.from_english(
            universities=[lund.larosateKod],
            language_of_instruction=InstructionLanguage.ENGLISH,
        ),
        sort=SortOrder.NAME_ASC,
    )
    for item in items:
        course = item.offering
        print(course.application_code, course.title, course.credits)
```
