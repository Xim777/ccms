"""Respondent evidence extraction using conservative caption/section heuristics.

These snippets support officer review; they are not legal determinations.
"""
from dataclasses import dataclass
import re
from typing import List

from app.services.pdf_extractor import PageText


RESPONDENT_WORD = re.compile(r"\\brespondents?\\b", re.IGNORECASE)
RESPONDENT_ROLE = re.compile(
    r"\\b(respondent\\s*(?:no\\.?\\s*)?\\d*|r\\s*\\d+|the\\s+respondent)\\b",
    re.IGNORECASE,
)
RESPONDENT_HEADING = re.compile(
    r"^\\s*(?:(?:\\d+[.)]\\s*)?)respondents?\\s*[:.\\-–]?\\s*$",
    re.IGNORECASE,
)
PARTY_BOUNDARY = re.compile(
    r"\\b(?:petitioner|appellant|plaintiff|applicant)\\b|"
    r"^\\s*-?\\s*vs?\\.?\\s*-?\\s*$",
    re.IGNORECASE,
)
SECTION_END = re.compile(
    r"\\b(?:prayer|grounds|affidavit|writ petition filed|petition filed)\\b",
    re.IGNORECASE,
)
VS_MARKER = re.compile(r"^\\s*-?\\s*vs?\\.?\\s*-?\\s*$", re.IGNORECASE)


@dataclass
class EvidenceSpan:
    page: int
    text: str
    kind: str


def _normalize_caption(text: str) -> str:
    """Remove layout-only separators while preserving extracted words."""
    parts = [part.strip() for part in re.split(r"\\s*\\|\\s*", text) if part.strip()]
    for index, part in enumerate(parts):
        if VS_MARKER.fullmatch(part):
            parts = parts[index + 1 :]
            break
        # OCR sometimes joins the Vs marker with surrounding caption text.
        if re.search(r"-\\s*vs?\\.?\\s*-", part, re.IGNORECASE):
            before, after = re.split(r"-\\s*vs?\\.?\\s*-", part, maxsplit=1, flags=re.IGNORECASE)
            parts = ([after.strip()] if after.strip() else []) + parts[index + 1 :]
            break
    normalized = " ".join(parts)
    normalized = re.sub(r"\\s+", " ", normalized)
    normalized = normalized.strip(" |")
    return normalized


def _caption_context(lines: List[str], index: int) -> str:
    """Capture the respondent side of a caption around its role marker."""
    start = max(0, index - 3)
    return _normalize_caption(" | ".join(lines[start : index + 1]))


def _respondent_section(lines: List[str], index: int, max_lines: int = 6) -> str:
    """Capture respondent entries beneath a heading, stopping at section text."""
    collected = []
    for line in lines[index + 1 : index + max_lines + 1]:
        if SECTION_END.search(line) or PARTY_BOUNDARY.search(line):
            break
        collected.append(line)
    return _normalize_caption(" | ".join(collected)) or lines[index]


def extract_respondent_evidence(
    pages: List[PageText], max_spans: int = 8
) -> List[EvidenceSpan]:
    """Return page-cited respondent caption/section snippets and role mentions."""
    spans: List[EvidenceSpan] = []
    seen = set()

    for page in pages:
        lines = [line.strip() for line in page.text.splitlines() if line.strip()]
        for index, line in enumerate(lines):
            if RESPONDENT_HEADING.fullmatch(line):
                snippet = _respondent_section(lines, index)
                kind = "respondent_section"
            elif RESPONDENT_WORD.search(line) and (
                "..." in line or "…" in line
            ):
                snippet = _caption_context(lines, index)
                kind = "respondent_caption"
            elif RESPONDENT_ROLE.search(line):
                snippet = re.sub(r"\\s+", " ", line).strip()[:1200]
                kind = "respondent_mention"
            else:
                continue

            snippet = snippet[:1200]
            key = (page.page_number, snippet.casefold())
            if snippet and key not in seen:
                spans.append(EvidenceSpan(page=page.page_number, text=snippet, kind=kind))
                seen.add(key)
            if len(spans) >= max_spans:
                return spans

    return spans
