# Paso R07 — Probar en la PC, con ROS 2 Humble, lo que va a correr en el robot

## Objetivo

La Jetson del R1 tiene **Ubuntu 22.04 + ROS 2 Humble**, y la PC del proyecto, **Ubuntu 24.04 +
Jazzy**. Todo lo que corra en el robot (o hable en vivo con él) va en Humble. Este paso deja
**compilado y probado en Humble, sin el robot**, todo lo que después se instala en la Jetson, para
que el día del robot solo falte la validación física:

- un **contenedor Docker** con Humble en la PC (x86), con los mismos paquetes que va a tener la
  Jetson;
- el driver del L2, las herramientas del sensor, la grabación, Point-LIO y la navegación,
  compilados y probados con grabaciones reales dentro de ese contenedor;
- la **compilación para aarch64** (la arquitectura de la Jetson), emulada con QEMU (sección 8).

La PC sigue con Jazzy para la primera etapa (sensor, grabación, mapas) y para la simulación con
Gazebo Harmonic (R05): **nada de eso cambia**.

!!! concepto "¿Qué es un contenedor?"
    Un contenedor Docker es un "Ubuntu dentro de la PC": tiene sus propios programas y librerías
    (acá, Ubuntu 22.04 + Humble) pero usa el núcleo, la red y las carpetas que se le indican de la
    PC. Se crea a partir de una **imagen** (la receta está en `config/docker/humble/Dockerfile`).
    Al cerrarlo, lo que se instaló adentro se pierde, pero lo que se escribió en las carpetas
    montadas (el repositorio, el espacio de trabajo) queda en la PC.

!!! importante "Por qué Humble y no Jazzy en el robot"
    Jazzy necesita Ubuntu 24.04 y no se puede instalar en la Jetson (22.04). ROS 2 no soporta
    oficialmente la comunicación en vivo entre Jazzy y Humble (cambió el descubrimiento: Jazzy
    anuncia *hashes* de tipos que Humble no conoce). Por eso todo lo que hable en vivo con el robot
    también tiene que ser Humble: en la PC, con este contenedor. Las **grabaciones** sí se pueden
    pasar de una distribución a la otra (sección 5).

## Requisitos

- La primera etapa en la PC (pasos 00–07), con las grabaciones en `bags/`.
- Unos 10 GB libres en `/` (imágenes de Docker en `/var/lib/docker`): 4,8 GB la imagen x86 y
  unos 2,5 GB la de aarch64. Unos 1,5 GB en `/home` para los espacios de trabajo.
- Internet (descarga de imágenes y repositorios).

## 1. Instalar Docker y QEMU (una sola vez)

Comandos con `sudo` (instalación de paquetes y cambio de grupo del usuario). Se usan los paquetes de
Ubuntu (`docker.io`), no los del sitio de Docker.

```bash
sudo apt update
sudo apt install -y docker.io qemu-user-static binfmt-support
sudo usermod -aG docker $USER
```

- `docker.io`: Docker (29.1.3 en la PC del laboratorio, 2026-12-23).
- `qemu-user-static` y `binfmt-support`: permiten ejecutar programas de aarch64 en la PC
  (sección 8). Al instalarlos queda registrado `/proc/sys/fs/binfmt_misc/qemu-aarch64`.
- `usermod -aG docker`: permite usar `docker` sin `sudo`. **Ojo:** equivale a dar acceso de
  administrador sobre la PC. Hace efecto al **cerrar la sesión y volver a entrar**; mientras tanto,
  en una terminal: `newgrp docker` (o anteponer `sg docker -c "..."` a cada comando).

Verificación:

```bash
docker info --format '{{.ServerVersion}} {{.Driver}}'      # 29.1.3 overlayfs
ls /proc/sys/fs/binfmt_misc/ | grep aarch64               # qemu-aarch64
```

## 2. Espacios de trabajo separados para Humble

El driver y Point-LIO de Jazzy están compilados en `~/lidar_ws` (pasos 03 y 05). Si el contenedor
compilara ahí, **pisaría los `build/` e `install/` de Jazzy**. Por eso Humble usa su propio espacio
de trabajo, clonado en los **mismos commits** (`docs/versiones.md`), y el contenedor lo ve como
`~/lidar_ws`: las rutas quedan iguales a las de la Jetson y los scripts no cambian.

