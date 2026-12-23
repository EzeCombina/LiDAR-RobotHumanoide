# Paso 05 — SLAM con Point-LIO: de la grabación al mapa 3D

## Objetivo

Procesar una grabación del L2 (paso 04) con el SLAM **Point-LIO** para obtener un **mapa 3D** del
lugar en un archivo `.pcd`, y verlo en RViz.

> **¿Qué es un SLAM?** *Simultaneous Localization And Mapping*: localización y mapeo simultáneos.
> Cada nube del sensor está expresada respecto del sensor en ese instante; si el sensor se mueve,
> las nubes no se pueden sumar directamente. Point-LIO combina la nube con la IMU y calcula,
> momento a momento, **dónde está el sensor** (su trayectoria). Con eso ubica cada nube en un
> sistema de coordenadas fijo (`camera_init`) y las suma en **un único mapa coherente**.

| | Driver + grabación (pasos 03–04) | Point-LIO (este paso) |
|---|---|---|
| Entrada | El sensor | Nube + IMU (en vivo o desde una grabación) |
| Salida | Nubes sueltas, relativas al sensor | Trayectoria del sensor + mapa 3D (`scans.pcd`) |
| Sensor en movimiento | Las nubes no se pueden juntar | Las junta correctamente |

## Requisitos

- Paso 00 completo (`ros-jazzy-pcl-ros`, `ros-jazzy-pcl-conversions`, `libpcl-dev`,
  `libeigen3-dev`, `rosdep`).
- Una grabación hecha con el paso 04. **No hace falta el sensor conectado.**
- Unos 2 GB de RAM libres por cada 10 millones de puntos del mapa (A VERIFICAR con mapas grandes).

## 1. Descargar y compilar Point-LIO

Se usa el *fork* para ROS 2 `dfloreaa/point_lio_ros2`, que trae la configuración del L2. No
necesita el driver de Livox (esa dependencia está comentada). Se compila en un espacio de trabajo
propio, fuera del repositorio del proyecto:

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/lidar_ws/point_lio_ws/src && cd ~/lidar_ws/point_lio_ws/src
git clone https://github.com/dfloreaa/point_lio_ros2.git
cd point_lio_ros2 && git checkout a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7   # versión probada
cd ~/lidar_ws/point_lio_ws
rosdep check --from-paths src --ignore-src
colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release
```

**Salida esperada:**

```text
All system dependencies have been satisfied
Starting >>> point_lio
--- stderr: point_lio
CMake Warning (dev) at /usr/lib/x86_64-linux-gnu/cmake/pcl/Modules/FindFLANN.cmake:45 (find_package):
  Policy CMP0144 is not set: ...
CMake Warning (dev) at CMakeLists.txt:61 (find_package):
  Policy CMP0148 is not set: The FindPythonInterp and FindPythonLibs modules
  are removed. ...
