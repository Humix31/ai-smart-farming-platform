from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

from app.core.config import get_settings

MODEL_INPUT_SIZE = (224, 224)

DISEASE_GUIDANCE = {
    "tomato_late_blight": {
        "symptoms": "Dark water-soaked lesions may appear on leaves and stems.",
        "causes": "Favored by cool, wet conditions and infected plant debris.",
        "treatment": "Consult a local agricultural officer for an approved treatment.",
        "prevention": "Improve airflow, avoid overhead irrigation, and remove infected debris.",
    },
    "tomato_early_blight": {
        "symptoms": "Concentric dark lesions may appear on older leaves.",
        "causes": "Fungal disease favored by warm, humid conditions.",
        "treatment": "Consult a local agricultural officer for an approved treatment.",
        "prevention": "Rotate crops, remove infected leaves, and avoid overhead irrigation.",
    },
    "rice_blast": {
        "symptoms": "Diamond-shaped lesions may appear on leaves.",
        "causes": "Fungal disease favored by humid conditions and excess nitrogen.",
        "treatment": "Use locally approved disease-management guidance.",
        "prevention": "Use resistant varieties and balanced nutrient management.",
    },
    "banana_black_sigatoka": {
        "symptoms": "Dark streaks and lesions may develop on banana leaves.",
        "causes": "Fungal disease favored by humid conditions.",
        "treatment": "Consult a local agricultural officer for approved control measures.",
        "prevention": "Remove infected leaves and improve field drainage and airflow.",
    },
    "groundnut_leaf_spot": {
        "symptoms": "Circular spots may appear on groundnut leaves.",
        "causes": "Fungal leaf diseases favored by humid weather.",
        "treatment": "Use locally approved disease-management guidance.",
        "prevention": "Rotate crops and remove infected crop residues.",
    },
    "chilli_leaf_curl": {
        "symptoms": "Leaves may curl, twist, or become distorted.",
        "causes": "Often associated with virus transmission by whiteflies.",
        "treatment": "Remove severely affected plants and consult an officer.",
        "prevention": "Control whitefly vectors and use resistant varieties where available.",
    },
}


def _normalize_label(label: str) -> str:
    return (
        label.lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("___", "_")
        .replace("__", "_")
    )


def _load_labels(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [str(item) for item in data]
    if isinstance(data, dict) and isinstance(data.get("labels"), list):
        return [str(item) for item in data["labels"]]
    raise ValueError("Labels file must contain a JSON list or a 'labels' array.")


def model_status() -> dict[str, object]:
    settings = get_settings()
    model_path = settings.disease_model_path.strip()
    labels_path = settings.disease_labels_path.strip()
    configured = bool(model_path and labels_path)
    return {
        "model_configured": configured,
        "model_path_configured": bool(model_path),
        "labels_path_configured": bool(labels_path),
        "model_version": settings.disease_model_version,
        "status": "configured" if configured else "missing_model",
        "message": (
            "Disease inference is configured."
            if configured
            else "A trained ONNX disease model and labels file are not configured."
        ),
    }


def _preprocess(image: Image.Image, input_shape: list[int]) -> np.ndarray:
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = image.resize(MODEL_INPUT_SIZE)
    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / np.array(
        [0.229, 0.224, 0.225],
        dtype=np.float32,
    )
    if len(input_shape) == 4 and input_shape[1] == 3:
        array = np.transpose(array, (2, 0, 1))
        return np.expand_dims(array, axis=0)
    return np.expand_dims(array, axis=0)


def predict_image(image: Image.Image, crop: str) -> dict[str, object]:
    settings = get_settings()
    model_path = Path(settings.disease_model_path).expanduser()
    labels_path = Path(settings.disease_labels_path).expanduser()
    if not settings.disease_model_path.strip() or not settings.disease_labels_path.strip():
        raise FileNotFoundError(
            "DISEASE_MODEL_PATH and DISEASE_LABELS_PATH are not configured."
        )
    if not model_path.exists():
        raise FileNotFoundError(f"Disease model file not found: {model_path}")
    if not labels_path.exists():
        raise FileNotFoundError(f"Disease labels file not found: {labels_path}")

    labels = _load_labels(labels_path)
    session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
    input_meta = session.get_inputs()[0]
    input_shape = [
        dimension if isinstance(dimension, int) else 1
        for dimension in input_meta.shape
    ]
    input_array = _preprocess(image, input_shape)
    output = session.run(None, {input_meta.name: input_array})[0]
    scores = np.asarray(output, dtype=np.float32).reshape(-1)
    if scores.size != len(labels):
        raise ValueError(
            f"Model produced {scores.size} scores for {len(labels)} labels."
        )
    scores = np.exp(scores - np.max(scores))
    scores = scores / scores.sum()
    index = int(np.argmax(scores))
    confidence = float(scores[index])
    disease_name = labels[index]
    normalized = _normalize_label(disease_name)
    status = "healthy" if "healthy" in normalized else "infected"
    guidance = DISEASE_GUIDANCE.get(normalized)
    if not guidance:
        guidance = {
            "symptoms": "Model metadata does not provide verified symptom guidance.",
            "causes": "Model metadata does not provide verified cause guidance.",
            "treatment": "Consult a qualified agricultural officer for field verification.",
            "prevention": "Follow official local crop-protection guidance.",
        }
    return {
        "crop": crop,
        "disease_name": disease_name,
        "confidence": round(confidence, 4),
        "status": status,
        "severity": "unknown",
        "symptoms": guidance["symptoms"],
        "causes": guidance["causes"],
        "treatment": guidance["treatment"],
        "prevention": guidance["prevention"],
        "model_name": "onnx_disease_classifier",
        "model_version": settings.disease_model_version,
    }