```bash
mkdir -p ~/lidar_ws_humble/point_lio_ws/src
cd ~/lidar_ws_humble
git clone https://github.com/unitreerobotics/unilidar_sdk2
git -C unilidar_sdk2 checkout 0e3c51f512e6b8ff60b8c32f160b412cb48445c2
git clone https://github.com/dfloreaa/point_lio_ros2 point_lio_ws/src/point_lio_ros2
git -C point_lio_ws/src/point_lio_ros2 checkout a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7
```

Para la compilación de aarch64 (sección 8), una copia más: `cp -a ~/lidar_ws_humble ~/lidar_ws_arm64`
(antes de compilar nada en `~/lidar_ws_humble`, o borrando después `build/`, `install/` y `log/`).

| En la PC | En el contenedor | En la Jetson |
|---|---|---|
| `~/Documentos/LiDAR-RobotHumanoide` | `~/LiDAR-RobotHumanoide` | `~/LiDAR-RobotHumanoide` |
| `~/lidar_ws_humble` (x86) o `~/lidar_ws_arm64` | `~/lidar_ws` | `~/lidar_ws` |
| usuario `eze` (uid 1000) | usuario `unitree` (uid 1000) | usuario `unitree` |

## 3. Abrir el contenedor

```bash
cd ~/Documentos/LiDAR-RobotHumanoide
./scripts/sistema/contenedor_humble.sh             # la primera vez construye la imagen (~3 min)
```

El script (`scripts/sistema/contenedor_humble.sh`) hace, en resumen:

```bash
docker build -t lidar-humble:x86 --build-arg UID=$(id -u) --build-arg GID=$(id -g) config/docker/humble
docker run --rm -it --name lidar-humble --net=host --ipc=host \
    -v /etc/localtime:/etc/localtime:ro \
    -v ~/Documentos/LiDAR-RobotHumanoide:/home/unitree/LiDAR-RobotHumanoide \
    -v ~/lidar_ws_humble:/home/unitree/lidar_ws \
    -w /home/unitree/LiDAR-RobotHumanoide lidar-humble:x86 bash
```

- `--net=host`: el contenedor usa la red de la PC (recibe el UDP del sensor en `eno1`, igual que
  la Jetson en su placa).
- `--ipc=host`: memoria compartida de la PC (DDS la usa entre procesos de la misma máquina).
- `/etc/localtime`: la hora local de la PC. Sin esto el contenedor queda en UTC y las carpetas de
  las grabaciones salen con 3 h de diferencia (`2026-12-23_1240_...` en vez de `..._0940_...`), y
  `revisar_grabacion.py` informa un falso corte de datos de 10 800 s.
- Si está conectado el USB del sensor, también pasa `/dev/ttyACM0`; si hay pantalla, `DISPLAY`
  (para RViz).
- Modos: `contenedor_humble.sh x86 <comando>` corre un comando y sale; `--fondo` lo deja abierto
  en segundo plano y las llamadas siguientes entran en el mismo (como abrir otra terminal). Para
  cerrarlo: `docker stop lidar-humble`.

La imagen (`config/docker/humble/Dockerfile`) parte de `osrf/ros:humble-desktop` y agrega los
paquetes de Humble del robot (lista en R02, sección 5) más un usuario `unitree` con el uid de la PC,
para que los archivos que se crean en las carpetas montadas sigan siendo del usuario de la PC.

!!! peligro "Humble y Jazzy al mismo tiempo en la PC"
    Con `--net=host`, los nodos de Humble del contenedor y los de Jazzy de la PC están en la misma
    red y el mismo dominio. **No correr nodos de Jazzy mientras el contenedor está en uso** (o usar
    otro `ROS_DOMAIN_ID` en uno de los dos). Además, el *daemon* de `ros2` (el proceso que acelera
    `ros2 topic list`) escucha en un puerto local: el `ros2` de Humble encontraba el de Jazzy y
    fallaba con `xmlrpc.client.ResponseError: ResponseError("unknown tag 'rclpy.type_hash.TypeHash'")`
    (2026-12-23). `contenedor_humble.sh` lo evita deteniéndolo antes (`ros2 daemon stop` con
    Jazzy); a mano: `source /opt/ros/jazzy/setup.bash && ros2 daemon stop` en la PC.

## 4. Driver del L2 y herramientas del sensor en Humble

Dentro del contenedor (`~` es `/home/unitree`):

```bash
cd ~/lidar_ws/unilidar_sdk2/unitree_lidar_ros2
colcon build
cd ~/LiDAR-RobotHumanoide/scripts/sensor
cmake -S . -B build_humble && make -C build_humble
```

**Salida obtenida** (2026-12-23):

