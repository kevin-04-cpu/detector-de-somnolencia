# Entrenamiento (Google Colab)

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ⬜ Sin empezar. Depende de que el [dataset](dataset.md) esté preparado.

## 1. Objetivo

Entrenar en Colab una CNN que clasifique un rostro recortado como `drowsy` o `non_drowsy`, y exportarla como `modelo.keras` para el [backend](backend.md).

## 2. Conceptos

**CNN (red convolucional)**
Aplica filtros que recorren la imagen para detectar patrones: primero bordes, luego formas (párpados, boca abierta) y al final conceptos (ojos cerrados, bostezo). `MaxPooling` reduce el tamaño de la imagen y se queda con lo más fuerte de cada zona.

**Clasificación binaria**
Hay una sola neurona de salida con `sigmoid`, que da la probabilidad de `drowsy`. La pérdida es `binary_crossentropy`. Si la probabilidad es ≥ 0,5, el resultado es `drowsy`.

**Sobreajuste (overfitting)**
La red memoriza el entrenamiento y falla con imágenes nuevas. Se nota cuando `val_loss` sube mientras `loss` baja. Se combate con:
- *Data augmentation:* volteo horizontal, cambios de brillo y pequeñas rotaciones.
- *Dropout:* apaga neuronas al azar mientras entrena.
- *EarlyStopping:* detiene el entrenamiento cuando la validación deja de mejorar.

**Transfer learning**
Se parte de una red ya entrenada con millones de imágenes (ImageNet), en este caso **MobileNetV2**. Se congela, se entrena solo una cabeza nueva y después se hace *fine-tuning*: se descongelan las últimas capas y se sigue entrenando con un learning rate muy bajo.

**Métricas**
- *Accuracy:* el porcentaje de aciertos.
- *Precision (drowsy):* de los que la red marcó como somnolientos, cuántos lo eran.
- *Recall (drowsy):* de los somnolientos reales, cuántos detectó. **Es la métrica más importante aquí**, porque no detectar a un conductor dormido es el peor error.
- *F1:* el balance entre precision y recall.

## 3. Pasos

El notebook `notebooks/entrenamiento.ipynb` copia la estructura del Taller 3.1.

**Parte A: datos**
1. Configuración: imports y semilla fija (`SEED = 123`).
2. Descarga en Colab con `gdown` desde Drive.
3. Conteo por partición y clase.
4. Revisión de calidad: tamaños y fuga de datos por sujeto con `manifiesto.csv`.
5. Ejemplos visuales por clase.
6. Carga con `image_dataset_from_directory` (`label_mode="binary"`) y `cache` + `prefetch`.

**Parte B: modelos**
7. Funciones de apoyo: callbacks, curvas, evaluación y registro de resultados.
8. **Modelo 1, CNN desde cero (línea base):** `Rescaling` → 3 o 4 bloques `Conv2D` + `MaxPooling2D` → `Dropout` → `Dense(1, sigmoid)`. Entrada de 150×150.
9. **Modelo 2, MobileNetV2:** entrada de 224×224 y augmentation, primero congelada y luego con fine-tuning.
10. Comparación de los dos modelos en el test. Se elige el mejor por recall y F1.
11. Exportación: `modelo.keras` y un `config.json` (tamaño de entrada y umbral), que se descargan desde Colab.

### Configuración de Colab

- *Entorno de ejecución → Cambiar tipo de entorno → GPU T4.*
- Guardar el modelo en Drive al final, porque Colab borra todo al cerrar la sesión.

## 4. Decisiones

| Decisión | Por qué |
|---|---|
| Entrenar dos modelos (propio y transfer learning) | El curso pide una línea base y permite medir cuánto aporta el transfer learning. |
| Usar MobileNetV2 y no ResNet o VGG | Es liviano y rápido para responder desde el backend. |
| Usar recall de `drowsy` como métrica principal | Un falso negativo (no avisar) es más grave que una falsa alarma. |
| Guardar en formato `.keras` | Es el formato nativo de Keras 3 y se carga directo en el backend. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| — | — |
