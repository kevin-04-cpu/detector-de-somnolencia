"""Prepara el Driver Drowsiness Dataset (DDD) para entrenar la CNN.

1. Detecta el rostro con MediaPipe Face Landmarker (el mismo modelo que usa la app).
2. Lo recorta igual que `cropToBlob` en frontend/app.js y lo guarda como JPG.
3. Divide por persona (prefijo del archivo) en train / validation / test.
4. Escribe manifiesto.csv con cada imagen, su persona, su clase y su partición.

Uso:
    .venv/bin/python scripts/preparar_dataset.py \
        "data/ddd_raw/Driver Drowsiness Dataset (DDD)" data/ddd_preparado \
        --modelo data/models/face_landmarker.task

Detalle y justificación: docs/dataset.md
"""
import argparse
import csv
import random
import re
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from PIL import Image

CLASES = {"Drowsy": "drowsy", "Non Drowsy": "non_drowsy"}
MARGEN = 1.0          # igual que MARGEN en frontend/app.js
CALIDAD_JPG = 92      # igual que toBlob(..., 0.92) en la app
SEED = 123
PROP_VAL = PROP_TEST = 0.15


def persona(nombre):
    """'ZB0826.png' y 'zb0628.png' -> 'ZB': mayúscula y minúscula son la misma persona."""
    return re.match(r"[A-Za-z]+", nombre).group(0).upper()


def recorte(landmarks, w, h, margen=MARGEN):
    """Caja (x0, y0, x1, y1) en píxeles. Misma cuenta que faceBox + cropToBlob en app.js."""
    x0 = min(1, *(p.x for p in landmarks)); x1 = max(0, *(p.x for p in landmarks))
    y0 = min(1, *(p.y for p in landmarks)); y1 = max(0, *(p.y for p in landmarks))
    bx, by, bw, bh = x0 * w, y0 * h, (x1 - x0) * w, (y1 - y0) * h
    lado = max(bw, bh) * margen
    sx = max(0, bx + bw / 2 - lado / 2)
    sy = max(0, by + bh / 2 - lado / 2)
    sw = min(lado, w - sx)
    sh = min(lado, h - sy)
    return round(sx), round(sy), round(sx + sw), round(sy + sh)


def dividir(personas, rng):
    """Asigna cada persona a una partición. Las que solo tienen una clase van a train."""
    completas = sorted(p for p, clases in personas.items() if len(clases) == 2)
    rng.shuffle(completas)
    n_test = round(len(personas) * PROP_TEST)
    n_val = round(len(personas) * PROP_VAL)
    asignacion = {p: "train" for p in personas}
    asignacion.update({p: "test" for p in completas[:n_test]})
    asignacion.update({p: "validation" for p in completas[n_test:n_test + n_val]})
    return asignacion


_landmarker = None


def _iniciar(modelo):
    global _landmarker
    _landmarker = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=modelo),
        running_mode=vision.RunningMode.IMAGE, num_faces=1))


def _procesar(tarea):
    origen, destino = tarea
    img = Image.open(origen).convert("RGB")
    res = _landmarker.detect(mp.Image.create_from_file(str(origen)))
    if not res.face_landmarks:
        return False
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.crop(recorte(res.face_landmarks[0], *img.size)).save(destino, quality=CALIDAD_JPG)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada", type=Path, help="carpeta con Drowsy/ y Non Drowsy/")
    ap.add_argument("salida", type=Path, help="carpeta nueva donde se escribe el dataset preparado")
    ap.add_argument("--modelo", required=True, help="ruta a face_landmarker.task")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    if args.salida.exists() and any(args.salida.iterdir()):
        ap.error(f"{args.salida} ya tiene archivos: bórrela o use otra carpeta")

    archivos = [(f, CLASES[d]) for d in CLASES for f in sorted((args.entrada / d).glob("*.png"))]
    if not archivos:
        ap.error(f"no hay imágenes en {args.entrada}/Drowsy ni en {args.entrada}/Non Drowsy")

    personas = {}
    for f, clase in archivos:
        personas.setdefault(persona(f.name), set()).add(clase)
    asignacion = dividir(personas, random.Random(args.seed))

    filas = [{"archivo": f"{asignacion[persona(f.name)]}/{clase}/{f.stem}.jpg", "original": f.name,
              "persona": persona(f.name), "clase": clase, "particion": asignacion[persona(f.name)]}
             for f, clase in archivos]
    tareas = [(f, args.salida / fila["archivo"]) for (f, _), fila in zip(archivos, filas)]

    print(f"{len(archivos)} imágenes, {len(personas)} personas. Recortando rostros...")
    with Pool(initializer=_iniciar, initargs=(args.modelo,)) as pool:
        detectado = pool.map(_procesar, tareas, chunksize=64)

    for fila, ok in zip(filas, detectado):
        fila["detectado"] = int(ok)
    with open(args.salida / "manifiesto.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    # Comprobación: ninguna persona puede quedar en dos particiones (fuga de datos).
    particiones_por_persona = {}
    for fila in filas:
        particiones_por_persona.setdefault(fila["persona"], set()).add(fila["particion"])
    assert all(len(p) == 1 for p in particiones_por_persona.values()), "fuga: persona en dos particiones"

    print(f"\nSin rostro detectado (descartadas): {detectado.count(False)}")
    conteo = Counter((f["particion"], f["clase"]) for f in filas if f["detectado"])
    print(f"\n{'partición':<11} {'drowsy':>7} {'non_drowsy':>10}  personas")
    for part in ("train", "validation", "test"):
        ps = sorted(p for p, a in asignacion.items() if a == part)
        print(f"{part:<11} {conteo[part, 'drowsy']:>7} {conteo[part, 'non_drowsy']:>10}  {', '.join(ps)}")


if __name__ == "__main__":
    # Comprobaciones rápidas de las funciones puras.
    assert persona("ZB0826.png") == persona("zb0628.png") == "ZB"
    assert persona("A0001.png") == "A"

    class P:  # punto normalizado como los de MediaPipe
        def __init__(self, x, y): self.x, self.y = x, y
    assert recorte([P(0.25, 0.25), P(0.75, 0.75)], 200, 200) == (50, 50, 150, 150)
    assert recorte([P(-0.1, 0.0), P(1.1, 1.0)], 100, 100) == (0, 0, 100, 100)  # se recorta al borde

    reparto = dividir({"A": {1, 2}, "B": {1, 2}, "C": {1}, **{f"X{i}": {1, 2} for i in range(25)}}, random.Random(0))
    assert reparto["C"] == "train"
    assert Counter(reparto.values()) == {"train": 20, "test": 4, "validation": 4}

    main()
