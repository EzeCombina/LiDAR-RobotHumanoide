#!/usr/bin/env python3
# =============================================================================
# comparar_mapas.py — Compara dos mapas 3D hechos con la MISMA grabación
# -----------------------------------------------------------------------------
# Qué hace:
#   Sirve para comprobar que dos corridas de Point-LIO sobre la misma grabación
#   (por ejemplo, una en Jazzy y otra en Humble, o en la PC y en la Jetson) dan
#   el mismo mapa. Los dos mapas están en el mismo marco (el de Point-LIO: el
#   origen es la posición del sensor al arrancar), así que se comparan punto a
#   punto, sin alinearlos:
#     1. Cantidad de puntos y extensión de cada mapa.
#     2. Distancia de cada punto de un mapa al punto más cercano del otro, en los
#        dos sentidos (mediana, percentiles 95 y 99 y fracción a menos de 5 cm).
#        Con una muestra de puntos (--muestra) para que sea rápido.
#     3. Si las dos carpetas tienen trayectoria.csv, la diferencia de posición
#        del sensor en el tiempo (se emparejan por tiempo desde el inicio) y el
#        error de cierre de cada una.
#   Criterio orientativo: mediana < 2 cm y percentil 95 < 10 cm -> el mismo mapa.
#
#   Solo usa NumPy y SciPy. No necesita ROS 2.
#
# Cómo se usa:
#   ./scripts/mapas/comparar_mapas.py mapas/<carpeta_A> mapas/<carpeta_B> [--muestra 200000]
#
#   Ejemplo:
#   ./scripts/mapas/comparar_mapas.py mapas/2026-12-23_0958_habitacion_jazzy_1 \
#       mapas/2026-12-23_0951_habitacion_humble_1
# =============================================================================
import argparse
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analizar_mapa import leer_pcd  # noqa: E402  (mismo lector de PCD que el resto)


def cargar(carpeta):
    pcd = carpeta if carpeta.endswith(".pcd") else os.path.join(carpeta, "mapa.pcd")
    _, xyz = leer_pcd(pcd)
    xyz = xyz[np.isfinite(xyz).all(axis=1)]
    return xyz


def leer_trayectoria(carpeta):
    archivo = os.path.join(carpeta, "trayectoria.csv")
    if not os.path.isfile(archivo):
        return None
    datos = np.genfromtxt(archivo, delimiter=",", names=True)
    nombres = datos.dtype.names
    t = datos[nombres[0]]
    xyz = np.column_stack([datos[n] for n in nombres[1:4]])
    return t - t[0], xyz


def distancias(a, b, n, rng):
    """Distancia de una muestra de n puntos de 'a' al punto más cercano de 'b'."""
    idx = rng.choice(len(a), size=min(n, len(a)), replace=False)
    d, _ = cKDTree(b).query(a[idx], k=1)
    return d


def resumen(d):
    return ("mediana %.3f m | p95 %.3f m | p99 %.3f m | a menos de 5 cm: %.1f %%"
            % (np.median(d), np.percentile(d, 95), np.percentile(d, 99), 100 * np.mean(d < 0.05)))


def main():
    ap = argparse.ArgumentParser(description="Compara dos mapas de la misma grabación")
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--muestra", type=int, default=200000, help="puntos por sentido (por defecto 200000)")
    args = ap.parse_args()
    rng = np.random.default_rng(0)

    a, b = cargar(args.a), cargar(args.b)
    for nombre, m in (("A", a), ("B", b)):
        ext = m.max(axis=0) - m.min(axis=0)
        print("%s: %s\n   %d puntos, extensión %.2f x %.2f x %.2f m"
              % (nombre, args.a if nombre == "A" else args.b, len(m), *ext))
    print("Diferencia de cantidad de puntos: %+d (%.2f %%)" % (len(b) - len(a), 100.0 * (len(b) - len(a)) / len(a)))

    dab, dba = distancias(a, b, args.muestra, rng), distancias(b, a, args.muestra, rng)
    print("\nDistancia de A al punto más cercano de B: " + resumen(dab))
    print("Distancia de B al punto más cercano de A: " + resumen(dba))

    ta, tb = leer_trayectoria(args.a), leer_trayectoria(args.b)
    if ta is not None and tb is not None:
        t_fin = min(ta[0][-1], tb[0][-1])
        t = np.arange(0.0, t_fin, 0.1)
        pa = np.column_stack([np.interp(t, ta[0], ta[1][:, i]) for i in range(3)])
        pb = np.column_stack([np.interp(t, tb[0], tb[1][:, i]) for i in range(3)])
        dif = np.linalg.norm(pa - pb, axis=1)
        print("\nTrayectorias (emparejadas por tiempo desde el inicio, %.1f s):" % t_fin)
        print("   diferencia de posición: mediana %.3f m | máxima %.3f m" % (np.median(dif), dif.max()))
        for nombre, (tt, xyz) in (("A", ta), ("B", tb)):
            cierre = np.linalg.norm(xyz[-1] - xyz[0])
            largo = np.linalg.norm(np.diff(xyz, axis=0), axis=1).sum()
            print("   %s: %d muestras, largo %.2f m, error de cierre %.3f m" % (nombre, len(tt), largo, cierre))

    igual = np.median(np.concatenate([dab, dba])) < 0.02 and np.percentile(np.concatenate([dab, dba]), 95) < 0.10
    print("\nResultado: %s" % ("los mapas coinciden (mediana < 2 cm y p95 < 10 cm)" if igual
                               else "los mapas DIFIEREN más que el criterio (revisar)"))


if __name__ == "__main__":
    main()
