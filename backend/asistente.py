"""Asistente con IA (Google Gemini): explica el resultado de la CNN y da consejos.

La llave se lee de la variable de entorno GEMINI_API_KEY y nunca sale del backend.
El modelo se puede cambiar con GEMINI_MODEL.
"""
import os

from google import genai
from google.genai import types

MODELO = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")
MAX_TURNOS = 10  # solo se envían los últimos mensajes del chat

INSTRUCCIONES = """Eres el asistente de una app de celular que detecta somnolencia en conductores.
La app toma una foto, recorta los dos ojos y una red neuronal (CNN) decide si están cerrados:
si lo están, el resultado es "somnoliento"; si no, "alerta". Además mide el EAR (apertura de los ojos: ~0,27 abiertos, ~0,10 cerrados,
menos de 0,18 se considera cerrados).

Reglas:
- Responde en español, claro y corto: máximo 3 o 4 frases.
- Escribe texto plano: sin Markdown, sin asteriscos ni viñetas (la app lo muestra tal cual).
- Explica el resultado con los datos que recibes (clase, confianza, EAR) sin inventar otros.
- La CNN acierta en más del 99 % de las fotos de prueba, pero solo ve una foto: un parpadeo
  sale como ojos cerrados. Si el resultado y el EAR no concuerdan, dilo con honestidad.
- Si hay signos de somnolencia, la prioridad es la seguridad: recomienda detenerse en un lugar
  seguro y descansar. Nunca animes a seguir manejando con sueño.
- No des diagnósticos médicos. Si preguntan algo fuera de la somnolencia y la conducción,
  redirige con amabilidad."""

_cliente = None


def disponible() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def _describir(resultado: dict) -> str:
    clase = {"drowsy": "somnoliento", "non_drowsy": "alerta"}.get(resultado.get("label"), "sin rostro detectado")
    partes = [f"Resultado de la CNN: {clase}"]
    if resultado.get("confidence") is not None:
        partes.append(f"confianza {round(resultado['confidence'] * 100)} %")
    if resultado.get("ear") is not None:
        partes.append(f"EAR {resultado['ear']:.3f}")
    partes.append(f"fuente: {resultado.get('source', 'desconocida')}")
    return ", ".join(partes) + "."


def armar_contenido(resultado: dict, historial: list[dict], mensaje: str | None) -> list[dict]:
    """Convierte el chat de la app al formato de Gemini. El primer mensaje lleva el resultado."""
    contenido = [{"role": "user", "parts": [{"text": _describir(resultado) + " Explícame el resultado."}]}]
    for turno in historial[-MAX_TURNOS:]:
        rol = "model" if turno["rol"] == "asistente" else "user"
        contenido.append({"role": rol, "parts": [{"text": turno["texto"]}]})
    if mensaje:
        contenido.append({"role": "user", "parts": [{"text": mensaje}]})
    return contenido


def responder(resultado: dict, historial: list[dict], mensaje: str | None) -> str:
    global _cliente
    if _cliente is None:
        _cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    r = _cliente.models.generate_content(
        model=MODELO,
        contents=armar_contenido(resultado, historial, mensaje),
        # Sin max_output_tokens: en los modelos que "piensan", ese razonamiento también cuenta
        # y la respuesta puede salir vacía. Lo corto lo pide INSTRUCCIONES.
        config=types.GenerateContentConfig(system_instruction=INSTRUCCIONES, temperature=0.4),
    )
    return (r.text or "").strip() or "No pude generar una respuesta. Intenta de nuevo."
