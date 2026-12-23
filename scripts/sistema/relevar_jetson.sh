#!/usr/bin/env bash
# =============================================================================
# relevar_jetson.sh — Relevamiento de la Jetson del robot Unitree R1 (PC2)
# -----------------------------------------------------------------------------
# Qué hace:
#   Muestra, SIN MODIFICAR NADA y SIN sudo, los datos de la Jetson que hacen
#   falta para instalar el LiDAR L2 y la navegación junto con lo que ya corre en
#   el robot (teleoperación del equipo de movilidad):
#     - sistema operativo, L4T/JetPack, modelo de la placa, modo de energía;
#     - distribuciones de ROS 2 en /opt/ros y paquetes que usa el proyecto;
#     - configuración de ROS 2 / DDS: RMW_IMPLEMENTATION, ROS_DOMAIN_ID,
#       ROS_LOCALHOST_ONLY, CYCLONEDDS_URI (en esta terminal y en ~/.bashrc);
#     - interfaces de red, rutas y vecinos de la red 192.168.123.x;
#     - SDK de Unitree: unitree_sdk2py (pip), unitree_sdk2 (C++), unitree_ros2;
#     - Docker, disco libre, RAM, CPU y servicios de Unitree.
#   Al final corre también scripts/sistema/relevar_sistema.sh (compiladores,
#   versiones generales), si está en la misma carpeta.
#
# Cómo se usa (en la Jetson, desde una terminal propia, la que se usa a diario,
# para que se vean las variables de ROS 2 que estén cargadas):
#   ./relevar_jetson.sh > relevamiento_jetson_$(date +%Y-%m-%d).txt 2>&1
#   (y enviar el archivo .txt). También se puede ver en pantalla: ./relevar_jetson.sh
#
#   Opcional: con ROS 2 cargado (source /opt/ros/<distro>/setup.bash), el
#   script lista además los nodos y tópicos visibles (tarda unos 10 s).
#   Para saltear esa parte: SIN_ROS2=1 ./relevar_jetson.sh
#
# Se puede copiar solo este archivo a la Jetson (scp); no depende de nada más.
# =============================================================================

export LC_ALL=C

titulo() { printf '\n== %s ==\n' "$1"; }
existe() { command -v "$1" >/dev/null 2>&1; }

# Versión instalada de un paquete apt, o "NO INSTALADO".
version_apt() {
    local v
    v=$(dpkg-query -W -f='${Status} ${Version}' "$1" 2>/dev/null | awk '/install ok installed/ {print $4}')
    printf '  %-44s %s\n' "$1" "${v:-NO INSTALADO}"
}

echo "Relevamiento de la Jetson — $(date '+%Y-%m-%d %H:%M') — host: $(hostname) — usuario: $(whoami)"

# -----------------------------------------------------------------------------
titulo "Sistema operativo y JetPack"
lsb_release -a 2>/dev/null || grep -E '^(PRETTY_NAME|VERSION_ID)' /etc/os-release
echo "Kernel: $(uname -r)  |  Arquitectura: $(uname -m)"
if [ -f /etc/nv_tegra_release ]; then
    echo "/etc/nv_tegra_release: $(head -n1 /etc/nv_tegra_release)"
else
    echo "/etc/nv_tegra_release: NO EXISTE (¿no es una Jetson?)"
fi
version_apt nvidia-jetpack
version_apt nvidia-l4t-core
version_apt nvidia-l4t-kernel

titulo "Modelo y energía"
if [ -r /proc/device-tree/model ]; then
    echo "Modelo: $(tr -d '\0' < /proc/device-tree/model)"
fi
if existe nvpmodel; then
    echo "Modo de energía (nvpmodel -q):"
    nvpmodel -q 2>&1 | sed 's/^/  /' | head -n 5
fi
existe tegrastats && echo "tegrastats: disponible (medir la carga con: tegrastats --interval 1000)"

titulo "Hardware"
lscpu | grep -E '^(Model name|CPU\(s\)|CPU max MHz)' | sed 's/  */ /g'
free -h
echo
echo "Disco:"
df -h / "$HOME" 2>/dev/null | awk 'NR==1 || !seen[$0]++'
echo
echo "Discos y particiones (para planificar el respaldo del NVMe):"
lsblk -e7 -o NAME,SIZE,TYPE,MOUNTPOINT,MODEL 2>/dev/null | sed 's/^/  /'

