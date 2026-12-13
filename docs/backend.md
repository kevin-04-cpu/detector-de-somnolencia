# Backend

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ⬜ Sin empezar. Depende de `modelo.keras` ([entrenamiento](entrenamiento.md)). Se puede adelantar con un modelo falso.

## 1. Objetivo

Exponer la CNN en una API que reciba el rostro que recorta la app y devuelva la predicción. Así la app pasa del modo demo al modelo real.

## 2. Conceptos

**API REST:** la app envía una petición HTTP y el servidor responde en JSON.

**multipart/form-data:** es el formato para enviar archivos en una petición. La app manda el JPG en el campo `file`.

**CORS:** el navegador bloquea las peticiones a otro dominio o puerto, salvo que el servidor las permita. La app corre en `:5500` y la API en `:8000`, así que hay que habilitarlo.

**Inferencia:** usar el modelo ya entrenado para predecir. Antes de pasarle la imagen hay que aplicarle **el mismo preprocesamiento que en el entrenamiento**: el mismo tamaño y la misma normalización.

## 3. Pasos

1. Crear `backend/main.py` con FastAPI.
2. Cargar `modelo.keras` y `config.json` una sola vez, al arrancar.
3. Endpoint `POST /predict`: leer la imagen, redimensionarla, predecir y responder.
4. Habilitar CORS para la app.
5. Probarlo con `curl -F file=@rostro.jpg localhost:8000/predict`.
6. Correr la app y comprobar que el indicador cambie de "Modo demo" a "Modelo conectado".

**Contrato** (ya lo usa `frontend/app.js`, no se cambia):

```
POST /predict   (multipart/form-data, campo "file")
→ { "label": "drowsy" | "non_drowsy", "confidence": 0.0 – 1.0 }
```

## 4. Decisiones

| Decisión | Por qué |
|---|---|
| Usar FastAPI | Es simple, recibe archivos sin esfuerzo y genera documentación automática en `/docs`. |
| Correr el modelo en el backend y no en el navegador (TFJS) | La app ya está construida así. Pasarlo a TFJS queda como mejora futura. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| — | — |
