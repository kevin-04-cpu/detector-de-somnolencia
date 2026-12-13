# Resultados

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> 🚧 En curso. La iteración 1 terminó y **ningún modelo sirve todavía** para la app. Aquí está el análisis y lo que se va a cambiar.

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

## Iteración 2 — pendiente

Propuesta de cambios (a decidir en [plan.md](plan.md)).