```text
Finished <<< unitree_lidar_ros2 [16.6s]
Summary: 1 package finished [16.8s]
  1 package had stderr output: unitree_lidar_ros2
...
[100%] Built target cambiar_ip_lidar
```

- El driver **compila sin cambios** en Humble. El `stderr` es un aviso de CMake
  (`Policy CMP0074 is not set ... PCL_ROOT`), sin consecuencias.
- Las herramientas (`cambiar_modo_lidar`, `estado_lidar`, `cambiar_ip_lidar`) compilan sin
  cambios. Se compilan en `build_humble/` para no pisar `build/` de Jazzy (los dos están en
  `.gitignore`). En la Jetson, que no tiene Jazzy, se usa `build/` como en el paso 01.
- `./build_humble/cambiar_ip_lidar 192.168.123.150 192.168.123.164` rechaza la IP igual que en
  Jazzy (R01, 2.2).

**Prueba en vivo con el sensor: PENDIENTE** (2026-12-23 no había sensor conectado). Cuando esté:

```bash
# En el contenedor, sensor por Ethernet en la red de fábrica (paso 01)
source ~/lidar_ws/unilidar_sdk2/unitree_lidar_ros2/install/setup.bash
ros2 launch config/unitree_lidar_ros2/l2_driver.launch.py modo:=ethernet rviz:=false
# En otra terminal del contenedor (./scripts/sistema/contenedor_humble.sh entra en el mismo)
ros2 topic hz /unilidar/cloud      # ~12 Hz esperado
ros2 topic hz /unilidar/imu        # ~250 Hz esperado
# Con el driver detenido:
./scripts/sensor/build_humble/estado_lidar udp 10      # IPs de fábrica
```

## 5. Grabación en Humble y grabaciones entre distribuciones

### 5.1 `grabar_lidar.sh` en Humble

Diferencias de `ros2 bag record` y `ros2 topic echo` entre las distribuciones (revisadas con
`--help` en las dos, 2026-12-23):

| Opción | Jazzy | Humble | Qué hace el script |
|---|---|---|---|
| `--topics /a /b` | Sí | **No**: los tópicos van sueltos al final | Lo detecta con `ros2 bag record --help` |
| `-s mcap` | Sí (viene con `ros-jazzy-desktop`) | Sí, con `ros-humble-rosbag2-storage-mcap` | Si falta, avisa qué paquete instalar |
| `ros2 topic echo --once --field` | Sí | Sí | Sin cambios |

Prueba: en el contenedor, se reprodujo la grabación de la habitación (hace de sensor) y se grabó con
el script:

```bash
ros2 bag play bags/2026-11-12_1442_habitacion_vertical_rapido_humble &     # ver 5.2
./scripts/grabacion/grabar_lidar.sh prueba_humble 20 "Prueba en Humble"
./scripts/grabacion/revisar_grabacion.py bags/2026-12-23_0942_prueba_humble
```

**Salida obtenida** (2026-12-23):

```text
Topic information: Topic: /unilidar/cloud | Type: sensor_msgs/msg/PointCloud2 | Count: 236 | Serialization Format: cdr
                   Topic: /unilidar/imu | Type: sensor_msgs/msg/Imu | Count: 4944 | Serialization Format: cdr
...
/unilidar/cloud
  mensajes: 236 en 19.59 s -> 12.05 por segundo
/unilidar/imu
  mensajes: 4944 en 19.69 s -> 251.04 por segundo
Resultado: grabación completa
```

Después del cambio se volvió a grabar en Jazzy (PC): 110 nubes (12,12/s) y 2297 IMU (250,9/s) en
10 s, igual que antes.

### 5.2 ¿Humble abre las grabaciones de Jazzy? No directamente

```text
$ ros2 bag info bags/2026-11-12_1442_habitacion_vertical_rapido        # en Humble
Exception on parsing info file: yaml-cpp: error at line 15, column 11: bad conversion
$ ros2 bag play -s mcap bags/.../2026-11-12_1442_habitacion_vertical_rapido_0.mcap
yaml-cpp: error at line 1, column 12: bad conversion
```

Causa: Jazzy escribe el `metadata.yaml` en la **versión 9** del formato, con los perfiles de QoS
como una lista con nombres (`reliability: reliable`); Humble entiende hasta la **versión 5**, con el
QoS como un texto con números (`reliability: 1`). Los datos (`.mcap`, mensajes CDR) son iguales.

Solución: `scripts/grabacion/grabacion_para_humble.py` crea una carpeta `<grabación>_humble/` con
un `metadata.yaml` en el formato de Humble y los `.mcap` como **enlaces duros** (no ocupan espacio
extra; la grabación original no se toca y Jazzy la sigue abriendo igual). No necesita ROS 2.

