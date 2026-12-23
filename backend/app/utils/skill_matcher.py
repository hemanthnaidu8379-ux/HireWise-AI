"""Deterministic skill normalization, alias mapping, and match reconciliation helpers."""

import re
from typing import Iterable, List, Tuple

# Maps common spelling/version variants to a canonical lowercase key.
SKILL_ALIASES: dict[str, str] = {
    "react.js": "react",
    "reactjs": "react",
    "react js": "react",
    "node": "node.js",
    "nodejs": "node.js",
    "node js": "node.js",
    "next.js": "nextjs",
    "next js": "nextjs",
    "vue.js": "vue",
    "vuejs": "vue",
    "js": "javascript",
    "es6": "javascript",
    "ecmascript": "javascript",
    "ts": "typescript",
    "py": "python",
    "python3": "python",
    "fast api": "fastapi",
    "tailwind": "tailwind css",
    "tailwindcss": "tailwind css",
    "postgres": "postgresql",
    "psql": "postgresql",
    "sql server": "mssql",
    "microsoft sql server": "mssql",
    "html5": "html",
    "css3": "css",
    "rest api": "rest apis",
    "restful api": "rest apis",
    "restful apis": "rest apis",
    "k8s": "kubernetes",
    "mongo": "mongodb",
    "aws cloud": "aws",
    "amazon web services": "aws",
    "gcp": "google cloud",
    "google cloud platform": "google cloud",
}

# Maps a concrete child skill (canonical lowercase) to generic parent skill(s) it satisfies.
SKILL_PARENTS: dict[str, Tuple[str, ...]] = {
    "mysql": ("sql",),
    "postgresql": ("sql",),
    "sqlite": ("sql",),
    "mssql": ("sql",),
    "oracle": ("sql",),
    "oracle sql": ("sql",),
    "mariadb": ("sql",),
}


def normalize_skill_key(skill: str) -> str:
    """Lowercase, collapse whitespace, and resolve known skill aliases."""
    cleaned = re.sub(r"\s+", " ", (skill or "").strip().lower())
    return SKILL_ALIASES.get(cleaned, cleaned)


def expand_satisfied_keys(skills: Iterable[str]) -> set[str]:
    """Return canonical skill keys plus any parent skills satisfied by concrete children."""
    satisfied: set[str] = set()
    for raw in skills:
        key = normalize_skill_key(raw)
        if not key:
            continue
        satisfied.add(key)
        for parent in SKILL_PARENTS.get(key, ()):
            satisfied.add(parent)
    return satisfied


def _dedupe_preserve_order(skills: Iterable[str]) -> List[str]:
    """Deduplicate skills by canonical key while preserving readable first-seen casing."""
    seen: set[str] = set()
    result: List[str] = []
    for raw in skills:
        text = (raw or "").strip()
        if not text:
            continue
        key = normalize_skill_key(text)
        if key in seen:
            continue
        seen.add(key)
        result.append(text)
    return result


def reconcile_skills(
    matched_skills: Iterable[str],
    missing_skills: Iterable[str],
    candidate_skills: Iterable[str] | None = None,
    core_skills: Iterable[str] | None = None,
    preferred_skills: Iterable[str] | None = None,
) -> Tuple[List[str], List[str]]:
    """Reconcile Agent 3's matched and missing skills deterministically.

    Guarantees:
    1. Matched and missing lists are deduplicated case-insensitively / by alias.
    2. No skill appears in both matched_skills and missing_skills.
    3. Concrete child skills (e.g., MySQL, PostgreSQL, SQLite) satisfy generic parent
       requirements (e.g., SQL) and remove the parent from missing_skills.
    4. Aliases (e.g., React.js -> React) satisfy their canonical equivalent.
    5. Preferred (nice-to-have) skills are excluded from missing core skills unless
       they are also explicitly required in core_skills.
    """
    cleaned_matched = _dedupe_preserve_order(matched_skills)
    cleaned_missing = _dedupe_preserve_order(missing_skills)

    # Skills satisfied directly, by alias, or by parent-child relationship
    satisfied_keys = expand_satisfied_keys(cleaned_matched)
    if candidate_skills is not None:
        satisfied_keys |= expand_satisfied_keys(candidate_skills)

    core_keys = {normalize_skill_key(s) for s in (core_skills or []) if (s or "").strip()}
    preferred_only_keys = {
        normalize_skill_key(s) for s in (preferred_skills or []) if (s or "").strip()
    } - core_keys

    reconciled_missing: List[str] = []
    for skill in cleaned_missing:
        key = normalize_skill_key(skill)
        if key in satisfied_keys:
            continue
        if key in preferred_only_keys:
            continue
        reconciled_missing.append(skill)

    return cleaned_matched, reconciled_missing
