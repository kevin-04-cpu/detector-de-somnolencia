# Guion de la exposición

[← Plan](plan.md) · [← README](../README.md)

Esta página reúne la historia completa del proyecto en el orden en que conviene contarla: cómo empezamos midiendo honestamente un primer modelo que fallaba por atajos en el rostro completo, cómo diagnosticamos la causa raíz y cómo el cambio a clasificación por ojos llevó el rendimiento a **99,18 % de balanced accuracy**.

> [!TIP]
> La idea central de la exposición es esta: **no nos quedamos con un número inflado ni con un modelo que fallaba sin entender por qué; diagnosticamos los datos y ajustamos la arquitectura del problema.**

## Reparto (3 personas, ~12 minutos)

| Parte | Quién | Secciones | Tiempo |
|---|---|---|---|
| El problema y la primera etapa | David | 1, 2 y 3 | ~4 min |
| El cambio y los resultados | Kevin | 4, 5 y 6 | ~4 min |
| La app en vivo y las conclusiones | Ronald | 7, 8 y la demo | ~4 min |

Las preguntas se las reparten según el tema. El reparto es una propuesta; cámbienlo si quieren. Las diapositivas en HTML están en [`presentacion.html`](presentacion.html) (abrir en el navegador y avanzar con las flechas).

---

## 1. El problema

**Mostrar:** el título y una frase.

**Decir:**
- La somnolencia al volante es una causa frecuente de accidentes, y el conductor casi nunca se da cuenta a tiempo.
- **Objetivo:** una app web móvil que, con la cámara frontal, detecte si el conductor está **Somnoliento** o **Alerta** usando una red neuronal convolucional (CNN).

---

## 2. Cómo funciona la app

**Mostrar:** el GIF de la demo ([`assets/demo.gif`](assets/demo.gif)) y este diagrama:

```mermaid
flowchart LR
    A[Cámara frontal] --> B[MediaPipe<br/>478 puntos del rostro]
    B --> C[EAR en vivo<br/>ojos verde / rojo]
    B --> D[Recorte ojo izq. y der.<br/>90×90 px]
    D --> E[Backend FastAPI<br/>CNN /predict-eyes]
    E --> F[Alerta / Somnoliento]
```

**Decir:**
1. **MediaPipe** detecta 478 puntos del rostro en el navegador, en tiempo real.
2. Con 6 puntos por ojo calcula el **EAR** (alto del ojo ÷ ancho) como indicador visual en pantalla.
3. Al tomar la foto, **recorta por separado el ojo izquierdo y el derecho (con su ceja, 90×90)** y los envía al backend, donde la **CNN decide** promediando ambos ojos.

Detalle: [arquitectura.md](arquitectura.md)

---

## 3. Primera etapa: qué pasó con el DDD (rostro completo)

**Mostrar:** [`assets/dataset-sujetos-1.jpg`](assets/dataset-sujetos-1.jpg) y la tabla de la iteración 2 ([resultados.md](resultados.md)).

**Decir:**
- Empezamos con el **Driver Drowsiness Dataset (DDD)** (41.793 imágenes de rostro completo, 28 personas).
- Descubrimos que `A0001` y `a0001` eran la misma persona grabada en dos videos distintos; por eso dividimos **estrictamente por persona** (20 train, 4 val, 4 test) para evitar fuga de datos.
- Con personas nuevas, el mejor modelo (CNN propia) solo logró **0,72 de balanced accuracy** y **0,52 de recall**: con la persona `E` fallaba el **100 %** de las fotos somnolientas, y MobileNetV2 quedó en **0,50** (azar puro).
- **Por qué falló:**
  1. **Etiquetas por video, no por foto:** cuadros con ojos abiertos dentro de un video somnoliento estaban marcados como `drowsy`, y parpadeos en videos despiertos como `non_drowsy`.
  2. **Atajos (*shortcut learning*):** cada persona tenía gafas, luz o fondo distinto entre su video dormido y despierto; las redes aprendieron a reconocer la sesión/persona en lugar de mirar los ojos.

---

## 4. El cambio clave: pasar de rostro completo a ojos individuales

**Mostrar:** [`assets/iter3-ejemplos_ojos.png`](assets/iter3-ejemplos_ojos.png)

