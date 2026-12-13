# Backend

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> 🚧 En curso. [`backend/main.py`](../backend/main.py) está listo y probado con el modelo de la iteración 1. Falta poner el modelo definitivo y probarlo con la app en el celular.

## 1. Objetivo

Exponer la CNN en una API que reciba el rostro que recorta la app y devuelva la predicción. Así la app pasa del modo demo al modelo real.

## 2. Conceptos

**API REST:** la app envía una petición HTTP y el servidor responde en JSON.

**multipart/form-data:** es el formato para enviar archivos en una petición. La app manda el JPG en el campo `file`.

**CORS:** el navegador bloquea las peticiones a otro dominio o puerto, salvo que el servidor las permita. La app corre en `:5500` y la API en `:8000`, así que hay que habilitarlo.

**Inferencia:** usar el modelo ya entrenado para predecir. Antes de pasarle la imagen hay que aplicarle **el mismo preprocesamiento que en el entrenamiento**: el mismo tamaño y la misma normalización.

## 3. Pasos

1. ✅ Crear `backend/main.py` con FastAPI.
2. ✅ Cargar `modelo.keras` y `config.json` una sola vez, al arrancar, desde `backend/modelo/` (o desde la carpeta que indique `MODELO_DIR`).
3. ✅ Endpoint `POST /predict`:
   - Lee la imagen y rechaza lo que no sea imagen (400) o pese más de 5 MB (413).
   - Preprocesa **igual que el notebook**: `tf.image.resize` bilineal a 160×160, píxeles 0–255. No se usa PIL, porque su *resize* suaviza la imagen distinto y la predicción cambiaría un poco.
   - Responde `drowsy` si p ≥ umbral. La `confidence` es la probabilidad de la clase elegida.
4. ✅ CORS abierto, para que la app pueda llamarlo desde otro puerto o dominio.
5. ✅ Pruebas (`backend/test_main.py`): el contrato de la respuesta, que dé lo mismo que el modelo directo y que rechace lo que no es imagen.
6. ✅ Copiar el modelo definitivo (CNN propia) a `backend/modelo/`. Se comprobó que da el mismo accuracy por persona que en Colab.
7. ⬜ Probarlo con la app en el celular.

**Cómo correrlo:**

```bash
uv pip install --python .venv/bin/python -r backend/requirements.txt
.venv/bin/uvicorn backend.main:app --env-file backend/.env --port 8000
```

- El modelo final ya viene en `backend/modelo/`.
- La llave de Gemini va en `backend/.env` ([asistente.md](asistente.md#configurar-la-llave)).
- **El backend también sirve la app:** <http://localhost:8000> abre la app y la API queda en la misma dirección. El estado está en <http://localhost:8000/estado>.
- Para el celular hace falta un túnel HTTPS ([frontend/README.md](../frontend/README.md#probar-en-el-celular)).

- Pruebas: `.venv/bin/python -m pytest backend -q`.
- Prueba manual: `curl -F file=@data/ddd_preparado/test/drowsy/E0001.jpg localhost:8000/predict`.
- Documentación automática de la API: <http://localhost:8000/docs>.

**Asistente:** `POST /asistente` (Gemini) está documentado en [asistente.md](asistente.md). Necesita la variable `GEMINI_API_KEY`.

**Contrato** (ya lo usa `frontend/app.js`, no se cambia):

```
POST /predict   (multipart/form-data, campo "file")
→ { "label": "drowsy" | "non_drowsy", "confidence": 0.0 – 1.0 }
```

## 4. Decisiones

| Decisión | Por qué |
|---|---|
| Usar FastAPI | Es simple, recibe archivos sin esfuerzo y genera documentación automática en `/docs`. |
| El backend sirve también la app | Una sola dirección: un solo túnel HTTPS basta para el celular y no hay que configurar la URL de la API. |
| Correr el modelo en el backend y no en el navegador (TFJS) | La app ya está construida así. Pasarlo a TFJS queda como mejora futura. |
| Redimensionar con `tf.image.resize` y no con PIL | Es lo mismo que hace `image_dataset_from_directory` en el entrenamiento. |
| Guardar el modelo final en git (`backend/modelo/`, 5 MB) | Así cualquiera del equipo puede correr el backend sin volver a entrenar. Mientras se iteraba no se guardaba, porque cambiaba en cada ejecución. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Se escribió el backend. Las 3 pruebas pasan con el modelo de la iteración 1, y `curl` con rostros reales del test responde bien. CORS comprobado. |
| 2026-12-13 | Se instaló el modelo final (CNN propia, ejecución 2). Las 8 pruebas pasan y reproduce el accuracy por persona del notebook. |
| 2026-12-13 | El backend ahora sirve también la app (`/`) y el estado pasó a `/estado`. Así un solo túnel HTTPS alcanza para el celular. 9 pruebas pasan. |
