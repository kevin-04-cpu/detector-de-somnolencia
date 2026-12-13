/*
 * Detector de somnolencia — frontend móvil (PWA).
 *
 * 1. La cámara frontal se muestra en vivo y MediaPipe Face Landmarker detecta
 *    el rostro y los ojos en cada cuadro (corre en el navegador).
 * 2. Con los puntos de los ojos se calcula el EAR (Eye Aspect Ratio) como
 *    indicador en vivo de apertura de ojos.
 * 3. Al capturar, se recorta el rostro y se envía al backend con la CNN:
 *      POST {API_URL}/predict   (multipart/form-data, campo "file")
 *      -> { "label": "drowsy" | "non_drowsy", "confidence": 0.0 - 1.0 }
 *    Si el backend no responde, se usa un resultado de demostración basado
 *    en el EAR (no es la CNN).
 * 4. Con el resultado, el asistente IA (Gemini, a través del backend) lo explica
 *    y responde preguntas:
 *      POST {API_URL}/asistente  { resultado, historial, mensaje } -> { respuesta }
 */
import { FaceLandmarker, FilesetResolver, DrawingUtils } from
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs";

// Servida por el backend (localhost:8000 o el túnel HTTPS): la API está en la misma dirección.
// Servida aparte con http.server en el puerto 5500 (desarrollo): la API está en localhost:8000.
const API_URL = location.port === "5500" ? "http://localhost:8000" : "";
const WASM_URL = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm";
const MODEL_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task";
// Margen del recorte del rostro: 1.0 = caja justa, igual que las imágenes del dataset (DDD).
// Debe coincidir con MARGEN en scripts/preparar_dataset.py.
const MARGEN = 1.0;
const EAR_THRESHOLD = 0.18; // por debajo => ojos cerrados. Calibrar con el dataset (sonriendo baja a ~0.21).

// Índices de la malla facial de MediaPipe para el EAR: [p1, p2, p3, p4, p5, p6]
const LEFT_EYE = [362, 385, 387, 263, 373, 380];
const RIGHT_EYE = [33, 160, 158, 133, 153, 144];
// Índices para recortar cada ojo incluyendo ceja (coherente con open-closed-eyes-dataset 90x90)
const LEFT_EYE_ALL = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398,
                      336, 296, 334, 293, 300, 276, 283, 282, 295, 285];
const RIGHT_EYE_ALL = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246,
                       70, 63, 105, 66, 107, 55, 65, 52, 53, 46];

const $ = (id) => document.getElementById(id);
const els = {
  stage: $("stage"), video: $("video"), photo: $("photo"), overlay: $("overlay"), work: $("work"),
  empty: $("empty"), emptyText: $("emptyText"), startCam: $("startCam"),
  faceChip: $("faceChip"), apiChip: $("apiChip"),
  shutter: $("shutter"), file: $("fileInput"), toggleCam: $("toggleCam"),
  sheet: $("sheet"), title: $("resTitle"), conf: $("resConf"), fill: $("meterFill"),
  desc: $("resDesc"), ear: $("resEar"), source: $("resSource"), closeSheet: $("closeSheet"),
  assist: $("assist"), assistLog: $("assistLog"), assistForm: $("assistForm"),
  assistInput: $("assistInput"), assistSend: $("assistSend"),
};
const ctx = els.overlay.getContext("2d");
const draw = new DrawingUtils(ctx);

let landmarker = null;
let runningMode = "VIDEO";
let stream = null;
let lastFace = null; // { landmarks, ear } del último cuadro analizado
let lastVideoTime = -1;
let frozen = false;
let backendMode = null; // "ojos" | "rostro" | null (se consulta al backend)