```bash
./scripts/grabacion/grabacion_para_humble.py bags/2026-11-12_1442_habitacion_vertical_rapido
# Grabación de jazzy (versión 9) -> bags/2026-11-12_1442_habitacion_vertical_rapido_humble (versión 5, Humble)
```

Con la copia convertida, en Humble: `ros2 bag info` y `ros2 bag play` funcionan (nube a 12,01 Hz e
IMU a 250,4 Hz) y `revisar_grabacion.py` da lo mismo que en Jazzy (874 nubes y 18 297 IMU, sin
huecos, arranque quieto).

### 5.3 ¿Jazzy abre las grabaciones de Humble? Sí, sin cambios

En la PC (Jazzy), con la grabación hecha en el contenedor: `revisar_grabacion.py` da los mismos
valores que en Humble y `ros2 bag play` publica la nube a 12,01 Hz, sin errores. Es el caso que
importa para el robot: **se graba en la Jetson (Humble) y se procesa en la PC (Jazzy)** sin
convertir nada.

### 5.4 Python 3.10

Humble usa Python 3.10 (Jazzy, 3.12). Todos los scripts de Python del repositorio (`scripts/` y
`config/`) se compilaron con el Python 3.10.12 del contenedor (`ast.parse`) sin errores, y no usan
funciones de 3.11 o posteriores. NumPy 1.21.5, SciPy 1.8.0, PyYAML 5.4.1 y Pillow 9.0.1 en Humble
(Jammy). Los que se ejecutaron en Humble en este paso: `revisar_grabacion.py`, `vigilar_datos.py`
(dentro de `grabar_lidar.sh`), `grabacion_para_humble.py` y `registrar_trayectoria.py` (dentro de
`procesar_grabacion.sh`).

## 6. Point-LIO en Humble

### 6.1 Compilación

Dentro del contenedor, con los mismos comandos del paso 05:

```bash
cd ~/lidar_ws/point_lio_ws
rosdep check --from-paths src --ignore-src      # pide "rosdep update" la primera vez: no hace falta
colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release
```

**Salida obtenida** (2026-12-23): `Finished <<< point_lio [55.8s]`, sin avisos (en Jazzy salen
avisos de PCL). Memoria máxima de la compilación: 2,6 GB. **Compila sin cambios en Humble.**

### 6.2 Mapa de la habitación: Humble contra Jazzy

Se procesó la grabación de la habitación en los dos entornos con `procesar_grabacion.sh` (en
Humble, la copia convertida de la sección 5.2) y se compararon los mapas punto a punto con la
herramienta nueva `scripts/mapas/comparar_mapas.py` (distancia de cada punto de un mapa al más
cercano del otro, y diferencia de las trayectorias):

```bash
# En el contenedor (Humble)
./scripts/mapas/procesar_grabacion.sh bags/2026-11-12_1442_habitacion_vertical_rapido_humble habitacion_humble_3
# En la PC (Jazzy)
./scripts/mapas/procesar_grabacion.sh bags/2026-11-12_1442_habitacion_vertical_rapido habitacion_jazzy_3
./scripts/mapas/comparar_mapas.py mapas/2026-12-23_0957_habitacion_jazzy_3 mapas/2026-12-23_0956_habitacion_humble_3
```

**Salida obtenida** (2026-12-23):

```text
A: mapas/2026-12-23_0957_habitacion_jazzy_3
   1102546 puntos, extensión 9.26 x 10.03 x 3.28 m
B: mapas/2026-12-23_0956_habitacion_humble_3
   1102546 puntos, extensión 9.26 x 10.03 x 3.28 m
Diferencia de cantidad de puntos: +0 (0.00 %)

Distancia de A al punto más cercano de B: mediana 0.000 m | p95 0.000 m | p99 0.000 m | a menos de 5 cm: 100.0 %
Distancia de B al punto más cercano de A: mediana 0.000 m | p95 0.000 m | p99 0.000 m | a menos de 5 cm: 100.0 %

Trayectorias (emparejadas por tiempo desde el inicio, 72.6 s):
   diferencia de posición: mediana 0.004 m | máxima 0.022 m
   A: 721 muestras, largo 17.15 m, error de cierre 0.119 m
   B: 721 muestras, largo 17.19 m, error de cierre 0.109 m

Resultado: los mapas coinciden (mediana < 2 cm y p95 < 10 cm)
```

