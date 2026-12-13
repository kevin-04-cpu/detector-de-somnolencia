"""Backend del detector de somnolencia: sirve la CNN entrenada en Colab.

POST /predict       (multipart/form-data, campo "file": rostro u ojo recortado)
POST /predict-eyes  (multipart/form-data, campos "left" y "right": ambos ojos recortados)
-> {"label": "drowsy" | "non_drowsy", "confidence": 0.0-1.0}

POST /asistente  (JSON: resultado, historial, mensaje) -> {"respuesta": "..."}
Asistente con Google Gemini; necesita la variable de entorno GEMINI_API_KEY.

También sirve la app (carpeta frontend/) en "/", así la app y la API comparten dirección
y un solo túnel HTTPS basta para usarla desde el celular.

Uso:
    .venv/bin/uvicorn backend.main:app --env-file backend/.env --port 8000

El modelo y su configuración se leen de backend/modelo/ (modelo.keras y config.json,
los que descarga el notebook). Otra carpeta: variable de entorno MODELO_DIR.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

from typing import Literal

import tensorflow as tf
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from tensorflow import keras

from backend import asistente

MODELO_DIR = Path(os.environ.get("MODELO_DIR", Path(__file__).parent / "modelo"))
MAX_BYTES = 5 * 1024 * 1024  # la app envía JPG de ~20 KB; esto frena archivos absurdos

config = json.loads((MODELO_DIR / "config.json").read_text(encoding="utf-8"))
modelo = keras.models.load_model(MODELO_DIR / "modelo.keras")
IMG_SIZE = tuple(config["img_size"])
UMBRAL = config["umbral"]
MODO = config.get("modo", "rostro")  # "rostro" (160x160) u "ojos" (90x90 por ojo)

app = FastAPI(title="Detector de somnolencia")
# shortcut: CORS abierto a cualquier origen; restringirlo al dominio de la app si se publica.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["POST", "GET"])


def preprocesar(datos: bytes) -> tf.Tensor:
    """Igual que image_dataset_from_directory en el notebook: RGB, resize bilineal sin
    mantener proporción, píxeles 0-255. La normalización la hace el modelo por dentro."""
    img = tf.io.decode_image(datos, channels=3, expand_animations=False)
    img = tf.image.resize(img, IMG_SIZE, method="bilinear")
    return img[tf.newaxis, ...]


@app.get("/estado")
def estado():
    return {"modelo": config["modelo"], "modo": MODO, "img_size": IMG_SIZE,
            "umbral": UMBRAL, "asistente": asistente.disponible()}


async def _leer_y_preprocesar(file: UploadFile) -> tf.Tensor:
    datos = await file.read(MAX_BYTES + 1)
    if len(datos) > MAX_BYTES:
        raise HTTPException(413, "La imagen supera 5 MB")
    try:
        return preprocesar(datos)
    except (tf.errors.InvalidArgumentError, ValueError):
        raise HTTPException(400, "El archivo no es una imagen válida (JPG o PNG)")


def _respuesta_binaria(p: float) -> dict:
    drowsy = p >= UMBRAL
    return {"label": "drowsy" if drowsy else "non_drowsy",
            "confidence": round(p if drowsy else 1 - p, 4)}


@app.post("/predict")
async def predict(file: UploadFile):
    x = await _leer_y_preprocesar(file)
    p = float(modelo(x, training=False)[0, 0])  # probabilidad de drowsy / closed
    return _respuesta_binaria(p)


@app.post("/predict-eyes")
async def predict_eyes(left: UploadFile, right: UploadFile):
    """Evalúa ojo izquierdo y derecho en un lote y promedia la probabilidad de cierre."""
    x_left = await _leer_y_preprocesar(left)
    x_right = await _leer_y_preprocesar(right)
    lote = tf.concat([x_left, x_right], axis=0)
    probs = modelo(lote, training=False)
    p_left = float(probs[0, 0])
    p_right = float(probs[1, 0])
    p = (p_left + p_right) / 2
    return {**_respuesta_binaria(p), "p_left": round(p_left, 4), "p_right": round(p_right, 4)}


class Resultado(BaseModel):
    label: Literal["drowsy", "non_drowsy"] | None = None
    confidence: float | None = Field(None, ge=0, le=1)
    ear: float | None = None
    source: str = Field("desconocida", max_length=60)


class Turno(BaseModel):
    rol: Literal["usuario", "asistente"]
    texto: str = Field(max_length=2000)


class Consulta(BaseModel):
    resultado: Resultado
    historial: list[Turno] = Field(default_factory=list, max_length=40)
    mensaje: str | None = Field(None, max_length=500)  # None = primera explicación del resultado


@app.post("/asistente")
def consultar_asistente(c: Consulta):
    if not asistente.disponible():
        raise HTTPException(503, "Asistente no configurado: falta GEMINI_API_KEY en el backend")
    try:
        texto = asistente.responder(c.resultado.model_dump(), [t.model_dump() for t in c.historial], c.mensaje)
    except Exception as e:  # errores de red, cuota o llave inválida de Gemini
        raise HTTPException(502, f"El asistente no respondió: {type(e).__name__}")
    return {"respuesta": texto}


# La app va al final: el montaje en "/" atiende todo lo que no sea una ruta de la API.
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True), name="app")