// ---------------------------------------------------------------- Detector
async function loadLandmarker() {
  setChip(els.faceChip, "Cargando detector…", "muted");
  try {
    const fileset = await FilesetResolver.forVisionTasks(WASM_URL);
    landmarker = await FaceLandmarker.createFromOptions(fileset, {
      baseOptions: { modelAssetPath: MODEL_URL, delegate: "GPU" },
      runningMode, numFaces: 1,
    });
    setChip(els.faceChip, "Sin rostro", "muted");
  } catch (err) {
    console.error(err);
    setChip(els.faceChip, "Detector no disponible", "bad");
  }
}

async function setMode(mode) {
  if (landmarker && runningMode !== mode) {
    runningMode = mode;
    await landmarker.setOptions({ runningMode: mode });
  }
}

function dist(a, b, w, h) {
  return Math.hypot((a.x - b.x) * w, (a.y - b.y) * h);
}
function eyeAspectRatio(lm, idx, w, h) {
  const [p1, p2, p3, p4, p5, p6] = idx.map((i) => lm[i]);
  return (dist(p2, p6, w, h) + dist(p3, p5, w, h)) / (2 * dist(p1, p4, w, h));
}

function faceBox(lm, w, h) {
  let x0 = 1, y0 = 1, x1 = 0, y1 = 0;
  for (const p of lm) {
    if (p.x < x0) x0 = p.x; if (p.x > x1) x1 = p.x;
    if (p.y < y0) y0 = p.y; if (p.y > y1) y1 = p.y;
  }
  return { x: x0 * w, y: y0 * h, w: (x1 - x0) * w, h: (y1 - y0) * h };
}

/** Caja cuadrada alrededor de un ojo y su ceja, similar a open-closed-eyes-dataset (90x90). */
function eyeCropBox(lm, eyeIdx, allIdx, w, h) {
  let x0 = 1, y0 = 1, x1 = 0, y1 = 0;
  for (const i of allIdx) {
    const p = lm[i];
    if (p.x < x0) x0 = p.x; if (p.x > x1) x1 = p.x;
    if (p.y < y0) y0 = p.y; if (p.y > y1) y1 = p.y;
  }
  let ey0 = 1, ey1 = 0;
  for (const i of eyeIdx) {
    const p = lm[i];
    if (p.y < ey0) ey0 = p.y; if (p.y > ey1) ey1 = p.y;
  }
  const bx = x0 * w, by = y0 * h, bw = (x1 - x0) * w, bh = (y1 - y0) * h;
  const eyeCy = ((ey0 + ey1) / 2) * h;
  const side = Math.max(bw * 1.2, bh * 1.25);
  const sx = Math.max(0, Math.min(bx + bw / 2 - side / 2, w - side));
  const sy = Math.max(0, Math.min(eyeCy - side * 0.56, h - side));
  return { x: sx, y: sy, w: Math.min(side, w - sx), h: Math.min(side, h - sy) };
}

/** Procesa el resultado de MediaPipe: dibuja y devuelve { landmarks, ear } o null. */
function handleResult(result, w, h) {
  els.overlay.width = w;
  els.overlay.height = h;
  ctx.clearRect(0, 0, w, h);

  const lm = result.faceLandmarks?.[0];
  if (!lm) {
    setChip(els.faceChip, "Sin rostro", "muted");
    return null;
  }
  const ear = (eyeAspectRatio(lm, LEFT_EYE, w, h) + eyeAspectRatio(lm, RIGHT_EYE, w, h)) / 2;
  const closed = ear < EAR_THRESHOLD;
  const color = closed ? "#ff453a" : "#34c759";
  const line = Math.max(2, w / 320);

  const b = faceBox(lm, w, h);
  ctx.strokeStyle = "rgba(255,255,255,.8)";
  ctx.lineWidth = line;
  ctx.strokeRect(b.x, b.y, b.w, b.h);

  if (backendMode === "ojos") {
    ctx.strokeStyle = "rgba(100,210,255,.75)";
    for (const [eyeIdx, allIdx] of [[LEFT_EYE, LEFT_EYE_ALL], [RIGHT_EYE, RIGHT_EYE_ALL]]) {
      const eb = eyeCropBox(lm, eyeIdx, allIdx, w, h);
      ctx.strokeRect(eb.x, eb.y, eb.w, eb.h);
    }
  }

  for (const set of [FaceLandmarker.FACE_LANDMARKS_LEFT_EYE, FaceLandmarker.FACE_LANDMARKS_RIGHT_EYE]) {
    draw.drawConnectors(lm, set, { color, lineWidth: line });
  }
  for (const set of [FaceLandmarker.FACE_LANDMARKS_LEFT_IRIS, FaceLandmarker.FACE_LANDMARKS_RIGHT_IRIS]) {
    draw.drawConnectors(lm, set, { color: "#ffffff", lineWidth: line / 1.5 });
  }

  setChip(els.faceChip, `Ojos ${closed ? "cerrados" : "abiertos"} · ${ear.toFixed(2)}`, closed ? "bad" : "ok");
  return { landmarks: lm, ear };
}

