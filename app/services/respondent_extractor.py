"""Respondent evidence extraction using conservative caption/section heuristics.

These snippets support officer review; they are not legal determinations.
"""
from dataclasses import dataclass
import re
from typing import List

from app.services.pdf_extractor import PageText


RESPONDENT_WORD = re.compile(r"\brespondents?\b", re.IGNORECASE)
RESPONDENT_ROLE = re.compile(
    r"\b(respondent\s*(?:no\.?\s*)?\d*|r\s*\d+|the\s+respondent)\b",
    re.IGNORECASE,
)
RESPONDENT_HEADING = re.compile(
    r"^\s*(?:(?:\d+[.)]\s*)?)respondents?\s*[:.\-–]?\s*$",
    re.IGNORECASE,
)
PARTY_BOUNDARY = re.compile(
    r"\b(?:petitioner|appellant|plaintiff|applicant)\b|"
    r"^\s*-?\s*vs?\.?\s*-?\s*$",
    re.IGNORECASE,
)
SECTION_END = re.compile(
    r"\b(?:prayer|grounds|affidavit|writ petition filed|petition filed)\b",
    re.IGNORECASE,
)


@dataclass
class EvidenceSpan:
    page: int
    text: str
    kind: str


def _caption_context(lines: List[str], index: int) -> str:
    """Capture a caption's party names around an inline respondent marker."""
    start = max(0, index - 3)
    return " | ".join(lines[start : index + 1])


def _respondent_section(lines: List[str], index: int, max_lines: int = 6) -> str:
    """Capture a heading plus following respondent entries, stopping at section text."""
    collected = [lines[index]]
    for line in lines[index + 1 : index + max_lines]:
        if SECTION_END.search(line):
            break
        # A fresh named section or another major caption boundary ends the list.
        if PARTY_BOUNDARY.search(line):
            break
        collected.append(line)
    return " | ".join(collected)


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
                snippet = line[:1200]
                kind = "respondent_mention"
            else:
                continue

            snippet = snippet[:1200]
            key = (page.page_number, snippet.casefold())
            if key not in seen:
                spans.append(EvidenceSpan(page=page.page_number, text=snippet, kind=kind))
                seen.add(key)
            if len(spans) >= max_spans:
                return spans

    return spans
