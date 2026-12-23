# Versiones de software, repositorios y firmware

Registrar todo lo que se instale o clone, para que la implementación sea reproducible.
Los datos de la PC se obtienen con `./scripts/sistema/relevar_sistema.sh`.

## PC de implementación

Relevada el 2026-11-06 (host `eze-laptop`).

| Elemento | Versión | Cómo se obtuvo |
|---|---|---|
| Ubuntu | 24.04.5 LTS (noble) | `lsb_release -a` |
| Kernel | 7.0.0-42-generic (x86_64) | `uname -r` |
| CPU / RAM | AMD Ryzen 5 4600H (12 hilos) / 22 GiB | `lscpu`, `free -h` |
| Disco (`/home`) | 57 GB, 39 GB libres | `df -h ~` |
| ROS 2 | Jazzy — `ros-jazzy-desktop` 0.11.0-1noble.20261006.040109 | `dpkg -l` |
| RViz 2 | `ros-jazzy-rviz2` 14.1.24-1noble.20260915.204213 | `dpkg -l` |
| colcon | `python3-colcon-common-extensions` 0.3.0-100 | `dpkg -l` |
| Compilador | gcc / g++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1) | `gcc --version` |
| CMake | 3.28.3 | `cmake --version` |
| Python | 3.12.3 | `python3 --version` |
| git | 2.43.0 | `git --version` |

### Red de la PC

| Interfaz | Uso | Dirección (2026-11-06) |
|---|---|---|
| `eno1` | Ethernet libre → **LiDAR** | sin configurar, sin cable |
| `wlp4s0` | Wi-Fi (internet) | `192.168.20.161/24` → **no choca** con la red de fábrica del L2 (`192.168.1.x`) |

Firewall `ufw`: **activo** (habrá que abrir el puerto UDP 6201 en el paso 01).

## Sensor

| Elemento | Versión | Cómo se obtuvo |
|---|---|---|
| Hardware del L2 | 2.2.1.1 | salida de `example_lidar_udp` (2026-11-12) |
| Firmware del L2 | 2.8.11.1 | salida de `example_lidar_udp` (2026-11-12) |
| Versión que informa la librería del SDK | 2.0.9 | salida de `example_lidar_udp` (repositorio en v2.0.10) |
| MAC del sensor | `0c:29:ab:7c:00:01` | `ip neigh show dev eno1` |
| Modo de trabajo | 0 (Ethernet, fábrica) | 2026-11-12 |

## Repositorios de terceros

| Repositorio | URL | Commit | Fecha de clonado |
|---|---|---|---|
| unilidar_sdk2 | https://github.com/unitreerobotics/unilidar_sdk2 | `0e3c51f512e6b8ff60b8c32f160b412cb48445c2` (tag `v2.0.10`, 2025-03-10; idéntico al `.zip` de la página de Unitree) | 2026-11-06, en `~/lidar_ws/unilidar_sdk2` |

> El driver ROS 2 de `unilidar_sdk2` (`unitree_lidar_ros2`, versión de paquete 0.0.0) compila sin
> cambios en Jazzy (verificado 2026-11-12).
| point_lio_ros2 | https://github.com/dfloreaa/point_lio_ros2 | `a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7` (2025-08-14, rama `main`) | 2026-11-12, en `~/lidar_ws/point_lio_ws/src/point_lio_ros2` |

> Point-LIO (`point_lio`) compila sin cambios en Jazzy (verificado 2026-11-12).

## Paquetes apt

Lista completa de lo que se instala en una Ubuntu 24.04 limpia siguiendo el paso 00. La columna
"Versión de referencia" es la que tiene la PC del laboratorio; sirve para reproducir el entorno si en
el futuro una versión nueva rompe algo.

> La PC del laboratorio ya tenía instalada parte de este software antes del proyecto (incluido ROS 2,
> agregado con el método anterior de `ros2.list` + llavero, sin `ros2-apt-source`). La documentación
> se escribe igual **como si se partiera de cero**.

