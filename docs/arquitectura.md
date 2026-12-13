# Arquitectura

[← Volver al README](../README.md)

## Flujo completo

```mermaid
sequenceDiagram
    participant U as Usuario
    participant App as App (navegador)
    participant MP as MediaPipe
    participant API as Backend (CNN)

    loop Cada cuadro de video
        App->>MP: cuadro de la cámara
        MP-->>App: 478 puntos del rostro
        App->>App: dibuja rostro, cajas de ojos y calcula EAR
    end
    U->>App: toca capturar o sube foto
    App->>App: recorta ojo izquierdo y derecho (90×90 JPG)
    App->>API: POST /predict-eyes (left, right)
    API-->>App: { label, confidence, p_left, p_right }
    App-->>U: Alerta / Somnoliento
    App->>API: POST /asistente (resultado + chat)
    API-->>App: { respuesta } (Gemini)
    App-->>U: explicación y consejos
```

## 1. Detección de rostro y ojos

Se usa [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker), que corre en el navegador y devuelve 478 puntos del rostro por cuadro. Con ellos se dibuja:

- El recuadro del rostro (mínimos y máximos de todos los puntos).
- El contorno de cada ojo y el iris.
- Cuando el backend opera en `"modo": "ojos"`, dos recuadros azules indicando la zona exacta que se recorta alrededor de cada ojo y su ceja.

## 2. EAR (Eye Aspect Ratio)

Indicador de qué tan abiertos están los ojos: es el **alto del ojo dividido entre su ancho**. Ojo abierto ≈ 0.27, ojo cerrado ≈ 0.10.

```
 Ojo abierto              Ojo cerrado
   ╭───────╮
  (    ●    )             ───────────
   ╰───────╯
```

> [!NOTE]
> El EAR **no decide el resultado** cuando el backend está conectado. Quien clasifica es la CNN a partir de los recortes de ambos ojos. Si el backend no responde, la app entra en **modo demo** usando el umbral de EAR.

Se calcula con 6 puntos por ojo:

$$EAR = \frac{\lVert p_2 - p_6 \rVert + \lVert p_3 - p_5 \rVert}{2\,\lVert p_1 - p_4 \rVert}$$

| Ojo | Índices MediaPipe (p1 … p6) |
|---|---|
| Izquierdo | 362, 385, 387, 263, 373, 380 |
| Derecho | 33, 160, 158, 133, 153, 144 |

Se promedian los dos ojos. Por debajo de **0.18** se consideran cerrados en pantalla.

## 3. Recorte de los ojos (`eyeCropBox`)

En `frontend/app.js`, antes de enviar la imagen al backend en `"modo": "ojos"`, se calcula una caja cuadrada alrededor de **cada ojo junto con su ceja** (`LEFT_EYE_ALL` y `RIGHT_EYE_ALL`), centrada verticalmente en el ojo (`eyeCy - side * 0.56`) y redimensionada a **90×90 px** en JPG. Esto reproduce el encuadre del dataset `open-closed-eyes-dataset` y elimina distractores como el fondo, la iluminación global de la habitación o el resto del rostro.

*(El backend conserva además `POST /predict` y el recorte facial `cropToBlob` como compatibilidad si se carga un modelo con `"modo": "rostro"`.)*

## 4. Clasificación (CNN)

La red instalada (`backend/modelo/modelo.keras`, **421.921 parámetros entrenables**) recibe tensores `90×90×3` (RGB `0–255`):

1. `Rescaling(1/255)` (normalización integrada dentro del modelo).
2. 4 bloques `Conv2D(3×3, padding="same")` → `BatchNormalization` → `ReLU` → `MaxPooling2D(2)` con `32 → 64 → 128 → 256` filtros.
3. `GlobalAveragePooling2D` → `Dropout(0.4)` → `Dense(128, relu)` → `Dropout(0.4)` → `Dense(1, sigmoid)`.

En `POST /predict-eyes`, el backend evalúa el ojo izquierdo y el derecho en un mismo lote, obtiene `p_left` y `p_right` (probabilidad de `closed`), y promedia ambos valores (`p ≥ 0,5` ⇒ `drowsy`).

**Contratos del backend:**

```
GET /estado
→ { "modelo": "CNN propia", "modo": "ojos", "img_size": [90, 90], "umbral": 0.5, "asistente": true|false }

POST /predict-eyes   (multipart/form-data, campos "left" y "right")
→ { "label": "drowsy" | "non_drowsy", "confidence": 0.0 – 1.0, "p_left": 0.0 – 1.0, "p_right": 0.0 – 1.0 }

POST /predict        (multipart/form-data, campo "file", compatibilidad)
→ { "label": "drowsy" | "non_drowsy", "confidence": 0.0 – 1.0 }
```

## 5. Asistente con IA

Después del resultado, el backend le pide a Google Gemini que lo explique y dé consejos. El conductor también puede hacerle preguntas. Detalle: [asistente.md](asistente.md).