| Corrida | Puntos | Cierre | Comparado con el mapa original de Jazzy (2026-11-12) |
|---|---|---|---|
| Original, Jazzy, 2026-11-12 (`2026-11-12_1445_...`, el del PDF v0.1.2) | 1 102 546 | 0,105 m | — |
| Humble, 3 corridas | 1 102 546 | 0,109–0,119 m | **Idéntico** (distancia 0,000 m) |
| Jazzy con la espera de 2 s | 1 102 546 | 0,105–0,119 m | **Idéntico** |
| Jazzy sin la espera (3 corridas) | 1 098 193 | 0,067–0,072 m | Mediana 1,9 cm, p95 8–10 cm; trayectoria hasta 0,32 m distinta |

**Conclusión: Point-LIO en Humble da exactamente el mismo mapa que en Jazzy.** El error de cierre
varía 1–2 cm con el mismo mapa porque `registrar_trayectoria.py` toma las muestras con el reloj de
la PC.

!!! importante "Defecto encontrado en `procesar_grabacion.sh` (corregido)"
    Las primeras corridas de Jazzy de hoy daban otro mapa (1 098 193 puntos): la reproducción
    empezaba antes de que Point-LIO estuviera suscripto y **se perdía la primera nube** (unos
    5 000 puntos). Con `ros2 bag play -d 2` (2 s de espera) Jazzy volvió a dar el mapa original.
    No se identificó qué cambió en la PC desde el 2026-11-12 (no se actualizó ningún paquete de
    ROS; sí `libc6` y el núcleo), pero con la espera el resultado ya no depende de eso. El PDF de la
    primera etapa (v0.1.2) no cambia: sus cifras son las del mapa original, que es el que se
    reproduce ahora.

### 6.3 En la Jetson

Point-LIO se compila igual en la Jetson (aarch64, sección 8), pero **en la fase 1 no se corre a
bordo**: la Jetson solo graba y el mapa se hace en la PC (Jazzy), para no quitarle recursos a la
teleoperación del equipo de movilidad (R01, "Convivencia con la teleoperación"). Para la
navegación (R03–R06) sí corre en la Jetson, como odometría.

## 7. Navegación en Humble (R03, R04, R06)

La simulación con Gazebo (R05) queda en Jazzy: no se porta. Lo que va a correr en el robot
(Point-LIO como odometría, `base_nivelada.py`, `filtro_cuerpo.py`, AMCL, Nav2 y el puente R06) se
probó en el contenedor con las grabaciones reales (convertidas con `grabacion_para_humble.py`).

### 7.1 Parámetros de Nav2 para Humble: `config/navegacion/nav2_lidar_humble.yaml`

Nav2 de Humble (1.1.20) y de Jazzy (1.3.13) cambian nombres de plugins y de parámetros. El archivo
nuevo tiene **los mismos cambios del proyecto** que `nav2_lidar.yaml` (su encabezado los lista) y
las diferencias de versión, marcadas con `HUMBLE` en los comentarios:

| Tema | Jazzy (`nav2_lidar.yaml`) | Humble (`nav2_lidar_humble.yaml`) |
|---|---|---|
| `bt_navigator` | `navigators`, `error_code_names` | No existen; lleva `plugin_lib_names` (lista del original de Humble) y los nodos internos `bt_navigator_navigate_*_rclcpp_node` |
| Verificador de progreso | `progress_checker_plugins: [...]` | `progress_checker_plugin: "..."` (singular) |
| Planificador | `nav2_navfn_planner::NavfnPlanner` | `nav2_navfn_planner/NavfnPlanner` |
| Comportamientos | `nav2_behaviors::Spin`...; `local_costmap_topic`, `global_costmap_topic`, `local_frame` | `nav2_behaviors/Spin`...; `costmap_topic`, `footprint_topic`, `global_frame: odom` |
| MPPI | Límites de aceleración `ax_max`...; `PathAngleCritic.mode: 0` | Sin límites de aceleración (los aplica el `velocity_smoother`); `forward_preference: true` |
| Costmaps | `initial_transform_timeout: 60.0` | No existe (Humble espera la transformada sin límite) |
| `collision_monitor` | `min_points: 6`; `points: "[[x, y], ...]"` (texto) | `max_points: 5`; `points: [x1, y1, x2, y2, ...]` (lista de números) |
| Costmap suelto (modo `obstaculos`) | Nodo `/obstaculos/costmap` | El ejecutable fuerza `/costmap/costmap`: parámetros bajo `costmap: costmap:` y el launch renombra los tópicos a `/obstaculos/...` |