| Paquete | Versión de referencia | Para qué | Paso |
|---|---|---|---|
| `build-essential` | 12.10ubuntu1 | Compiladores C/C++ | 00 |
| `cmake` | 3.28.3-1build7 | Compilación del SDK y paquetes ROS 2 | 00 |
| `git` | 1:2.43.0-1ubuntu7.4 | Repositorios | 00 |
| `curl` | 8.5.0-2ubuntu10.16 | Descargas | 00 |
| `tcpdump` | 4.99.4-3ubuntu4.24.04.1 | Diagnóstico de red del LiDAR | 00 |
| `tmux` | 3.4-1ubuntu0.2 (instalado 2026-11-06) | Procesos largos por SSH | 00 |
| `software-properties-common` | 0.99.49.4 | `add-apt-repository` | 00 |
| `ros2-apt-source` | no usado en la PC del laboratorio (método anterior) | Repositorio de ROS 2 | 00 |
| `ros-jazzy-desktop` | 0.11.0-1noble.20261006.040109 | ROS 2 Jazzy + RViz | 00 |
| `ros-dev-tools` | 1.0.3 (instalado 2026-11-06) | colcon, rosdep, vcstool | 00 |
| `python3-colcon-common-extensions` | 0.3.0-100 | Compilar espacios de trabajo ROS 2 | 00 |
| `python3-vcstool` | 0.3.0-1 (instalado 2026-11-06, con `ros-dev-tools`) | Descarga de varios repositorios | 00 |
| `python3-rosdep` | 0.27.0-1 (instalado 2026-11-06, con `ros-dev-tools`) | Dependencias de paquetes ROS 2 | 00 |
| `ros-jazzy-pcl-ros` | 2.6.5-1noble.20260916.065720 (instalado 2026-11-06) | Driver ROS 2 del L2 | 00 |
| `ros-jazzy-rosbag2` | 0.26.11-1noble.20261006.034645 (viene con `ros-jazzy-desktop`) | Grabación (`ros2 bag`) | 04 |
| `ros-jazzy-rosbag2-storage-mcap` | 0.26.11-1noble.20260911.143733 (viene con `ros-jazzy-desktop`) | Formato MCAP de las grabaciones | 04 |
| `ros-jazzy-pcl-conversions` | 2.6.5-1noble.20260912.165932 | Driver ROS 2 del L2 | 00 |
| `libpcl-dev` | 1.14.0+dfsg-1 | Driver del L2 / Point-LIO | 00 |
| `libeigen3-dev` | 3.4.0-4build0.1 | Driver del L2 / Point-LIO | 00 |
| `gh` | 2.45.0-1ubuntu0.3 (instalado 2026-11-06) | Autenticación con GitHub (opcional) | 00 |
| `python3-numpy` | 1:1.26.4+ds-6ubuntu1 | Scripts de Python (nubes, grillas) | 00, 07 |
| `python3-scipy` | 1.11.4-6build1 | Vecinos más cercanos y morfología (limpieza y mapa 2D) | 07 |
| `python3-pil` | 10.2.0-1ubuntu1.4 | PNG del mapa 2D | 07 |
| `ros-jazzy-nav2-map-server` | 1.3.13-1noble.20260921.024942 | Cargar el mapa 2D (`map_server`) | 07 |
| `ros-jazzy-nav2-util` | 1.3.13-1noble.20260921.024419 | `lifecycle_bringup` (activar el servidor de mapas) | 07 |
| `weasyprint` | 61.1-1 (instalado 2026-11-13) | Generar el PDF | 08 |
| `python3-markdown` | 3.5.2-1 (instalado 2026-11-13) | Capítulos del PDF en Markdown | 08 |
| `fonts-open-sans` | 1.11-2 | Tipografía del PDF | 08 |

## Etapa del robot: navegación y simulación (docs/robot/)

Paquetes que agrega el paso R02 (`docs/robot/pasos/02_instalacion_navegacion.md`), sobre lo
anterior. Versiones de la PC del laboratorio (2026-11-20).

