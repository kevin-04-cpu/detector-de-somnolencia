# Resultados

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ El **modelo final** es la **CNN propia de la iteración 3 (clasificación por ojos, 90×90)**, con balanced accuracy de **0,9918** y recall de `closed` de **0,9904** en test (6.991 imágenes). Está instalado en [backend/modelo](../backend/modelo).

## Evolución del proyecto

| Iteración | Dataset y entrada | Modelo ganador | Balanced acc. | Recall (`drowsy`/`closed`) | Conclusión |
|---|---|---|---|---|---|
| **1** | DDD · rostro 160×160 (división por persona) | MobileNetV2 (mal elegido por F1) | 0,49 | 0,74 | El F1 premiaba decir siempre *drowsy*; se corrigió el criterio a *balanced accuracy*. |
| **2** | DDD · rostro 160×160 (división por persona) | CNN propia | 0,72 | 0,52 | Fallaba por atajos de luz/gafas/identidad y etiquetas por video completo (0 % en sujeto E). |
| **3 (final)** | `open-closed-eyes-dataset` · **cada ojo + ceja 90×90** | **CNN propia** ✅ | **0,9918** | **0,9904** | Recortar solo el ojo elimina atajos de rostro/fondo y dispara el acierto. |

---

## Iteración 3 (modelo final por ojos) — 2026-12-13

