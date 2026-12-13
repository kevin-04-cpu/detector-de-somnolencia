# Guion de la exposición

[← Plan](plan.md) · [← README](../README.md)

Esta página reúne la historia completa del proyecto en el orden en que conviene contarla. Cada diapositiva dice **qué mostrar**, **qué decir** y **las cifras exactas**. Los detalles están en las páginas enlazadas.

> [!TIP]
> La idea central de la exposición es esta: **no buscamos el porcentaje más alto, buscamos un porcentaje honesto.** Si la primera oración y la última transmiten eso, la exposición se sostiene.

---

## 1. El problema

**Mostrar:** el título y una frase.

**Decir:**
- La somnolencia al volante es una causa frecuente de accidentes, y el conductor casi nunca se da cuenta a tiempo.
- **Objetivo:** una app de celular que, con la cámara frontal, clasifique el rostro del conductor como **Somnoliento** o **Alerta** usando una red neuronal convolucional (CNN).

---

## 2. Cómo funciona la app

**Mostrar:** el GIF de la demo ([`assets/demo.gif`](assets/demo.gif)) y este diagrama:

```mermaid
flowchart LR
    A[Cámara frontal] --> B[MediaPipe<br/>478 puntos del rostro]
    B --> C[EAR en vivo<br/>ojos verde / rojo]
    B --> D[Recorte del rostro]
    D --> E[Backend<br/>CNN]
    E --> F[Alerta / Somnoliento]
```

**Decir:**
1. **MediaPipe** detecta el rostro y 478 puntos de la cara en el navegador, en tiempo real.
2. Con los puntos de los ojos se calcula el **EAR** (alto del ojo ÷ ancho). Solo sirve como indicador en pantalla.
3. Al tomar la foto, **se recorta el rostro** y se envía al backend, donde la **CNN decide**.

Detalle: [arquitectura.md](arquitectura.md)

---

## 3. El dataset: por qué este

**Mostrar:** la tabla.

| | Driver Drowsiness Dataset (DDD), Kaggle |
|---|---|
| Imágenes | **41.793** (22.348 Drowsy y 19.445 Non Drowsy) |
| Formato | PNG, RGB, 227×227, ya recortadas al rostro |
| Origen | Cuadros de videos reales del *UTA Real-Life Drowsiness Dataset* |
| Personas | **28** |

**Decir:** se eligió porque:
- es **grande** y **se descarga directo de Kaggle**;
- sus clases coinciden con las de la app (`drowsy` / `non_drowsy`);
- y, lo más importante, **permite saber qué foto es de qué persona**. Sin eso no habría forma de evaluar con honestidad (diapositiva 5).

**Alternativas que se evaluaron y por qué no:**

| Dataset | Por qué no |
|---|---|
| UTA-RLDD completo (60 personas) | Son 111 GB de video y tiene el mismo problema de etiquetas por video |
| NTHU-DDD (36 personas) | Hay que pedirlo al laboratorio y la somnolencia es actuada |
| CEW (2.423 personas) | Solo distingue ojos abiertos de ojos cerrados, no somnolencia |

Detalle: [dataset.md](dataset.md)

---

## 4. Cómo viene el dataset: el detalle de "A" y "a"

**Mostrar:** la hoja de comparación [`assets/dataset-sujetos-1.jpg`](assets/dataset-sujetos-1.jpg).

**Decir:**
- Hay dos carpetas: `Drowsy/` y `Non Drowsy/`.
- **El nombre de cada archivo dice quién es la persona:**
  - En `Drowsy` empiezan con **mayúscula**: `A0001.png`, `ZB0826.png`.
  - En `Non Drowsy` empiezan con **minúscula**: `a0001.png`, `zb0628.png`.
  - Al poner las fotos lado a lado se ve que **`A` y `a` son la misma persona**, grabada en un video con sueño y en otro despierta.
- En total hay **28 personas**. `F` y `T` solo tienen imágenes con sueño.
- Como son cuadros seguidos de un video, cada persona tiene entre 109 y 1.749 fotos **casi idénticas**.

> **Frase clave:** "41.000 fotos suena a mucho, pero en realidad son 28 personas y 54 videos."

---

## 5. La trampa: fuga de datos

**Mostrar:** dos columnas, "dividir al azar" frente a "dividir por persona".

**Decir:**
- Si las fotos se reparten **al azar** entre entrenamiento y prueba, la foto 100 del video de A queda en entrenamiento y la 101 en prueba. Son casi iguales, así que la red **reconoce a la persona** en vez de detectar el sueño, y el porcentaje sale **inflado**.
- Por eso se **dividió por persona**: cada persona está en una sola partición. El test mide qué tan bien funciona con **personas que la red nunca vio**, que es lo que pasa con un conductor real.