`scripts/navegacion/navegacion.launch.py` elige el archivo según `$ROS_DISTRO` (y lo muestra en la
línea `[navegacion.launch] humble modo=...`). En Jazzy no cambia nada.

Errores encontrados y resueltos al probar (2026-12-23):

1. Modo `obstaculos`: `Waiting for service obstaculos/costmap/get_state...` sin fin. En Humble el
   nodo se llamaba `/costmap/costmap` (`ros2 node list`). Resuelto como indica la tabla.
2. Modo `navegacion`: `[collision_monitor]: [ZonaLenta]: Error while getting polygon parameters:
   parameter 'ZonaLenta.points' has invalid type` → lista plana de números.
3. Modo `navegacion` con Fast DDS (el RMW por defecto de Humble): una de dos corridas se colgó en
   `Configuring map_server` (la respuesta del servicio de ciclo de vida no llegó). Con
   **CycloneDDS** (`RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`) las corridas siguientes arrancaron
   completas. CycloneDDS es además el DDS de Unitree y el que fija `config/robot/entorno_ros_robot.sh`.
4. Al cerrar con Ctrl+C, `filtro_cuerpo.py` terminaba con `RCLError: failed to initialize wait
   set: the given context is not valid` (en Humble, `rclpy` no siempre lanza
   `ExternalShutdownException`). Corregido en los 5 nodos propios (`base_nivelada.py`,
   `filtro_cuerpo.py`, `puente_cmd_vel_r1.py`, `vigilar_datos.py`, `publicar_trayectoria.py`).
5. Al cerrar, el costmap suelto de Nav2 termina con `exit code -6` en Humble (`-11` en Jazzy): es
   el cierre brusco de `nav2_costmap_2d`, en las dos distribuciones, después de la evaluación. No
   afecta los resultados.

### 7.2 Resultados: Humble contra Jazzy con las mismas grabaciones

Mismos comandos que en R03 y R04 (en Humble, la grabación `..._humble`), en la misma PC y el mismo
día. AMCL es un filtro de partículas (aleatorio) y las pruebas dependen de en qué momento arranca
cada proceso: hay variación entre corridas **en las dos distribuciones**.

| Prueba | Jazzy 2026-11-20 | Jazzy 2026-12-23 | Humble, Fast DDS | Humble, CycloneDDS |
|---|---|---|---|---|
| R03 localización, error medio / % bajo 0,2 m | 0,121 m / 98 % | 0,136 m / 83 % | 0,126 m / 93 % | **0,101 m / 99 %** |
| R03 pose inicial equivocada: se corrige a los | 30,7 s | 34,6 s | 36,0 s | — |
| R04 persona caminando, grupo dinámico (mediana / máx.) | 40 / 501 | 85 / 659 | 89 / 707 | 216 / 671 |
| R04 sala quieta (control) | 20 / 48 | 34 / 73 | 20 / 81 | — |
| R06 puente `--simular`: límites y watchdog | Correctos | — | — | **Correctos**, igual salida |

- **R03:** Humble localiza igual que Jazzy (error medio 0,10–0,13 m) y también se recupera solo de una
  pose inicial equivocada (~35 s).
- **R04:** en todas las corridas, con la persona el grupo dinámico es varias veces mayor que en la
  sala quieta, y los primeros ~20 s marcan 30–50 celdas (la persona). Después aparece la zona
  grande que ya se había visto en Jazzy (A CONFIRMAR qué fue); la mediana depende de en qué segundo
  de la ventana aparece. Es una prueba cualitativa.
- **R06:** pedido 0,8 / −0,5 / 2,0 → enviado 0,30 / −0,10 / 0,60, y `StopMove()` a los 0,5 s de
  cortar las órdenes, igual que en Jazzy.

### 7.3 Pila completa de Nav2 en Humble con una grabación

Prueba nueva (no estaba en Jazzy con grabaciones): modo `navegacion`, un destino y el puente
simulado. Resultado en `resultados/2026-12-23_1030_navegacion_completa_humble/`.

```bash
# Terminal 1 (contenedor, con CycloneDDS)
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
ros2 launch scripts/navegacion/navegacion.launch.py modo:=navegacion rviz:=false \
    bag:=bags/2026-11-12_1442_habitacion_vertical_rapido_humble \
    mapa:=mapas/2026-11-12_1445_habitacion_vertical_rapido
# Terminal 2
./scripts/navegacion/puente_cmd_vel_r1.py --simular
# Terminal 3, a los ~30 s
for n in map_server amcl controller_server planner_server behavior_server velocity_smoother collision_monitor bt_navigator; do
    echo "$n: $(ros2 lifecycle get /$n)"; done
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
    "{pose: {header: {frame_id: map}, pose: {position: {x: 0.68, y: 1.88}, orientation: {w: 1.0}}}}"
```

