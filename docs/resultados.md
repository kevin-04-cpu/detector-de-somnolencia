# Resultados

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ El **modelo final** es la **CNN propia de la ejecución 2**, con balanced accuracy de **0,72** en personas nuevas. Está instalado en el backend. El equipo decidió quedarse con el DDD y no hacer más iteraciones; abajo se explica qué se podría mejorar.

Todas las métricas son del **test: 4 personas (E, H, K, M) que la red nunca vio** (5.450 imágenes, 53 % drowsy). La división está explicada en [dataset.md](dataset.md#resultado).

## Cómo leer las métricas

| Métrica | Qué mide | Referencia "sin aprender nada" |
|---|---|---|
| Accuracy | Porcentaje de aciertos | 0,53 si siempre dice drowsy |
| **Balanced accuracy** | Promedio del recall de cada clase | **0,50** con cualquier modelo que siempre diga lo mismo |
| Precision (drowsy) | De los que marcó como somnolientos, cuántos lo eran | — |
| Recall (drowsy) | De los somnolientos reales, cuántos detectó | 1,00 si siempre dice drowsy |
| F1 (drowsy) | Balance entre precision y recall | **0,69** si siempre dice drowsy ⚠️ |

## Iteración 1 — 2026-12-13

Notebook [`entrenamiento.ipynb`](../notebooks/entrenamiento.ipynb) en Colab con GPU T4. Rostro completo de 160×160 y todos los cuadros de los videos.

| Modelo | Épocas | Tiempo | Val acc. (mejor) | Test acc. | **Balanced acc.** | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| CNN propia (422 mil parámetros) | 15 | 16 min | 0,71 | 0,67 | **0,68** | 0,88 | 0,43 | 0,58 |
| MobileNetV2 (1,5 M entrenables) | 12 | 8 min | 0,45 | 0,50 | **0,49** | 0,52 | 0,74 | 0,61 |

### CNN propia

![Curvas CNN propia](assets/iter1-curvas_cnn_propia.png)

![Matriz CNN propia](assets/iter1-matriz_cnn_propia.png)

- **Sobreajuste desde la época 1.** En entrenamiento llega a 99 % de accuracy y su loss baja a 0,02. En validación salta entre 51 % y 71 %, y la `val_loss` entre 1,7 y 4,4.
- **Es conservadora.** Cuando dice drowsy acierta (precision 0,88), pero **solo detecta al 43 % de los somnolientos**. Para un detector de somnolencia ese es el peor error.
- Es mejor que el azar (balanced accuracy de 0,68), pero no alcanza para usarla.

### MobileNetV2

![Curvas MobileNetV2](assets/iter1-curvas_mobilenetv2.png)

![Matriz MobileNetV2](assets/iter1-matriz_mobilenetv2.png)

- **En validación queda por debajo del azar (27–45 %),** y empeora en cada época, sobre todo con el *fine-tuning*. Está aprendiendo algo que en las personas nuevas apunta al revés.
- En test predice "drowsy" casi siempre (4.119 de 5.450 veces). Su balanced accuracy de 0,49 es la de una moneda al aire.

### Por qué falló

1. **Atajos (*shortcut learning*).** Cada persona tiene un video con sueño y otro despierta, grabados con distinta luz, gafas, fondo y ropa ([dataset.md § Hallazgos](dataset.md#hallazgos)). Para la red es más fácil reconocer "este es el video somnoliento de A" que mirar los ojos. Con personas nuevas esos detalles no sirven, o hasta engañan.
2. **Pocos datos de verdad.** Son 30.000 imágenes, pero vienen de 20 personas y 40 videos de entrenamiento. Los cuadros seguidos son casi idénticos, así que hay muy pocas situaciones distintas.
3. **Etiquetas ruidosas.** La etiqueta es la del video, no la de cada cuadro. Una persona somnolienta tiene los ojos abiertos en muchos cuadros (por ejemplo `A0001` o `I0001` en la [hoja de comparación](assets/dataset-sujetos-1.jpg)), pero esos cuadros igual están marcados como drowsy.
4. **La validación es inestable.** Con solo 4 personas, la `val_loss` salta mucho entre épocas y `EarlyStopping` elige casi al azar.

### Error en el notebook (corregido)

El mejor modelo se elegía por **F1 de drowsy**. Esa métrica premia decir "drowsy" a todo: hacerlo da 0,69, más que los dos modelos. Por eso se exportó MobileNetV2, el peor de los dos. **Ahora se elige por balanced accuracy** y la tabla de accuracy por persona se guarda en el ZIP. El `modelo.keras` de esta iteración no debe usarse.

## Ejecución 2 (modelo final) — 2026-12-13

Se usó el **mismo notebook**, ya con el criterio de selección corregido, y los mismos datos. Esta vez exportó la CNN propia.

| Modelo | Épocas | Tiempo | Test acc. | **Balanced acc.** | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| **CNN propia** ✅ | 10 | 10 min | 0,71 | **0,72** | 0,89 | 0,52 | 0,66 |
| MobileNetV2 | 12 | 8 min | 0,51 | **0,50** | 0,52 | 0,73 | 0,61 |

![Curvas CNN propia (ejecución 2)](assets/iter2-curvas_cnn_propia.png)

![Matriz CNN propia (ejecución 2)](assets/iter2-matriz_cnn_propia.png)

### Accuracy por persona del test

| Persona | CNN: drowsy | CNN: non_drowsy | MobileNetV2: drowsy | MobileNetV2: non_drowsy |
|---|---|---|---|---|
| E | **0,00** | 1,00 | 0,98 | 0,15 |
| H | **0,96** | **0,97** | 0,74 | 0,00 |
| K | 0,36 | 1,00 | 0,00 | 0,99 |
| M | **1,00** | 0,65 | 1,00 | 0,00 |

Esta tabla es **lo más revelador del proyecto**:

- **La CNN funciona muy bien con H y M, y nunca detecta el sueño de E.** El 0,72 es un promedio que esconde personas muy distintas: con algunas acierta casi todo y con otras falla siempre.
- **MobileNetV2 da casi la misma respuesta para todas las fotos de una persona.** Con E, H y M dice "drowsy" en casi todas las fotos, y con K dice "non_drowsy" en casi todas, sin importar si está dormida o despierta. Es la prueba de que **aprendió a reconocer el aspecto de cada persona (luz, cámara, fondo) y no su estado**: el atajo que se anticipó en [dataset.md](dataset.md#hallazgos).

### Variación entre ejecuciones

El mismo notebook con los mismos datos dio 0,68 en la ejecución 1 y 0,72 en la 2. La diferencia viene del azar del entrenamiento en GPU. Por eso **no conviene leer diferencias de pocas centésimas** como mejoras reales.

### Qué se podría mejorar (no se hizo)

1. Recortar **solo la región de los ojos**, para quitar los atajos de identidad, luz y fondo.
2. Usar **1 de cada 5 cuadros**, porque los cuadros seguidos son casi idénticos.
3. **Validación cruzada por persona**, para no depender de 4 personas.
4. Datasets con etiquetas por cuadro (NTHU-DDD) o con más personas (UTA-RLDD completo).
