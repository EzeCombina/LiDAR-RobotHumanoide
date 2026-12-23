#!/usr/bin/env bash
# =============================================================================
# contenedor_humble.sh — Abre el contenedor ROS 2 Humble del proyecto en la PC
# -----------------------------------------------------------------------------
# Qué hace:
#   1. Construye la imagen de config/docker/humble/Dockerfile si no existe
#      (lidar-humble:x86 o lidar-humble:arm64).
#   2. Abre un contenedor con:
#        --net=host   la red de la PC (recibe el UDP del sensor, como la Jetson)
#        el repositorio montado en  /home/unitree/LiDAR-RobotHumanoide
#        ~/lidar_ws_humble (x86) o ~/lidar_ws_arm64 (aarch64) montado en
#                     /home/unitree/lidar_ws   (las mismas rutas que en la Jetson)
#        el puerto serie /dev/ttyACM0 del sensor, si está conectado (modo USB)
#        la pantalla de la PC (DISPLAY), para abrir RViz desde el contenedor (x86)
#   3. Si el contenedor ya está abierto, entra en él (docker exec).
#
#   Los espacios de trabajo son DISTINTOS de ~/lidar_ws (Jazzy): si el contenedor
#   compilara en ~/lidar_ws, pisaría los build/ e install/ de Jazzy de la PC.
#   Se preparan una vez clonando los repositorios en los mismos commits (ver
#   docs/robot/pasos/07_humble_en_la_pc.md, sección 2).
#
# Requisitos: Docker (docker.io) y el usuario en el grupo docker. Para arm64,
#   además qemu-user-static y binfmt-support.
#
# Cómo se usa:
#   ./scripts/sistema/contenedor_humble.sh                 # x86, terminal interactiva
#   ./scripts/sistema/contenedor_humble.sh x86 <comando>   # corre un comando y sale
#   ./scripts/sistema/contenedor_humble.sh arm64           # aarch64 emulado (lento)
#   ./scripts/sistema/contenedor_humble.sh x86 --reconstruir   # vuelve a construir la imagen
#   ./scripts/sistema/contenedor_humble.sh x86 --fondo     # lo deja abierto en segundo plano;
#       las llamadas siguientes entran en el mismo (como abrir otra terminal).
#       Para cerrarlo: docker stop lidar-humble
#
# ATENCIÓN: con --net=host, los nodos de Humble del contenedor y los de Jazzy de
#   la PC están en la misma red. No correr nodos de Jazzy al mismo tiempo (o usar
#   otro ROS_DOMAIN_ID en uno de los dos), y detener el daemon de ROS 2 de la PC
#   antes (ros2 daemon stop), porque el contenedor lo encontraría en el mismo puerto.
# =============================================================================
set -euo pipefail

ARQ="${1:-x86}"
[ $# -gt 0 ] && shift
REPO="$(cd "$(dirname "$0")/../.." && pwd)"

case "$ARQ" in
    x86)   IMAGEN=lidar-humble:x86;   BASE=osrf/ros:humble-desktop; PLATAFORMA=linux/amd64
           WS="${LIDAR_WS:-$HOME/lidar_ws_humble}"; NOMBRE=lidar-humble ;;
    arm64) IMAGEN=lidar-humble:arm64; BASE=ros:humble-ros-base;     PLATAFORMA=linux/arm64
           WS="${LIDAR_WS:-$HOME/lidar_ws_arm64}";  NOMBRE=lidar-humble-arm64 ;;
    *) sed -n '/^# Cómo se usa/,/^# ATENCIÓN/p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac

if ! docker info >/dev/null 2>&1; then
    echo "ERROR: no se puede usar Docker (¿instalado? ¿usuario en el grupo docker?)."
    exit 1
fi

RECONSTRUIR=false
if [ "${1:-}" = "--reconstruir" ]; then RECONSTRUIR=true; shift; fi
if $RECONSTRUIR || ! docker image inspect "$IMAGEN" >/dev/null 2>&1; then
    echo "Construyendo la imagen $IMAGEN (base $BASE)..."
    docker build --platform "$PLATAFORMA" -t "$IMAGEN" \
        --build-arg BASE="$BASE" --build-arg UID="$(id -u)" --build-arg GID="$(id -g)" \
        "$REPO/config/docker/humble"
fi

mkdir -p "$WS"

# El daemon de "ros2" (el que acelera "ros2 topic list") escucha en un puerto
# local (11511 + ROS_DOMAIN_ID). Con --net=host, el contenedor encontraría el de
# Jazzy de la PC y fallaría con: ResponseError("unknown tag 'rclpy.type_hash.TypeHash'").
# Se lo detiene (se vuelve a abrir solo la próxima vez que se use ros2 en la PC).
for d in /opt/ros/*/; do
    distro="$(basename "$d")"
    [ "$distro" = humble ] && continue
    if [ -f "$d/setup.bash" ]; then
        bash -c "source '$d/setup.bash' >/dev/null 2>&1; ros2 daemon stop" >/dev/null 2>&1 || true
    fi
done
TTY=(-i); [ -t 0 ] && TTY=(-it)

# Si ya está abierto, entrar en el mismo contenedor.
if docker ps --format '{{.Names}}' | grep -qx "$NOMBRE"; then
    if [ $# -gt 0 ]; then
        exec docker exec "${TTY[@]}" "$NOMBRE" bash -lc "source /opt/ros/humble/setup.bash; $*"
    fi
    exec docker exec "${TTY[@]}" "$NOMBRE" bash
fi

EXTRA=()
[ -e /dev/ttyACM0 ] && EXTRA+=(--device /dev/ttyACM0 --group-add dialout)
if [ "$ARQ" = x86 ] && [ -n "${DISPLAY:-}" ]; then
    EXTRA+=(-e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix:ro)
fi
for v in ROS_DOMAIN_ID RMW_IMPLEMENTATION CYCLONEDDS_URI ROS_LOCALHOST_ONLY; do
    [ -n "${!v:-}" ] && EXTRA+=(-e "$v")
done

CMD=(bash)
MODO_RUN=("${TTY[@]}")
if [ "${1:-}" = "--fondo" ]; then
    MODO_RUN=(-d); CMD=(sleep infinity); shift
elif [ $# -gt 0 ]; then
    CMD=(bash -lc "source /opt/ros/humble/setup.bash; $*")
fi

exec docker run --rm "${MODO_RUN[@]}" --name "$NOMBRE" --platform "$PLATAFORMA" \
    --net=host --ipc=host -v /etc/localtime:/etc/localtime:ro \
    -v "$REPO":/home/unitree/LiDAR-RobotHumanoide \
    -v "$WS":/home/unitree/lidar_ws \
    -w /home/unitree/LiDAR-RobotHumanoide \
    "${EXTRA[@]}" "$IMAGEN" "${CMD[@]}"