function loop() {
  if (!stream) return;
  const v = els.video;
  if (!frozen && landmarker && runningMode === "VIDEO" && v.readyState >= 2 && v.currentTime !== lastVideoTime) {
    lastVideoTime = v.currentTime;
    lastFace = handleResult(landmarker.detectForVideo(v, performance.now()), v.videoWidth, v.videoHeight);
  }
  requestAnimationFrame(loop);
}

// ---------------------------------------------------------------- Cámara
async function startCam() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
    });
  } catch (err) {
    console.error(err);
    els.emptyText.textContent = window.isSecureContext
      ? "No se pudo acceder a la cámara. Revisa los permisos del navegador."
      : "La cámara solo funciona con HTTPS o en localhost.";
    return;
  }
  await setMode("VIDEO");
  els.video.srcObject = stream;
  els.stage.className = "stage live";
  els.photo.hidden = true;
  els.empty.hidden = true;
  els.shutter.disabled = false;
  frozen = false;
  requestAnimationFrame(loop);
}

function stopCam() {
  stream?.getTracks().forEach((t) => t.stop());
  stream = null;
  els.video.srcObject = null;
  els.shutter.disabled = true;
  ctx.clearRect(0, 0, els.overlay.width, els.overlay.height);
  if (!els.stage.classList.contains("photo")) {
    els.stage.className = "stage";
    els.empty.hidden = false;
    els.emptyText.textContent = "La cámara está apagada";
    setChip(els.faceChip, landmarker ? "Sin rostro" : els.faceChip.textContent, "muted");
  }
}

// ---------------------------------------------------------------- Captura
function boxToBlob(source, sx, sy, sw, sh, size = null) {
  const c = els.work;
  c.width = size ?? Math.round(sw);
  c.height = size ?? Math.round(sh);
  c.getContext("2d").drawImage(source, sx, sy, sw, sh, 0, 0, c.width, c.height);
  return new Promise((res) => c.toBlob(res, "image/jpeg", 0.92));
}

/** Dibuja la fuente en el canvas de trabajo, recortando el rostro si se detectó. */
function cropToBlob(source, w, h, face) {
  let sx = 0, sy = 0, sw = w, sh = h;
  if (face) {
    const b = faceBox(face.landmarks, w, h);
    const side = Math.max(b.w, b.h) * MARGEN;
    sx = Math.max(0, b.x + b.w / 2 - side / 2);
    sy = Math.max(0, b.y + b.h / 2 - side / 2);
    sw = Math.min(side, w - sx);
    sh = Math.min(side, h - sy);
  }
  return boxToBlob(source, sx, sy, sw, sh);
}

async function syncBackendMode() {
  try {
    const r = await fetch(`${API_URL}/estado`, { signal: AbortSignal.timeout(2500) });
    if (!r.ok) return null;
    const info = await r.json();
    backendMode = info.modo || "rostro";
    setChip(els.apiChip, backendMode === "ojos" ? "Modelo ojos" : "Modelo conectado", "ok");
    return backendMode;
  } catch {
    return null;
  }
}

