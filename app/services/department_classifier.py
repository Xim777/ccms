"""Load and run the locally trained State department classifier."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

DEFAULT_MODEL_PATH = Path("artifacts/department_classifier.joblib")
DEPARTMENTS_PATH = Path(__file__).resolve().parents[1] / "data" / "departments.json"


class DepartmentModelUnavailable(RuntimeError):
    """Raised when the local department model is missing or invalid."""


@lru_cache(maxsize=1)
def canonical_departments() -> frozenset[str]:
    try:
        values = json.loads(DEPARTMENTS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        raise DepartmentModelUnavailable("Canonical department list is unavailable.") from exc
    if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
        raise DepartmentModelUnavailable("Canonical department list has an invalid format.")
    return frozenset(values)


@lru_cache(maxsize=1)
def load_department_model() -> Any:
    model_path = Path(os.getenv("CCMS_DEPARTMENT_MODEL", str(DEFAULT_MODEL_PATH)))
    if not model_path.is_file():
        raise DepartmentModelUnavailable(
            f"Department model not found at {model_path}. Run "
            "'python scripts/train_department_classifier.py' first."
        )
    try:
        model = joblib.load(model_path)
    except Exception as exc:
        raise DepartmentModelUnavailable("The department model artifact could not be loaded.") from exc
    if not hasattr(model, "predict_proba") or not hasattr(model, "predict"):
        raise DepartmentModelUnavailable("The saved artifact is not a supported department model.")
    if not set(model.classes_).issubset(canonical_departments()):
        raise DepartmentModelUnavailable("Model contains labels outside the canonical department list.")
    return model


def predict_department(text: str, model: Any | None = None) -> dict[str, Any]:
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Cannot classify a document with no extracted text.")
    active_model = model if model is not None else load_department_model()
    label = str(active_model.predict([cleaned])[0])
    if label not in canonical_departments():
        raise DepartmentModelUnavailable(f"Model returned non-canonical department: {label}")
    probabilities = active_model.predict_proba([cleaned])[0]
    classes = list(active_model.classes_)
    confidence = float(probabilities[classes.index(label)])
    return {"department": label, "confidence": max(0.0, min(1.0, confidence))}
