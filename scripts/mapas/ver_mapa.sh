#!/usr/bin/env bash
# =============================================================================
# ver_mapa.sh — Muestra un mapa .pcd (y su trayectoria) en RViz
# -----------------------------------------------------------------------------
# Qué hace:
#   1. Publica el archivo .pcd en el tópico /cloud_pcd (marco "map") con el
#      programa pcd_to_pointcloud de pcl_ros (viene con ROS 2, no hay que
#      instalar nada).
#   2. Si existe la trayectoria del mapa (trayectoria.csv en la carpeta del
#      mapa, la genera procesar_grabacion.sh) o se indica otra, la publica con
#      publicar_trayectoria.py: recorrido en /trayectoria, esfera verde en la
#      partida y roja en la llegada.
#   3. Publica el marco "map" en /tf (evita el aviso "No tf data" de RViz).
#   4. Abre RViz con config/rviz/ver_mapa.rviz.
#   5. Al cerrar RViz, detiene las publicaciones.
#
# Requisitos: ROS 2 (Jazzy o Humble) con ros-<distro>-pcl-ros (paso 00). Correrlo desde una
#             terminal del escritorio de Ubuntu (RViz es una ventana gráfica; no
#             desde la terminal integrada de VS Code instalado como snap).
#
# Cómo se usa:
#   ./scripts/mapas/ver_mapa.sh <carpeta_del_mapa | archivo.pcd> [trayectoria.csv]
#
#   Ejemplos:
#   ./scripts/mapas/ver_mapa.sh mapas/2026-11-12_1339_departamento_vertical
#       (usa mapa.pcd y trayectoria.csv de esa carpeta)
#   ./scripts/mapas/ver_mapa.sh /otra/ruta/nube.pcd
# =============================================================================
set -euo pipefail

ENTRADA="${1:-}"
if [ -d "$ENTRADA" ]; then
    PCD="$ENTRADA/mapa.pcd"               # carpeta de un mapa (procesar_grabacion.sh)
else
    PCD="$ENTRADA"                        # archivo .pcd suelto
fi
if [ -z "$ENTRADA" ] || [ ! -f "$PCD" ]; then
    echo "Uso: $0 <carpeta_del_mapa | archivo.pcd> [trayectoria.csv]"
    [ -n "$ENTRADA" ] && echo "ERROR: no existe '$PCD'"
    exit 1
fi
PCD="$(realpath "$PCD")"
TRAY="${2:-$(dirname "$PCD")/trayectoria.csv}"
# Carpeta del repositorio (este script está en <repo>/scripts/mapas/).
REPO="$(cd "$(dirname "$0")/../.." && pwd)"

set +u
# Distribución de ROS 2: la cargada en la terminal o, si no hay ninguna, la
# instalada en /opt/ros (jazzy en la PC, humble en la Jetson del robot).
DISTRO="${ROS_DISTRO:-$(ls /opt/ros 2>/dev/null | head -n1)}"
source "/opt/ros/${DISTRO:?no hay ROS 2 instalado en /opt/ros}/setup.bash"
set -u

PIDS=()
# Al salir (normalmente, con Ctrl+C o con SIGTERM) se detienen los procesos lanzados.
# - Cada programa se lanza con "setsid", en su propio grupo de procesos, y al salir
#   se termina el grupo entero con SIGTERM (envoltorio "ros2 run" + programa real).
# - No se usa SIGINT: en un script, los procesos en segundo plano lo ignoran.
# - Sin el "trap ... INT TERM", bash no limpia si lo terminan con una señal.
limpiar() { for p in "${PIDS[@]}"; do kill -TERM -- "-$p" 2>/dev/null || true; done; }
trap limpiar EXIT
trap 'exit 1' INT TERM

# Publica el marco "map" en /tf (transformada fija, vacía). Sin esto RViz muestra
# el aviso "Fixed Frame: No tf data" aunque el mapa se vea bien.
setsid ros2 run tf2_ros static_transform_publisher --frame-id map --child-frame-id mapa_origen \
    > /dev/null 2>&1 < /dev/null &
PIDS+=($!)

echo "Publicando $PCD en /cloud_pcd (cada 2 s)..."
setsid ros2 run pcl_ros pcd_to_pointcloud --ros-args \
    -p file_name:="$PCD" -p tf_frame:=map -p publishing_period_ms:=2000 \
    > /dev/null 2>&1 < /dev/null &
PIDS+=($!)

if [ -f "$TRAY" ]; then
    echo "Publicando la trayectoria $TRAY (verde = partida, rojo = llegada)..."
    setsid python3 "$REPO/scripts/mapas/publicar_trayectoria.py" "$TRAY" > /dev/null 2>&1 < /dev/null &
    PIDS+=($!)
else
    echo "Sin trayectoria (no existe $TRAY)."
fi

echo "Abriendo RViz (cerrar la ventana para terminar)..."
rviz2 -d "$REPO/config/rviz/ver_mapa.rviz"
