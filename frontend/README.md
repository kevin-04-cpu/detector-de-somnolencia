# Frontend — Detector de somnolencia

App web móvil (PWA) en HTML + CSS + JS puro, sin build. Pensada para el celular con la cámara frontal.

## Qué hace
- Abre la cámara frontal a pantalla completa.
- Detecta el **rostro** y la **ubicación de los ojos** en vivo con
  [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)
  (corre en el navegador, se carga desde CDN).
- Calcula el **EAR** (Eye Aspect Ratio) como indicador en vivo de apertura de ojos.
- Al capturar (o elegir una imagen de la galería), **recorta ambos ojos con su ceja** (o el rostro completo si el backend usa un modelo de rostro) y los envía a la CNN.
- Se puede instalar en la pantalla de inicio del celular (manifest + service worker).

## Ejecutar en el computador
Lo normal es que el backend sirva la app (ver el README principal):
```
.venv/bin/uvicorn backend.main:app --env-file backend/.env --port 8000
```
Abrir http://localhost:8000 (localhost permite usar la cámara).

Solo para tocar el diseño sin backend: `cd frontend && python -m http.server 5500`. En ese
caso la app busca la API en `localhost:8000` y, si no está, funciona en modo demo.

## Probar en el celular
El navegador solo permite la cámara con **HTTPS** (o en localhost), así que abrir
`http://IP-del-PC:8000` desde el celular no sirve. Se usa un **túnel HTTPS** que da una
dirección pública `https://….trycloudflare.com` apuntando al backend:

```
.venv/bin/uvicorn backend.main:app --env-file backend/.env --port 8000   # terminal 1
cloudflared tunnel --url http://localhost:8000                          # terminal 2
```

Se abre en el celular la dirección `https://…` que imprime `cloudflared`. Como la app y la
API comparten esa dirección, no hay que cambiar nada en `app.js`.

> Mientras el túnel está abierto, cualquiera que tenga la dirección puede usar la app (y
> gastar cuota de Gemini). La dirección es aleatoria y cambia cada vez: cerrarlo al terminar.

## Conectar con el backend
`API_URL` en `app.js` queda vacío cuando el backend sirve la app (misma dirección). El frontend consulta `GET /estado` para detectar el modo del modelo (`"ojos"` o `"rostro"`):

- **Modo ojos (actual):** `POST /predict-eyes` (multipart, campos `left` y `right` con cada ojo en 90×90 JPG) →
  `{ "label": "drowsy" | "non_drowsy", "confidence": 0.98, "p_left": 0.99, "p_right": 0.97 }`
- **Modo rostro (compatibilidad):** `POST /predict` (multipart, campo `file`) →
  `{ "label": "drowsy" | "non_drowsy", "confidence": 0.93 }`

Si la app se sirve desde otro dominio, el backend debe habilitar CORS (ya lo hace).

Sin backend funciona en **modo demo**: el resultado sale de una regla simple con el EAR
(`EAR < 0.18` ⇒ somnoliento). Es solo para mostrar el flujo; **no es la CNN**.
