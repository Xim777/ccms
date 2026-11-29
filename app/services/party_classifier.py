"""Load and run the locally trained party-classification baseline."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib


DEFAULT_MODEL_PATH = Path("artifacts/party_classifier.joblib")
PARTY_LABELS = ("State", "Central", "Private")


class PartyModelUnavailable(RuntimeError):
    """Raised when the local trained model artifact is missing or invalid."""


@lru_cache(maxsize=1)
def load_party_model() -> Any:
    model_path = Path(os.getenv("CCMS_PARTY_MODEL", str(DEFAULT_MODEL_PATH)))
    if not model_path.is_file():
        raise PartyModelUnavailable(
            f"Party model not found at {model_path}. Run "
            "'python scripts/train_party_classifier.py' first."
        )
    try:
        model = joblib.load(model_path)
    except Exception as exc:
        raise PartyModelUnavailable("The party model artifact could not be loaded.") from exc
    if not hasattr(model, "predict_proba") or not hasattr(model, "predict"):
        raise PartyModelUnavailable("The saved artifact is not a supported party model.")
    return model


def predict_party(text: str, model: Any | None = None) -> dict[str, Any]:
    """Return label and maximum class probability for non-empty extracted text."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Cannot classify a document with no extracted text.")

    active_model = model if model is not None else load_party_model()
    prediction = str(active_model.predict([cleaned])[0])
    if prediction not in PARTY_LABELS:
        raise PartyModelUnavailable(f"Model returned unsupported party label: {prediction}")
    probabilities = active_model.predict_proba([cleaned])[0]
    classes = list(active_model.classes_)
    confidence = float(probabilities[classes.index(prediction)])
    return {"party": prediction, "confidence": max(0.0, min(1.0, confidence))}