---
Finished <<< point_lio [52.8s]
Summary: 1 package finished [53.0s]
```

Los avisos de CMake no afectan; el compilador no da advertencias. El autor lo probó en Ubuntu
22.04 + Humble; en este proyecto se verificó que **compila y funciona en Ubuntu 24.04 + Jazzy**
(2026-11-12), sin necesidad de un contenedor con Humble.

> **Dónde guarda el mapa:** Point-LIO escribe `PCD/scans.pcd` dentro de su **carpeta fuente**
> (`~/lidar_ws/point_lio_ws/src/point_lio_ros2/PCD/scans.pcd`), no en `install/`. La ruta queda
> fija al compilar (`ROOT_DIR`). Cada corrida **sobrescribe** el archivo anterior.

## 2. Configuración para el L2

Se usa la configuración que trae el paquete, sin cambios: `config/unilidar_l2.yaml` y
`launch/mapping_unilidar_l2.launch.py`. Los parámetros más importantes:

| Parámetro | Valor | Significado |
|---|---|---|
| `lid_topic` / `imu_topic` | `/unilidar/cloud` / `/unilidar/imu` | Tópicos del driver del L2 |
| `lidar_type` / `scan_line` | 5 / 18 | Formato de nube de Unitree, 18 anillos |
| `timestamp_unit` | 0 | El campo `time` de cada punto está en segundos |
| `blind` | 0,5 m | Descarta puntos a menos de 0,5 m (la mano o el cuerpo de quien lleva el sensor) |
| `start_in_aggressive_motion` | false | Hay que **empezar con el sensor quieto**: la IMU se inicializa en reposo |
| `gravity_align` | true | El eje Z del mapa se alinea con la gravedad medida al inicio, **cualquiera sea la orientación del sensor** |
| `acc_norm` | 9,81 | La IMU entrega la aceleración en m/s² |
| `extrinsic_T` / `extrinsic_R` | `[0.007698, 0.014655, -0.00667]` / identidad | Posición de la IMU respecto de la nube (de fábrica, no se estima: `extrinsic_est_en: false`) |
| `pcd_save_en` / `interval` | true / -1 | Guarda **todo** el mapa en un único archivo al cerrar |
| `filter_size_map` (launch) | 0,1 m | Resolución del mapa interno de Point-LIO |

## 3. Procesar una grabación con el script del proyecto

El script `scripts/mapas/procesar_grabacion.sh` hace todo el proceso: verifica que no haya otra fuente de
datos activa, lanza Point-LIO, reproduce la grabación **una vez**, cierra Point-LIO correctamente
(que es cuando guarda el mapa) y copia el resultado a `mapas/` con un nombre propio.

**Con el driver del sensor detenido:**

```bash
cd ~/Documentos/LiDAR-RobotHumanoide
./scripts/mapas/procesar_grabacion.sh bags/<carpeta> [nombre_del_mapa] [--rviz]
```

- `nombre_del_mapa` es opcional (por defecto, el nombre de la grabación).
- `--rviz` abre la ventana de Point-LIO para ver cómo se arma el mapa (desde una terminal del
  escritorio).
- Tarda lo mismo que duró la grabación, más unos segundos.

**Salida obtenida** (grabación `persona_caminando`, 60 s, sensor fijo):

```text
Grabación: bags/2026-11-12_1028_persona_caminando
Carpeta del mapa: .../mapas/2026-11-12_1412_persona_caminando

Point-LIO en marcha. Reproduciendo la grabación (tarda lo mismo que duró)...
Reproducción terminada. Deteniendo Point-LIO y guardando el mapa...

Mapa: 2026-11-12_1412_persona_caminando/mapa.pcd
Generado: 2026-11-12 14:13:10 en eze-laptop
Grabación de origen: bags/2026-11-12_1028_persona_caminando
SLAM: Point-LIO (point_lio_ros2), config/unilidar_l2.yaml + mapping_unilidar_l2.launch.py
Puntos: 1128052
Tamaño: 35M
Commit del proyecto: 6f32ac0
Trayectoria: 588 muestras, 59.1 s
Largo del recorrido: 4.45 m
Zona recorrida (x, y, z): 0.06 x 0.11 x 0.02 m
Error de cierre (final vs. inicio): 0.052 m (horizontal 0.052 m, vertical -0.002 m)
Trayectoria guardada en: 2026-11-12_1412_persona_caminando/trayectoria.csv

