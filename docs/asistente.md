# Asistente con IA

[← Plan](plan.md) · [← README](../README.md)

> [!NOTE]
> ✅ Listo. Se probó con Gemini real (`gemini-3.6-flash`) y el modelo final de la CNN, en un navegador con tamaño de celular. Falta probarlo en un celular de verdad.

## 1. Objetivo

Después de cada foto, un **asistente con IA** explica en lenguaje sencillo el resultado de la CNN y da consejos de seguridad. Además, el conductor puede hacerle preguntas en un chat dentro de la misma tarjeta de resultado.

## 2. Conceptos

**LLM (modelo de lenguaje grande)**
Es una red neuronal entrenada con enormes cantidades de texto que genera respuestas en lenguaje natural. Aquí se usa **Google Gemini** a través de su API.

**CNN frente a LLM: cada uno hace lo suyo**
- La **CNN decide** si el rostro está somnoliento o alerta, a partir de la imagen.
- El **LLM no ve la imagen**. Recibe los números que produjo la CNN (clase, confianza y EAR) y los **explica**.

**Instrucción de sistema (*system prompt*)**
Son las reglas fijas que el modelo recibe antes de la conversación ([`backend/asistente.py`](../backend/asistente.py)):
- responder en español y en máximo 3 o 4 frases;
- no inventar datos;
- reconocer los límites de la CNN: solo mira si los ojos están cerrados en una foto, y un parpadeo también sale como cerrado;
- si hay sueño, priorizar la seguridad y nunca animar a seguir manejando;
- no dar diagnósticos médicos.

**Contexto e historial**
El LLM no recuerda nada entre llamadas. En cada pregunta la app le envía **el resultado y los mensajes anteriores** del chat (solo los últimos 10).

**Por qué la llave va en el backend**
Si la llave de la API estuviera en la app, cualquiera podría verla en el navegador y gastar la cuota. Por eso la app le habla al **backend** y solo el backend le habla a Gemini.

```mermaid
sequenceDiagram
    participant App
    participant API as Backend
    participant G as Gemini
    App->>API: POST /predict (foto del rostro)
    API-->>App: { label, confidence }
    App->>API: POST /asistente (resultado + historial)
    API->>G: instrucciones + resultado + chat
    G-->>API: texto
    API-->>App: { respuesta }
```

## 3. Pasos

1. ✅ **Backend:** [`backend/asistente.py`](../backend/asistente.py) arma la conversación y llama a Gemini. En [`backend/main.py`](../backend/main.py) se agregó `POST /asistente`, que:
   - valida la entrada (mensaje de máximo 500 caracteres, máximo 40 turnos);
   - responde **503** si no hay llave y **502** si Gemini falla (red, cuota o llave inválida).
2. ✅ **Frontend:** un bloque "Asistente IA" dentro de la tarjeta de resultado, con burbujas de chat y un campo para preguntar.
   - Si el backend no responde, se muestra "Asistente no disponible" y la app sigue funcionando.
   - El texto del modelo se muestra con `textContent`, nunca como HTML.
3. ✅ **Pruebas:** 5 pruebas nuevas en [`backend/test_main.py`](../backend/test_main.py), con Gemini simulado: sin llave, respuesta normal, validación, error de Gemini y formato del contenido. También se probó en un navegador con tamaño de celular: foto → CNN → explicación → pregunta → respuesta.
4. ✅ Se configuró la llave y se probó con respuestas reales: tarda entre 5 y 16 s por respuesta.

![Asistente con Gemini real](assets/asistente-demo.png)

En esta prueba, la CNN dijo "somnoliento (62 %)" pero el EAR era 0,32 (ojos abiertos). **El asistente señaló que podría ser una falsa alarma**, como pide la instrucción de sistema, y aun así recomendó detenerse si había cansancio.

### Configurar la llave

1. Entrar a [Google AI Studio](https://aistudio.google.com/), iniciar sesión con una cuenta de Google y crear una **API key**.
2. Guardar la llave en **`backend/.env`**, un archivo que **solo existe en tu computador**: está en `.gitignore`, así que nunca se sube a GitHub, y tiene permisos `600`, así que solo tu usuario puede leerlo. Se crea a partir de la plantilla [`backend/.env.example`](../backend/.env.example):

```bash
cp backend/.env.example backend/.env   # solo la primera vez
chmod 600 backend/.env
nano backend/.env                      # pegar la llave después de GEMINI_API_KEY=
```

3. Arrancar el backend indicándole ese archivo:

```bash
.venv/bin/uvicorn backend.main:app --env-file backend/.env --host 0.0.0.0 --port 8000
```

> [!CAUTION]
> La llave nunca se pega en el código, en un chat ni en un commit. Si se filtra, hay que borrarla en Google AI Studio y crear otra.

- `GET /estado` muestra `"asistente": true` cuando la llave está configurada.
- El modelo de Gemini se cambia con `GEMINI_MODEL` (por defecto `gemini-3.6-flash`).

## 4. Decisiones

| Decisión | Alternativa descartada | Por qué |
|---|---|---|
| Google Gemini | Groq u Ollama local | Suele tener capa gratuita con una cuenta de Google y es fácil de configurar. |
| Explicar y aconsejar + chat | Chat libre o agente con herramientas | Es lo que más ayuda al conductor y se conecta directo con el resultado de la CNN. |
| La llave solo en el backend | Llamar a Gemini desde la app | Si estuviera en la app, cualquiera podría verla y gastar la cuota. |
| El LLM no ve la foto | Enviarle la imagen | La CNN es la que clasifica. El LLM explica los números, así no hay dos "opiniones" distintas sobre la misma foto. |
| Respuestas cortas y prudentes | Respuestas libres | Se leen en el celular y el tema es la seguridad vial. |

## 5. Bitácora

| Fecha | Qué pasó |
|---|---|
| 2026-12-13 | Se construyó el asistente (backend y app). 8 pruebas del backend pasan. Se probó la interfaz en Chromium con Gemini simulado: sin errores de JavaScript. |
| 2026-12-13 | Se configuró la llave en `backend/.env`. El modelo por defecto `gemini-flash-latest` ya no existe (error 404), así que se cambió a `gemini-3.6-flash`. Se probó de punta a punta con Gemini real y la CNN final. |
