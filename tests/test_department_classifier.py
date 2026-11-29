from app.services.department_classifier import DEPARTMENTS_PATH, predict_department


class FakeModel:
    classes_ = ["Finance", "Human Resource Management"]

    def predict(self, texts):
        return ["Finance"]

    def predict_proba(self, texts):
        return [[0.8, 0.2]]


def test_predict_department_returns_canonical_label_and_probability():
    result = predict_department("petition text", model=FakeModel())
    assert result == {"department": "Finance", "confidence": 0.8}


def test_canonical_list_is_from_versioned_assignment_source():
    import json
    departments = json.loads(DEPARTMENTS_PATH.read_text(encoding="utf-8"))
    assert len(departments) == 38
    assert "Revenue and Disaster Management" in departments
