"""Pruebas del backend. Necesitan backend/modelo/ (o MODELO_DIR) con un modelo entrenado.

    .venv/bin/python -m pytest backend -q
"""
import io

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from backend.main import app, modelo, preprocesar

client = TestClient(app)


def jpg(w=200, h=190):
    buf = io.BytesIO()
    Image.fromarray(np.random.default_rng(0).integers(0, 256, (h, w, 3), dtype=np.uint8)).save(buf, "JPEG")
    return buf.getvalue()


def test_predict_devuelve_el_contrato_de_la_app():
    r = client.post("/predict", files={"file": ("rostro.jpg", jpg(), "image/jpeg")})
    assert r.status_code == 200
    body = r.json()
    assert body["label"] in ("drowsy", "non_drowsy")
    assert 0.5 <= body["confidence"] <= 1.0


def test_coincide_con_el_modelo_directo():
    # Misma probabilidad que el modelo con el preprocesamiento del notebook.
    datos = jpg()
    p = float(modelo.predict(preprocesar(datos), verbose=0)[0, 0])
    body = client.post("/predict", files={"file": ("rostro.jpg", datos, "image/jpeg")}).json()
    assert abs(body["confidence"] - (p if body["label"] == "drowsy" else 1 - p)) < 1e-3


def test_rechaza_lo_que_no_es_imagen():
    r = client.post("/predict", files={"file": ("x.jpg", b"no soy una imagen", "image/jpeg")})
    assert r.status_code == 400


# ---------------------------------------------------------------- Asistente (Gemini simulado)
from backend import asistente

RESULTADO = {"label": "drowsy", "confidence": 0.84, "ear": 0.15, "source": "Modelo CNN"}


def test_asistente_sin_llave_responde_503(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert client.post("/asistente", json={"resultado": RESULTADO}).status_code == 503


def test_asistente_devuelve_la_respuesta(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    recibido = {}
    def falso(resultado, historial, mensaje):
        recibido.update(resultado=resultado, historial=historial, mensaje=mensaje)
        return "Tus ojos están casi cerrados."
    monkeypatch.setattr(asistente, "responder", falso)
    historial = [{"rol": "asistente", "texto": "Hola"}]
    r = client.post("/asistente", json={"resultado": RESULTADO, "historial": historial, "mensaje": "¿Qué hago?"})
    assert r.status_code == 200 and r.json() == {"respuesta": "Tus ojos están casi cerrados."}
    assert recibido["mensaje"] == "¿Qué hago?" and recibido["historial"] == historial


def test_asistente_valida_la_entrada(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    assert client.post("/asistente", json={"resultado": RESULTADO, "mensaje": "a" * 501}).status_code == 422
    assert client.post("/asistente", json={"resultado": {"label": "dormido"}}).status_code == 422


def test_asistente_error_de_gemini_responde_502(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    def falla(*_):
        raise RuntimeError("cuota agotada")
    monkeypatch.setattr(asistente, "responder", falla)
    assert client.post("/asistente", json={"resultado": RESULTADO}).status_code == 502


def test_armar_contenido_pone_el_resultado_primero():
    c = asistente.armar_contenido(RESULTADO, [{"rol": "asistente", "texto": "Hola"}], "¿Y ahora?")
    assert [m["role"] for m in c] == ["user", "model", "user"]
    assert "somnoliento" in c[0]["parts"][0]["text"] and "0.150" in c[0]["parts"][0]["text"]
    assert c[-1]["parts"][0]["text"] == "¿Y ahora?"


# ---------------------------------------------------------------- App servida por el backend
def test_sirve_la_app_y_el_estado():
    r = client.get("/")
    assert r.status_code == 200 and "Detector de somnolencia" in r.text
    assert client.get("/app.js").status_code == 200
    assert client.get("/estado").json()["modelo"]
