# Paso R02 — Instalación: Nav2, Gazebo y archivos del proyecto

## Objetivo

Dejar instalado, en una PC con Ubuntu 24.04 + ROS 2 Jazzy, todo lo que usan los pasos R03 a R06:
Nav2 (navegación), `pointcloud_to_laserscan`, Gazebo Harmonic (simulación) y su puente con ROS 2.

En el **robot** (Jetson con Ubuntu 22.04 + **ROS 2 Humble**) se instala la lista de la sección 5:
lo mismo en su versión de Humble, **sin Gazebo**. En la PC, Humble se prueba en un contenedor (R07).

## Requisitos

- La primera etapa completa: pasos 00 a 07 (`docs/pasos/`). En particular, Point-LIO compilado en
  `~/lidar_ws/point_lio_ws` (paso 05) y al menos un mapa con `mapa_2d.yaml` y
  `trayectoria_limpia.csv` (paso 07).
- Conexión a internet.
- Unos 1,5 GB libres en disco para los paquetes.

## 1. Paquetes

```bash
sudo apt update
sudo apt install -y ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
    ros-jazzy-pointcloud-to-laserscan \
    ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge \
    python3-matplotlib python3-scipy python3-pil
```

| Paquete | Para qué |
|---|---|
| `ros-jazzy-navigation2` | Nav2 completo: AMCL (localización), costmaps, planificador NavFn, controlador MPPI, `collision_monitor`, comportamientos de recuperación, `nav2_simple_commander` |
| `ros-jazzy-nav2-bringup` | El archivo de parámetros de referencia (`nav2_params.yaml`) del que sale `config/navegacion/nav2_lidar.yaml` |
| `ros-jazzy-pointcloud-to-laserscan` | Convierte la nube 3D en un barrido 2D para AMCL |
| `ros-jazzy-ros-gz-sim`, `ros-jazzy-ros-gz-bridge` | Gazebo Harmonic (lo instalan como dependencia) y el puente de tópicos con ROS 2 |
| `python3-matplotlib` | La figura de la prueba automática en simulación |

Versiones de referencia: `docs/versiones.md`, sección "Etapa del robot".

!!! nota "En la PC del laboratorio"
    Nav2 y Gazebo ya estaban instalados; el 2026-11-20 solo se instaló
    `ros-jazzy-pointcloud-to-laserscan` (2.0.2-3noble.20261105.112224).

## 2. Verificación de la instalación

```bash
source /opt/ros/jazzy/setup.bash
for p in nav2_amcl pointcloud_to_laserscan ros_gz_sim ros_gz_bridge nav2_mppi_controller; do
    echo "$p: $(ros2 pkg prefix $p)"
done
gz sim --version
python3 -c "import nav2_simple_commander, matplotlib, scipy; print('python ok')"
```

**Salida esperada:**

```text
nav2_amcl: /opt/ros/jazzy
pointcloud_to_laserscan: /opt/ros/jazzy
ros_gz_sim: /opt/ros/jazzy
ros_gz_bridge: /opt/ros/jazzy
nav2_mppi_controller: /opt/ros/jazzy
Gazebo Sim, version 8.15.0
python ok
```

Si falta un paquete, `ros2 pkg prefix` responde `Package not found` (salida obtenida el 2026-11-20).

## 3. Archivos del proyecto que se usan

No hay que compilar nada nuevo: los nodos propios son scripts de Python y los lanzamientos se
ejecutan con `ros2 launch <archivo>`.

| Archivo | Qué es |
|---|---|
| `scripts/navegacion/navegacion.launch.py` | Lanzamiento principal (modos `localizacion`, `navegacion`, `obstaculos`) |
| `scripts/navegacion/base_nivelada.py` | Odometría del robot desde Point-LIO (R00, sección 2) |
| `scripts/navegacion/filtro_cuerpo.py` | Quita de la nube los puntos del propio robot |
| `scripts/navegacion/probar_con_grabacion.sh` | Prueba de los objetivos 1 y 2 con una grabación |
| `scripts/navegacion/evaluar_localizacion.py`, `evaluar_obstaculos.py` | Evaluadores de esas pruebas |
| `scripts/navegacion/puente_cmd_vel_r1.py` | Puente hacia la marcha del R1 (R06) |
| `config/navegacion/nav2_lidar.yaml` | Parámetros de Nav2 (encabezado: original y cambios) |
| `config/navegacion/montaje_mano.yaml`, `montaje_robot.yaml` | Montaje del sensor y caja del cuerpo |
| `config/navegacion/navegacion.rviz`, `obstaculos.rviz` | Vistas de RViz |
| `scripts/simulacion/*`, `config/simulacion/*` | Simulación (R05) |