**Salida obtenida** (2026-12-23, resumida):

```text
map_server: active [3]          ... (los 8 servidores) ...          bt_navigator: active [3]
Goal accepted with ID: 44fafde6f0c14173ad33c8aa956c8742
[planner_server]: GridBased: failed to create plan with tolerance 0.30.
[simulado] Move(vx=+0.00 m/s, vy=+0.00 m/s, vyaw=+0.07 rad/s)       <- recuperación (spin)
[WARN] [puente_cmd_vel_r1]: WATCHDOG: sin /cmd_vel hace más de 0.5 s -> StopMove()
Goal finished with status: ABORTED
```

- **Verificado en Humble:** los ocho servidores se configuran y activan con
  `nav2_lidar_humble.yaml` (plugins del planificador, MPPI con sus críticos, comportamientos,
  `collision_monitor`, árbol de `bt_navigator`), el destino se acepta, corren las recuperaciones
  (spin, backup, wait) y su `/cmd_vel` pasa por el `velocity_smoother` y el `collision_monitor`
  hasta el puente.
- **No verificado en Humble:** que MPPI **siga un camino**. Con esta grabación el planificador no
  encuentra camino: la trayectoria del sensor pasa siempre por celdas ocupadas o infladas del mapa 2D
  (iba en la mano, a 0,87 m, sobre los muebles), y una grabación no obedece las órdenes. El
  seguimiento de caminos se verificó en Gazebo (R05, Jazzy). En Humble queda **A VERIFICAR** con el
  robot en su soporte (R06, sección 3) o con una simulación en Humble (no se hizo, por decisión).

## 8. Compilación para la Jetson (aarch64) con QEMU, sin el robot

La Jetson es **aarch64** (ARM de 64 bits). Con QEMU (sección 1) la PC ejecuta programas aarch64 y
Docker puede usar imágenes `linux/arm64`: se compila exactamente lo que se va a compilar en la
Jetson, con la librería `lib/aarch64/libunilidar_sdk2.a` del SDK. **Solo se valida que compile y
arranque**: la emulación es entre 10 y 20 veces más lenta que lo nativo, así que no sirve para
medir rendimiento.

### 8.1 Imagen y espacio de trabajo

```bash
./scripts/sistema/contenedor_humble.sh arm64        # la primera vez construye lidar-humble:arm64
```

Base `ros:humble-ros-base` (arm64, sin interfaz gráfica, como la Jetson) con los mismos paquetes de
la imagen x86 (sección 3). Construirla tardó **13 min 24 s** (2026-12-23; la instalación de paquetes
corre emulada). Usa el espacio de trabajo `~/lidar_ws_arm64` (sección 2).

### 8.2 Compilación

Dentro del contenedor aarch64 (`uname -m` → `aarch64`; Python 3.10.12, gcc 11.4.0):

```bash
cd ~/lidar_ws/unilidar_sdk2/unitree_lidar_ros2 && colcon build
cd ~/LiDAR-RobotHumanoide/scripts/sensor && cmake -S . -B build_arm64 && make -C build_arm64
L=/lib/aarch64-linux-gnu      # ver 8.3: solo hace falta con QEMU
cd ~/lidar_ws/point_lio_ws && colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release \
    -DOPENSSL_CRYPTO_LIBRARY=$L/libcrypto.so -DOPENSSL_SSL_LIBRARY=$L/libssl.so \
    -DFLANN_LIBRARY=$L/libflann_cpp.so
```

| Qué | Resultado (2026-12-23) | Tiempo con QEMU | Nativo x86 (sección 4 y 6) |
|---|---|---|---|
| Driver `unitree_lidar_ros2` | Compila sin cambios; enlaza `unitree_lidar_sdk/lib/aarch64/libunilidar_sdk2.a` | 2 min 51 s (1,5 GB de memoria) | 17 s |
| `cambiar_modo_lidar`, `estado_lidar`, `cambiar_ip_lidar` | Compilan sin cambios; `cambiar_ip_lidar` corre emulado y valida las IPs | 37 s | — |
| Point-LIO | Compila (con las opciones de 8.3); `-DMP_PROC_NUM=1` (un hilo de procesamiento, lo fija su `CMakeLists.txt` fuera de x86) | 7 min 49 s (3,1 GB de memoria) | 56 s |

