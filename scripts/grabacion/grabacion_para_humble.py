#!/usr/bin/env python3
# =============================================================================
# grabacion_para_humble.py — Hace que ROS 2 Humble pueda abrir una grabación de Jazzy
# -----------------------------------------------------------------------------
# Por qué hace falta:
#   Jazzy escribe el metadata.yaml de las grabaciones en la versión 9 del
#   formato, con los perfiles de QoS como una lista YAML con nombres
#   ("reliability: reliable"). Humble (rosbag2 0.15) solo entiende hasta la
#   versión 5, con el QoS como un texto con números ("reliability: 1"), y falla
#   al abrirla:
#       ros2 bag info  -> Exception on parsing info file: yaml-cpp: error at line 15, column 11: bad conversion
#       ros2 bag play  -> yaml-cpp: error at line 1, column 12: bad conversion
#   Los datos (.mcap, mensajes en CDR) son iguales en las dos distribuciones:
#   solo hay que reescribir el metadata.yaml.
#   El sentido contrario (Jazzy abre grabaciones de Humble) funciona sin cambios.
#
# Qué hace:
#   Crea una carpeta nueva <grabación>_humble/ con:
#     - los archivos de datos (.mcap) como ENLACES DUROS a los originales: no
#       ocupan espacio extra y la grabación original no se toca (Jazzy la sigue
#       abriendo igual);
#     - descripcion.txt copiado;
#     - un metadata.yaml en el formato de Humble (versión 5, QoS como texto).
#   No necesita ROS 2 (solo Python 3 y PyYAML). Funciona con Python 3.8 o más.
#
# Cómo se usa:
#   ./scripts/grabacion/grabacion_para_humble.py bags/<carpeta> [carpeta_destino]
#
#   Ejemplo:
#   ./scripts/grabacion/grabacion_para_humble.py bags/2026-11-12_1442_habitacion_vertical_rapido
#       -> bags/2026-11-12_1442_habitacion_vertical_rapido_humble/
# =============================================================================
import os
import shutil
import sys

import yaml

# Valores de las políticas de QoS en rmw (los mismos números en Humble y Jazzy).
HISTORIA = {"system_default": 0, "keep_last": 1, "keep_all": 2, "unknown": 3}
CONFIABILIDAD = {"system_default": 0, "reliable": 1, "best_effort": 2, "unknown": 3,
                 "best_available": 0}   # best_available no existe en Humble: valor por defecto
DURABILIDAD = {"system_default": 0, "transient_local": 1, "volatile": 2, "unknown": 3,
               "best_available": 0}
VIDA = {"system_default": 0, "automatic": 1, "manual_by_node": 2, "manual_by_topic": 3,
        "unknown": 4, "best_available": 0}


def numero(valor, tabla):
    """Nombre de una política (Jazzy) -> número (Humble). Si ya es un número, lo deja."""
    if isinstance(valor, int):
        return valor
    return tabla[str(valor).lower()]


def qos_a_texto_humble(perfiles):
    """Lista de perfiles de QoS de Jazzy -> texto YAML con números, como lo escribe Humble."""
    if isinstance(perfiles, str):          # ya está en formato de Humble
        return perfiles
    salida = []
    for p in perfiles or []:
        salida.append({
            "history": numero(p.get("history", "unknown"), HISTORIA),
            "depth": int(p.get("depth", 0)),
            "reliability": numero(p.get("reliability", "unknown"), CONFIABILIDAD),
            "durability": numero(p.get("durability", "unknown"), DURABILIDAD),
            "deadline": p.get("deadline", {"sec": 9223372036, "nsec": 854775807}),
            "lifespan": p.get("lifespan", {"sec": 9223372036, "nsec": 854775807}),
            "liveliness": numero(p.get("liveliness", "unknown"), VIDA),
            "liveliness_lease_duration": p.get("liveliness_lease_duration",
                                               {"sec": 9223372036, "nsec": 854775807}),
            "avoid_ros_namespace_conventions": bool(p.get("avoid_ros_namespace_conventions", False)),
        })
    return yaml.safe_dump(salida, sort_keys=False, default_flow_style=False).rstrip("\n")


def enlazar(origen, destino):
    """Enlace duro (sin copiar datos); si el destino está en otro disco, enlace simbólico."""
    try:
        os.link(origen, destino)
    except OSError:
        os.symlink(os.path.abspath(origen), destino)


def main():
    if len(sys.argv) < 2:
        print("Uso: grabacion_para_humble.py <carpeta_de_la_grabación> [carpeta_destino]")
        sys.exit(1)
    origen = sys.argv[1].rstrip("/")
    destino = (sys.argv[2] if len(sys.argv) > 2 else origen + "_humble").rstrip("/")
    archivo_meta = os.path.join(origen, "metadata.yaml")
    if not os.path.isfile(archivo_meta):
        print("ERROR: '%s' no tiene metadata.yaml (¿es una grabación de ROS 2?)" % origen)
        sys.exit(1)
    if os.path.exists(destino):
        print("ERROR: ya existe %s" % destino)
        sys.exit(1)

    meta = yaml.safe_load(open(archivo_meta))
    info = meta["rosbag2_bagfile_information"]
    version = info.get("version", 0)
    if version <= 5:
        print("La grabación ya está en un formato que Humble entiende (versión %s): no hace falta convertirla." % version)
        sys.exit(0)

    os.makedirs(destino)
    for nombre in info.get("relative_file_paths", []):
        enlazar(os.path.join(origen, nombre), os.path.join(destino, nombre))
    for extra in ("descripcion.txt",):
        if os.path.isfile(os.path.join(origen, extra)):
            shutil.copy2(os.path.join(origen, extra), os.path.join(destino, extra))

    # Formato de la versión 5 (Humble): mismos campos, sin los que agregó Jazzy.
    temas = []
    for t in info.get("topics_with_message_count", []):
        tm = t["topic_metadata"]
        temas.append({
            "topic_metadata": {
                "name": tm["name"],
                "type": tm["type"],
                "serialization_format": tm.get("serialization_format", "cdr"),
                "offered_qos_profiles": qos_a_texto_humble(tm.get("offered_qos_profiles", [])),
            },
            "message_count": t["message_count"],
        })
    nueva = {"rosbag2_bagfile_information": {
        "version": 5,
        "storage_identifier": info["storage_identifier"],
        "duration": info["duration"],
        "starting_time": info["starting_time"],
        "message_count": info["message_count"],
        "topics_with_message_count": temas,
        "compression_format": info.get("compression_format", ""),
        "compression_mode": info.get("compression_mode", ""),
        "relative_file_paths": info.get("relative_file_paths", []),
        "files": info.get("files", []),
    }}
    with open(os.path.join(destino, "metadata.yaml"), "w") as f:
        yaml.safe_dump(nueva, f, sort_keys=False, default_flow_style=False, allow_unicode=True)

    print("Grabación de %s (versión %s) -> %s (versión 5, Humble)" % (info.get("ros_distro", "?"), version, destino))
    print("Los datos son enlaces duros a los originales: no ocupan espacio extra.")


if __name__ == "__main__":
    main()