Notebook [`entrenamiento.ipynb`](../notebooks/entrenamiento.ipynb) en Colab con GPU T4 usando [`sehriyarmemmedli/open-closed-eyes-dataset`](https://www.kaggle.com/datasets/sehriyarmemmedli/open-closed-eyes-dataset) (174.756 imágenes de ojos en 90×90; evaluación sobre las **6.991 imágenes de test**: 5.325 `open` y 1.666 `closed`).

Para compensar el desbalance del dataset (76,2 % `open` vs. 23,8 % `closed`), ambos modelos se entrenaron con `class_weight` (`open`: 0,656 · `closed`: 2,098) y aumento de datos con volteo horizontal, rotación, zoom, brillo y contraste.

| Modelo | Parámetros entrenables | Épocas | Tiempo | Val acc. | Test acc. | **Balanced acc.** | Precision (`closed`) | Recall (`closed`) | F1 (`closed`) |
|---|---|---|---|---|---|---|---|---|---|
| **CNN propia** ✅ | 421.921 | 14 | 24,1 min | 0,9933 | 0,9926 | **0,9918** | 0,9786 | 0,9904 | 0,9845 |
| MobileNetV2 | 1.527.681 | 16 (8 + 8) | 20,0 min | 0,9832 | 0,9848 | **0,9872** | 0,9472 | 0,9916 | 0,9689 |

![Comparación en test (ojos abiertos vs. cerrados)](assets/iter3-comparacion.png)

### CNN propia (modelo exportado)

![Curvas CNN propia (iteración 3)](assets/iter3-curvas_cnn_propia.png)

![Matriz de confusión CNN propia (iteración 3)](assets/iter3-matriz_cnn_propia.png)

- **Convergencia limpia sin sobreajuste:** entrenamiento y validación bajan juntos hasta `val_loss = 0,0188` y `val_accuracy = 0,9933` en la época 10 (`EarlyStopping` restauró los mejores pesos).
- **Solo 52 errores sobre 6.991 imágenes de test:**
  - **16 falsos negativos** (`closed` predicho como `open`): deja escapar menos del **1 %** de los ojos cerrados (recall = 0,9904).
  - **36 falsos positivos** (`open` predicho como `closed`): precision de 0,9786.
- **Análisis de los errores:** en la muestra de errores se observa que la mayoría ocurren en casos ambiguos o difíciles del propio dataset: gafas de sol oscuras o con reflejos, pestañas/accesorios, ojos muy entrecerrados mirando hacia abajo o sombras extremas.

![Errores de la CNN propia en test](assets/iter3-errores_cnn_propia.png)

### MobileNetV2

![Curvas MobileNetV2 (iteración 3)](assets/iter3-curvas_mobilenetv2.png)

![Matriz de confusión MobileNetV2 (iteración 3)](assets/iter3-matriz_mobilenetv2.png)

- Con la base congelada alcanzó ~0,956 de validación; al descongelar las últimas 30 capas (*fine-tuning*) subió hasta **0,9832** de validación y **0,9872** de balanced accuracy en test.
- Aun así, comete **106 errores** (14 falsos negativos y **92 falsos positivos**, más del doble de falsas alarmas que la CNN propia) usando casi **4 veces más parámetros** (1,53 M frente a 422 k).

### Por qué funciona tanto mejor que las iteraciones 1 y 2

1. **Coherencia espacial:** al clasificar únicamente el recorte de un ojo + ceja (y promediar ambos ojos en `POST /predict-eyes`), la red no puede apoyarse en iluminación de la habitación, fondo, barba, ropa ni identidad del rostro.
2. **Etiquetas por imagen, no por video:** en `open-closed-eyes-dataset` cada recorte tiene la etiqueta de ese ojo en ese instante, eliminando la contradicción del DDD (ojos abiertos etiquetados como `drowsy`).
3. **Variedad visual real:** mezcla imágenes RGB a color y en escala de grises (`L` / infrarrojo) con distintas iluminaciones y gafas.

### Alcance y honestidad metodológica

- **División aleatoria en Kaggle:** a diferencia de las iteraciones 1 y 2 (divididas estrictamente por persona), `open-closed-eyes-dataset` viene pre-dividido de forma estratificada al azar (`seed 123`), no garantizado por sujeto. Por eso el **99,2 %** en test es un techo optimista frente a personas nuevas con cámara web/celular.
- **Comprobado en la app (no solo en Colab):** se pasaron rostros del test del DDD por la app real (MediaPipe → recorte de cada ojo → `POST /predict-eyes`). Los recortes salen con ojo y ceja como en el dataset y los casos claros se clasifican bien. En `H0052` (un ojo entrecerrado y el otro abierto) salió *Alerta*: `p_left` 0,00 y `p_right` 0,69, promedio 0,35. **Promediar los dos ojos puede ocultar un ojo cerrado.**

![Fila 1: rostro. Fila 2: recorte del ojo derecho que envía la app](assets/iter3-recortes-app.png)

- **Ojos cerrados ≠ diagnóstico completo de somnolencia:** el modelo clasifica si los ojos están cerrados en una foto fija. En una foto aislada, un parpadeo normal también se verá como `closed`; el indicador en vivo de MediaPipe (EAR) y la extensión futura a secuencias temporales (PERCLOS) complementan esa limitación.

---

## Cómo leer las métricas (histórico DDD)

| Métrica | Qué mide | Referencia "sin aprender nada" (DDD, 53 % drowsy) |
|---|---|---|
| Accuracy | Porcentaje de aciertos | 0,53 si siempre dice drowsy |
| **Balanced accuracy** | Promedio del recall de cada clase | **0,50** con cualquier modelo que siempre diga lo mismo |
| Precision | De los que marcó positivos, cuántos lo eran | — |
| Recall | De los positivos reales, cuántos detectó | 1,00 si siempre dice positivo |
| F1 | Balance entre precision y recall | **0,69** si siempre dice drowsy ⚠️ |

---

## Iteración 1 (DDD, rostro completo) — 2026-12-13

Notebook inicial con el *Driver Drowsiness Dataset (DDD)*: rostro completo de 160×160, evaluación sobre **4 personas nuevas (E, H, K, M)** (5.450 imágenes, 53 % drowsy).

| Modelo | Épocas | Tiempo | Val acc. (mejor) | Test acc. | **Balanced acc.** | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| CNN propia (422 mil parámetros) | 15 | 16 min | 0,71 | 0,67 | **0,68** | 0,88 | 0,43 | 0,58 |
| MobileNetV2 (1,5 M entrenables) | 12 | 8 min | 0,45 | 0,50 | **0,49** | 0,52 | 0,74 | 0,61 |

![Curvas CNN propia (iteración 1)](assets/iter1-curvas_cnn_propia.png)
![Matriz CNN propia (iteración 1)](assets/iter1-matriz_cnn_propia.png)
![Curvas MobileNetV2 (iteración 1)](assets/iter1-curvas_mobilenetv2.png)
![Matriz MobileNetV2 (iteración 1)](assets/iter1-matriz_mobilenetv2.png)

- **Error detectado y corregido:** el notebook elegía el ganador por F1 de `drowsy`, lo que premió a MobileNetV2 (que decía `drowsy` casi siempre) frente a la CNN propia. Se cambió el criterio a **balanced accuracy**.

---

## Iteración 2 (DDD, rostro completo, criterio corregido) — 2026-12-13

Mismo dataset DDD (4 personas nuevas en test) con selección por balanced accuracy:

| Modelo | Épocas | Tiempo | Test acc. | **Balanced acc.** | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| CNN propia | 10 | 10 min | 0,71 | **0,72** | 0,89 | 0,52 | 0,66 |
| MobileNetV2 | 12 | 8 min | 0,51 | **0,50** | 0,52 | 0,73 | 0,61 |

![Curvas CNN propia (iteración 2)](assets/iter2-curvas_cnn_propia.png)
![Matriz CNN propia (iteración 2)](assets/iter2-matriz_cnn_propia.png)

| Persona | CNN: drowsy | CNN: non_drowsy | MobileNetV2: drowsy | MobileNetV2: non_drowsy |
|---|---|---|---|---|
| E | **0,00** | 1,00 | 0,98 | 0,15 |
| H | **0,96** | **0,97** | 0,74 | 0,00 |
| K | 0,36 | 1,00 | 0,00 | 0,99 |
| M | **1,00** | 0,65 | 1,00 | 0,00 |

- **Por qué falló este enfoque:** en DDD cada persona tenía un video dormida y otro despierta con distinta luz, gafas y fondo; además las etiquetas eran por video completo (cuadros con ojos abiertos etiquetados como `drowsy`). MobileNetV2 memorizó el aspecto de cada video y la CNN propia fallaba el 100 % de las fotos dormidas de la persona `E`. Este diagnóstico motivó el cambio al enfoque de **recorte por ojos** de la **Iteración 3**.