Para verlo:    ./scripts/mapas/ver_mapa.sh mapas/2026-11-12_1412_persona_caminando
Para medirlo:  ./scripts/mapas/analizar_mapa.py mapas/2026-11-12_1412_persona_caminando
```

Cada mapa queda en su **propia carpeta**, `mapas/<fecha>_<nombre>/`, con cuatro archivos:

| Archivo | Contenido | ¿Se sube a git? |
|---|---|---|
| `mapa.pcd` | El mapa 3D | No (pesa decenas o cientos de MB) |
| `resumen.txt` | Datos del mapa y de la trayectoria | Sí |
| `trayectoria.csv` | Posición estimada del sensor cada 0,1 s | Sí |
| `pointlio.log` | Registro de Point-LIO | No |

El resumen incluye datos de la trayectoria (los calcula `scripts/mapas/registrar_trayectoria.py`):

```text
Trayectoria: 1335 muestras, 134.4 s
Largo del recorrido: 12.44 m
Zona recorrida (x, y, z): 1.11 x 0.65 x 0.31 m
Error de cierre (final vs. inicio): 1.059 m (horizontal 1.058 m, vertical -0.055 m)
```

- **Zona recorrida:** tiene que coincidir, a grandes rasgos, con lo que realmente se caminó. Si se
  recorrieron varios metros y la zona da 1 m, el SLAM no siguió el movimiento.
- **Error de cierre:** distancia entre la posición final y la inicial. Si el recorrido empezó y
  terminó en el mismo lugar, debería ser de pocos centímetros. Es el indicador más simple de la
  calidad del mapa. Referencia: con el sensor quieto da 5 a 9 cm (`persona_caminando` y
  `sala_quieta`).
- **Largo del recorrido:** solo orientativo. Incluye el pequeño temblor de la estimación: con el
  sensor quieto, `sala_quieta` da 7,9 m en 90 s.

!!! nota "La misma grabación da el mismo mapa (desde el 2026-12-23)"
    El script espera 2 s después de lanzar Point-LIO antes de reproducir (`ros2 bag play -d 2`).
    Sin esa espera, a veces la reproducción empezaba antes de que Point-LIO estuviera suscripto y
    **se perdía la primera nube**: el mapa de la habitación daba 1 098 193 puntos en lugar de
    1 102 546 y una trayectoria hasta 0,3 m distinta (comprobado en la PC del laboratorio). Con la
    espera, varias corridas (en Jazzy y en Humble) dan el **mismo mapa punto por punto**
    (`scripts/mapas/comparar_mapas.py`). El error de cierre puede variar 1–2 cm entre corridas
    con el mismo mapa: `registrar_trayectoria.py` toma muestras con el reloj de la PC. A mano
    (sección siguiente) no pasa, porque la reproducción se lanza cuando Point-LIO ya está listo.

### Hacerlo a mano (lo mismo que hace el script, paso por paso)

Con el driver detenido, abrir **tres terminales** y cargar en todas el entorno:

```bash
source /opt/ros/jazzy/setup.bash
source ~/lidar_ws/point_lio_ws/install/setup.bash
cd ~/Documentos/LiDAR-RobotHumanoide
```

1. **Terminal 1 — Point-LIO.** Esperar a que muestre `... file opened`:

   ```bash
   ros2 launch point_lio mapping_unilidar_l2.launch.py rviz:=false   # o rviz:=true
   ```

2. **Terminal 2 — registrar la trayectoria** (opcional, pero da el error de cierre):

   ```bash
   ./scripts/mapas/registrar_trayectoria.py /tmp/trayectoria.csv
   ```

3. **Terminal 3 — reproducir la grabación una vez.** Tarda lo mismo que duró la grabación:

   ```bash
   ros2 bag play bags/<carpeta>
   ```

4. Cuando la terminal 3 termina, esperar unos 3 segundos y hacer **Ctrl+C en la terminal 2**:
   muestra el resumen de la trayectoria (largo, zona recorrida, error de cierre).
5. **Ctrl+C en la terminal 1**: Point-LIO guarda el mapa en
   `~/lidar_ws/point_lio_ws/src/point_lio_ros2/PCD/scans.pcd` (puede tardar unos segundos con
   mapas grandes; esperar a que la terminal vuelva al *prompt*).
6. Copiar los resultados con un nombre propio, porque la próxima corrida sobrescribe `scans.pcd`:

   ```bash
   CARPETA=mapas/$(date +%Y-%m-%d_%H%M)_<nombre>
   mkdir -p $CARPETA
   cp ~/lidar_ws/point_lio_ws/src/point_lio_ros2/PCD/scans.pcd $CARPETA/mapa.pcd
   cp /tmp/trayectoria.csv $CARPETA/trayectoria.csv
   ```

7. Copiar el resumen que mostró la terminal 2 en `$CARPETA/resumen.txt` y anotar el mapa en
   `docs/mapas.md`.

**Salida esperada de Point-LIO al recibir los primeros datos:**

```text
[pointlio_mapping-1] lidar_type: 5
[pointlio_mapping-1] ~~~~/home/<usuario>/lidar_ws/point_lio_ws/src/point_lio_ros2/ file opened
[pointlio_mapping-1] first lidar time1.79449e+09
[pointlio_mapping-1] [INFO] [...] [laserMapping]: IMU Initializing: 1.0 %
[pointlio_mapping-1] [WARN] [...] [laserMapping]: Reset ImuProcess
[pointlio_mapping-1] [INFO] [...] [laserMapping]: IMU Initializing: 100.0 %
```

Tópicos que publica Point-LIO: `/cloud_registered` (nube actual ubicada en el mapa), `/Laser_map`,
`/aft_mapped_to_init` (posición estimada del sensor, `nav_msgs/Odometry`), `/path` (trayectoria) y
`/tf`.

## 4. Ver el mapa

Desde una terminal del escritorio de Ubuntu:

```bash
cd ~/Documentos/LiDAR-RobotHumanoide
./scripts/mapas/ver_mapa.sh mapas/<carpeta_del_mapa>
```

El script publica el `.pcd` en `/cloud_pcd` con `pcd_to_pointcloud` (de `pcl_ros`, ya instalado) y
abre RViz con `config/rviz/ver_mapa.rviz` (marco fijo `map`, colores por altura). Si junto al mapa
existe su trayectoria (`trayectoria.csv` en la carpeta del mapa), también la muestra: **línea blanca** = recorrido
del sensor, **esfera verde** = partida, **esfera roja** = llegada (la distancia entre ambas es el
error de cierre). Se puede indicar otra trayectoria como segundo argumento. Al cerrar RViz se
detiene todo.

> **¿Por qué el mapa aparece "girado" respecto de la grilla?** La grilla de RViz sigue los ejes
> x e y del mapa, y esos ejes los fija la dirección en que apuntaba el sensor al empezar la
> grabación. Que las paredes crucen la grilla en diagonal es **normal**. Lo que **no** es normal es
> que el piso no sea paralelo a la grilla (ver 4.1, planos principales).

**Lo mismo a mano (terminales del escritorio):**

```bash
# Terminal 1: publicar el mapa cada 2 s
source /opt/ros/jazzy/setup.bash
ros2 run pcl_ros pcd_to_pointcloud --ros-args \
    -p file_name:=$HOME/Documentos/LiDAR-RobotHumanoide/mapas/<carpeta_del_mapa>/mapa.pcd \
    -p tf_frame:=map -p publishing_period_ms:=2000

