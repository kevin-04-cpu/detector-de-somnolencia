<div align="center">

<img src="docs/assets/logo.svg" width="72" alt="Logo" />

# Detector de somnolencia

Clasificación binaria de somnolencia en conductores mediante redes neuronales convolucionales a partir de imágenes faciales.

![Estado](https://img.shields.io/badge/estado-prototipo-orange?style=flat-square)
![App](https://img.shields.io/badge/app-web%20m%C3%B3vil%20(PWA)-black?style=flat-square)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Landmarker-0097A7?style=flat-square)

<img src="docs/assets/demo.gif" width="300" alt="Demo: detección de rostro y ojos en vivo y resultado" />

</div>

## Qué hace

Usa la **cámara frontal** del celular para detectar el **rostro** y la **ubicación de los ojos** en tiempo real. Al capturar, recorta ambos ojos con su ceja (90×90) y una **CNN** clasifica si están abiertos o cerrados para determinar **Somnoliento** o **Alerta**. Después, un **asistente con IA** (Google Gemini) explica el resultado y responde preguntas.

## Cómo funciona

```mermaid
flowchart LR
    A[Cámara frontal] --> B[MediaPipe<br/>rostro + ojos]
    B -. solo en pantalla .-> C[EAR<br/>verde / rojo]
    B --> D[Recorte ojo izq. y der.<br/>90×90]
    D --> E[CNN<br/>/predict-eyes]
    E --> F[Alerta / Somnoliento]
```

La foto **siempre** pasa por la CNN, que evalúa ambos ojos y promedia la probabilidad de cierre. El EAR (qué tan abiertos están los ojos) solo se muestra en pantalla como indicador en vivo.

→ Detalle en [docs/arquitectura.md](docs/arquitectura.md)

## Avance

| Parte | Estado |
|---|---|
| App móvil con cámara frontal | ✅ Listo |
| Detección de rostro y ojos en vivo | ✅ Listo |
| Dataset de entrenamiento | ✅ Listo · [docs/dataset.md](docs/dataset.md) |
| Entrenamiento de la CNN | ✅ Listo (balanced accuracy de 0,9918 en test de ojos) · [docs/resultados.md](docs/resultados.md) |
| Backend con el modelo | ✅ Listo (`/predict-eyes`, 11 pruebas) · [docs/backend.md](docs/backend.md) |
| Asistente con IA (Gemini) | ✅ Listo · [docs/asistente.md](docs/asistente.md) |

Hoja de ruta completa: [docs/plan.md](docs/plan.md) · Guion para exponer: [docs/exposicion.md](docs/exposicion.md) · Diapositivas: [docs/presentacion.html](docs/presentacion.html)

> [!NOTE]
> Si el backend no está corriendo, la app funciona en **modo demo**: el resultado sale de una regla simple con el EAR, no del modelo.

## Ejecutar

El backend sirve la app y la API en la misma dirección:

```powershell
.venv\Scripts\uvicorn.exe backend.main:app --env-file backend/.env --port 8000   # Windows
.venv/bin/uvicorn backend.main:app --env-file backend/.env --port 8000            # Linux / macOS
```

Abrir <http://localhost:8000> y permitir la cámara. La instalación y la llave del asistente están en [docs/backend.md](docs/backend.md) y [docs/asistente.md](docs/asistente.md). Para el celular ver [frontend/README.md](frontend/README.md#probar-en-el-celular).

## Estructura

```
├── frontend/   App web móvil (HTML + CSS + JS, MediaPipe)
├── backend/    API con la CNN (FastAPI)
├── notebooks/  Entrenamiento en Google Colab
├── scripts/    Preparación del dataset
└── docs/       Arquitectura, dataset y resultados
```

## Equipo

- David Orlando Hernández Murillo
- Kevin Jesús Parada Castillo
- Ronald Santiago Tineo Niño

<sub>Universidad de Pamplona · Sistemas Inteligentes · Proyecto de curso</sub>