**Decir:**
- Si la señal real está en los ojos y el resto de la cara introduce ruido e identidad, **no tiene sentido darle toda la cara a la red**.
- Cambiamos a [`sehriyarmemmedli/open-closed-eyes-dataset`](https://www.kaggle.com/datasets/sehriyarmemmedli/open-closed-eyes-dataset):

| Campo | Valor |
|---|---|
| Total de imágenes | **174.756** (90×90 px, RGB y escala de grises) |
| Clases | `open` (133.103 · 76,2 %) y `closed` (41.653 · 23,8 %) |
| Particiones | `train`: 139.804 · `val`: 27.961 · `test`: 6.991 |
| Encuadre | Un ojo + su ceja con margen mínimo |

- Aprovechando que MediaPipe ya ubica los ojos y cejas en `frontend/app.js`, adaptamos la app para enviar ambos recortes en `90×90` a `POST /predict-eyes`.
- Como el dataset tiene 3,2 veces más ojos abiertos que cerrados, entrenamos aplicando **`class_weight`** (`open`: 0,656 · `closed`: 2,098) y **volteo horizontal** para que el mismo modelo funcione con ojo izquierdo y derecho.

---

## 5. Los dos modelos (Iteración 3)

| | CNN propia ✅ | MobileNetV2 |
|---|---|---|
| Idea | Construida desde cero | Preentrenada en ImageNet + *fine-tuning* (últimas 30 capas) |
| Capas | 4 bloques Conv2D + BatchNorm + MaxPool, GlobalAvgPool, Dropout | Base MobileNetV2 (`96×96` interno) + Dropout |
| Parámetros entrenables | **421.921** | 1.527.681 |
| Entrada | 90×90 RGB | 90×90 RGB |

- Se entrenó en **Google Colab con GPU T4**: [`notebooks/entrenamiento.ipynb`](../notebooks/entrenamiento.ipynb).

---

## 6. Resultados finales

**Mostrar:** [`assets/iter3-comparacion.png`](assets/iter3-comparacion.png), [`assets/iter3-curvas_cnn_propia.png`](assets/iter3-curvas_cnn_propia.png) y [`assets/iter3-matriz_cnn_propia.png`](assets/iter3-matriz_cnn_propia.png).

| Modelo | Test acc. | **Balanced acc.** | Precision (`closed`) | Recall (`closed`) | Errores (de 6.991) |
|---|---|---|---|---|---|
| **CNN propia (final)** ✅ | **0,9926** | **0,9918** | **0,9786** | **0,9904** | **52** (16 FN · 36 FP) |
| MobileNetV2 | 0,9848 | 0,9872 | 0,9472 | 0,9916 | 106 (14 FN · 92 FP) |

**Decir:**
- La **CNN propia gana** con **99,18 % de balanced accuracy** y **99,04 % de recall** en ojos cerrados, con menos de la mitad de errores que MobileNetV2 y casi 4 veces menos parámetros.
- Las curvas muestran convergencia limpia sin sobreajuste (`val_loss = 0,0188` en la época 10).
- En [`assets/iter3-errores_cnn_propia.png`](assets/iter3-errores_cnn_propia.png) se ve que los pocos errores (52 de 6.991) corresponden a casos límite: gafas de sol oscuras, reflejos o ojos muy entrecerrados.

---

## 7. Integración: backend, app y asistente IA

**Mostrar:** la demo en vivo con el backend corriendo.

**Decir:**
- **Backend con FastAPI** ([backend.md](backend.md)): sirve la app en `/`, informa el modo en `GET /estado` (`modo: "ojos"`) y clasifica con `POST /predict-eyes`. Verificado con **11 pruebas automáticas** en `pytest`.
- **Asistente con IA (Google Gemini)** ([asistente.md](asistente.md)): recibe los resultados numéricos (clase, confianza, EAR) y explica en español sencillo recomendaciones de seguridad sin exponer la llave en el frontend.

---

## 8. Conclusiones, limitaciones y trabajo futuro

**Decir con honestidad:**
1. **Qué demostramos:** cambiar la formulación del problema (de rostro completo con ruido a ojos recortados) tuvo mucho más impacto que usar una red más grande.
2. **Limitaciones que reconocemos:**
   - La partición del dataset en Kaggle es estratificada al azar, no garantizada por persona, por lo que el 99,2 % es más optimista que una prueba de campo con personas nuevas.
   - El modelo evalúa **una foto fija**: distingue ojos abiertos de cerrados, así que un parpadeo justo al capturar se marcará como cerrado.
3. **Trabajo futuro:** medir secuencia continua de video (PERCLOS: porcentaje de tiempo con ojos cerrados en una ventana de 2–3 segundos) y añadir detección de bostezos.

---

## Preguntas probables

**¿Por qué la CNN propia superó a MobileNetV2?**
Para una tarea visual muy focalizada y pequeña (ojos en 90×90), 4 bloques convolucionales entrenados desde cero se adaptan directo al patrón de párpado/iris, con menos parámetros (422k vs. 1,53M) y menos falsas alarmas (36 vs. 92).

**¿Por qué cambiaron de dataset si al principio usaban DDD?**
Porque en DDD las etiquetas eran por video completo (había ojos abiertos marcados como `drowsy`) y la red aprendía atajos de luz, gafas y fondo de cada sujeto (0,72 balanced accuracy). Al pasar a recortes individuales de ojos etiquetados por imagen, eliminamos esos atajos.

**¿El dataset original solo tenía un ojo; cómo funciona con dos ojos en la cámara?**
En `frontend/app.js`, MediaPipe detecta por separado la región del ojo izquierdo y del derecho (incluyendo la ceja), recorta ambos en 90×90 y los envía a `POST /predict-eyes`, donde el backend los evalúa en lote y promedia la probabilidad de cierre.

**¿Para qué sirve el EAR si decide la CNN?**
Es un indicador geométrico en tiempo real sobre el video y sirve de respaldo en «Modo demo» cuando el backend no está encendido.

**¿Qué pasa si la persona parpadea justo cuando toma la foto?**
Como el prototipo clasifica una captura individual, un parpadeo puntual saldrá como ojo cerrado (`closed`/`drowsy`). En producción se integraría sobre varios cuadros seguidos (PERCLOS).

**¿Y si solo un ojo está cerrado?**
El backend promedia los dos ojos. En una prueba con la app, un rostro con un ojo entrecerrado dio `p_left` 0,00 y `p_right` 0,69: el promedio (0,35) quedó en *Alerta*. Una mejora simple sería marcar *Somnoliento* si cualquiera de los dos ojos supera el umbral.

**¿De dónde salen los 174 mil ojos y cuál es su licencia?**
Del dataset de Shahriyar Mammadli en Kaggle, con licencia Apache 2.0. Los archivos no dicen de qué persona es cada ojo, por eso no pudimos dividir por persona como en el DDD.