# Terminal 2 (opcional): marco "map" en /tf, para que RViz no muestre "No tf data"
source /opt/ros/jazzy/setup.bash
ros2 run tf2_ros static_transform_publisher --frame-id map --child-frame-id mapa_origen

# Terminal 3 (opcional): trayectoria
source /opt/ros/jazzy/setup.bash
~/Documentos/LiDAR-RobotHumanoide/scripts/mapas/publicar_trayectoria.py \
    ~/Documentos/LiDAR-RobotHumanoide/mapas/<carpeta_del_mapa>/trayectoria.csv

# Terminal 4: RViz
source /opt/ros/jazzy/setup.bash
rviz2 -d ~/Documentos/LiDAR-RobotHumanoide/config/rviz/ver_mapa.rviz
```

`file_name` tiene que ser la **ruta completa** del archivo.

### 4.1 Medidas del mapa y de la trayectoria

Para comprobar con números que el mapa tiene las medidas del lugar y revisar la trayectoria:

```bash
cd ~/Documentos/LiDAR-RobotHumanoide
./scripts/mapas/analizar_mapa.py mapas/<carpeta_del_mapa>
```

(usa `mapa.pcd` y `trayectoria.csv` de la carpeta; también acepta un `.pcd` suelto y, opcionalmente,
un CSV de trayectoria como segundo argumento). No necesita ROS 2 cargado ni el sensor.

**Salida obtenida** (departamento, sensor vertical, 2026-11-12):

```text
Mapa: mapas/2026-11-12_1339_departamento_vertical/mapa.pcd
  puntos: 2.247.488
  campos: x y z normal_x normal_y normal_z intensity curvature

  eje   mínimo   máximo  |  útil (1 %-99 %)   extensión útil
   x    -5.99     3.33  |   -4.88 a   3.09     7.97 m
   y    -2.46     3.63  |   -2.24 a   2.14     4.38 m
   z    -1.89     2.52  |   -1.65 a   2.25     3.90 m

