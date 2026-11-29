from app.services.pdf_extractor import PageText
from app.services.respondent_extractor import extract_respondent_evidence


def test_extracts_inline_respondent_caption_and_page_citation():
    pages = [
        PageText(
            page_number=2,
            text="""1. M. Shanmugavel ... Petitioner
-Vs-
1. The Secretary to Government, Housing & Urban Development Department,
Secretariat, Fort St. George, Chennai 600 009.
2. The Registrar, Erode University, Erode.
... Respondents
WRIT PETITION FILED UNDER ARTICLE 226""",
        )
    ]

    evidence = extract_respondent_evidence(pages)

    assert evidence
    assert evidence[0].page == 2
    assert evidence[0].kind == "respondent_caption"
    assert "Secretary to Government" in evidence[0].text
    assert "Registrar, Erode University" in evidence[0].text
    assert "Respondents" in evidence[0].text
    assert "|-Vs-|" not in evidence[0].text
    assert "| " not in evidence[0].text


def test_extracts_inline_single_line_respondent_caption():
    pages = [
        PageText(
            page_number=1,
            text="M. Shanmugavel ... Petitioner\n-Vs-\nThe Secretary to Government and 1 others ... Respondents",
        )
    ]

    evidence = extract_respondent_evidence(pages)

    assert evidence
    assert evidence[0].page == 1
    assert "Secretary to Government" in evidence[0].text
