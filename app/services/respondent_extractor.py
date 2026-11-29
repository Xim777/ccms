"""Conservative first-pass respondent/evidence extraction.

This is a heuristic locator, not a legal determination or party classifier.
"""
from dataclasses import dataclass
import re
from typing import List

from app.services.pdf_extractor import PageText


# Match section labels only, not sentences that merely mention a respondent.
RESPONDENT_HEADING = re.compile(
    r"^\\s*(?:(?:\\d+[.)]\\s*)?)"
    r"(?:respondents?|opposite\\s+part(?:y|ies)|arrayed\\s+as\\s+respondents?)"
    r"(?:\\s*(?:no\\.?\\s*\\d+|\\d+\\s*(?:to|-)\\s*\\d+))?"
    r"\\s*[:.\\-–]?\\s*$",
    re.IGNORECASE,
)
RESPONDENT_ROLE = re.compile(
    r"\\b(respondent\\s*(?:no\\.?\\s*)?\\d*|r\\s*\\d+|the\\s+respondent)\\b",
    re.IGNORECASE,
)


@dataclass
class EvidenceSpan:
    page: int
    text: str
    kind: str


def extract_respondent_evidence(pages: List[PageText], max_spans: int = 8) -> List[EvidenceSpan]:
    """Return page-cited snippets around respondent-list headings and role mentions."""
    spans: List[EvidenceSpan] = []
    seen = set()

    for page in pages:
        lines = [line.strip() for line in page.text.splitlines() if line.strip()]
        for index, line in enumerate(lines):
            if RESPONDENT_HEADING.search(line):
                # Capture the heading and a short following window; avoid dumping
                # an entire page into the evidence field.
                snippet = " | ".join(lines[index : min(index + 4, len(lines))])
                key = (page.page_number, snippet.casefold())
                if key not in seen:
                    spans.append(EvidenceSpan(page=page.page_number, text=snippet[:1200], kind="respondent_section"))
                    seen.add(key)
            elif RESPONDENT_ROLE.search(line):
                snippet = line[:1200]
                key = (page.page_number, snippet.casefold())
                if key not in seen:
                    spans.append(EvidenceSpan(page=page.page_number, text=snippet, kind="respondent_mention"))
                    seen.add(key)
            if len(spans) >= max_spans:
                return spans

    return spans