| Paquete | Versión de referencia | Para qué | Paso |
|---|---|---|---|
| `ros-jazzy-navigation2` | 1.3.13-1noble.20260921.033624 | Nav2 completo (AMCL, costmaps, planificador, MPPI, collision_monitor, behaviors) | R02 |
| `ros-jazzy-nav2-bringup` | 1.3.13-1noble.20261006.042503 | Parámetros de referencia `nav2_params.yaml` | R02 |
| `ros-jazzy-nav2-simple-commander` | 1.3.13-1noble.20260921.030016 (con `navigation2`) | Prueba automática en la simulación | R05 |
| `ros-jazzy-pointcloud-to-laserscan` | 2.0.2-3noble.20261105.112224 (instalado 2026-11-20) | Barrido 2D nivelado para AMCL | R02 |
| `ros-jazzy-ros-gz-sim` | 1.0.24-1noble.20261006.035056 | Gazebo desde ROS 2 (`create`) | R02, R05 |
| `ros-jazzy-ros-gz-bridge` | 1.0.24-1noble.20260920.234644 | Puente de tópicos Gazebo ↔ ROS 2 | R02, R05 |
| `ros-jazzy-gz-sim-vendor` | 0.0.13-1noble.20260905.073557 (Gazebo Sim 8.15.0, Harmonic) | Simulador | R05 |
| `python3-matplotlib` | 3.6.3-1ubuntu5 | Figura del recorrido de la prueba en simulación | R05 |

> En la PC del laboratorio, Nav2 y Gazebo ya estaban instalados antes de esta etapa; solo se
> instaló `ros-jazzy-pointcloud-to-laserscan` (2026-11-20). El meta-paquete `ros-jazzy-ros-gz`
> (candidato 1.0.25) no está instalado: alcanzan `ros-gz-sim` y `ros-gz-bridge`.

## Humble en la PC: contenedor que reproduce la Jetson (docs/robot/pasos/07_humble_en_la_pc.md)

Agregado el 2026-12-23. La Jetson del R1 tiene Ubuntu 22.04 + ROS 2 Humble (informado por el equipo
de movilidad, 2026-12-04; JetPack/L4T **A VERIFICAR** con `relevar_jetson.sh`). En la PC, Humble
corre en un contenedor; Jazzy sigue siendo el sistema de la PC.

### Herramientas en la PC

| Paquete | Versión | Para qué |
|---|---|---|
| `docker.io` | 29.1.3-0ubuntu3~24.04.2 (instalado 2026-12-23) | Contenedores Humble (x86 y aarch64) |
| `qemu-user-static` | 1:8.2.2+ds-0ubuntu1.20 (instalado 2026-12-23) | Emular aarch64 (compilación para la Jetson) |
| `binfmt-support` | 2.2.2-7 (instalado 2026-12-23) | Registro de QEMU para ejecutar binarios aarch64 |

### Imágenes de Docker

| Imagen | Digest | Uso |
|---|---|---|
| `osrf/ros:humble-desktop` (amd64) | `sha256:262bea8c4fc5b9aa5a1d44c4fabd880073b5c724ca07fd87f3aa1a4406e978b3` (descargada 2026-12-23) | Base de `lidar-humble:x86` |
| `ros:humble-ros-base` (arm64) | `sha256:c9216ad36f6d7c69994cb192df28f6d325766dc2e0851f0c2809f438d7e5c221` (descargada 2026-12-23) | Base de `lidar-humble:arm64`  (**borrada** el 2026-12-23, junto con `lidar-humble:arm64`, después de validar la compilación) |

Receta: `config/docker/humble/Dockerfile`. Imágenes propias: `lidar-humble:x86` y
`lidar-humble:arm64` (no se publican; se construyen con `scripts/sistema/contenedor_humble.sh`).

### Paquetes de Humble en la imagen x86 (2026-12-23)