| Partición | Imágenes | % | Personas |
|---|---|---|---|
| Entrenamiento | 29.716 | 71 % | 20 (A, B, C, D, F, G, J, L, N, O, Q, R, S, T, U, X, Y, ZA, ZB, ZC) |
| Validación | 6.603 | 16 % | 4 (I, P, V, W) |
| Prueba | 5.450 | 13 % | 4 (E, H, K, M) |

- `F` y `T` van a entrenamiento, porque solo tienen una clase.
- Un `assert` en el código comprueba que ninguna persona quede en dos particiones.

---

## 6. Preparación: el mismo recorte que la app

**Mostrar:** la comparación de original y recorte, y el script [`scripts/preparar_dataset.py`](../scripts/preparar_dataset.py).

**Decir:**
- **Regla de oro:** la red debe ver en el entrenamiento **exactamente lo mismo** que va a ver en el celular.
- Por eso el script recorta cada foto del dataset **con el mismo MediaPipe y la misma cuenta** que usa la app.
- Las fotos del DDD ya venían ajustadas a la cara, sin margen, y la app recortaba con un 30 % de margen. **Se cambió la app a margen 1,0** para que los dos coincidan.
- MediaPipe no encontró el rostro en **24 de 41.793** fotos (0,06 %), y esas se descartaron.
- Al guardar en JPG, el ZIP baja de 2,6 GB a 437 MB. Ese ZIP se subió a Google Drive y Colab lo descarga solo.

---

## 7. Los dos modelos

**Mostrar:** la tabla.

| | CNN propia | MobileNetV2 |
|---|---|---|
| Idea | Construida desde cero | Red preentrenada con 1,4 millones de imágenes (ImageNet) y adaptada |
| Capas | 4 bloques Conv2D + BatchNorm + MaxPool, Dropout | Base congelada → *fine-tuning* de las últimas 30 capas |
| Parámetros entrenables | 422 mil | 1,5 millones (en el fine-tuning) |
| Entrada | 160×160 RGB | 160×160 RGB |

**Decir:**
- Las dos usan **aumento de datos**: volteo, rotación, zoom, **brillo y contraste**. El brillo y el contraste están ahí porque cada persona se grabó con luz distinta en sus dos videos, y no queremos que la red aprenda "luz = sueño".
- Se entrenó en **Google Colab con GPU T4**: [`notebooks/entrenamiento.ipynb`](../notebooks/entrenamiento.ipynb).

---

## 8. Resultados

**Mostrar:** la tabla de [resultados.md](resultados.md) y las curvas.

| Modelo | Test acc. | **Balanced acc.** | Precision | Recall (somnoliento) |
|---|---|---|---|---|
| **CNN propia (modelo final)** | 0,71 | **0,72** | 0,89 | 0,52 |
| MobileNetV2 | 0,51 | **0,50** | 0,52 | 0,73 |

**Y por persona** (lo que más impacta mostrar):

| Persona del test | CNN acierta con sueño | CNN acierta despierta |
|---|---|---|
| H | 96 % | 97 % |
| M | 100 % | 65 % |
| K | 36 % | 100 % |
| E | **0 %** | 100 % |

**Decir:**
- La **CNN propia es la mejor**. Cuando dice "somnoliento" acierta el 89 % de las veces, pero detecta a la mitad de los somnolientos (52 %).
- **Por persona** se ve la verdad detrás del promedio: con H funciona casi perfecto y el sueño de E no lo detecta nunca.
- **MobileNetV2 queda en el azar.** Además, da casi la misma respuesta para todas las fotos de una persona (con K siempre "despierta"; con E, H y M casi siempre "somnolienta"), esté como esté. Reconoce **a la persona**, no su estado.
- Al correr el mismo notebook dos veces salió 0,68 y 0,72. Es variación normal del entrenamiento.
- Las curvas muestran **sobreajuste**: en entrenamiento llega a 99 % y en validación queda entre 50 y 70 %.

---

## 9. ¿Por qué los porcentajes son bajos? (y por qué igual nos quedamos con el dataset)

**Decir:** el porcentaje bajo **no es un error del código**, es lo que este dataset permite medir honestamente:

1. **Atajos:** cada persona tiene un video con sueño y otro despierta, grabados con distinta luz, gafas o fondo. Para la red es más fácil aprender "este es el video somnoliento de A" que mirar los ojos.
2. **Pocos datos de verdad:** son 30.000 fotos, pero vienen de solo 20 personas para aprender.
3. **Etiquetas ruidosas:** la etiqueta es del video completo. Una persona con sueño **tiene los ojos abiertos en muchos cuadros**, pero esos cuadros igual dicen "drowsy".
4. **Validación inestable:** con 4 personas, el resultado depende mucho de cuáles tocaron.

**Por qué nos quedamos con el DDD:** es el único que reúne tamaño, descarga inmediata, las mismas clases que la app e identificación de personas. Cambiar de dataset implicaba 111 GB de video, esperar un permiso o cambiar el problema a "ojos cerrados". El equipo decidió **entregar un resultado honesto y bien explicado** en vez de uno inflado.

