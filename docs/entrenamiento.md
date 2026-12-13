# Entrenamiento (Google Colab)

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ Listo. El modelo final es la **CNN propia entrenada por ojos (90×90)** con balanced accuracy de **0,9918** y recall de `closed` de **0,9904** en test. Ver [resultados.md](resultados.md).

## 1. Objetivo

Entrenar en Colab una CNN que clasifique un **ojo recortado (90×90 RGB con ceja)** como `open` (alerta) o `closed` (somnoliento), y exportarla como `modelo.keras` + `config.json` para el [backend](backend.md).

## 2. Conceptos

**CNN (red convolucional)**
Aplica filtros que recorren la imagen para detectar patrones: primero bordes, luego párpados, iris y pestañas, y al final si el ojo está abierto o cerrado. `MaxPooling2D` reduce el tamaño espacial conservando la respuesta más fuerte de cada zona.

**Clasificación binaria**
Una neurona de salida con `sigmoid` entrega `p(closed)` (`open` = 0, `closed` = 1). La pérdida es `binary_crossentropy` ponderada con `class_weight` (`open`: 0,656 · `closed`: 2,098) para compensar el desbalance 3,2:1 del dataset. Si `p ≥ 0,5` (o el promedio de ambos ojos en la app es `≥ 0,5`), el resultado es `drowsy`.

**Sobreajuste y aumento de datos (*data augmentation*)**
Para evitar que la red memorice o dependa del ojo izquierdo/derecho o la iluminación, durante el entrenamiento se aplica:
- *Volteo horizontal (`RandomFlip`):* indispensable para que un mismo modelo sirva igual para el ojo izquierdo y el derecho.
- *Rotación, zoom, brillo y contraste:* tolerancia a inclinaciones de cabeza y cambios de luz.
- *Dropout (0,4) + `EarlyStopping` + `ReduceLROnPlateau`.*

**Transfer learning (MobileNetV2)**
Parte de pesos preentrenados en ImageNet (redimensionando internamente de 90×90 a 96×96 mediante una capa `Resizing`). Primero se entrena solo la cabeza (`Adam 1e-3`, 8 épocas) y luego se hace *fine-tuning* de las últimas 30 capas (`Adam 1e-5`, 8 épocas).

**Métricas**
- *Balanced accuracy:* promedio del recall de `open` y `closed`; criterio principal para elegir el ganador.
- *Recall (`closed`):* porcentaje de ojos cerrados detectados correctamente (evita falsos negativos en conducción).

## 3. Pasos en `notebooks/entrenamiento.ipynb`

1. Configuración: semilla (`SEED = 123`), GPU T4 en Colab.
2. Descarga automática de `sehriyarmemmedli/open-closed-eyes-dataset` con `kagglehub` (1,44 GB, 174.756 imágenes).
3. Conteo por partición (`train`: 139.804 · `val`: 27.961 · `test`: 6.991) y cálculo automático de `class_weight`.
4. Verificación de formato (`90×90`, modos `L` y `RGB`) y visualización de muestras.
5. Pipeline `tf.data` en `uint8` (`BATCH_SIZE = 128`) con `.cache().prefetch(AUTOTUNE)`.
6. **Modelo 1 — CNN propia:** 4 bloques `Conv2D` + `BatchNormalization` + `ReLU` + `MaxPooling2D` (32 → 64 → 128 → 256 filtros) → `GlobalAveragePooling2D` → `Dropout(0.4)` → `Dense(128, relu)` → `Dropout(0.4)` → `Dense(1, sigmoid)`. **421.921 parámetros entrenables.**
7. **Modelo 2 — MobileNetV2:** extracción (8 épocas) + *fine-tuning* de las últimas 30 capas (8 épocas). **1.527.681 parámetros entrenables.**
8. Comparación en test por *balanced accuracy*: gana la **CNN propia** (0,9918 vs. 0,9872).
9. Exportación de `modelo.keras` y `config.json` (`"modo": "ojos"`, `"img_size": [90, 90]`), comprobación de recarga idéntica en disco y descarga de `entrenamiento_ojos_resultados.zip`.

**Normalización dentro del modelo:** `Rescaling(1.0 / 255)` va dentro de `modelo.keras`, por lo que el backend solo decodifica y redimensiona bilinealmente a `90×90` en rango `0–255`.

## 4. Decisiones

| Decisión | Por qué |
|---|---|
| Cambiar de rostro completo (DDD) a ojos individuales (90×90) | El rostro completo sufría atajos de iluminación, gafas e identidad (balanced accuracy 0,72). Los ojos eliminan esos distractores. |
| Mantener entrada `90×90` en ambos modelos | Es la resolución nativa del dataset; MobileNetV2 escala internamente a `96×96` con una capa `Resizing`. |
| Usar `class_weight` en `fit()` | El dataset tiene 76,2 % `open` y 23,8 % `closed`; sin ponderación el modelo ignoraría la clase minoritaria. |
| Elegir por *balanced accuracy* | Exige alto rendimiento simultáneo en ojos abiertos y cerrados. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Iteración 1 y 2 en Colab con DDD (rostro completo 160×160): CNN propia llegó a 0,72 de balanced accuracy (fallando por atajos de identidad y etiquetas por video). |
| 2026-12-13 | Iteración 3 en Colab con `open-closed-eyes-dataset` (90×90 por ojo): CNN propia alcanza **0,9918** de balanced accuracy y **0,9904** de recall (`closed`), superando a MobileNetV2 (0,9872). Modelo instalado en `backend/modelo/`. |
