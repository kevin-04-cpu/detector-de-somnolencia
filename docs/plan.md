# Plan de trabajo

[← Volver al README](../README.md)

Esta es la hoja de ruta para terminar el proyecto: conseguir los datos, entrenar la CNN en Google Colab y conectarla con la app. Cada paso tiene su propia página, y todas siguen la misma estructura para que sea fácil estudiarlas:

1. **Objetivo:** qué se busca con el paso.
2. **Conceptos:** la teoría que hay que entender para explicarlo.
3. **Pasos:** qué se hace, en orden.
4. **Decisiones:** qué se eligió y por qué.
5. **Bitácora:** lo que fue pasando, con fecha.

## Visión general

```mermaid
flowchart LR
    A[1. Dataset<br/>open-closed-eyes 90×90] --> B[2. Recorte en vivo<br/>MediaPipe cada ojo + ceja]
    B --> C[3. Entrenamiento<br/>Colab + Keras]
    C --> D[4. Backend<br/>FastAPI /predict-eyes]
    D --> E[5. Resultados<br/>métricas + docs]
    D --> G[4b. Asistente IA<br/>Gemini]
    F[App móvil ✅] --> D
```

| # | Paso | Página | Entregable | Estado |
|---|---|---|---|---|
| 1 | Elegir y entender el dataset | [dataset.md](dataset.md) | `open-closed-eyes-dataset` (174.756 ojos) e histórico DDD | ✅ |
| 2 | Alinear el recorte con la app | [dataset.md](dataset.md#2-dataset-final-open-closed-eyes-dataset-por-ojos) | Recorte de cada ojo + ceja a 90×90 en `frontend/app.js` | ✅ |
| 3 | Entrenar en Colab | [entrenamiento.md](entrenamiento.md) | `notebooks/entrenamiento.ipynb` y `modelo.keras` (CNN ojos) | ✅ |
| 4 | Servir el modelo | [backend.md](backend.md) | `backend/main.py` (`/predict-eyes` + `/predict`, 11 pruebas) | ✅ |
| 4b | Asistente con IA (Gemini) | [asistente.md](asistente.md) | `POST /asistente` y chat en la app | ✅ |
| 5 | Medir y documentar | [resultados.md](resultados.md) | Métricas, gráficas y docs actualizados | ✅ |
| — | Preparar la exposición | [exposicion.md](exposicion.md) | Guion por diapositiva y preguntas probables | ✅ |

Leyenda: ✅ listo · 🚧 en curso · ⬜ sin empezar

**Orden:** 1 → 2 → 3 → 4 → 5. El paso 4 se puede adelantar con un modelo falso mientras el 3 entrena.

## Referencias usadas

| Referencia | Qué se toma de ella |
|---|---|
| Notebook del curso *Taller 3.1 (Animals-5)* | Toda la estructura del notebook: descarga en Colab con `gdown`, `image_dataset_from_directory`, revisión de fuga de datos, callbacks, curvas, matriz de confusión y comparación entre una CNN propia y transfer learning. |
| [proyecto-C-postura-y-borde](https://github.com/Daxdzzzy/proyecto-C-postura-y-borde) | Solo la división estratificada 70/15/15. Ese proyecto es una red MLP en C/CUDA sin Keras ni Colab, así que no sirve como plantilla de entrenamiento. |

## Decisiones globales

| Decisión | Por qué |
|---|---|
| Entrenar con **Keras / TensorFlow en Colab** | Es lo que se ve en el curso y Colab da GPU gratis. |
| El modelo corre en un **backend**, no en el navegador | La app llama a `POST /predict-eyes` (o `POST /predict` en modo rostro) ([arquitectura.md](arquitectura.md#4-clasificación-cnn)). |
| El preprocesamiento es **igual en el entrenamiento y en la app** | Si la red se entrena con un recorte distinto al de la app, en el celular falla aunque las métricas sean buenas. |

## Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Se definió el plan y se revisaron las referencias. Se eligió el DDD como dataset (falta verificarlo). |
| 2026-12-13 | Paso 1 listo: DDD descargado y verificado (28 personas). Ver [dataset.md § Hallazgos](dataset.md#hallazgos). |
| 2026-12-13 | Paso 2: script listo y dataset preparado (41.769 imágenes, división por persona). Se igualó el recorte de la app (margen 1,0). Falta subir el ZIP a Drive. |
| 2026-12-13 | Paso 2 listo: ZIP en Drive. |
| 2026-12-13 | Paso 3: notebook listo y probado en local. Falta correrlo en Colab. |
| 2026-12-13 | Iteración 1 en Colab: CNN propia con balanced accuracy de 0,68, MobileNetV2 con 0,49. Ninguna sirve. Se corrigió el criterio de selección (F1 → balanced accuracy). Ver [resultados.md](resultados.md). |
| 2026-12-13 | Paso 4: backend listo y probado con el modelo de la iteración 1. Falta el modelo definitivo. |
| 2026-12-13 | Se agregó un asistente con IA (Gemini) que explica el resultado y responde preguntas. Ver [asistente.md](asistente.md). |
| 2026-12-13 | Paso 3 listo: modelo final = CNN propia, balanced accuracy de 0,72. Instalado en el backend. |
| 2026-12-13 | Asistente probado con Gemini real. |
| 2026-12-13 | Cambio de estrategia tras diagnosticar atajos en DDD: entrenamiento por ojos (90×90) con `open-closed-eyes-dataset` alcanza **0,9918** de balanced accuracy y **0,9904** de recall (`closed`). Se actualizaron `frontend/app.js`, `backend/main.py` (`/predict-eyes`), pruebas (11/11) y toda la documentación. |