| Paquete | Versión |
|---|---|
| Ubuntu | 22.04 (jammy) |
| Python | 3.10.12 |
| gcc / cmake | 11.2.0 / 3.22.1 |
| `ros-humble-desktop` | 0.10.0-1jammy.20261123.221435 |
| `ros-humble-rclcpp` | 16.0.23-1jammy.20261110.085103 |
| `ros-humble-pcl-ros` | 2.4.5-2jammy.20261110.105658 |
| `libpcl-dev` | 1.12.1+dfsg-3build1 |
| `ros-humble-rosbag2` / `-storage-mcap` | 0.15.17-1jammy.20261110.133901 / 0.15.17-1jammy.20261110.121520 |
| `ros-humble-navigation2` | 1.1.20-1jammy.20261123.222744 |
| `ros-humble-pointcloud-to-laserscan` | 2.0.1-3jammy.20261110.105208 |
| `ros-humble-nav2-bringup` | 1.1.20-1jammy.20261123.224650 (de su `nav2_params.yaml` sale `config/navegacion/nav2_lidar_humble.yaml`) |
| `ros-humble-nav2-mppi-controller` / `-collision-monitor` | 1.1.20-1jammy.20261110.121109 / 1.1.20-1jammy.20261110.115023 |
| `ros-humble-rmw-cyclonedds-cpp` | 1.3.6-1jammy.20261105.210505 |
| NumPy / SciPy / PyYAML / Pillow | 1.21.5 / 1.8.0 / 5.4.1 / 9.0.1 |

### Espacios de trabajo de Humble en la PC

Mismos commits que `~/lidar_ws` (tabla "Repositorios de terceros"), clonados el 2026-12-23 en
carpetas aparte para no pisar las compilaciones de Jazzy:

| Carpeta en la PC | Se ve en el contenedor como | Contenido |
|---|---|---|
| `~/lidar_ws_humble` | `~/lidar_ws` (x86) | `unilidar_sdk2` @ `0e3c51f`, `point_lio_ws/src/point_lio_ros2` @ `a8e2d0d` |
| `~/lidar_ws_arm64` | `~/lidar_ws` (aarch64) | Copia de los mismos fuentes, para la compilación emulada |

> El driver ROS 2 del L2, las herramientas de `scripts/sensor/` y Point-LIO compilan sin cambios en
> Humble x86 (2026-12-23).

### Compilación para aarch64 (QEMU, imagen `lidar-humble:arm64`, 2026-12-23)

| Elemento | Versión / resultado |
|---|---|
| Imagen | `ros:humble-ros-base` arm64 + paquetes de `config/docker/humble/Dockerfile` (incluye `libssl-dev` 3.0.2-0ubuntu1.31) |
| Python / gcc | 3.10.12 / 11.4.0 |
| Driver del L2 | Compila sin cambios (2 min 51 s emulado), con `lib/aarch64/libunilidar_sdk2.a` |
| Herramientas de `scripts/sensor/` | Compilan sin cambios (37 s emulado) |
| Point-LIO | Compila (7 min 49 s emulado, `MP_PROC_NUM=1`) con rutas de OpenSSL y FLANN explícitas por una rareza de CMake bajo QEMU (R07, 8.3) |

### SDK de Unitree en el contenedor Humble (2026-12-23, R06 sección 3)

| Componente | Versión | Dónde |
|---|---|---|
| `unitree_sdk2_python` | commit `814556d15970dd2ecf1c9984e845ca02ab07e206` (2026-09-21), paquete 1.0.1 | `~/lidar_ws_humble/unitree_sdk2_python` (se usa desde el código fuente, por `PYTHONPATH`) |
| `cyclonedds` (Python), rueda de PyPI | 0.10.2 (trae `libddsc-62ba48e6.so.0.11.0` propia) | `~/lidar_ws_humble/python_usuario` (`PYTHONUSERBASE`) |
| `cyclonedds` (Python), compilado contra la CycloneDDS de ROS | 0.10.2 sobre `ros-humble-cyclonedds` 0.10.5 | `~/lidar_ws_humble/python_usuario_fuente` (prueba del caso de la Jetson: no hay rueda aarch64) |