async function analyze(source, w, h, face) {
  els.shutter.classList.add("busy");
  els.shutter.disabled = true;
  if (!backendMode) await syncBackendMode();
  let res;
  if (backendMode === "ojos") {
    if (!face) {
      res = { label: null, confidence: 0, source: "Modelo CNN (ojos)" };
    } else {
      const lb = eyeCropBox(face.landmarks, LEFT_EYE, LEFT_EYE_ALL, w, h);
      const rb = eyeCropBox(face.landmarks, RIGHT_EYE, RIGHT_EYE_ALL, w, h);
      const leftBlob = await boxToBlob(source, lb.x, lb.y, lb.w, lb.h, 90);
      const rightBlob = await boxToBlob(source, rb.x, rb.y, rb.w, rb.h, 90);
      res = await predictEyes(leftBlob, rightBlob, face.ear);
    }
  } else {
    const blob = await cropToBlob(source, w, h, face);
    res = await predict(blob, face?.ear ?? null);
  }
  els.shutter.classList.remove("busy");
  els.shutter.disabled = !stream;
  showResult(res, face);
}

els.shutter.addEventListener("click", () => {
  if (!stream) return;
  frozen = true;
  els.video.pause();
  const v = els.video;
  analyze(v, v.videoWidth, v.videoHeight, lastFace);
});

els.file.addEventListener("change", async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  stopCam();
  els.photo.src = URL.createObjectURL(f);
  await els.photo.decode();
  els.photo.hidden = false;
  els.empty.hidden = true;
  els.stage.className = "stage photo";

  const img = els.photo, w = img.naturalWidth, h = img.naturalHeight;
  let face = null;
  if (landmarker) {
    await setMode("IMAGE");
    face = handleResult(landmarker.detect(img), w, h);
  }
  analyze(img, w, h, face);
});

function demoFallback(ear) {
  setChip(els.apiChip, "Modo demo", "muted");
  if (ear == null) return { label: null, confidence: 0, source: "Demo" };
  // Demostración: regla simple con el EAR mientras no exista la CNN.
  const margin = Math.min(Math.abs(ear - EAR_THRESHOLD) / 0.1, 1);
  return {
    label: ear < EAR_THRESHOLD ? "drowsy" : "non_drowsy",
    confidence: 0.6 + margin * 0.35,
    source: "Demo (regla EAR)",
  };
}

