# =============================================================================
# entorno_ros_robot.sh — Entorno de ROS 2 para el LiDAR y la navegación en el R1
# -----------------------------------------------------------------------------
# Qué hace (se carga con "source", no se ejecuta):
#   1. Carga ROS 2 (Humble en la Jetson; la distribución que haya en /opt/ros).
#   2. Fija el middleware y el aislamiento de los nodos del proyecto, para
#      convivir en la Jetson con los nodos del equipo de movilidad
#      (teleoperación XR) y con el DDS de Unitree (dominio 0):
#        RMW_IMPLEMENTATION = rmw_cyclonedds_cpp   (el DDS que usa Unitree)
#        ROS_DOMAIN_ID      = 1                    (los de Unitree están en el 0)
#      y, según el modo:
#        local  Fase 1 (solo grabar): ningún dato sale de la Jetson.
#               Humble: ROS_LOCALHOST_ONLY=1. Jazzy: ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST.
#        red    Ver en vivo desde la PC del LiDAR o hablar con otra máquina:
#               CycloneDDS limitado a la interfaz cableada del robot (ROBOT_IFACE).
#               La PC tiene que cargar este mismo archivo con "red" y su interfaz
#               (y usar Humble: Jazzy y Humble no se comunican de forma confiable).
#   3. Carga los espacios de trabajo del driver y de Point-LIO, si existen.
#   4. Agrega a PYTHONPATH el SDK de Unitree (unitree_sdk2_python), si existe, para
#      el puente R06 en modo real.
#
#   TODOS LOS VALORES SON "A ACORDAR CON EL EQUIPO DE MOVILIDAD" (ver
#   docs/robot/pasos/01_lidar_en_el_robot.md, sección "Convivencia con la
#   teleoperación"). Si el equipo de movilidad usa otro RMW u otro dominio, cambiar
#   acá y en ningún otro lado.
#
# Cómo se usa (en cada terminal, o al final de ~/.bashrc de una terminal propia):
#   source ~/LiDAR-RobotHumanoide/config/robot/entorno_ros_robot.sh            # modo local
#   source ~/LiDAR-RobotHumanoide/config/robot/entorno_ros_robot.sh red        # modo red
#   ROBOT_IFACE=eth0 source .../entorno_ros_robot.sh red     # otra interfaz
#   DOMINIO_LIDAR=7  source .../entorno_ros_robot.sh         # otro dominio acordado
#
#   En la PC (contenedor Humble), modo red con su placa cableada:
#   ROBOT_IFACE=eno1 source config/robot/entorno_ros_robot.sh red
#
#   Para ver qué quedó: entorno_ros_robot_mostrar
# =============================================================================

# Valores A ACORDAR con el equipo de movilidad. Se pueden pisar desde afuera.
_MODO="${1:-local}"
# No se respeta un ROS_DOMAIN_ID previo a propósito (el de ~/.bashrc de la Jetson
# puede ser el 0 de Unitree): para otro dominio, usar DOMINIO_LIDAR.
export ROS_DOMAIN_ID="${DOMINIO_LIDAR:-1}"
ROBOT_IFACE="${ROBOT_IFACE:-eth10}"     # interfaz con 192.168.123.164 (A VERIFICAR: eth10 según un issue del R1)
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# 1. ROS 2
_DISTRO="${ROS_DISTRO:-$(ls /opt/ros 2>/dev/null | head -n1)}"
if [ -z "$_DISTRO" ] || [ ! -f "/opt/ros/$_DISTRO/setup.bash" ]; then
    echo "entorno_ros_robot: ERROR, no hay ROS 2 en /opt/ros" >&2
    return 1 2>/dev/null || exit 1
fi
# shellcheck disable=SC1090
source "/opt/ros/$_DISTRO/setup.bash"

# 2. Aislamiento
unset ROS_LOCALHOST_ONLY ROS_AUTOMATIC_DISCOVERY_RANGE CYCLONEDDS_URI
case "$_MODO" in
    local)
        if [ "$_DISTRO" = "humble" ] || [ "$_DISTRO" = "foxy" ]; then
            export ROS_LOCALHOST_ONLY=1
        else
            export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
        fi
        ;;
    red)
        if [ ! -d "/sys/class/net/$ROBOT_IFACE" ]; then
            echo "entorno_ros_robot: AVISO, no existe la interfaz '$ROBOT_IFACE' (indicar ROBOT_IFACE=...)." >&2
        fi
        export CYCLONEDDS_URI="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"$ROBOT_IFACE\" priority=\"default\" multicast=\"default\"/></Interfaces></General></Domain></CycloneDDS>"
        ;;
    *)
        echo "entorno_ros_robot: modo '$_MODO' desconocido (local | red)" >&2
        return 1 2>/dev/null || exit 1
        ;;
esac

# 3. Espacios de trabajo del proyecto (si están compilados)
for _ws in "$HOME/lidar_ws/unilidar_sdk2/unitree_lidar_ros2/install" "$HOME/lidar_ws/point_lio_ws/install"; do
    # shellcheck disable=SC1091
    [ -f "$_ws/setup.bash" ] && source "$_ws/setup.bash"
done

# 4. SDK de Unitree para el puente R06 (modo real). Se usa desde su código fuente:
#    la instalación con "pip install ." no incluye unitree_sdk2py.r1 (le falta un
#    __init__.py; ver docs/robot/pasos/06_puente_robot.md). Otra ubicación: UNITREE_SDK2PY=...
for _sdk in "${UNITREE_SDK2PY:-}" "$HOME/lidar_ws/unitree_sdk2_python" "$HOME/unitree_sdk2_python"; do
    if [ -n "$_sdk" ] && [ -d "$_sdk/unitree_sdk2py/r1" ]; then
        case ":${PYTHONPATH:-}:" in *":$_sdk:"*) ;; *) export PYTHONPATH="$_sdk${PYTHONPATH:+:$PYTHONPATH}" ;; esac
        break
    fi
done

entorno_ros_robot_mostrar() {
    echo "ROS_DISTRO=$ROS_DISTRO  RMW_IMPLEMENTATION=$RMW_IMPLEMENTATION  ROS_DOMAIN_ID=$ROS_DOMAIN_ID"
    echo "ROS_LOCALHOST_ONLY=${ROS_LOCALHOST_ONLY:-}  ROS_AUTOMATIC_DISCOVERY_RANGE=${ROS_AUTOMATIC_DISCOVERY_RANGE:-}"
    echo "CYCLONEDDS_URI=${CYCLONEDDS_URI:-}"
    echo "SDK de Unitree: $(python3 -c 'import unitree_sdk2py, os; print(os.path.dirname(unitree_sdk2py.__file__))' 2>/dev/null || echo 'no encontrado')"
}
echo "entorno_ros_robot: $_DISTRO, modo $_MODO, dominio $ROS_DOMAIN_ID, $RMW_IMPLEMENTATION" \
     "$( [ "$_MODO" = red ] && echo "por $ROBOT_IFACE" )"
unset _MODO _DISTRO _ws _sdk
