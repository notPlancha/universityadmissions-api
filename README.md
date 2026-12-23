# universityadmissions-api

Python API wrapper for [UniversityAdmissions.se](https://www.universityadmissions.se) / [Antagning.se](https://www.antagning.se) public course and programme endpoints.

Models preserve the **exact website JSON field names** (e.g., `sokresultatItems`, `anmalningsalternativKod`, `titel`, `studietakt`) alongside **English aliases** (e.g., `.items`, `.application_option_code`, `.title`, `.study_pace`, `SokFilter.from_english(...)`).

## Usage

```python
from universityadmissions import (
    InstructionLanguage,
    SokFilter,
    SortOrder,
    UniversityAdmissionsClient,
)

with UniversityAdmissionsClient() as client:
    semesters = client.get_semesters()
    results = client.search(
        "machine learning",
        semester=semesters.default_semester,
        filters=SokFilter.from_english(
            masters_level=True,
            language_of_instruction=InstructionLanguage.ENGLISH,
        ),
        sort=SortOrder.RELEVANCE,
    )
    for item in results.items:
        course = item.offering
        print(course.application_code, course.title, course.university, course.credits)
```