Trayectoria: 1335 muestras, 134.4 s
  largo del recorrido: 12.44 m
  zona recorrida (x, y, z): 1.11 x 0.65 x 0.31 m
  error de cierre: 1.059 m (horizontal 1.058 m, vertical -0.055 m)

  t [s]       x       y       z   [m]
      0    0.01   -0.00    0.03
     10    0.03   -0.09   -0.03
  ...
```

La salida incluye también los **planos principales** (ejemplo real del mismo mapa):

```text
  Planos principales (muestra de 40000 puntos):
    plano horizontal a z =  1.52 m: inclinación 13.5° (16 % de los puntos)
    plano horizontal a z = -1.23 m: inclinación 13.5° (4 % de los puntos)
    pared principal: girada 76.8° respecto del eje X en planta (equivale a -13.2°; ...)
```

- **Planos horizontales** (techo y piso): su **inclinación** tiene que ser de 1–2° como máximo. En
  el ejemplo dan 13,5°: **el mapa quedó torcido** (ver el punto 6). La distancia entre
  ambos planos es la altura del lugar (1,52 − (−1,23) = 2,75 m).
- **Pared principal:** el ángulo en planta es solo informativo (ver la nota del punto 4).
- Cómo se miden los planos: RANSAC sobre una muestra de 40.000 puntos encuentra cada plano y
  después se **reajusta con todos los puntos cercanos del mapa**, repitiendo hasta que no cambia
  (versión del 2026-11-13; la anterior, sin reajuste, podía dar valores hasta 3° distintos entre
  el piso y el techo de un mismo mapa).
- **Extensión útil:** medidas aproximadas del lugar (descarta el 1 % de puntos más alejados en cada
  eje, que suelen ser reflejos por ventanas o puertas). Compararlas con las medidas reales.
- **El origen (0, 0, 0)** es la posición del sensor al empezar; **z es vertical**.
- **Tabla cada 10 s:** dónde estaba el sensor según Point-LIO; sirve para ver en qué momento del
  recorrido aparece un salto o una deriva.

## 5. Resultados de las grabaciones de referencia (2026-11-12)

| Grabación | Puntos del mapa | Tamaño | Observaciones |
|---|---|---|---|
| `sala_quieta` (90 s) | 1.735.865 | 53 MB | Mapa de ~8 × 6 m en planta y 2,85 m de alto (de 0 a 2,85 m: el sensor estaba en el piso y solo ve hacia arriba). Piso/techo nivelados (0,7°). Error de cierre 8,6 cm |
| `persona_caminando` (60 s) | 1.128.052 | 35 MB | Error de cierre 5,2 cm |

**Prueba de estabilidad con el sensor quieto (`sala_quieta`):** se registró la posición estimada por
Point-LIO (`/aft_mapped_to_init`) durante toda la grabación. Como el sensor no se movió, debería
quedar en cero:

| Medida | Resultado |
|---|---|
| Variación en altura (Z) | ±2 cm |
| Desplazamiento horizontal | ~9 cm en los primeros segundos, después estable |
| Desplazamiento máximo respecto del inicio | 15 cm |

Es aceptable para una primera prueba, pero mayor de lo esperable. Posibles causas, **A VERIFICAR**:
la vibración del sensor (bitácora del 2026-11-12) y que la IMU de este sensor mide en reposo una
aceleración media de 7,8 m/s² en lugar de 9,8 m/s².

> La cantidad de puntos varía levemente entre corridas de la misma grabación (por ejemplo, 1.729.416
> y 1.735.865), porque depende de los tiempos de reproducción. Es normal.

## 6. Orientación del sensor al grabar

Gracias a `gravity_align: true`, Point-LIO funciona con el sensor en **cualquier orientación**
(horizontal, inclinado o vertical), siempre que **empiece quieto** para medir la gravedad. Lo que
cambia es qué parte del lugar ve el sensor:

| Orientación | Ve | No ve |
|---|---|---|
| Horizontal, cúpula hacia arriba | 360° alrededor: paredes, objetos altos, techo | Piso y obstáculos por debajo del sensor |
| Vertical, cúpula hacia adelante | Lo que está adelante: piso, paredes, obstáculos bajos y techo | Todo lo que está detrás |
| Inclinado (intermedio) | Parte del piso adelante y casi todo alrededor | Una parte del piso detrás |

**Condición crítica: arrancar quieto.** Point-LIO mide la dirección de la gravedad en los primeros
instantes y con eso fija la orientación de todo el mapa (`gravity_align`). Si en ese momento el
sensor se mueve, la gravedad se mide mal y **el mapa queda inclinado para siempre**.

Primer resultado (2026-11-12):

| Grabación | Orientación | Movimiento al empezar (desvío del giróscopo, primeros 4 s) | Inclinación del piso/techo en el mapa |
|---|---|---|---|
| `sala_quieta` | Horizontal, apoyado en el piso | 0,006–0,09 rad/s (quieto) | 0,7° (nivelado) |
| `departamento_vertical` | Vertical, en la mano | **0,24–0,31 rad/s** (en movimiento) | **13,5°** (torcido) |
| `habitacion_vertical_rapido` | Arranque apoyado (horizontal) y recorrido en vertical | 0,04–0,05 rad/s (quieto) | 1,9° (casi nivelado) |

(Inclinaciones medidas con `analizar_mapa.py` del 2026-11-13, con reajuste de planos.)

**Confirmado (2026-11-12):** arrancando con el sensor apoyado y quieto, la inclinación bajó de
13,5° a 1,9° y el error de cierre de 1,06 m a 10,5 cm. El sensor puede estar apoyado en
otra orientación que la de trabajo (en la prueba estuvo horizontal y después se lo llevó vertical):
lo importante es que esté **quieto**. Los ~2° que quedan pueden deberse al error de la IMU de este
sensor o al giro al levantarlo (A VERIFICAR); se corrigen con `limpiar_mapa.py` (paso 07).

Para revisar el arranque de cualquier grabación **antes de procesarla**:
`./scripts/grabacion/revisar_grabacion.py bags/<carpeta>` (paso 04, punto 2.1) indica si el sensor estaba
quieto en los primeros 4 s. Después de procesarla, la inclinación del mapa se mide con
`analizar_mapa.py` (punto 4.1).

## 7. Mapa en tiempo real (SLAM en vivo)

Point-LIO también funciona con los datos **en vivo** del sensor: el mapa se arma en pantalla
mientras se recorre el lugar. Comandos probados por el usuario el 2026-11-17 (funcionaron
correctamente):

```bash
# Terminal 1 — driver (en tmux, como siempre)
tmux new -s lidar
source /opt/ros/jazzy/setup.bash
source ~/lidar_ws/unilidar_sdk2/unitree_lidar_ros2/install/setup.bash
cd ~/Documentos/LiDAR-RobotHumanoide
ros2 launch config/unitree_lidar_ros2/l2_driver.launch.py modo:=ethernet rviz:=false