// ---------------------------------------------------------------- Predicción
async function predict(blob, ear) {
  try {
    const fd = new FormData();
    fd.append("file", blob, "rostro.jpg");
    const r = await fetch(`${API_URL}/predict`, { method: "POST", body: fd, signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    setChip(els.apiChip, "Modelo conectado", "ok");
    return { ...(await r.json()), source: "Modelo CNN" };
  } catch {
    return demoFallback(ear);
  }
}

async function predictEyes(leftBlob, rightBlob, ear) {
  try {
    const fd = new FormData();
    fd.append("left", leftBlob, "ojo_izq.jpg");
    fd.append("right", rightBlob, "ojo_der.jpg");
    const r = await fetch(`${API_URL}/predict-eyes`, { method: "POST", body: fd, signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    setChip(els.apiChip, "Modelo ojos", "ok");
    return { ...(await r.json()), source: "Modelo CNN (ojos)" };
  } catch {
    return demoFallback(ear);
  }
}

function showResult({ label, confidence, source }, face) {
  const s = els.sheet;
  els.ear.textContent = face ? face.ear.toFixed(3) : "—";
  els.source.textContent = source;
  els.fill.style.width = "0";

  if (label == null) {
    s.className = "sheet";
    els.title.textContent = "Sin rostro";
    els.conf.textContent = "";
    els.desc.textContent = "No se detectó un rostro. Acércate a la cámara con buena luz.";
  } else {
    const drowsy = label === "drowsy";
    s.className = "sheet " + (drowsy ? "drowsy" : "awake");
    els.title.textContent = drowsy ? "Somnoliento" : "Alerta";
    els.conf.textContent = Math.round(confidence * 100) + "%";
    els.desc.textContent = drowsy
      ? "Hay signos de somnolencia. Detente en un lugar seguro y descansa."
      : "No se ven signos de somnolencia.";
    requestAnimationFrame(() => (els.fill.style.width = confidence * 100 + "%"));
  }
  s.hidden = false;
  startAssistant({ label, confidence: label == null ? null : confidence, ear: face?.ear ?? null, source });
}

// ---------------------------------------------------------------- Asistente IA
// El chat vive mientras la tarjeta está abierta. chatId descarta respuestas de un chat ya cerrado.
let chat = { id: 0, resultado: null, historial: [] };

function bubble(cls, text) {
  const b = document.createElement("p");
  b.className = "msg " + cls;
  b.textContent = text; // textContent: el texto del modelo nunca se interpreta como HTML
  els.assistLog.append(b);
  els.assistLog.scrollTop = els.assistLog.scrollHeight;
  return b;
}

function startAssistant(resultado) {
  chat = { id: chat.id + 1, resultado, historial: [] };
  els.assistLog.replaceChildren();
  els.assist.hidden = false;
  askAssistant(null);
}

async function askAssistant(mensaje) {
  const id = chat.id;
  if (mensaje) bubble("user", mensaje);
  const wait = bubble("bot wait", "Pensando…");
  els.assistInput.disabled = els.assistSend.disabled = true;
  try {
    const r = await fetch(`${API_URL}/asistente`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ resultado: chat.resultado, historial: chat.historial, mensaje }),
      signal: AbortSignal.timeout(30000),
    });
    if (id !== chat.id) return;
    if (!r.ok) throw new Error(r.status === 503 ? "El asistente no está configurado en el backend." : `Error ${r.status}`);
    const { respuesta } = await r.json();
    wait.className = "msg bot";
    wait.textContent = respuesta;
    if (mensaje) chat.historial.push({ rol: "usuario", texto: mensaje });
    chat.historial.push({ rol: "asistente", texto: respuesta });
  } catch (e) {
    if (id !== chat.id) return;
    wait.className = "msg bot error";
    wait.textContent = e instanceof TypeError || e.name === "TimeoutError"
      ? "Asistente no disponible: no hay conexión con el backend."
      : "Asistente no disponible. " + e.message;
  } finally {
    if (id === chat.id) {
      els.assistInput.disabled = els.assistSend.disabled = false;
      els.assistLog.scrollTop = els.assistLog.scrollHeight;
    }
  }
}

els.assistForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const texto = els.assistInput.value.trim();
  if (!texto || els.assistSend.disabled) return;
  els.assistInput.value = "";
  askAssistant(texto);
});

els.closeSheet.addEventListener("click", () => {
  els.sheet.hidden = true;
  chat.id++; // descarta la respuesta pendiente del asistente
  if (stream) {
    frozen = false;
    els.video.play();
  } else {
    els.photo.hidden = true;
    els.stage.className = "stage";
    ctx.clearRect(0, 0, els.overlay.width, els.overlay.height);
    startCam();
  }
});

// ---------------------------------------------------------------- Varios
function setChip(el, text, tone) {
  el.textContent = text;
  el.className = "chip " + tone;
}

els.startCam.addEventListener("click", startCam);
els.toggleCam.addEventListener("click", () => {
  els.sheet.hidden = true;
  if (stream) stopCam();
  else {
    els.photo.hidden = true;
    els.stage.className = "stage";
    startCam();
  }
});

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
setChip(els.apiChip, "Modo demo", "muted");
syncBackendMode();
loadLandmarker();
startCam();