# -----------------------------------------------------------------------------
titulo "ROS 2 instalado"
if [ -d /opt/ros ]; then
    echo "Distribuciones en /opt/ros: $(ls /opt/ros | tr '\n' ' ')"
else
    echo "No hay ROS 2 en /opt/ros"
fi
echo "ROS_DISTRO en esta terminal: ${ROS_DISTRO:-(no cargado)}"
for distro in $(ls /opt/ros 2>/dev/null); do
    echo "Paquetes de ${distro} que usa el proyecto:"
    for p in desktop ros-base ros-core rmw-cyclonedds-cpp rmw-fastrtps-cpp cyclonedds \
             pcl-ros pcl-conversions rosbag2 rosbag2-storage-mcap \
             navigation2 nav2-bringup nav2-map-server pointcloud-to-laserscan \
             tf2-ros robot-state-publisher rviz2; do
        version_apt "ros-${distro}-${p}"
    done
    echo "  Cantidad total de paquetes ros-${distro}-*: $(dpkg -l "ros-${distro}-*" 2>/dev/null | grep -c '^ii')"
done
for p in python3-colcon-common-extensions python3-rosdep ros-dev-tools libpcl-dev libeigen3-dev; do
    version_apt "$p"
done
ls /etc/apt/sources.list.d/ 2>/dev/null | grep -i ros | sed 's/^/  repositorio apt: /'

# -----------------------------------------------------------------------------
titulo "Configuración de ROS 2 / DDS en esta terminal"
for v in RMW_IMPLEMENTATION ROS_DOMAIN_ID ROS_LOCALHOST_ONLY ROS_AUTOMATIC_DISCOVERY_RANGE \
         ROS_STATIC_PEERS CYCLONEDDS_URI FASTRTPS_DEFAULT_PROFILES_FILE AMENT_PREFIX_PATH; do
    printf '  %-32s %s\n' "$v" "${!v:-(sin definir)}"
done

