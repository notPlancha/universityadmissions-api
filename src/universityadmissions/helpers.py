"""Pure lookup and resolution helpers for semesters, universities, degrees, and subjects."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TypeVar

from universityadmissions.exceptions import ResolutionError
from universityadmissions.models.reference import Amne, Examen, Larosate, Termin

T = TypeVar("T")


def _ranked_matches(
    items: list[T],
    query: str,
    *,
    get_code: Callable[[T], str],
    get_name: Callable[[T], str],
) -> tuple[list[T], list[T]]:
    """Return `(all_matches_deduped, best_tier_matches)` ranked by specificity."""
    q = query.strip()
    if not q:
        return list(items), list(items)
    q_low = q.lower()
    word_re = re.compile(rf"(?<!\w){re.escape(q)}(?!\w)", re.IGNORECASE)
    prefix_re = re.compile(rf"(?<!\w){re.escape(q)}", re.IGNORECASE)

    tiers: list[list[T]] = [[], [], [], [], []]
    for item in items:
        code = get_code(item).strip()
        name = get_name(item).strip()
        if not code and not name:
            continue
        code_low = code.lower()
        name_low = name.lower()
        if code_low == q_low:
            tiers[0].append(item)
        elif name_low == q_low:
            tiers[1].append(item)
        elif word_re.search(name):
            tiers[2].append(item)
        elif prefix_re.search(name):
            tiers[3].append(item)
        elif q_low in name_low or q_low in code_low:
            tiers[4].append(item)

    seen: set[int] = set()
    all_matches: list[T] = []
    best_tier: list[T] = []
    for tier in tiers:
        if tier and not best_tier:
            best_tier = tier
        for item in tier:
            obj_id = id(item)
            if obj_id not in seen:
                seen.add(obj_id)
                all_matches.append(item)
    return all_matches, best_tier


def _resolve_item(
    items: list[T],
    query: str,
    *,
    kind: str,
    get_code: Callable[[T], str],
    get_name: Callable[[T], str],
) -> T:
    _, best_tier = _ranked_matches(items, query, get_code=get_code, get_name=get_name)
    if len(best_tier) == 1:
        return best_tier[0]
    labels = [f"{get_name(x).strip()} ({get_code(x).strip()})" for x in best_tier]
    raise ResolutionError(kind, query, labels)


def match_terminer(terminer: list[Termin], query: str) -> list[Termin]:
    """Return semesters matching a semester ID or description."""
    all_matches, _ = _ranked_matches(
        terminer,
        query,
        get_code=lambda t: t.terminId,
        get_name=lambda t: t.beskrivning,
    )
    return all_matches


def resolve_termin(terminer: list[Termin], query: str) -> Termin:
    """Resolve a single semester by ID (`'30'`) or description (`'Autumn 2027'`)."""
    return _resolve_item(
        terminer,
        query,
        kind="semester",
        get_code=lambda t: t.terminId,
        get_name=lambda t: t.beskrivning,
    )


def match_larosaten(larosaten: list[Larosate], query: str) -> list[Larosate]:
    """Return universities matching a code (`'lu'`) or name (`'Lund University'`)."""
    all_matches, _ = _ranked_matches(
        larosaten,
        query,
        get_code=lambda u: u.larosateKod,
        get_name=lambda u: u.larosate,
    )
    return all_matches


def resolve_larosate(larosaten: list[Larosate], query: str) -> Larosate:
    """Resolve a single university by code or name (word-boundary preferred over substring)."""
    return _resolve_item(
        larosaten,
        query,
        kind="university",
        get_code=lambda u: u.larosateKod,
        get_name=lambda u: u.larosate,
    )


def match_examina(examina: list[Examen], query: str) -> list[Examen]:
    """Return degree types matching a degree code or name."""
    all_matches, _ = _ranked_matches(
        examina,
        query,
        get_code=lambda e: e.examenKod,
        get_name=lambda e: e.examen,
    )
    return all_matches


def resolve_examen(examina: list[Examen], query: str) -> Examen:
    """Resolve a single degree type by code or name."""
    return _resolve_item(
        examina,
        query,
        kind="degree",
        get_code=lambda e: e.examenKod,
        get_name=lambda e: e.examen,
    )


def flatten_amnen(amnen: list[Amne]) -> list[Amne]:
    """Flatten the hierarchical subject tree in depth-first order."""
    result: list[Amne] = []
    stack = list(reversed(amnen))
    while stack:
        node = stack.pop()
        result.append(node)
        if node.subSubjects:
            stack.extend(reversed(node.subSubjects))
    return result


def match_amnen(amnen: list[Amne], query: str) -> list[Amne]:
    """Return flattened subject nodes matching `code`, `name`, or `webName`."""
    flat = flatten_amnen(amnen)
    q = query.strip()
    if not q:
        return flat
    all_matches, _ = _ranked_matches(
        flat,
        q,
        get_code=lambda a: a.code,
        get_name=lambda a: f"{a.name} {a.webName or ''}".strip(),
    )
    return all_matches
