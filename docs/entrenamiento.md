# Entrenamiento (Google Colab)

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ Listo. El modelo final es la CNN propia (balanced accuracy de 0,72 en personas nuevas). Ver [resultados.md](resultados.md).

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
1. Configuración: imports, semilla fija (`SEED = 123`) y épocas máximas.
2. Descarga en Colab con `gdown` desde Drive (ID en [dataset.md](dataset.md#resultado)).
3. Estructura: el orden de las clases es `non_drowsy` = 0 y `drowsy` = 1.
4. Conteo por partición, clase y persona.
5. Revisión de calidad: un `assert` comprueba que no haya fuga por persona y que el manifiesto coincida con las carpetas.
6. Ejemplos visuales por clase.
7. Carga con `image_dataset_from_directory` (`label_mode="binary"`, 160×160).
8. Revisión de un lote.
9. `cache` en **`uint8`** + `prefetch`: ~2,3 GB de RAM en vez de ~9 GB con `float32`.

**Parte B: modelos**
10. Funciones de apoyo:
    - Callbacks y curvas.
    - Evaluación con **accuracy por persona** (el test tiene solo 4 personas).
    - Cuadrícula de errores y registro en `resultados/resultados.csv`.
    - Aumento de datos: volteo, rotación, zoom, **brillo y contraste** (contra el atajo de la luz).
11. **Modelo 1, CNN propia:** 4 bloques `Conv2D` + `BatchNormalization` + `ReLU` + `MaxPooling2D` (32 → 256 filtros) → `GlobalAveragePooling2D` → `Dropout` → `Dense(1, sigmoid)`. Tiene unos 422.000 parámetros.
12. **Modelo 2, MobileNetV2:** primero con la base congelada (`Adam 1e-3`) y luego con *fine-tuning* de las últimas 30 capas (`Adam 1e-5`).
13. Comparación de los dos modelos y elección del mejor por **balanced accuracy**. Exporta `modelo.keras` y `config.json`, y comprueba que el modelo guardado se carga y predice igual.
14. Descarga de `entrenamiento_resultados.zip`: el modelo, la configuración, las curvas, las matrices y la tabla.

**La normalización va dentro del modelo** (`Rescaling`). El backend solo tiene que pasarle la imagen RGB de 160×160 con píxeles de 0 a 255.

### Configuración de Colab

- *Entorno de ejecución → Cambiar tipo de entorno → GPU T4.*
- Guardar el modelo en Drive al final, porque Colab borra todo al cerrar la sesión.

## 4. Decisiones

| Decisión | Por qué |
|---|---|
| Entrenar dos modelos (propio y transfer learning) | El curso pide una línea base y permite medir cuánto aporta el transfer learning. |
| Usar MobileNetV2 y no ResNet o VGG | Es liviano y rápido para responder desde el backend. |
| Entrada de 160×160 para los dos modelos | Con 224×224, la caché de 30.000 imágenes no cabe en la RAM de Colab. 160 también es un tamaño nativo de MobileNetV2. |
| Normalización dentro del modelo | El backend no puede equivocarse en el preprocesamiento: solo redimensiona. |
| Elegir el modelo por balanced accuracy | Exige acertar en las dos clases. Al principio se usó el F1 de drowsy, pero premia decir "drowsy" a todo: con eso saca 0,69 (ver [resultados.md](resultados.md#error-en-el-notebook-corregido)). |
| Reportar siempre el recall de `drowsy`, también por persona | Un falso negativo (no avisar) es más grave que una falsa alarma. |
| Guardar en formato `.keras` | Es el formato nativo de Keras 3 y se carga directo en el backend. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Se escribió el notebook. Se probó completo en local, en CPU, con ~700 imágenes y 1–2 épocas: no hay errores y `modelo.keras` se recarga y predice igual. Esas métricas no significan nada por lo poco que entrenó. |
| 2026-12-13 | Iteración 1 en Colab ([resultados.md](resultados.md#iteración-1--2026-12-13)). Se cambió el criterio de selección a balanced accuracy y ahora se guarda la tabla por persona. |
| 2026-12-13 | Ejecución 2 en Colab: la CNN propia (0,72) queda como modelo final. Ver [resultados.md](resultados.md#ejecución-2-modelo-final--2026-12-13). |