titulo "Variables de ROS 2 / DDS en archivos de arranque"
# Las terminales nuevas cargan ~/.bashrc; los servicios, sus propios archivos.
for f in "$HOME/.bashrc" "$HOME/.profile" "$HOME/.bash_profile" /etc/environment /etc/bash.bashrc \
         /etc/profile.d/*.sh; do
    [ -f "$f" ] || continue
    lineas=$(grep -n -E 'ROS_|RMW_|CYCLONE|FASTRTPS|/opt/ros|setup\.(bash|sh)|unitree' "$f" 2>/dev/null)
    if [ -n "$lineas" ]; then
        echo "--- $f"
        echo "$lineas" | sed 's/^/  /'
    fi
done
echo
echo "Archivos de configuración de CycloneDDS encontrados (hasta 4 niveles en ~):"
find "$HOME" -maxdepth 4 \( -iname 'cyclonedds*.xml' -o -iname 'cyclone*.xml' \) 2>/dev/null | sed 's/^/  /'

# -----------------------------------------------------------------------------
titulo "Red"
ip -br addr
echo
echo "Rutas:"
ip route | sed 's/^/  /'
echo
echo "Equipos vistos recientemente en la red (ip neigh, no envía nada):"
ip neigh | sed 's/^/  /'
echo
echo "Placas inalámbricas: $(ls /sys/class/net | while read -r i; do [ -d /sys/class/net/$i/wireless ] && printf '%s ' "$i"; done)"
if existe nmcli; then
    echo
    echo "Perfiles de NetworkManager:"
    nmcli -t -f NAME,TYPE,DEVICE connection show 2>/dev/null | sed 's/^/  /'
fi
ls /etc/netplan/ 2>/dev/null | sed 's/^/  netplan: /'
echo
echo "Firewall (ufw): $(systemctl is-active ufw 2>/dev/null)"
echo "Puertos UDP en uso (6201 = datos del LiDAR):"
ss -lunp 2>/dev/null | awk 'NR==1 || /:620[0-9]|:7400|:7410/' | sed 's/^/  /'

# -----------------------------------------------------------------------------
titulo "SDK de Unitree"
echo "Python: $(python3 --version 2>&1)"
if existe pip3; then
    pip3 show unitree_sdk2py 2>/dev/null | grep -E '^(Name|Version|Location)' | sed 's/^/  /' \
        || echo "  unitree_sdk2py: NO INSTALADO (pip3)"
    pip3 show cyclonedds 2>/dev/null | grep -E '^(Name|Version)' | sed 's/^/  /' \
        || echo "  cyclonedds (Python): NO INSTALADO (pip3)"
fi
python3 - <<'EOF' 2>&1 | sed 's/^/  /'
try:
    import unitree_sdk2py, os
    print("import unitree_sdk2py: OK en", os.path.dirname(unitree_sdk2py.__file__))
    try:
        from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient  # noqa: F401
        print("unitree_sdk2py.r1.loco.r1_loco_client.LocoClient: OK")
    except Exception as e:
        print("LocoClient del R1: NO DISPONIBLE (%s)" % e)
except Exception as e:
    print("import unitree_sdk2py: FALLA (%s)" % e)
EOF
echo
echo "Carpetas de Unitree (hasta 3 niveles en ~, y /opt):"
find "$HOME" /opt -maxdepth 3 -type d \( -iname 'unitree_ros2' -o -iname 'unitree_sdk2*' \
     -o -iname 'unitree_sdk2_python' -o -iname 'xr_teleoperate' -o -iname 'teleimager' \
     -o -iname 'unitree_robotics' -o -iname 'cyclonedds*' \) 2>/dev/null | sed 's/^/  /'
for d in "$HOME/unitree_ros2" "$HOME/xr_teleoperate" "$HOME/unitree_sdk2" "$HOME/unitree_sdk2_python"; do
    if [ -d "$d/.git" ]; then
        echo "  $d: commit $(git -C "$d" rev-parse --short HEAD 2>/dev/null) ($(git -C "$d" log -1 --format=%cs 2>/dev/null))"
    fi
done
[ -f "$HOME/unitree_ros2/setup.sh" ] && { echo "--- ~/unitree_ros2/setup.sh"; sed 's/^/  /' "$HOME/unitree_ros2/setup.sh"; }

# -----------------------------------------------------------------------------
titulo "Docker"
if existe docker; then
    docker --version
    if docker info >/dev/null 2>&1; then
        echo "Imágenes:"
        docker images --format '  {{.Repository}}:{{.Tag}}  {{.Size}}' 2>/dev/null
        echo "Contenedores:"
        docker ps -a --format '  {{.Names}}  {{.Image}}  {{.Status}}' 2>/dev/null
    else
        echo "  (el usuario $(whoami) no puede usar docker sin sudo)"
    fi
    version_apt nvidia-container-toolkit
else
    echo "Docker: NO INSTALADO"
fi

# -----------------------------------------------------------------------------
titulo "Servicios y procesos (Unitree, teleoperación, ROS)"
systemctl list-units --type=service --state=running 2>/dev/null \
    | grep -i -E 'unitree|tele|xr|ros|video|ai_|robot|docker' | sed 's/^/  /'
echo
echo "Procesos relacionados (ps):"
ps -eo pid,user,%cpu,%mem,args --sort=-%cpu 2>/dev/null \
    | grep -i -E 'ros2|_node|teleop|teleimager|unitree|python3' | grep -v -E 'grep|relevar_jetson' \
    | head -n 20 | cut -c1-150 | sed 's/^/  /'
echo
echo "Carga del sistema: $(cat /proc/loadavg)"

# -----------------------------------------------------------------------------
if [ -z "${SIN_ROS2:-}" ] && existe ros2; then
    titulo "Nodos y tópicos de ROS 2 visibles (con la configuración de esta terminal)"
    echo "Nodos:"
    timeout 10 ros2 node list --no-daemon 2>&1 | head -n 40 | sed 's/^/  /'
    echo "Tópicos:"
    timeout 10 ros2 topic list --no-daemon 2>&1 | head -n 60 | sed 's/^/  /'
fi

# -----------------------------------------------------------------------------
RELEVAR_SISTEMA="$(dirname "$0")/relevar_sistema.sh"
if [ -f "$RELEVAR_SISTEMA" ]; then
    titulo "Relevamiento general (relevar_sistema.sh)"
    bash "$RELEVAR_SISTEMA"
fi

echo
echo "Fin del relevamiento."