## 4. Entorno de cada terminal

Cada terminal que lance algo de esta etapa necesita (en la PC, `$ROS_DISTRO` es `jazzy`; en la
Jetson o en el contenedor de R07, `humble`):

```bash
source /opt/ros/$ROS_DISTRO/setup.bash     # o /opt/ros/jazzy/... y /opt/ros/humble/... escrito a mano
source ~/lidar_ws/point_lio_ws/install/setup.bash      # Point-LIO (no hace falta en la simulación)
cd ~/Documentos/LiDAR-RobotHumanoide
```

En la Jetson, en lugar de esas líneas, `source ~/LiDAR-RobotHumanoide/config/robot/entorno_ros_robot.sh`
(carga Humble, el driver y Point-LIO, y fija el entorno compartido con el equipo de movilidad: R01,
4.7).

## 5. Paquetes de Humble para la Jetson (sin Gazebo)

Lista para la Jetson del R1 (Ubuntu 22.04 + Humble). Es la misma que tiene la imagen de prueba
`config/docker/humble/Dockerfile` (R07), con la que se probó todo. **En la Jetson: pedir permiso,
coordinar con el equipo de movilidad, instalar solo lo que falte (`relevar_jetson.sh` lo muestra) y
no hacer `apt upgrade`.**

```bash
# Driver, grabación y Point-LIO (fase 1: grabar)
sudo apt install -y ros-humble-pcl-ros ros-humble-pcl-conversions libpcl-dev libeigen3-dev \
    ros-humble-rosbag2 ros-humble-rosbag2-storage-mcap ros-humble-rmw-cyclonedds-cpp \
    libssl-dev python3-colcon-common-extensions python3-numpy python3-yaml tmux
# Navegación (fase 2: objetivos 1 y 2)
sudo apt install -y ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-pointcloud-to-laserscan \
    python3-scipy
```

| Paquete | Para qué | En Jazzy (PC) |
|---|---|---|
| `ros-humble-pcl-ros`, `ros-humble-pcl-conversions`, `libpcl-dev`, `libeigen3-dev` | Driver del L2 y Point-LIO | Igual (paso 00) |
| `ros-humble-rosbag2`, `ros-humble-rosbag2-storage-mcap` | Grabación en formato MCAP (`grabar_lidar.sh`) | MCAP viene con `ros-jazzy-desktop` |
| `ros-humble-rmw-cyclonedds-cpp` | DDS del proyecto en el robot (R01, 4.7) | No se usa en la PC |
| `libssl-dev` | Compilar Point-LIO (sin él: `Could NOT find OpenSSL`, R07, 8) | Ya instalado |
| `ros-humble-navigation2`, `ros-humble-nav2-bringup` | Nav2: AMCL, costmaps, NavFn, MPPI, `collision_monitor`, comportamientos; el `nav2_params.yaml` de referencia de `nav2_lidar_humble.yaml` | Igual, versión 1.3 |
| `ros-humble-pointcloud-to-laserscan` | Barrido 2D nivelado para AMCL | Igual |
| `python3-scipy`, `python3-numpy`, `python3-yaml` | Scripts del proyecto | Igual |
| — (no se instala) | Gazebo y `ros_gz`: la simulación queda en la PC con Jazzy (R05) | `ros-jazzy-ros-gz-*` |
| `unitree_sdk2_python` (pip, A VERIFICAR) | Puente R06 con el robot real | No se usa en la PC (`--simular`) |

Versiones de referencia (las de la imagen de prueba, 2026-12-23): `docs/versiones.md`, sección
"Humble en la PC". Las de la Jetson se registran al relevarla.

## Verificación final

- [ ] `ros2 pkg prefix` encuentra los cinco paquetes de la sección 2.
- [ ] `gz sim --version` responde 8.x (Harmonic).
- [ ] `ros2 launch scripts/navegacion/navegacion.launch.py --show-args` lista los argumentos.

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `Package 'pointcloud_to_laserscan' not found` al lanzar | Falta el paquete | Sección 1 |
| `Package 'point_lio' not found` | No se cargó el entorno de Point-LIO | `source ~/lidar_ws/point_lio_ws/install/setup.bash` |
| `sudo` pide contraseña y no se puede escribir (sesión sin terminal) | Asistente o script sin terminal interactiva | Ejecutar el `apt install` a mano en una terminal |