> **Frase clave:** "Con una división al azar habríamos mostrado un número casi perfecto, pero sería falso. La red solo habría memorizado a las 28 personas."

---

## 10. Cómo se mide bien: balanced accuracy

**Mostrar:** la tabla de [resultados.md § Cómo leer las métricas](resultados.md#cómo-leer-las-métricas).

**Decir:**
- El **recall de "somnoliento"** importa mucho: no detectar a un conductor dormido es el peor error.
- Para **elegir el mejor modelo** se usa la ***balanced accuracy*** (el promedio del acierto en cada clase). Un modelo que dice siempre lo mismo saca 0,50.
- **Error que encontramos y corregimos:** al principio se elegía por el F1 de "somnoliento". Pero un modelo que dice "somnoliento" a todo saca F1 = 0,69, más que los dos modelos reales. La métrica premiaba al peor modelo. **Elegir bien la métrica es tan importante como el modelo.**

---

## 11. Integración: backend y app

**Mostrar:** la demo en vivo, o el `curl`.

**Decir:**
- **Backend con FastAPI** ([backend.md](backend.md)). Recibe el rostro que envía la app, lo prepara **igual que en el entrenamiento** (160×160) y responde `{"label": "drowsy", "confidence": 0.84}`.
- La app pasa de "Modo demo" a "Modelo conectado".
- Está probado con 3 pruebas automáticas y con rostros reales del test.

---

## 11b. Asistente con IA

**Mostrar:** la tarjeta de resultado con el chat ([asistente.md](asistente.md)).

**Decir:**
- Después de cada foto, un **asistente con IA (Google Gemini)** explica el resultado en lenguaje sencillo y responde preguntas.
- **Cada modelo hace lo suyo:** la **CNN decide** a partir de la imagen y el **LLM explica** los números que ella produjo (clase, confianza y EAR). El LLM no ve la foto.
- Tiene reglas fijas (*system prompt*): respuestas cortas, decir con honestidad que la CNN puede equivocarse, priorizar la seguridad y no dar diagnósticos médicos.
- La llave de la API está **solo en el backend**. Si estuviera en la app, cualquiera podría verla.

---

## 12. Conclusiones y trabajo futuro

**Decir:**
- Se construyó el **sistema completo**: app móvil, preparación de datos, entrenamiento, backend y evaluación.
- **La lección principal:** la forma de dividir los datos y la métrica que se elige cambian por completo la conclusión.
- **Para mejorar:**
  1. Recortar **solo la región de los ojos**, para quitar los atajos de identidad, luz y fondo.
  2. Usar **1 de cada 5 cuadros**, porque los cuadros seguidos son casi iguales.
  3. **Validación cruzada por persona**, para no depender de 4 personas.
  4. Probar datasets con etiquetas por cuadro (NTHU-DDD) o con más personas (UTA-RLDD completo).

---

## Preguntas probables

**¿Por qué no dividieron al azar, si así da más porcentaje?**
Porque el porcentaje sería falso: la misma persona estaría en entrenamiento y en prueba con fotos casi idénticas. La app se usará con personas que la red nunca vio, y eso es lo que mide la división por persona.

**¿Cómo saben que `A` y `a` son la misma persona?**
Por el patrón de los nombres (mayúscula en una clase y minúscula en la otra, con las mismas letras) y porque al poner las fotos lado a lado se ve que es la misma cara ([`dataset-sujetos-1.jpg`](assets/dataset-sujetos-1.jpg)).

**¿Por qué la red preentrenada (MobileNetV2) salió peor que la propia?**
Tiene más capacidad, así que memoriza más rápido los atajos de cada video (luz, gafas, fondo). Con personas nuevas, esos atajos apuntan al revés y en validación queda por debajo del azar.

**¿Para qué sirve el EAR si decide la CNN?**
Es un indicador visual en vivo. Además, antes de tener el modelo la app lo usaba en "modo demo".

**¿Por qué 160×160 y no 224×224?**
Con 224, las 30.000 imágenes de entrenamiento no caben en la RAM de Colab. 160 también es un tamaño nativo de MobileNetV2 y alcanza para ver los ojos.

**¿Por qué el margen del recorte es 1,0?**
Porque las fotos del dataset vienen ajustadas a la cara. Si la app recortara con más margen, la red vería en el celular caras a una escala distinta a la del entrenamiento.

**¿Cuántas fotos se descartaron y por qué?**
24 de 41.793, porque MediaPipe no encontró el rostro.

**¿El asistente es el que detecta la somnolencia?**
No. La que decide es la CNN, a partir de la imagen. El asistente (Gemini) recibe solo los números del resultado y los explica en lenguaje sencillo.

**¿Por qué no llamar a Gemini directo desde la app?**
Porque habría que poner la llave de la API en el código de la app, y cualquiera podría verla en el navegador y gastar la cuota.