# Terminal 2 — Point-LIO en vivo, con RViz para ver cómo se arma el mapa (terminal del escritorio)
source /opt/ros/jazzy/setup.bash
source ~/lidar_ws/point_lio_ws/install/setup.bash
ros2 launch point_lio mapping_unilidar_l2.launch.py rviz:=true
```

- **Lanzar la terminal 2 con el sensor apoyado y quieto** (Point-LIO mide la gravedad al empezar;
  punto 6) y recién después moverse.
- RViz usa la configuración de Point-LIO (`rviz_cfg/loam_livox.rviz`): marco fijo `camera_init`,
  vistas *Odometry*, *Path* (recorrido), *CloudRegistered* (nube ubicada en el mapa),
  *CloudEffected* y *CloudMap*. *CloudRegistered* tiene **Decay Time de 30 s**: solo se ven los
  puntos de los últimos 30 segundos. Para ver el mapa completo, subirlo (por ejemplo, a 9999). El
  mapa que se guarda tiene todo, sin importar ese valor.
- Al terminar: **Ctrl+C en la terminal 2**. Point-LIO guarda
  `~/lidar_ws/point_lio_ws/src/point_lio_ros2/PCD/scans.pcd` (se sobrescribe en cada corrida).
  Copiarlo a una carpeta propia:

  ```bash
  CARPETA=mapas/$(date +%Y-%m-%d_%H%M)_<nombre>_vivo
  mkdir -p $CARPETA
  cp ~/lidar_ws/point_lio_ws/src/point_lio_ros2/PCD/scans.pcd $CARPETA/mapa.pcd
  ```

  Después se usan las mismas herramientas: `ver_mapa.sh`, `analizar_mapa.py`, `limpiar_mapa.py`,
  `generar_mapa_2d.py`. Para tener también la trayectoria, correr
  `./scripts/mapas/registrar_trayectoria.py $CARPETA/trayectoria.csv` en otra terminal mientras
  Point-LIO funciona y cortarlo con Ctrl+C antes que Point-LIO (A VERIFICAR en vivo).
- **Recomendación:** grabar al mismo tiempo con `grabar_lidar.sh` (paso 04) en una tercera
  terminal. En vivo no se puede repetir el procesamiento; con la grabación, sí (A VERIFICAR la carga
  de la PC con las tres cosas a la vez).

## Verificación final

- [ ] `colcon build` termina con `1 package finished`.
- [ ] `procesar_grabacion.sh` termina mostrando el resumen del mapa.
- [ ] `ver_mapa.sh` muestra el mapa y se reconoce el lugar.
- [ ] Con una grabación con el sensor quieto, el mapa no aparece duplicado ni "corrido".

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `ERROR: ya hay algo publicando /unilidar/cloud` | El driver o un `ros2 bag play` siguen abiertos | Detenerlos antes de procesar |
| `ERROR: ya hay un Point-LIO corriendo` | Quedó un Point-LIO abierto | Cerrarlo (Ctrl+C en su terminal) |
| No se crea `scans.pcd` | Point-LIO se cerró de golpe (no con Ctrl+C) o nunca recibió datos | Cerrar siempre con Ctrl+C; revisar el `.log` |
| El mapa se ve duplicado o torcido | Movimientos bruscos, inicio con el sensor en movimiento o pocas superficies de referencia | Repetir la grabación siguiendo el procedimiento del paso 04 |
| El `scans.pcd` de una corrida tiene datos de otra | Point-LIO sobrescribe siempre el mismo archivo | Usar el script, que copia el mapa con nombre propio |
| En RViz, aviso naranja `Fixed Frame: No tf data` (el mapa se ve igual) | Nadie publica el marco `map` en `/tf` (versión anterior de `ver_mapa.sh`, o RViz abierto a mano) | Usar `ver_mapa.sh` actualizado, o la terminal 2 del punto 4 |
| `PackageNotFoundError: "package 'point_lio' not found` | No se cargó el entorno de Point-LIO | `source ~/lidar_ws/point_lio_ws/install/setup.bash` |
