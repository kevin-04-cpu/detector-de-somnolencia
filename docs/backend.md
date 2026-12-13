# Backend

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ Listo. [`backend/main.py`](../backend/main.py) está actualizado con el modelo final de ojos (`90×90`, `"modo": "ojos"`), endpoint `POST /predict-eyes` y **10 pruebas pasando** en `pytest`. Falta probarlo en vivo con el celular.

## 1. Objetivo

Exponer la CNN en una API que reciba los ojos (o el rostro, por compatibilidad) que recorta la app y devuelva la predicción. Así la app pasa del modo demo al modelo real.

## 2. Conceptos

**API REST:** la app envía una petición HTTP y el servidor responde en JSON.

**multipart/form-data:** es el formato para enviar archivos en una petición. La app manda el JPG en el campo `file`.

**CORS:** el navegador bloquea las peticiones a otro dominio o puerto, salvo que el servidor las permita. La app corre en `:5500` y la API en `:8000`, así que hay que habilitarlo.

**Inferencia:** usar el modelo ya entrenado para predecir. Antes de pasarle la imagen hay que aplicarle **el mismo preprocesamiento que en el entrenamiento**: el mismo tamaño y la misma normalización.

## 3. Pasos

1. ✅ Crear `backend/main.py` con FastAPI.
2. ✅ Cargar `modelo.keras` y `config.json` una sola vez, al arrancar, desde `backend/modelo/` (o desde la carpeta que indique `MODELO_DIR`).
3. ✅ Endpoints de inferencia:
   - `POST /predict-eyes`: recibe `left` y `right` (los dos ojos recortados con ceja), los evalúa en un solo lote (`tf.image.resize` bilineal a `90×90`, píxeles `0–255`), promedia `p_left` y `p_right` y devuelve `label`, `confidence`, `p_left` y `p_right`.
   - `POST /predict`: recibe un único archivo `file` (compatibilidad con modelos de rostro u ojo individual).
   - `GET /`: informa `modelo`, `modo` (`"ojos"` o `"rostro"`), `img_size`, `umbral` y estado del asistente.
4. ✅ CORS abierto, para que la app pueda llamarlo desde otro puerto o dominio.
5. ✅ Pruebas (`backend/test_main.py`): 10 pruebas cubriendo `/predict`, `/predict-eyes`, rechazo de archivos inválidos (400) y el asistente con Gemini simulado.
6. ✅ Modelo definitivo por ojos (`CNN propia`, iteración 3) instalado en `backend/modelo/`.
7. ⬜ Probarlo en vivo con la app en el celular.

**Cómo correrlo (Windows PowerShell):**

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r backend/requirements.txt pillow
.venv\Scripts\uvicorn.exe backend.main:app --host 0.0.0.0 --port 8000
```

- Pruebas: `.venv\Scripts\python.exe -m pytest backend -v`.
- Documentación automática de la API: <http://localhost:8000/docs>.

**Asistente:** `POST /asistente` (Gemini) está documentado en [asistente.md](asistente.md). Necesita la variable `GEMINI_API_KEY` (con `--env-file backend/.env`).

**Contratos** (los consume `frontend/app.js` según `GET /`):

```
POST /predict-eyes   (multipart/form-data, campos "left" y "right")
→ { "label": "drowsy" | "non_drowsy", "confidence": 0.0 – 1.0, "p_left": 0.0 – 1.0, "p_right": 0.0 – 1.0 }

POST /predict        (multipart/form-data, campo "file")
→ { "label": "drowsy" | "non_drowsy", "confidence": 0.0 – 1.0 }
```

## 4. Decisiones

| Decisión | Por qué |
|---|---|
| Usar FastAPI | Es simple, recibe archivos sin esfuerzo y genera documentación automática en `/docs`. |
| Correr el modelo en el backend y no en el navegador (TFJS) | La app ya está construida así. Pasarlo a TFJS queda como mejora futura. |
| Redimensionar con `tf.image.resize` y no con PIL | Es lo mismo que hace `image_dataset_from_directory` en el entrenamiento. |
| Guardar el modelo final en git (`backend/modelo/`, 5 MB) | Así cualquiera del equipo puede correr el backend sin volver a entrenar. Mientras se iteraba no se guardaba, porque cambiaba en cada ejecución. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Se escribió el backend. Las 3 pruebas pasan con el modelo de la iteración 1, y `curl` con rostros reales del test responde bien. CORS comprobado. |
| 2026-12-13 | Se instaló el modelo final de DDD (iteración 2). Las 8 pruebas pasan. |
| 2026-12-13 | Se agregó `POST /predict-eyes` y `GET /` con `"modo": "ojos"`; se instaló la CNN propia por ojos (90×90, iteración 3) y pasaron las 10 pruebas en `.venv`. |
