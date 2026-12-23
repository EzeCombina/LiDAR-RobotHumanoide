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
- la **compilación para aarch64** (la arquitectura de la Jetson), emulada con QEMU (sección 7).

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
  (sección 7). Al instalarlos queda registrado `/proc/sys/fs/binfmt_misc/qemu-aarch64`.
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

Para la compilación de aarch64 (sección 7), una copia más: `cp -a ~/lidar_ws_humble ~/lidar_ws_arm64`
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
./scripts/sensor/build_humble/estado_lidar ethernet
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

## 6. Python 3.10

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

Point-LIO se compila igual en la Jetson (aarch64, sección 7), pero **en la fase 1 no se corre a
bordo**: la Jetson solo graba y el mapa se hace en la PC (Jazzy), para no quitarle recursos a la
teleoperación del equipo de movilidad (R01, "Convivencia con la teleoperación"). Para la
navegación (R03–R06) sí corre en la Jetson, como odometría.

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock` | El usuario no está en el grupo `docker`, o la sesión es anterior al cambio | Sección 1: `usermod -aG docker`, cerrar sesión (o `newgrp docker`) |
| `ResponseError("unknown tag 'rclpy.type_hash.TypeHash'")` en el contenedor | El `ros2` de Humble usó el daemon de Jazzy de la PC | `ros2 daemon stop` en la PC (Jazzy) y en el contenedor |
| `yaml-cpp: error at line 15, column 11: bad conversion` | Grabación de Jazzy abierta en Humble | Sección 5.2: `grabacion_para_humble.py` |
| Carpetas de grabación con 3 h de diferencia | Contenedor sin la zona horaria de la PC | Montar `/etc/localtime` (ya lo hace el script) |
| `ERROR: falta el formato MCAP de rosbag2` | Falta `ros-humble-rosbag2-storage-mcap` | Instalarlo (en la imagen ya está) |
