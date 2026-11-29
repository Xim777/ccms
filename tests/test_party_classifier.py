from app.services.party_classifier import PARTY_LABELS, predict_party


class FakeModel:
    classes_ = ["Central", "Private", "State"]

    def predict(self, texts):
        assert len(texts) == 1
        return ["State"]

    def predict_proba(self, texts):
        return [[0.1, 0.2, 0.7]]


def test_predict_party_returns_supported_label_and_probability():
    result = predict_party("Respondents: State of Tamil Nadu", model=FakeModel())
    assert result == {"party": "State", "confidence": 0.7}
    assert result["party"] in PARTY_LABELS


def test_predict_party_rejects_empty_text():
    import pytest

    with pytest.raises(ValueError, match="no extracted text"):
        predict_party("  ", model=FakeModel())
