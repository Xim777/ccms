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
PARTY_BOUNDARY = re.compile(
    r"\b(?:petitioner|appellant|plaintiff|applicant)\b|"
    r"^\s*-?\s*vs?\.?\s*-?\s*$",
    re.IGNORECASE,
)


@dataclass
class EvidenceSpan:
    page: int
    text: str
    kind: str


def _caption_context(lines: List[str], index: int) -> str:
    """Capture a caption's respondent line and nearby party-list lines."""
    line = lines[index]
    # Caption-style documents often put the party name and role on one line:
    # "The Secretary to Government ... ... Respondents".
    if RESPONDENT_WORD.search(line) and ("..." in line or "… " in line):
        start = max(0, index - 3)
        return " | ".join(lines[start : index + 1])

    # In a multi-line caption, respondent names sit between the Vs separator
    # and the trailing "... Respondents" marker. Include that block.
    start = index
    for cursor in range(index - 1, max(-1, index - 10), -1):
        if PARTY_BOUNDARY.search(lines[cursor]):
            start = cursor
            break
        start = cursor
    return " | ".join(lines[start : min(index + 1, start + 12)])


def extract_respondent_evidence(
    pages: List[PageText], max_spans: int = 8
) -> List[EvidenceSpan]:
    """Return page-cited respondent caption/section snippets and role mentions."""
    spans: List[EvidenceSpan] = []
    seen = set()

    for page in pages:
        lines = [line.strip() for line in page.text.splitlines() if line.strip()]
        for index, line in enumerate(lines):
            if RESPONDENT_WORD.search(line):
                # Prefer the caption/list where the role label is used. This
                # catches inline captions and trailing "... Respondents" labels.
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