Comprobaciones: `file` informa `ELF 64-bit LSB pie executable, ARM aarch64` para los tres;
`ldd` del nodo de Point-LIO no tiene librerías faltantes; emulados, Point-LIO arranca hasta
`file opened` (queda esperando datos) y el driver abre el puerto (`[UDPHandler] bind udp port
success. port 6201.`).

!!! nota "Imagen aarch64 borrada (2026-12-23)"
    Una vez validada la compilación, se borraron `lidar-humble:arm64`, `ros:humble-ros-base`,
    `~/lidar_ws_arm64` y `scripts/sensor/build_arm64` para liberar disco (Docker pasó de 9,6 a
    5,1 GB; `/` de 13 a 17 GB libres). Para repetir la prueba: `cp -a ~/lidar_ws_humble
    ~/lidar_ws_arm64` sin `build/`, `install/` ni `log/` (sección 2) y
    `./scripts/sistema/contenedor_humble.sh arm64` (reconstruye la imagen, ~15 min).
    Para ver qué ocupa cada imagen: `docker system df -v` (las capas compartidas no se suman).

### 8.3 Problemas encontrados

1. **`Could NOT find OpenSSL ... (missing: OPENSSL_CRYPTO_LIBRARY)`** al configurar Point-LIO.
   Point-LIO genera mensajes propios y CMake busca Fast DDS, que pide OpenSSL de desarrollo. La
   imagen x86 (`osrf/ros:humble-desktop`) ya trae `libssl-dev`; `ros:humble-ros-base` no. Se agregó
   `libssl-dev` a la imagen. **En la Jetson puede faltar también**: está en la lista de R02, sección 5.
2. Con `libssl-dev` instalado, el mismo error seguía, y después `Could NOT find FLANN (missing:
   FLANN_LIBRARY)`. Es una **rareza de la emulación**: bajo QEMU, CMake no encuentra las librerías
   cuando las busca en `/usr/lib/aarch64-linux-gnu` (aunque el archivo existe y Python lo ve), y sí
   las encuentra por `/lib/aarch64-linux-gnu`, que es la misma carpeta. Un proyecto CMake mínimo
   con `find_package(OpenSSL)` falla igual. Se resolvió indicando las tres rutas a mano
   (`OPENSSL_CRYPTO_LIBRARY`, `OPENSSL_SSL_LIBRARY`, `FLANN_LIBRARY`); `CMAKE_LIBRARY_PATH` no
   alcanzó. En x86 no pasa; en la Jetson (aarch64 nativo) **no debería pasar** (A VERIFICAR): compilar
   primero sin esas opciones.

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock` | El usuario no está en el grupo `docker`, o la sesión es anterior al cambio | Sección 1: `usermod -aG docker`, cerrar sesión (o `newgrp docker`) |
| `ResponseError("unknown tag 'rclpy.type_hash.TypeHash'")` en el contenedor | El `ros2` de Humble usó el daemon de Jazzy de la PC | `ros2 daemon stop` en la PC (Jazzy) y en el contenedor |
| `yaml-cpp: error at line 15, column 11: bad conversion` | Grabación de Jazzy abierta en Humble | Sección 5.2: `grabacion_para_humble.py` |
| Carpetas de grabación con 3 h de diferencia | Contenedor sin la zona horaria de la PC | Montar `/etc/localtime` (ya lo hace el script) |
| `ERROR: falta el formato MCAP de rosbag2` | Falta `ros-humble-rosbag2-storage-mcap` | Instalarlo (en la imagen ya está) |
| `Waiting for service obstaculos/costmap/get_state...` sin fin (Humble) | Launch anterior al 2026-12-23 | Sección 7.1, error 1 |
| Nav2 se queda en `Configuring map_server` (Humble) | Fast DDS pierde la respuesta del servicio | `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` (sección 7.1, error 3) |
| `Could NOT find OpenSSL` al compilar Point-LIO | Falta `libssl-dev` | Instalarlo (sección 8.3) |
| `Could NOT find OpenSSL` o `FLANN` con `libssl-dev` instalado, en el contenedor aarch64 | Rareza de CMake bajo QEMU | Rutas explícitas (sección 8.2) |
| `parameter 'ZonaLenta.points' has invalid type` | Se usó `nav2_lidar.yaml` (Jazzy) en Humble | Usar `nav2_lidar_humble.yaml` (el launch lo elige por `$ROS_DISTRO`) |
