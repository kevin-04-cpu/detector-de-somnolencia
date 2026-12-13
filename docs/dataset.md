# Dataset

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ Listo. El dataset definitivo del modelo final es [`sehriyarmemmedli/open-closed-eyes-dataset`](https://www.kaggle.com/datasets/sehriyarmemmedli/open-closed-eyes-dataset) (174.756 recortes de ojos 90×90). Abajo también se documenta el trabajo previo con el DDD y por qué se decidió cambiar.

## 1. Objetivo

Conseguir imágenes etiquetadas por fotograma real y prepararlas con la misma geometría que recorta la app (`frontend/app.js`), evitando que la red aprenda atajos de fondo, iluminación o identidad del rostro.

## 2. Dataset final: `open-closed-eyes-dataset` (por ojos)

Después de las iteraciones 1 y 2 con el DDD (ver [resultados.md](resultados.md)), se comprobó que entrenar sobre el rostro completo con etiquetas por video inducía *shortcut learning* (luz, gafas, identidad) y solo alcanzaba 0,72 de balanced accuracy en personas nuevas. Se cambió al enfoque de **clasificación por ojo individual** usando [`sehriyarmemmedli/open-closed-eyes-dataset`](https://www.kaggle.com/datasets/sehriyarmemmedli/open-closed-eyes-dataset), descargado automáticamente con `kagglehub` desde el notebook.

### Composición verificada

| Partición | `open` (0) | `closed` (1) | Total | % `closed` |
|---|---|---|---|---|
| `train` | 106.482 | 33.322 | 139.804 | 23,8 % |
| `val` | 21.296 | 6.665 | 27.961 | 23,8 % |
| `test` | 5.325 | 1.666 | 6.991 | 23,8 % |
| **Total** | **133.103** | **41.653** | **174.756** | **23,8 %** |

- **Formato:** imágenes de **90×90 px** recortadas alrededor de un ojo y su ceja, mezclando imágenes **RGB** a color y escala de grises (`L`, de origen infrarrojo/cámara).
- **Desbalance de clases:** hay ~3,2 veces más imágenes `open` que `closed`, por lo que en el entrenamiento se aplicó `class_weight` (`open`: **0,656**, `closed`: **2,098**).
- **Coherencia con la app:** `frontend/app.js` usa MediaPipe Face Landmarker para recortar una caja cuadrada alrededor de cada ojo incluyendo la ceja (`eyeCropBox`) redimensionada a 90×90, enviando ambos ojos a `POST /predict-eyes`.
- **Licencia:** Apache 2.0 (según los metadatos de Kaggle). Autor: Shahriyar Mammadli, versión 3 (2024-05-07).
- **Criterio de etiquetado (del autor):** `open` = párpados abiertos e iris visible, también con gafas si el ojo se ve. `closed` = párpados cerrados o casi, ojo entrecerrado con iris apenas visible, gafas que no dejan ver el ojo u objeto tapando el ojo.
- **Limitación conocida:** la partición de Kaggle se hizo barajando al azar (`seed 123`) y estratificando por clase. Los archivos se llaman solo con un número (`_132.png`), así que **no hay forma de saber de qué persona es cada ojo** ni de dividir por persona. La descripción tampoco dice de qué datasets originales salen las imágenes.

![Muestras de ojos open y closed](assets/iter3-ejemplos_ojos.png)

---

## 3. Antecedente: Driver Drowsiness Dataset (DDD — Iteraciones 1 y 2)

En la primera etapa se trabajó con el DDD de rostro completo. Se conserva esta documentación para explicar los hallazgos que motivaron el cambio.

## 4. Conceptos de preparación y división

**Train / validation / test**
- *Train:* las imágenes con las que la red aprende.
- *Validation:* se usan durante el entrenamiento para elegir la época y los hiperparámetros. La red nunca aprende de ellas.
- *Test:* se usan una sola vez, al final, para dar el resultado honesto.

**Fuga de datos (data leakage)**
Pasa cuando información del test se cuela en el entrenamiento. En este proyecto el caso típico son **cuadros del mismo video**: dos fotos de la misma persona, tomadas con un segundo de diferencia, son casi idénticas. Si una queda en train y la otra en test, la red "reconoce" a la persona en vez de aprender a detectar el sueño. Así la accuracy sale en 99 %, pero el modelo falla con cualquier persona nueva.

**División por sujeto**
Para evitar esa fuga, todas las imágenes de una persona van a una sola partición. Las personas del test nunca se vieron en el entrenamiento.

**Coherencia del preprocesamiento**
La red solo aprende lo que ve. Si en el entrenamiento ve rostros recortados de una forma y en la app de otra (más margen, otra escala), el rendimiento cae. Por eso el dataset se recorta con el mismo MediaPipe y el mismo margen que usa `frontend/app.js` (al final, 1,0).

## 5. Pasos realizados con el DDD (histórico)

### Origen

| Campo | Valor |
|---|---|
| Nombre | Driver Drowsiness Dataset (DDD) |
| Enlace | <https://www.kaggle.com/datasets/ismailnasri20/driver-drowsiness-dataset-ddd> |
| Fuente original | Cuadros extraídos de videos del *Real-Life Drowsiness Dataset* (UTA-RLDD), según la descripción en Kaggle |
| Clases | `Drowsy` y `Non Drowsy` |
| Tamaño | **41.793** imágenes PNG, RGB, de **227×227**: 22.348 Drowsy y 19.445 Non Drowsy (2,6 GB comprimido) |
| Licencia | *(no se confirmó; ya no se usa en el modelo final)* |

### Verificación (al descargar)

- [x] Contar las imágenes por clase.
- [x] Averiguar cómo se identifica a cada persona: con el **prefijo de letras** del nombre del archivo (ver *Hallazgos*).
- [x] Contar las personas y las imágenes de cada una.
- [ ] Revisar a mano unas 30 imágenes por clase en busca de etiquetas dudosas.
- [ ] Confirmar la licencia en la página de Kaggle (quedó pendiente al cambiar de dataset).

### Hallazgos

**1. El prefijo del nombre del archivo identifica a la persona.**
- En `Drowsy` los archivos empiezan con mayúscula (`A0001.png`, `ZB0826.png`).
- En `Non Drowsy` empiezan con minúscula (`a0001.png`, `zb0628.png`).
- Al comparar las imágenes, `A` y `a` son la **misma persona** grabada en dos videos: uno con sueño y otro despierta. Lo mismo pasa con el resto de las letras.

| | Prefijos | Personas |
|---|---|---|
| Drowsy | A–Y (sin Z), ZA, ZB, ZC | 28 |
| Non Drowsy | a–y (sin f ni t), za, zb, zc | 26 |
| **Total** | | **28 personas**. `F` y `T` solo tienen imágenes Drowsy |

Hay entre 109 y 1.749 imágenes por persona y clase, porque son cuadros seguidos de un video.

![Comparación por persona: 2 Drowsy (izq.) y 2 Non Drowsy (der.)](assets/dataset-sujetos-1.jpg)

*Más personas en [dataset-sujetos-2.jpg](assets/dataset-sujetos-2.jpg).*

**2. Hay riesgo de "atajos" (shortcut learning).** El video con sueño y el video despierto de cada persona se grabaron en momentos distintos. Por eso cambian cosas que no tienen nada que ver con la somnolencia:
- Las **gafas**: `A`, `Y` y `M` las usan solo en un video.
- La **iluminación y el color**: por ejemplo `D/d`, `W/w` y `ZA/za`.
- El **fondo** y el **encuadre**.

La red podría aprender "gafas = despierto" en vez de mirar los ojos. Así se mitiga:
- **División por persona**, para que las personas del test sean nuevas.
- **Augmentation** de brillo, contraste y color.
- **Revisar los errores** del test para ver en qué se fija la red.

**3. Las imágenes ya vienen recortadas al rostro**, con un recorte ajustado (de la frente al mentón) y sin margen. La app, en cambio, recorta con un margen de ×1,3 y se ve más cabello y fondo. **Hay que igualar los dos recortes** (ver *Decisiones*).

**4. Con 28 personas, el test es pequeño.** Con 70/15/15 quedan unas 20 personas para train, 4 para validation y 4 para test. Con solo 4 personas el resultado del test depende mucho de cuáles tocaron. Como mejora se puede usar validación cruzada por persona (`GroupKFold`).

### Preparación

Lo hace el script [`scripts/preparar_dataset.py`](../scripts/preparar_dataset.py), que se corre una vez en local:

1. Recorre cada imagen y detecta el rostro con MediaPipe Face Landmarker (el mismo modelo que usa la app).
2. Recorta un cuadrado **sin margen** (`MARGEN = 1.0`), con la misma cuenta que `faceBox` y `cropToBlob` en `frontend/app.js`. Lo guarda como JPG con calidad 92, igual que la app.
3. Descarta las imágenes donde no se detecta el rostro y lleva la cuenta de cuántas fueron.
4. Divide **por persona**: 4 personas para test, 4 para validation y el resto para train, elegidas al azar con `seed = 123`. `F` y `T` siempre van a train. Al final comprueba con un `assert` que ninguna persona quede en dos particiones.
5. Escribe `train/`, `validation/` y `test/`, cada una con `drowsy/` y `non_drowsy/`, más un `manifiesto.csv` (archivo, sujeto, clase, partición).
6. Se comprime en un ZIP, se sube a Google Drive y el notebook lo descarga con `gdown`, igual que en el Taller 3.1.

**Cómo correrlo** (MediaPipe todavía no funciona con Python 3.14, por eso se usa un entorno con 3.12):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python mediapipe pillow
curl -L -o data/models/face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
.venv/bin/python scripts/preparar_dataset.py "data/ddd_raw/Driver Drowsiness Dataset (DDD)" data/ddd_preparado --modelo data/models/face_landmarker.task
cd data/ddd_preparado && zip -qr ../ddd_preparado.zip .
```

Tarda unos 4 minutos con 12 núcleos.

### Resultado

Se descartaron **24 imágenes** de 41.793 (0,06 %) porque MediaPipe no encontró el rostro. Quedan 41.769.

| Partición | drowsy | non_drowsy | total | % | personas |
|---|---|---|---|---|---|
| train | 15.591 | 14.125 | 29.716 | 71 % | A, B, C, D, F, G, J, L, N, O, Q, R, S, T, U, X, Y, ZA, ZB, ZC |
| validation | 3.873 | 2.730 | 6.603 | 16 % | I, P, V, W |
| test | 2.868 | 2.582 | 5.450 | 13 % | E, H, K, M |

Las clases quedan razonablemente balanceadas en todas las particiones (entre 52 % y 59 % de drowsy), así que la accuracy sigue siendo una métrica útil, aunque se reportará también el recall.

El ZIP `ddd_preparado.zip` pesa **437 MB** (el original pesaba 2,6 GB) y tiene `train/`, `validation/`, `test/` y `manifiesto.csv`.

**Descarga:** [ddd_preparado.zip en Google Drive](https://drive.google.com/file/d/1Jyzo13JIJosFU100ioPReiM1gZFpoOsD/view). El ID para `gdown` es `1Jyzo13JIJosFU100ioPReiM1gZFpoOsD`.

Ejemplos: [dataset-sujetos-1.jpg](assets/dataset-sujetos-1.jpg) y [dataset-sujetos-2.jpg](assets/dataset-sujetos-2.jpg).

## 6. Decisiones globales y evolución

| Decisión | Alternativa descartada | Por qué |
|---|---|---|
| Usar el DDD | Grabar un dataset propio | Es grande, las etiquetas coinciden con las de la app y está disponible en Kaggle (la licencia está por confirmar). |
| Dividir por sujeto | Dividir al azar | Al azar hay fuga entre cuadros del mismo video. |
| Dejar a `F` y `T` (solo Drowsy) en train | Descartarlos | Aportan ejemplos de sueño, pero en validation o test desbalancearían la evaluación de esa persona. |
| Igualar el recorte de la app y del dataset | Dejar cada uno como está | El DDD viene con un recorte ajustado y la app recorta con ×1,3. La red vería rostros con otra escala en el celular. |
| Recortar con MediaPipe antes de entrenar | Usar las imágenes tal cual | Así el entrenamiento ve el mismo recorte que la app. |
| Margen de recorte 1,0 en la app y en el script | Mantener ×1,3 en la app | Las imágenes del DDD no tienen margen alrededor del rostro, así que no se pueden recortar con ×1,3 sin rellenar con negro. Se ajustó la app (`MARGEN` en `frontend/app.js`). |
| Guardar en JPG con calidad 92 | Mantener PNG | Es lo mismo que envía la app y el ZIP pasa de 2,6 GB a 437 MB. |

## 7. Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Se eligió el DDD. Falta descargarlo y verificar cómo se identifica a cada sujeto. |
| 2026-12-13 | Se descargó y se verificó: 41.793 imágenes de 227×227 y 28 personas identificadas por el prefijo (mayúscula = Drowsy, minúscula = Non Drowsy). Se detectó el riesgo de atajos (gafas, luz) y la diferencia de recorte con la app. |
| 2026-12-13 | Se cambió el margen de la app a 1,0 y se escribió `scripts/preparar_dataset.py`. Se corrió con todo el dataset: 24 imágenes descartadas y división 71/16/13 por persona. Falta subir el ZIP a Drive. |
| 2026-12-13 | Se subió `ddd_preparado.zip` a Google Drive, compartido con enlace. |
| 2026-12-13 | Tras analizar el límite del DDD (atajos y etiquetas por video en iteraciones 1 y 2), se migró a `sehriyarmemmedli/open-closed-eyes-dataset` (174.756 ojos 90×90) y se adaptó `frontend/app.js` para recortar ambos ojos con ceja. |
