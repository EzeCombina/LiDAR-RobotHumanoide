# Bitácora de trabajo

Cada sesión agrega una entrada con: fecha, qué se hizo, qué funcionó, qué falló (con el error
literal) y cómo se resolvió.

---

## 2026-11-06 — Creación del repositorio

- Se creó la estructura inicial: `CLAUDE.md` (contexto e instrucciones), `README.md`,
  `docs/FORMATO_DOCUMENTO.md`, logo de la UTN FRSF y documentación de referencia del robot.
- Estado: el LiDAR L2 ya está en el laboratorio. El robot todavía no está disponible.
- Próximo paso: Etapa 0 y Etapa 1 de `CLAUDE.md` en la PC con Ubuntu 24.04 + Jazzy.

## 2026-11-06 — Etapa 0: preparación del entorno

**Qué se hizo**

- Relevamiento de la PC de implementación con el nuevo script `scripts/relevar_sistema.sh` (no
  modifica nada, no usa `sudo`, sirve también para la Jetson). Datos cargados en
  `docs/versiones.md`.
- Documento del paso: `docs/pasos/00_preparacion_entorno.md`. Por pedido del usuario, se escribió
  **como instalación desde cero** sobre una Ubuntu 24.04 limpia (incluye ROS 2 Jazzy con el método
  oficial actual, `ros2-apt-source` + `ros-dev-tools`), aunque esta PC ya tenía software instalado
  de antes. Las versiones de esta PC quedan como versiones de referencia.
- Identidad de git configurada a nivel del repositorio (`git config --local`): la PC no tenía
  `~/.gitconfig`.

**Qué se encontró en la PC**

- Ubuntu 24.04.5, kernel 7.0.0-42, ROS 2 Jazzy (`ros-jazzy-desktop` 0.11.0), gcc 13.3.0,
  CMake 3.28.3, PCL 1.14.0, Eigen 3.4.0, `tcpdump` 4.99.4.
- El repositorio de ROS 2 está agregado con el **método anterior** (`/etc/apt/sources.list.d/ros2.list`
  + `/usr/share/keyrings/ros-archive-keyring.gpg`). Funciona; no se toca. Se documentó el conflicto
  `Signed-By` que aparece si se mezclan ambos métodos.
- Red: placa Ethernet libre `eno1` (sin cable por ahora). El Wi-Fi está en `192.168.20.161/24`, así
  que **no hay choque** con la red de fábrica del L2 (`192.168.1.x`).
- `ufw` está activo: en el paso 01 habrá que abrir el puerto UDP 6201.

**Qué falló**

- `git pull` →
  `fatal: could not read Username for 'https://github.com': No existe el dispositivo o la dirección`.
  El remoto es HTTPS y la PC no tiene credenciales (no hay `gh`, ni clave SSH, ni *credential
  helper*). Una prueba con `ssh -T git@github.com` dio `Host key verification failed.`
- Faltan paquetes: `ros-jazzy-pcl-ros`, `ros-dev-tools` (trae `python3-rosdep`), `tmux`, `gh`. No se
  pudieron instalar desde la sesión de Claude porque `sudo` pide contraseña.

**Cómo se resolvió**

- El usuario instaló `ros-jazzy-pcl-ros`, `ros-dev-tools`, `tmux` y `gh`, corrió
  `sudo rosdep init && rosdep update` y se autenticó con `gh auth login` + `gh auth setup-git`
  (cuenta `EzeCombina`, protocolo HTTPS). Después de eso `git pull` y `git push` funcionaron.
- Relevamiento posterior: todos los paquetes del paso 00 instalados (versiones en
  `docs/versiones.md`). Etapa 0 cerrada.

## 2026-11-06 — Etapa 1: preparación del software (sin el sensor conectado)

**Qué se hizo**

- Se clonó y compiló `unilidar_sdk2` en `~/lidar_ws/unilidar_sdk2` (commit `0e3c51f`, SDK v2.0.10).
  Los cinco ejemplos compilaron sin errores; CMake solo avisa
  `CMake Deprecation Warning ... Compatibility with CMake < 3.5 will be removed` (no afecta).
- Script `scripts/configurar_red_lidar.sh`: crea el perfil de NetworkManager `lidar-l2` (IP fija,
  sin puerta de enlace, prioridad 10) y abre UDP 6201 en `ufw` solo en la placa del LiDAR. En esta
  PC ya existía el perfil por DHCP "Conexión cableada 1" en `eno1` (prioridad −999): no se toca.
  Todavía no se ejecutó (falta conectar el sensor y la confirmación del usuario).
- **Decisión del usuario:** documentar las dos conexiones, Ethernet y USB (serie). USB para el
  trabajo diario; Ethernet para el robot. Registrada en `CLAUDE.md`.
- Herramienta propia `scripts/cambiar_modo_lidar/` (C++ + SDK) para pasar de Ethernet a serie y
  viceversa. Compila; probado solo el camino de error sin sensor:
  `[ERROR] Unilidar failed to initialize! Serial port "/dev/ttyACM0" does not exist!`.
- Launch propio `config/unitree_lidar_ros2/l2_driver.launch.py` con `modo:=ethernet|usb` y
  `rviz:=true|false`. Sintaxis verificada; falta probarlo con el driver compilado (paso 03).

**Hallazgos al revisar el SDK y el driver**

- Modo de fábrica: Ethernet (work mode 0). Para pasar a serie hay que comunicarse primero por
  Ethernet (o con Unilidar 2) y después apagar y prender el sensor.
- El driver ROS 2 ejecuta `setLidarWorkMode(work_mode)` al arrancar (`unitree_lidar_ros2.h:149`):
  por USB hay que usar `work_mode: 8`; con el valor por defecto (0) el sensor vuelve a Ethernet.
- `set_to_serial_mode` y `set_ip_address` del SDK tienen IPs fijas `192.168.123.110/.120`.
  `set_ip_address` **cambia la IP del sensor** si se ejecuta: no correrlo.
- `example_lidar_udp` reescribe el modo 0 y reinicia el sensor; si no llegan datos, se queda
  esperando para siempre sin mensaje de error.
- No hay una función para leer el modo actual: se deduce por qué interfaz responde.
- El usuario `eze` ya pertenece al grupo `dialout` (acceso a `/dev/ttyACM0` sin `sudo`).

**Equipo informado por el usuario**

- L2 con fuente de 12 V 1 A, cable Ethernet y módulo adaptador con entrada de 12 V, USB y Ethernet.
  Multímetro y PC con Windows disponibles. Polaridad del plug: **pendiente de medir**.

## 2026-11-12 — Etapa 1, paso 01: conexión por Ethernet

**Qué se hizo**

- El usuario conectó el L2 por Ethernet a `eno1` y ejecutó `./scripts/configurar_red_lidar.sh eno1`.
  Resultado: perfil `lidar-l2` activo, `eno1 UP 192.168.1.2/24`, enlace a 100 Mbit/s.
- `ping 192.168.1.62`: 4/4 respuestas, ~0,1 ms. MAC del sensor `0c:29:ab:7c:00:01`.
- Llegada de datos verificada **sin sudo** con un receptor UDP en Python (convertido en
  `scripts/verificar_udp_lidar.py`), en lugar de `tcpdump`.
- `example_lidar_udp`: hardware **2.2.1.1**, firmware **2.8.11.1**, librería del SDK 2.0.9,
  *dirty percentage* 4,8 %, *time delay* 2,6 ms. Mensajes de IMU y de nube (≈5.100 puntos, 18
  anillos).
- Documento del paso: `docs/pasos/01_conexion_ethernet.md`.

**Observaciones**

- Con el sensor recién encendido llegaban solo paquetes de 1044 bytes (~215/s, 1,8 Mbit/s). Después
  de correr el ejemplo aparecen también los de 80 bytes (~240/s, IMU) y de 1124 bytes (~11/s, tipo
  sin identificar, A VERIFICAR). Tráfico total ≈ 2 Mbit/s: debería entrar en el serie de 4 Mbit/s.
- En 40 s de `example_lidar_udp` (cortado con `timeout`) se imprimieron 1688 mensajes de IMU
  (≈267 Hz) pero solo 2 de nube, y la salida se detuvo a los ~6 s de empezar a leer datos. El
  ejemplo imprime mucho texto y no sirve para medir tasas: **A VERIFICAR** con `ros2 topic hz` en el
  driver (paso 03).


## 2026-11-12 — Etapa 1: driver ROS 2 en Jazzy (prueba por Ethernet)

**Qué se hizo**

- `rosdep check --from-paths src --ignore-src` → `All system dependencies have been satisfied`.
- `colcon build` en `~/lidar_ws/unilidar_sdk2/unitree_lidar_ros2`: **compila de forma nativa en
  Jazzy** (25 s), 0 advertencias del compilador. Solo avisos de CMake que vienen de los módulos de PCL
  (`Policy CMP0144 is not set` / `Policy CMP0074 is not set`), sin efecto.
- Se lanzó con el launch propio, dentro de `tmux` (sesión `lidar`):
  `ros2 launch config/unitree_lidar_ros2/l2_driver.launch.py modo:=ethernet rviz:=false`.

**Resultados**

- Tópicos: `/unilidar/cloud`, `/unilidar/imu`, `/tf`.
- `ros2 topic hz /unilidar/cloud` → **11,99 Hz** (período 83–84 ms).
  `ros2 topic hz /unilidar/imu` → **251 Hz**.
- Nube `sensor_msgs/PointCloud2`, frame `unilidar_lidar`, campos `x y z intensity` (float32),
  `ring` (uint16), `time` (float32), `point_step` 32; ~4.400 puntos por mensaje en el laboratorio.
- `/tf`: `unilidar_imu_initial` → `unilidar_imu` (orientación estimada por la IMU).
- Conclusión: las 2 nubes del ejemplo del SDK eran un problema del ejemplo, no del sensor.
  **No hace falta el contenedor Humble para el driver.**

**Pendiente**

- Polaridad medida del plug, comportamiento de los LEDs y verificación visual en RViz (usuario).

## 2026-11-12 — Observación: ruido fuerte del sensor al girar

- El usuario informa que el L2 hace un **ruido raro y bastante fuerte al girar**, que no parece
  normal.
- No existe una calibración a cargo del usuario: la API del SDK no tiene ninguna función de
  calibración (solo modo, IP/MAC, rotación, reinicio, sincronización de tiempo y suciedad). Si
  Unilidar 2 ofrece algo así: A VERIFICAR.
- Medición de 10 s con la IMU del sensor (driver por Ethernet, 251 Hz): desvío de la aceleración
  [1,47; 1,13; 2,37] m/s², pico a pico [9,9; 9,1; 13,8] m/s², desvío del giróscopo
  [0,43; 0,35; 0,24] rad/s, |g| medio 8,35 m/s². Frecuencias dominantes: X e Y por debajo de
  0,5 Hz (indica que el sensor se estaba moviendo o manipulando), Z en 8,7 Hz con 4,4 y 17,5 Hz.
  **No concluyente**: no se sabe si estaba quieto y no hay un valor de referencia de un L2 sano.
- Driver detenido. Se recomienda dejar el sensor sin alimentación hasta caracterizar el ruido.
  No se pasa a modo USB hasta resolverlo.

### Segunda medición, con el sensor quieto (2026-11-12)

Sensor en el piso, sobre su almohadilla, sin tocar. Driver por Ethernet. Script nuevo
`scripts/medir_vibracion_imu.py`, 20 s, 5017 muestras a 251 Hz. Datos crudos en
`docs/mediciones/imu_reposo_2026-11-12.csv`.

| Magnitud | x | y | z |
|---|---|---|---|
| Aceleración media [m/s²] | 0,012 | 0,119 | 7,818 |
| Aceleración, desvío [m/s²] | 0,336 | 0,416 | **1,706** |
| Aceleración, pico a pico [m/s²] | 2,61 | 3,04 | **9,18** |
| Velocidad angular, desvío [rad/s] | 0,064 | 0,036 | 0,040 |
| Frecuencias dominantes [Hz] | 23,3 / 14,5 / 78,6 | 23,3 / 14,5 | **8,7** / 13,1 |

- El giróscopo casi en cero confirma que el sensor estaba quieto: la medición es válida.
- **Vibración vertical fuerte**: 9,2 m/s² pico a pico en Z, dominante en 8,7 Hz. El módulo
  instantáneo de la aceleración va de 2,66 a 11,59 m/s² (mediana 8,00).
- **Módulo medio de la aceleración 7,82 m/s²**, cuando en reposo debería ser ≈ 9,81 m/s²
  (≈ 20 % menos). Puede ser un error de la IMU o un efecto de la vibración: A VERIFICAR.
- No hay una medición de un L2 sano para comparar. Los datos son coherentes con el ruido que
  escucha el usuario. Si no se corrige, podría afectar al SLAM (Point-LIO usa la IMU): A VERIFICAR.
- Recomendación: consultar al vendedor o al soporte de Unitree con un video con sonido y esta
  medición antes de seguir usando el sensor por períodos largos.

## 2026-11-12 — Software Unilidar 2 y manuales oficiales

- Se descargaron de `https://www.unitree.com/download/L2` el manual del L2 (v1.1, 2024.10) y el de
  Unilidar 2 (v1.0, 2024.11). Quedan en `docs/referencias/`.
- **Unilidar 2 solo funciona en Windows de 64 bits** (lo dicen los dos manuales). Se ejecuta como
  administrador. En la página de descargas, leída de forma automática, no aparece el instalador:
  el usuario tiene que verificarlo desde el navegador.
- La página también ofrece dos grabaciones de ejemplo (`L2 Indoor/Park Point Cloud Data.bag`,
  formato ROS 1) y el SLAM oficial `unitreerobotics/point_lio_unilidar` v2.0.2. Sirven para probar
  el SLAM sin el sensor.
- Datos del manual útiles para el diagnóstico del ruido: el L2 tiene **dos motores**, uno de alta
  velocidad (espejo, barrido vertical, **216 Hz**) y uno de baja velocidad (cabezal, barrido
  horizontal, **5,55 Hz**). Unilidar 2 muestra sus velocidades (`sys_rotation_period`,
  `com_rotation_period`), las temperaturas del APD y de la IMU, las tensiones del APD y del láser y
  la pérdida de paquetes.
- El SDK recibe esos mismos datos de estado dentro de cada paquete de puntos (`LidarInsideState`
  en `unitree_lidar_protocol.h`), así que también se pueden leer desde Ubuntu.
- Diferencia entre manuales: el de Unilidar 2 dice que el modo de ángulo negativo (NEGA) viene
  activado de fábrica; el del L2 y el README del SDK dicen que no. A VERIFICAR en Unilidar 2.

## 2026-11-12 — Renumeración de pasos y herramienta `estado_lidar`

- El usuario descargó de la página de Unitree `unilidar_sdk2-2.0.10.zip`: es **idéntico** al clon
  (commit `0e3c51f` = tag `v2.0.10`). No incluye el programa Unilidar 2. El manual de Unilidar 2
  descargado es el mismo que ya estaba en `docs/referencias/`.
- **Renumeración de los pasos** (decisión del usuario): 01 primera prueba con Unilidar 2 en Windows
  (nuevo, `01_prueba_unilidar2_windows.md`, pendiente de validar), 02 Ethernet (antes 01,
  `02_conexion_ethernet.md`), 03 USB, 04 driver ROS 2. Referencias actualizadas en `CLAUDE.md`,
  paso 00, `versiones.md` y `configurar_red_lidar.sh` (que además apuntaba a un archivo
  inexistente, `01_red_y_conexion.md`). Las entradas anteriores de esta bitácora conservan la
  numeración vieja.
- Las herramientas en C++ pasan a `scripts/herramientas_sdk/`: `cambiar_modo_lidar` y la nueva
  **`estado_lidar`**, que lee el estado interno (`LidarInsideState`) de cada paquete de puntos:
  velocidades de los dos motores, suciedad, pérdida de paquetes, temperaturas y tensiones, más un
  conteo de paquetes por tipo. Solo escucha, no envía comandos. Compila sin advertencias; falta
  probarla con el sensor conectado.

## 2026-11-12 — Se descarta Unilidar 2; se vuelve a la numeración anterior

- El usuario verificó que **Unilidar 2 ya no se puede descargar** de la página de Unitree. Se
  elimina el paso de prueba en Windows y se vuelve a la numeración anterior: **01 Ethernet**
  (`01_conexion_ethernet.md`), **02 USB**, **03 driver ROS 2**. Referencias actualizadas en
  `CLAUDE.md`, paso 00, `versiones.md` y `configurar_red_lidar.sh`.
- Todo lo que dependía de Unilidar 2 pasa al SDK en Ubuntu: cambio de modo con
  `cambiar_modo_lidar`, diagnóstico con `estado_lidar` y, si hiciera falta, cambio de IP con
  `setLidarIpAddressConfig` (procedimiento A VERIFICAR; se usa para el choque de redes y para la red
  del robot).
- El manual de Unilidar 2 se conserva en `docs/referencias/` porque describe los campos de estado
  del sensor (unidades de los motores, temperaturas, tensiones).

## 2026-11-12 — Estado de los motores con `estado_lidar`

- Sensor conectado por Ethernet, apoyado en la almohadilla, en el piso. `estado_lidar udp 15` y
  luego `udp 20` (con unos minutos de funcionamiento, guardado en
  `docs/mediciones/estado_lidar_2026-11-12.txt`).
- **Motores estables:** `sys_rotation_period` 4.616–4.629 (≈ 4.621) y `com_rotation_period`
  229.384–232.396 (≈ 230.100). Interpretados como períodos en µs: **espejo 216,4 Hz** (coincide
  con los 216 Hz del manual) y **cabezal 4,35 Hz** (el manual dice 5,55 Hz: A VERIFICAR). Las
  unidades y la asignación sys/com contradicen al manual de Unilidar 2, que habla de r/min y asigna
  `sys` al motor horizontal.
- Sin pérdida de paquetes internos. APD 38,7 → 41,5 °C y 148 → 152 V (sube con la temperatura),
  láser 49,7 V, IMU ≈ 60,5 °C (calefaccionada), `dirty_index` promedio ≈ 5.
- Paquetes por tipo: puntos 3D 216/s, IMU 251/s, ACK ≈ 1/s, 1 de versión, 1 de parámetros. La
  librería del SDK intercambia mensajes con el sensor al conectarse aunque el programa no llame a
  funciones de configuración: se corrigió el texto de `estado_lidar` que decía "solo escucha".
  Los paquetes de 1124 bytes (~11/s) vistos con `verificar_udp_lidar.py` siguen sin identificar:
  el SDK no los reporta con ningún tipo conocido (A VERIFICAR).
- **Relación con el ruido:** en la medición de vibración del eje Z (`imu_reposo_2026-11-12.csv`),
  ≈ 59 % de la energía está en **8,70–8,80 Hz = 2,00 × la rotación del cabezal**, con armónicos en
  13,1 Hz (×3,0) y 18,9 Hz (×4,35). La vibración vertical está sincronizada con el giro del cabezal
  (dos golpes por vuelta). En X e Y dominan 23,3 y 14,5 Hz, que no son armónicos del cabezal ni el
  alias del espejo (34,4 Hz con la IMU a 250,8 Hz). Hipótesis: desbalance, juego o roce en el
  conjunto que gira. No se puede confirmar sin un L2 de referencia; dato útil para el soporte de
  Unitree.
- Driver relanzado en `tmux` (sesión `lidar`, `modo:=ethernet rviz:=false`): `/unilidar/cloud` a
  12,01 Hz.

## 2026-11-12 — Primera nube en RViz y documento del driver

- El usuario abrió RViz con `view.rviz` del SDK mientras el driver corría en `tmux`: la nube se ve
  bien y se reconoce el lugar. Captura en `docs/img/rviz_primera_nube_2026-11-12.png`.
- **Falló** el primer intento desde la terminal integrada de VS Code:
  `rviz2: symbol lookup error: /snap/core20/current/lib/x86_64-linux-gnu/libpthread.so.0: undefined symbol: __libc_pthread_init, version GLIBC_PRIVATE`.
  Causa: VS Code está instalado como snap (`code` 278, classic) y su terminal hereda `GTK_PATH`,
  `GTK_EXE_PREFIX`, `GIO_MODULE_DIR`, `GTK_IM_MODULE_FILE`, `LOCPATH` y `SNAP`. **Se resolvió**
  abriendo RViz desde la terminal de Ubuntu. Quitar esas variables con `env -u` queda A VERIFICAR
  (con `rviz2 --help` sin ventana el error no se reproduce).
- Documento del paso: `docs/pasos/03_driver_ros2.md` (Ethernet completo; USB pendiente del paso 02).

## 2026-11-12 — Etapa 2: grabación (paso 04)

- Por decisión del usuario (cable USB corto), se posterga el paso 02 (USB) y se pasa a la grabación.
- Script `scripts/grabar_lidar.sh <nombre> [segundos] ["descripción"]`: controla entorno, tópicos y
  espacio; graba `/unilidar/cloud` y `/unilidar/imu` en MCAP en `bags/<fecha>_<nombre>/`; corta con
  `timeout -s INT` (Jazzy no tiene opción de duración en `ros2 bag record`) y escribe
  `descripcion.txt`.
- Prueba de 15 s: 173 nubes (11,98/s) y 3619 IMU (250,6/s) en 14,44 s, **sin pérdidas**;
  28,2 MiB → **~117 MB/min**. Aviso corregido:
  `[WARN] [ros2bag]: Positional "topics" argument deprecated. Please use optional "--topics" argument instead.`
  (se pasó a `--topics`; prueba de 5 s sin aviso). Las grabaciones de prueba se borraron.
- `bags/` está excluida de git (verificado con `git check-ignore`). Nuevo registro
  `docs/grabaciones.md` para anotar cada grabación útil y dónde está.
- Documento del paso: `docs/pasos/04_grabacion.md`, con el procedimiento de las tres grabaciones de
  referencia (`sala_quieta`, `persona_caminando`, `recorrido_mano`).

### Falla del script de grabación desde la terminal del usuario (2026-11-12)

- El usuario corrió `./scripts/grabar_lidar.sh sala_quieta 90 ...` en su terminal: pasados los
  90 s no terminaba y no se había creado la carpeta de la grabación. `ps` mostró
  `ros2 bag record` en estado **`Tl` (detenido)** desde el inicio, en un grupo de procesos distinto
  del de primer plano de la terminal.
- Causa: `timeout` (sin `--foreground`) ejecuta el comando en segundo plano; `ros2 bag record`
  intenta leer el teclado (pausa con la barra espaciadora) y el sistema lo congela (SIGTTIN). En las
  pruebas de Claude no apareció porque no había terminal ("stdin is not a terminal device. Keyboard
  handling disabled.").
- Solución: `timeout --foreground -s INT`, entrada `< /dev/null` para `ros2 bag record` y
  `trap ':' INT` en lugar de `trap '' INT` (una señal ignorada se hereda a los procesos hijos).
- Verificado con una terminal simulada (`script -qec`): la versión anterior se cuelga (código 124);
  la nueva termina sola con duración, se corta con Ctrl+C sin duración y también se corta antes de
  tiempo con Ctrl+C. Los procesos trabados se cerraron; las grabaciones de prueba se borraron.

## 2026-11-12 — Grabación de referencia `sala_quieta` y reproducción en RViz

- Con el script corregido, el usuario grabó `2026-11-12_1016_sala_quieta`: 89,45 s, 1071 nubes
  (11,97/s), 22409 IMU (250,5/s), 184 MB. Sin pérdidas. Anotada en `docs/grabaciones.md`.
- Se detuvo el driver y el usuario la reprodujo con `ros2 bag play ... --loop` y RViz en dos
  terminales de Ubuntu: **funciona correctamente**.
- Paso 04, sección 2, reescrita con comandos genéricos (cualquier grabación y usuario): la
  configuración de RViz se ubica con `$(ros2 pkg prefix unitree_lidar_ros2)`, en lugar de una ruta
  absoluta con el nombre de usuario. Se agregó el uso de *Decay Time* para acumular puntos.

## 2026-11-12 — Grabación `persona_caminando` y corrección sobre cómo llevar el sensor

- Grabación de referencia 2 `2026-11-12_1028_persona_caminando`: 59,47 s, 712 nubes (11,97/s),
  14882 IMU (250,2/s), 123 MB. Sin pérdidas. El usuario la revisó: bien. Registrada.
- Se corrigió el paso 04, punto 4.2: decía que el cuerpo tapa la vista "hacia abajo", pero el L2
  con la cúpula hacia arriba **no ve nada por debajo de su base** (semiesfera superior). Se agregó
  la limitación: los obstáculos bajos no quedan en el mapa con el sensor horizontal; la altura e
  inclinación para el robot se definen con el soporte (A VERIFICAR).

## 2026-11-12 — Etapa 2: SLAM con Point-LIO (paso 05)

- Se clonó `dfloreaa/point_lio_ros2` (commit `a8e2d0d`) en `~/lidar_ws/point_lio_ws/src`.
  `rosdep check` sin faltantes. `colcon build` en Release: **compila nativo en Jazzy** (53 s),
  0 advertencias del compilador; avisos de CMake `CMP0144`/`CMP0074` (PCL) y `CMP0148`
  (`FindPythonLibs`). No hace falta Docker/Humble.
- Primera corrida manual con `sala_quieta`: Point-LIO inicializa la IMU y procesa sin errores.
  Trayectoria registrada desde `/aft_mapped_to_init` (≈ 3.840 mensajes/s): Z estable ±2 cm,
  ~9 cm de corrimiento horizontal al inicio y luego estable, máximo 15 cm. Aceptable pero mayor
  de lo esperable; posibles causas (A VERIFICAR): vibración y aceleración media de la IMU 7,8 m/s².
- Mapa `sala_quieta`: 1,7 M de puntos, ~8 × 6 m en planta, Z de 0 a 2,85 m.
- No hay visor de PCD instalado (`pcl-tools`, CloudCompare, Open3D). Se usa
  `pcl_ros/pcd_to_pointcloud` (ya instalado) + RViz con `config/rviz/ver_mapa.rviz`.
- Scripts nuevos: `procesar_grabacion.sh` (grabación → mapa en `mapas/` con `.txt` y `.log`) y
  `ver_mapa.sh`. Probados con terminal simulada; `persona_caminando` → 1,12 M de puntos en 66 s.
- **Falló** el control "ya hay un Point-LIO corriendo" con un falso positivo: `pgrep -f
  pointlio_mapping` encontraba ese texto en la línea de comando del propio shell de pruebas. Se
  cambió el patrón a la ruta del ejecutable (`lib/point_lio/pointlio_mapping`).
- `mapas/*.log` agregado a `.gitignore`. Registro nuevo `docs/mapas.md`.
- Documento del paso: `docs/pasos/05_slam_pointlio.md`. Incluye la orientación del sensor:
  con `gravity_align: true` cualquier orientación sirve si se arranca quieto (comparación
  práctica pendiente).

## 2026-11-12 — Paso 06: procedimiento completo de mapeo

- Nuevo `docs/pasos/06_mapeo_de_un_lugar.md`: reúne en orden preparación, grabación, generación,
  revisión y registro de un mapa, con el resumen de comandos y la prueba sugerida de orientación
  (mismo recorrido horizontal y vertical). Falta el recorrido real (el usuario lo hará en su
  departamento).
- `README.md`: tabla de pasos con su estado y "uso rápido" de cuatro comandos.

## 2026-11-12 — Primer recorrido: departamento con el sensor vertical

- Antes de grabar: `grabar_lidar.sh` dio `ERROR: no llegan mensajes en /unilidar/cloud`. El
  registro de NetworkManager mostró un corte de enlace a las 13:26:10
  (`device (eno1): state change: activated -> unavailable (reason 'carrier-changed')`): cable o
  alimentación desconectados al acomodar el equipo. Al reconectar, el perfil `lidar-l2` se
  reactivó solo y el driver retomó sin reiniciarlo.
- Grabación `2026-11-12_1333_departamento_vertical`: 135,1 s, 1621 nubes, 33884 IMU, 243 MB.
  Sin cortes de enlace durante la grabación; intervalo máximo entre nubes 84,5 ms (sin huecos).
- Mejora: `scripts/registrar_trayectoria.py` (nuevo) guarda la trayectoria de Point-LIO a 10 Hz y
  calcula largo, zona recorrida y **error de cierre**. `procesar_grabacion.sh` lo usa y agrega
  esos datos al `.txt` del mapa y un `_trayectoria.csv`. (El primer intento de medirlo falló porque
  el script temporal de Claude estaba en una carpeta que se borró al cambiar de sesión.)
- Mapa `2026-11-12_1339_departamento_vertical_pointlio.pcd`: 2,25 M puntos, 69 MB, ~8 × 4,4 m.
  Trayectoria estimada: zona de solo 1,11 × 0,65 m, largo 12,4 m, **error de cierre 1,06 m**.
  Sin errores en el registro de Point-LIO. Pendiente: confirmar con el usuario el recorrido real y
  revisar el mapa en RViz para saber si el SLAM siguió el movimiento.

## 2026-11-12 — Documentación de todo lo automático

- El usuario confirmó que la trayectoria corta del recorrido vertical es correcta: no se salió de
  una habitación. Quedan por confirmar si se volvió al punto de partida (error de cierre 1,06 m) y
  las medidas reales (el mapa da 7,97 × 4,38 m y 3,90 m de alto).
- **Criterio del usuario:** todo lo que Claude hace automáticamente tiene que quedar documentado
  con su procedimiento manual (quien use la guía puede no tener acceso al chat). Se revisó la
  sesión y se documentó lo que faltaba:
  - `scripts/revisar_grabacion.py` (nuevo): mensajes, frecuencia, intervalos y huecos de una
    grabación → paso 04 y paso 06.
  - `scripts/analizar_mapa.py` (nuevo): puntos, extensión de cada eje y trayectoria cada 10 s →
    paso 05 (4.1) y paso 06.
  - Paso 05: el modo manual ahora reproduce todo lo que hace `procesar_grabacion.sh` (tres
    terminales, trayectoria, copia de resultados) y cómo ver un mapa sin `ver_mapa.sh`.
  - Paso 01: medición de vibración con `medir_vibracion_imu.py` (5.1) y diagnóstico de cortes de
    red con `ip`, `/sys/class/net/eno1/carrier` y `journalctl -u NetworkManager`.
  - Pasos 03 y 06: detener un driver lanzado en otra terminal con
    `pkill -INT -f l2_driver.launch.py`. Verificado: `process has finished cleanly`, código 0.
    (Las dos primeras pruebas fallaron porque `pkill -f` también encontró ese texto en la línea de
    comando del shell de Claude y lo interrumpió; no afecta al uso desde una terminal normal.)

## 2026-11-12 — Mapa del departamento inclinado y trayectoria en el visor

- El usuario revisó el mapa: "bastante bueno", pero la habitación aparece **inclinada respecto de
  la grilla de RViz** y no se veía el recorrido.
- **Recorrido:** `ver_mapa.sh` ahora publica también la trayectoria con el nuevo
  `scripts/publicar_trayectoria.py` (`/trayectoria` como `nav_msgs/Path`, esferas verde/roja de
  partida/llegada en `/trayectoria_extremos`); `config/rviz/ver_mapa.rviz` tiene las vistas
  *Trayectoria* y *Extremos*. Primer intento: `rclpy.executors.ExternalShutdownException` al
  cerrarlo con SIGTERM; se agregó a las excepciones manejadas.
- **Inclinación:** `analizar_mapa.py` ahora busca los planos principales con RANSAC (muestra de
  40.000 puntos, ~3 s). El primer intento (RANSAC sobre todos los puntos) tardó más de 2 min y se
  canceló. Resultados: `sala_quieta` (horizontal, apoyado) 1,3–1,4°; `departamento_vertical`
  **13,5–15,4°**. Altura de la habitación medida entre planos: 2,75 m (la extensión de 3,90 m se
  debía a la inclinación).
- Primeros 4 s de IMU: en el departamento, desvío del giróscopo 0,24–0,31 rad/s (sensor en la
  mano, moviéndose) contra 0,006–0,09 rad/s con el sensor apoyado; gravedad a 20° del eje x del
  sensor (no estaba perfectamente vertical, eso Point-LIO lo compensa). La hipótesis del error
  de la IMU (eje Z ~2 m/s² bajo) no queda confirmada ni descartada.
- Conclusión provisoria: el mapa quedó torcido porque Point-LIO midió la gravedad con el sensor en
  movimiento. Se actualizó el procedimiento (paso 06): **arrancar con el sensor apoyado y quieto
  en la orientación de trabajo**. Prueba pendiente: repetir en vertical arrancando apoyado.
- (Continuación) `revisar_grabacion.py` ahora revisa también el **arranque** (primeros 4 s de IMU:
  aceleración media, eje de la gravedad y desvío del giróscopo con límite 0,1 rad/s → "QUIETO" o
  "EN MOVIMIENTO"). Departamento: EN MOVIMIENTO (0,24–0,31 rad/s); sala quieta: QUIETO. Así el
  análisis de arranque queda en un script y no solo en la bitácora.
- Captura del usuario de RViz (13:53): el mapa se ve como una "caja" inclinada respecto de la
  grilla, y aparece el aviso `Fixed Frame: No tf data. Actual err...` porque nadie publicaba el
  marco `map`. Se agregó a `ver_mapa.sh` un `static_transform_publisher` (`map` → `mapa_origen`);
  verificado en `/tf_static`. Esa ventana no mostraba la trayectoria porque se abrió con la versión
  anterior de `ver_mapa.sh`.

## 2026-11-12 — Reorganización de `scripts/` y `mapas/`

Pedido del usuario: separar los archivos en subcarpetas. Opciones elegidas (de las propuestas):

- **`scripts/` por función:** `sistema/` (`relevar_sistema.sh`), `red/` (`configurar_red_lidar.sh`,
  `verificar_udp_lidar.py`), `sensor/` (herramientas C++ `cambiar_modo_lidar` y `estado_lidar` con
  su `CMakeLists.txt`, antes en `scripts/herramientas_sdk/`, y `medir_vibracion_imu.py`),
  `grabacion/` (`grabar_lidar.sh`, `revisar_grabacion.py`) y `mapas/` (`procesar_grabacion.sh`,
  `registrar_trayectoria.py`, `ver_mapa.sh`, `publicar_trayectoria.py`, `analizar_mapa.py`).
  Movidos con `git mv`. Los scripts que calculan la raíz del repositorio pasaron de `..` a `../..`.
- **`mapas/` con una carpeta por mapa:** `mapas/<fecha>_<nombre>/` con `mapa.pcd`, `resumen.txt`,
  `trayectoria.csv` y `pointlio.log`. `procesar_grabacion.sh` genera esa estructura;
  `ver_mapa.sh` y `analizar_mapa.py` aceptan la carpeta (o un `.pcd` suelto). `.gitignore`:
  `mapas/**/*.log`.
- Mapas migrados. `sala_quieta` y `persona_caminando` se regeneraron (carpetas `1413` y `1412`)
  para tener trayectoria: cierre 8,6 cm y 5,2 cm con el sensor quieto; `sala_quieta` nivelado
  0,7–0,9°. Con el sensor quieto el "largo del recorrido" da 7,9 m en 90 s (temblor de la
  estimación): solo orientativo. Se incorporó el mapa `1403_departamento_vertical` que generó el
  usuario con `--rviz` (cierre 0,83 m contra 1,06 m de la corrida `1339`: varía entre corridas).
- `git rm` de los resúmenes viejos falló con `error: los siguientes archivos tienen contenido en
  stage diferente a los mismos y a HEAD` (se habían editado después del `git mv`); se resolvió con
  `git rm --cached`.
- Referencias actualizadas en todos los documentos (excepto esta bitácora, que conserva las rutas
  de cada momento), `CLAUDE.md`, `README.md` y `config/rviz/ver_mapa.rviz`. Verificado: ninguna
  referencia a rutas viejas y todos los scripts mencionados existen. Herramientas C++ recompiladas
  en `scripts/sensor/build/`.

## 2026-11-12 — Grabación `habitacion_vertical_rapido` incompleta y vigilante de datos

- El usuario grabó `2026-11-12_1432_habitacion_vertical_rapido` y quedó trabado en el paso 3. Estado
  encontrado: `ros2 bag record` seguía corriendo (~4 min) y `eno1` sin enlace. El kernel registró
  `eno1: Link is Down` a las 14:32:48, el mismo instante del último dato (nube e IMU);
  NetworkManager lo informó 6 s después (14:32:54). El usuario explicó que probablemente apretó
  mal Ctrl+C y desconectó el sensor creyendo que la grabación ya estaba cortada. Claude cerró la
  grabación con SIGINT.
- Resultado: 15 s útiles (181 nubes, sin huecos internos). Arranque EN MOVIMIENTO (giróscopo
  0,47–0,92 rad/s, gravedad a 42,5° del eje x): no se apoyó el sensor al empezar. Grabación marcada
  como incompleta en `docs/grabaciones.md`.
- **Falla detectada:** `revisar_grabacion.py` decía "sin huecos / grabación completa", porque un
  corte que dura hasta el final no deja intervalos largos entre mensajes. Se agregó la comparación
  del último dato con la hora de fin de `descripcion.txt` → ahora informa
  `GRABACIÓN INCOMPLETA` ("no llegaron datos durante los últimos 255 s"). Sin falsos avisos en la
  grabación buena del departamento.
- **Mejora:** `scripts/grabacion/vigilar_datos.py` (nuevo), lanzado por `grabar_lidar.sh` durante
  la grabación: si pasan más de 1,5 s sin nubes, aviso en pantalla con pitido cada 2 s (incluye
  "si ya terminaste, la grabación sigue abierta"); informa cuando vuelven los datos. Probado con
  el sensor desconectado y simulando datos con `ros2 bag play`.
- Documentado en los pasos 01 (hora exacta del corte con `journalctl -k`), 04 (aviso y grabación
  incompleta) y 06 (esperar el resumen antes de desconectar).

## 2026-11-12 — Habitación con arranque apoyado: se confirma la causa de la inclinación

- Grabación `2026-11-12_1442_habitacion_vertical_rapido`: 74 s, completa (sin huecos, datos hasta
  el final), arranque QUIETO (giróscopo 0,04–0,05 rad/s; el sensor estaba apoyado horizontal y
  después se lo llevó vertical).
- Driver detenido enviando SIGINT al proceso `ros2 launch` (padre del nodo) en lugar de
  `pkill -f`, para no afectar al shell de Claude.
- Mapa `2026-11-12_1445_habitacion_vertical_rapido`: 1,10 M puntos, **error de cierre 10,5 cm**
  (antes 1,06 m), inclinación de los planos horizontales **2,1–2,9°** (antes 13,5–15,4°).
  **Confirmado: la inclinación se debía a arrancar con el sensor en movimiento.** Quedan 2–3°
  (posible error de la IMU o el giro al levantarlo; A VERIFICAR). `analizar_mapa.py` detectó dos
  planos a z ≈ 1,9 m (techo) y no el piso.
- El usuario revisó el mapa `2026-11-12_1445_habitacion_vertical_rapido` en RViz: "se ve genial".
  **Objetivo de corto plazo cumplido: mapa 3D de una habitación recorriéndola con el LiDAR en la
  mano.** Paso 06 marcado como validado en el README.

## 2026-11-13 — Etapa 3: productos del mapa (paso 07)

Sin el sensor. Decisiones del usuario: la Jetson (etapa 4) pasa al documento siguiente, junto con
la etapa 5; ahora se hacen los productos de la etapa 3 y después el PDF del objetivo de corto plazo.
Paso 02 (USB) para otro día.

**Qué se hizo**

- `scripts/mapas/limpiar_mapa.py` (nuevo): voxel 3 cm, filtro estadístico de puntos sueltos,
  nivelación con el piso (RANSAC + segunda pasada con la franja del piso) llevando el piso a z = 0,
  alineación de paredes con los ejes; guarda `mapa_limpio.pcd`, `trayectoria_limpia.csv`,
  `transformacion.txt` y `limpieza.txt`. Universal para cualquier `.pcd` si se ve el piso; con
  control de seguridad (si hay más de 5 % de puntos debajo del "piso", no nivela) y opciones
  `--referencia techo`, `--sin-nivelar`, `--sin-alinear`. Habitación: 34 MB → 5,4 MB, piso/techo
  0,3–0,8°. `sala_quieta` (sin piso): no nivela y lo avisa; con `--referencia techo`, 0,5°.
- `scripts/mapas/generar_mapa_2d.py` (nuevo): grilla de 5 cm, ocupadas = ≥ 2 puntos entre 0,10 y
  1,80 m; libres = piso visto o ±20 cm de la trayectoria, con cierre morfológico; desconocidas el
  resto; `mapa_2d.pgm/.yaml/.png`. Habitación: 85 × 180 celdas (4,25 × 9,00 m), 41,7 % ocupadas
  (muebles: ~5 m² de superficies a 0,7–1,0 m de altura), 14,7 % libres, 43,6 % desconocidas.
- `scripts/mapas/ver_mapa_2d.sh` y `verificar_mapa_2d.py` (nuevos), `config/rviz/ver_mapa_2d.rviz`.
  `nav2_map_server` carga el mapa (`Read map ...: 85 X 180 map @ 0.05 m/cell`) y Nav2 recibe los
  mismos porcentajes, 0 % de otros valores.
- Documento `docs/pasos/07_productos_del_mapa.md`; paquetes agregados al paso 00 y a
  `versiones.md`; pasos 05 y 06, README, CLAUDE.md y `docs/mapas.md` actualizados.

**Qué falló y cómo se resolvió**

- Un ajuste de planos se colgó (más de 60 s): `np.linalg.svd` con `full_matrices=True` (valor por
  defecto) arma una matriz N × N. El mismo error estaba en `ransac_plano` de `analizar_mapa.py`.
  Corregido con `full_matrices=False` (0,3 s).
- `analizar_mapa.py` daba inclinaciones inconsistentes entre piso y techo de un mismo mapa (0,8° y
  3,3° en el mapa limpio, cuando un ajuste directo daba 0,1° y 0,3°): RANSAC sobre una muestra
  mezclaba bordes de muebles. Se agregó un reajuste iterativo con todos los puntos cercanos.
  Valores actualizados: sala 0,7°, departamento 13,5°, habitación 1,9° (antes 0,7–0,9°,
  13,5–15,4°, 2,1–2,9°).
- `free_thresh: 0.25` en el `.yaml` hacía que Nav2 interpretara las celdas desconocidas (205, p =
  0,196) como **libres**. Corregido a `0.196` (estándar de ROS) y verificado con
  `verificar_mapa_2d.py`.
- Los visores dejaban procesos huérfanos (`map_server`, `static_transform_publisher`,
  `pcd_to_pointcloud`) al terminarlos con SIGTERM, y `kill -INT` no los cerraba: en un script, los
  procesos en segundo plano **ignoran SIGINT**. Solución: `setsid` + `kill -TERM` al grupo, y
  `trap` de EXIT/INT/TERM. Probado en tres casos (cierre de RViz, Ctrl+C, SIGTERM): 0 procesos
  restantes. El vigilante de `grabar_lidar.sh` también pasa a cerrarse con SIGTERM; prueba de
  grabación con datos simulados: termina bien.
- Dos pruebas se interrumpieron porque `pkill -f` encontró el patrón en la línea de comando del
  propio shell de Claude (no afecta al uso normal).
- El usuario revisó el mapa 2D: "para cómo se realizó el escaneo, está bastante bien"; queda así.
  Altura del robot con el sensor: algo menos de 1,8 m, se mantiene 1,80 m como margen. Gemelo de
  Gazebo y altura definitiva pasan al documento siguiente (con la Jetson y la etapa 5). Se aclaró
  que Gazebo es para simulación; la localización usa el mapa 2D (AMCL) o el 3D.

## 2026-11-13 — Etapa 6: documento PDF v0.1.0 (paso 08)

- El usuario instaló `weasyprint` 61.1 y `python3-markdown` 3.5.2. Fuentes Open Sans y DejaVu Sans
  Mono ya disponibles.
- Se armó la generación: `docs/pdf/fuente/documento.yaml` (datos y versión), `estilos.css`
  (formato de `docs/FORMATO_DOCUMENTO.md`: portada con banda azul y logo en recuadro blanco, índice
  con líneas de puntos y números de página, encabezado con el emblema de la UTN, pie, tablas,
  recuadros concepto/nota/importante/peligro) y `scripts/documentacion/generar_pdf.py`. Emblema
  para el encabezado: `assets/logo_utn_emblema.png`, recortado del logo.
- Contenido (15 archivos en `docs/pdf/fuente/capitulos/`): 1 Resumen, 2 Conceptos, 3 Materiales,
  4 Instalación, 5 Sensor, 6 Driver, 7 Grabación, 8 SLAM, 9 Mapeo, 10 Procesamiento del mapa,
  11 Problemas frecuentes, anexos A Parámetros, B Versiones, C Archivos, D Referencias. Sin la
  Jetson ni el trabajo futuro (próximo documento). Resultado: 40 páginas, 0,7 MB.
- Revisión página por página: se corrigió una página casi vacía (recuadro de 7.3 movido antes de
  los comandos) y se limitó la altura de las figuras a 80 mm. La captura de RViz sigue pasando a la
  página siguiente: no entra en los 72 mm que quedan (medido con el *layout* de WeasyPrint); se deja
  así. Un intento con `max-height` no cambiaba la paginación; se usa `height: 80mm`.
- Documento del paso: `docs/pasos/08_documento_pdf.md`.

## 2026-11-13 — PDF con la marca DataPyme y la colaboración de la UTN

- **Decisión del usuario:** el documento es **de DataPyme**, con sus colores y su logo como en el
  documento de referencia; la UTN FRSF figura como institución colaboradora, con su logo. Esto
  reemplaza la indicación anterior de CLAUDE.md y `docs/FORMATO_DOCUMENTO.md` (que prohibía la marca
  DataPyme); ambos actualizados.
- Logos extraídos del PDF de referencia con `pdfimages`: `assets/logo_datapyme.png` (portada, 717 ×
  717, con su máscara) y `assets/logo_datapyme_icono.png` (encabezado). Verde medido: `#108550`. Se
  quitó `assets/logo_utn_emblema.png` (ya no se usa).
- Portada: logo de DataPyme en la banda verde; debajo de la tabla, "Proyecto realizado en
  colaboración con la UTN Facultad Regional San Francisco" y el logo de la UTN; pie "DataPyme ·
  Documentación técnica · En colaboración con la UTN FRSF". Páginas interiores: ícono de DataPyme en
  el encabezado; pie "DataPyme · En colaboración con la UTN Facultad Regional San Francisco ·
  Página N". Resumen: "proyecto de DataPyme … en conjunto con la UTN FRSF".
- Detalle: WeasyPrint no aplica `gap` en *flex* (el texto quedaba pegado al logo de la UTN y al
  ícono): se usa `margin-right`.

## 2026-11-13 — PDF: sin el recuadro de polaridad; repositorio público

- Por pedido del usuario se quitó del PDF el recuadro "Polaridad de la fuente" (capítulo 5.1) y la
  frase del capítulo 3 que remitía a él. El procedimiento de medición sigue en
  `docs/pasos/01_conexion_ethernet.md`.
- El usuario va a hacer público el repositorio: se quitó "(privado)" de la portada del PDF
  (`documento.yaml`) y de `docs/FORMATO_DOCUMENTO.md`. PDF regenerado (40 páginas).
- El repositorio pasó a ser **público** (2026-11-13). Claude advirtió que el historial incluye el
  PDF de referencia interno de DataPyme, el PDF del R1 con las credenciales de fábrica del robot
  (`unitree` / `123`), los manuales de Unitree y el correo del autor en los commits, y propuso
  reescribir el historial y publicar en un repositorio nuevo. El usuario decidió dejarlo como está
  por ahora. CLAUDE.md actualizado: repositorio público, no subir credenciales ni documentos
  internos.

## 2026-11-16 — PDF v0.1.0: ajustes del usuario

- El usuario corrigió el texto de la sección 1.2 del resumen ("Para estudiantes y docentes con
  conocimientos básicos, medios o avanzados…").
- Se quitó el subtítulo de la portada ("Del sensor nuevo al mapa de una habitación"). En
  `generar_pdf.py` el subtítulo pasa a ser opcional: solo se muestra si está en `documento.yaml`.
- PDF regenerado (40 páginas) y revisado por el usuario antes de subirlo.

## 2026-11-17 — Paso 02: conexión por USB (documentado, sin probar el cambio de modo)

- El usuario conectó el USB-C del módulo adaptador. Al principio la PC no veía nada (cable sin
  conectar); al conectarlo: `QinHeng Electronics USB Single Serial` (`1a86:55d3`), driver
  `cdc_acm`, `/dev/ttyACM0` (grupo `dialout`, el usuario ya pertenece), nombre fijo
  `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5A2A026354-if00`. No hace falta instalar drivers.
- Con el sensor en modo Ethernet, `estado_lidar serie 5` dio `[WARNING] Serial port timeout!` y
  ningún paquete: confirma que solo una interfaz está activa.
- ModemManager revisó el puerto al conectarlo (`couldn't check support for device ... not
  supported by any plugin`); se documentó como posible causa de problemas.
- No se pudo pasar a USB en el momento: el enlace Ethernet se había cortado a las 11:09:30
  (`eno1: Link is Down`, justo antes de conectar el USB) y la orden de cambio viaja por Ethernet.
  El usuario decidió **no probarlo ahora**, sino documentar si por USB se puede hacer lo mismo,
  cómo pasar de una conexión a la otra a mano y qué cambia en cada caso.
- Documento `docs/pasos/02_conexion_usb.md`: comparación Ethernet/USB, reconocimiento del
  adaptador (verificado), cómo saber en qué modo está el sensor, cambio de modo en los dos
  sentidos (`cambiar_modo_lidar`, y alternativas con el driver y con el ejemplo `set_to_udp_mode`
  del SDK), uso por USB, diagnóstico y problemas frecuentes. Lo no probado, marcado A VERIFICAR.
- (Continuación) PDF **v0.1.1**: nota en el resumen (todo lo de la guía se puede hacer por
  Ethernet o por USB; los ejemplos usan Ethernet) y sección 5.7 reescrita y breve ("Ethernet o
  USB": una conexión a la vez, cambio con `cambiar_modo_lidar` + apagar y prender, tabla de qué
  cambia, Ethernet para el robot). Tabla de alcance actualizada. 40 páginas. Se quitó el
  `v0.1.0.pdf` de `docs/pdf/salida/` (queda en el historial). Pendiente de revisión del usuario
  antes de subir.
- (Continuación) **Mapa en tiempo real:** el usuario probó en otra sesión (2026-11-17) el SLAM en
  vivo: driver en tmux + `ros2 launch point_lio mapping_unilidar_l2.launch.py rviz:=true`; funcionó
  correctamente. Se documentó en el paso 05 (sección 7) y en el PDF (sección 8.6): arrancar quieto,
  Decay Time de 30 s de *CloudRegistered* en la configuración de RViz de Point-LIO, guardar con
  Ctrl+C y copiar `scans.pcd`, y la recomendación de grabar al mismo tiempo (A VERIFICAR la carga).
- PDF v0.1.1 final: 41 páginas (USB en 5.7 y mapa en tiempo real en 8.6). Revisado y aprobado por
  el usuario.

## 2026-11-17 — Mapa Oficina_1 y corrección de la nivelación de `limpiar_mapa.py`

- Mapa del usuario `2026-11-17_1019_Oficina_1` (generado con `procesar_grabacion.sh` desde
  `bags/2026-11-17_1014_Oficina_1`). Grabación: 110 s, completa, arranque QUIETO. Mapa: 2,0 M de
  puntos (61 MB), ~8 × 9,1 × 3 m, inclinación 1,4°, error de cierre 0,45 m (vuelta al punto de
  partida: a confirmar), recorrido corto (zona 0,78 × 1,09 m).
- **Problema encontrado:** `limpiar_mapa.py` niveló con el piso (corrigió 3,7°) y el **techo quedó
  torcido 3,3–4,1°** (antes 1,4°). En la oficina el piso se ve poco (3,5 % de los puntos, tapado por
  escritorios y sillas) y su plano RANSAC no es confiable.
- **Solución:** la horizontal se toma del plano horizontal con **más puntos** (reajustado con todos
  sus puntos con `refinar_plano`); el piso solo define z = 0. Opción nueva
  `--orientacion auto|piso|techo`. Control final: inclinación de las franjas de piso y techo medida
  con todos sus puntos (`inclinacion_franja`), aviso si supera 1,5°. Primer control con la normal
  de RANSAC del piso daba 3,1° (falso aviso); medido con la franja, 1,3°.
- Resultados: Oficina piso 1,3° / techo 0,0°; habitación piso 0,5° / techo 0,0° (antes 0,3–0,8° y
  0,8–1,0°); `sala_quieta` sigue sin nivelar sin `--referencia techo` (11 % de puntos bajo el plano
  más bajo) y con `--referencia techo` queda en 0,2°.
- Productos regenerados: habitación (`mapa_limpio`, 2D prácticamente igual: 41,7 % ocupadas, 14,1 %
  libres) y oficina (limpio 8,4 MB; 2D 283 × 252 celdas, 80 % desconocido).
- Actualizados: paso 07, `docs/mapas.md`, `docs/grabaciones.md`, CLAUDE.md y el capítulo 10 del
  PDF (pendiente de generar la v0.1.2 y de la revisión del usuario).
- PDF **v0.1.2** (41 páginas): capítulo 10 con la nivelación nueva (horizontal del plano con más
  puntos, control de piso y techo), salidas e imagen del mapa 2D regeneradas. Paso 07 actualizado
  con las cifras del 2D regenerado (origen −2,491 / −3,805; libres 14,1 %; verificado con Nav2).
  Revisado y aprobado por el usuario.

## 2026-11-20 — Documento 2: el L2 en el robot y la navegación (objetivos 1 y 2)

**Equipo:** sin sensor conectado y sin robot. Todo se probó con grabaciones reales y en Gazebo.

- **Decisiones del usuario:** el siguiente documento es un **PDF separado**, con los objetivos al
  centro: (1) pasarle al robot un mapa ya hecho para que lo reconozca y se mueva por él, y (2) usar
  el LiDAR en tiempo real para esquivar obstáculos al moverse solo. Hay que **implementarlo y
  probarlo** donde se pueda, y documentar todo paso a paso (instalación, configuración y
  simulación). La etapa queda separada de la primera: `docs/robot/`, `scripts/navegacion/`,
  `scripts/simulacion/`, `config/navegacion/`, `config/simulacion/`, `docs/pdf/fuente_robot/`.
- **R01 (Jetson, sin validar):** el paso 09 pasó a `docs/robot/pasos/01_lidar_en_el_robot.md`.
  Herramienta nueva `scripts/sensor/cambiar_ip_lidar` (compila y valida IPs; **no probada con el
  sensor**). El panel del R1 tiene un solo RJ45: hace falta un switch para el sensor y la PC.
  Montaje provisorio: sensor **invertido** y **adelantado 0,20 m** (derecho no ve nada por debajo
  de su altura; invertido sobre la cabeza, el cuerpo le tapa el piso cercano).
- **Instalación:** Nav2, Gazebo Harmonic y `ros_gz` ya estaban en la PC. Faltaba
  `ros-jazzy-pointcloud-to-laserscan`: el asistente no pudo usar `sudo` (pide contraseña sin
  terminal) y lo instaló el usuario (2.0.2-3noble.20261105.112224).
- **Implementado:** `base_nivelada.py` (odometría Point-LIO → `odom -> base_footprint` nivelado),
  `filtro_cuerpo.py`, `navegacion.launch.py` (modos localizacion / navegacion / obstaculos, con
  sensor o grabación), `nav2_lidar.yaml` (desde `nav2_params.yaml` de Jazzy), evaluadores y
  `probar_con_grabacion.sh`, `puente_cmd_vel_r1.py` (límites + watchdog), sala de prueba, generador
  de mundos de Gazebo desde el mapa 2D, robot simplificado y `probar_navegacion_sim.py`.
- **Objetivo 1 con datos reales (habitación, grabación del mapa):** error medio de AMCL 0,12 m
  (98 % del tiempo bajo 0,2 m). Arrancando con una pose equivocada (0,5 m y 20°), se corrigió solo a
  los 31 s y después se mantuvo bajo 0,2 m. **Oficina: falla** (AMCL diverge; mapa con 80 %
  desconocido y recorrido de menos de 1 m²). Falta probar con una grabación nueva del mismo lugar.
- **Objetivo 2 con datos reales:** `persona_caminando` frente a `sala_quieta`: grupo dinámico más
  grande del costmap de 30–50 celdas contra 10–20 en los primeros 35 s; después, una zona grande
  (hasta 500 celdas) que no se sabe qué fue (A CONFIRMAR con el usuario). Prueba cualitativa.
- **Simulación (objetivos 1 y 2 juntos):** 4 de 4 corridas llegaron al destino (6,9–7,5 m, con una
  puerta), AMCL con 5–6 cm de error medio, la caja que aparece en el camino se esquiva con un plan
  nuevo a 0,66–0,70 m y el costmap la borra al quitarla.

Problemas encontrados y cómo se resolvieron:

1. Costmap suelto sin activar: `Waiting for service costmap/costmap/get_state...` → el nodo se
   llama `/costmap`; se lo puso en el espacio de nombres `/obstaculos`.
2. `Failed to activate costmap because transform from base_footprint to odom did not become
   available before timeout` → con grabación, los gestores de ciclo de vida arrancan después de la
   reproducción; `initial_transform_timeout: 60.0`. Con tiempo simulado, `bond_timeout: 0.0`
   (`Server obstaculos/costmap was unable to be reached after 4.00s by bond`).
3. Lo que pasaba por delante del sensor quedaba marcado para siempre en el costmap → la fuente de
   la nube filtraba a 0,10–1,80 m y descartaba los rayos al techo; fuente 0–3 m, capa 0,10–1,80 m.
   Además la grilla de vóxeles llegaba solo a 1,6 m (16 × 0,10): ahora 16 × 0,125 m.
4. AMCL con incertidumbre creciente (error medio 0,26 m) → `alpha1..5` de 0,2 a 0,05 (0,12 m).
5. Robot simulado sin moverse: `Failed to make progress` y `Robot to approach for 1.200000 seconds
   away from collision` → el LiDAR veía el propio cuerpo; `filtro_cuerpo.py`.
6. Robot detenido antes de la puerta de 1 m → radio 0,26 m, inflado 0,45 m, controlador a 10 Hz
   (`Control loop missed its desired rate of 20.0000 Hz`).
7. Robot a 0,18 m del destino sin terminar → la zona "stop" del `collision_monitor` frenaba también
   el giro frente a la pared; pasó a `slowdown` 40 %, y el destino de la prueba mira hacia la sala.
8. AMCL saltó a (0, 0) en la prueba (`Setting pose (30.288000): 0.000 0.000 0.000`) →
   `BasicNavigator` publica esa pose si no se le da una; la prueba le pasa la pose de inicio.
9. La odometría de Gazebo (`OdometryPublisher`) está en coordenadas del mundo, no desde el inicio
   (error de la prueba, corregido).
10. `filtro_cuerpo.py` no publicaba nada con grabaciones (`"base_footprint" passed to lookupTransform
    argument target_frame does not exist` en la depuración, y antes `Lookup would require
    extrapolation into the future`) → esperar la transformada dentro del callback colgaba el nodo
    con el reloj de la grabación; ahora no espera y usa la transformada más reciente si la exacta no
    llegó. Mientras tanto, quedaron **dos lanzamientos corriendo a la vez** (los `pkill -f` del
    asistente coincidían con su propia línea de comandos y fallaban): resultados de localización de
    1,4 m de error. `probar_con_grabacion.sh` ahora se niega a correr si encuentra otro Point-LIO,
    Gazebo o reproducción.
11. El evaluador de localización no terminaba al acabar la grabación (el reloj simulado se detiene
    y los temporizadores de ROS también) → el corte por inactividad usa el reloj de la PC (60 s:
    en la oficina el sensor estuvo quieto 33 s y AMCL solo publica con movimiento).

Pendiente: probar con el sensor `cambiar_ip_lidar` (R01, 2.3) y la localización con una grabación
nueva de la habitación; confirmar qué pasó después de los 35 s en `persona_caminando`; todo lo del
robot (R01, R06).
- (Continuación) **PDF del documento 2 v0.1.0** (34 páginas):
  `docs/pdf/salida/Guia_Navegacion_R1_LiDAR_L2_v0.1.0.pdf`, generado con
  `generar_pdf.py --fuente docs/pdf/fuente_robot` (opción nueva; sin ella, la guía 1 sale con el
  texto idéntico, comprobado con `pdftotext`). Revisión página por página: la tabla de la portada
  con 8 filas se superponía con el bloque de la UTN (se dejó en 6) y los bloques de código dentro de
  listas numeradas salían como texto corrido (se reescribieron como párrafos "Paso N."). Pendiente
  de revisión del usuario.

## 2026-12-23 — Etapa del robot en Humble (información nueva de la Jetson)

**Información nueva** (2026-12-04, del compañero que trabaja la movilidad del R1): la Jetson tiene
**Ubuntu 22.04 + ROS 2 Humble** (no 20.04 como se supuso en R01; la imagen de fábrica documentada
es JetPack 5.1.1 con 20.04, así que la unidad fue actualizada o reinstalada; JetPack/L4T A
VERIFICAR). El compañero ya teleopera la parte superior con un visor XR, en Humble sobre la
Jetson; se comparten el RJ45 del panel, la red `192.168.123.x`, la configuración de ROS 2 y los
recursos de la Jetson.

**Decisión del usuario:** todo lo que corra en el robot (o hable en vivo con él) va en **Humble**;
la PC sigue con **Jazzy** para la etapa 1 y la simulación con Gazebo Harmonic. Objetivo de la
sesión: dejar probado en Humble (contenedor `osrf/ros:humble-desktop` en la PC) todo lo que va a
correr en la Jetson.

**Equipo:** sin sensor conectado (`eno1` sin enlace, sin `/dev/ttyACM0`) y sin robot. Docker no
estaba instalado; el asistente no puede usar `sudo` y la instalación la hace el usuario.

- **Tarea 1 — Relevamiento de la Jetson:** script nuevo `scripts/sistema/relevar_jetson.sh` (sin
  `sudo`, no modifica nada; al final llama a `relevar_sistema.sh`). Probado en la PC (6 s, informa
  "no es una Jetson"). Es lo que va a correr el compañero en el robot. R01 4.1 actualizado.
- **Instalación (usuario):** `docker.io` 29.1.3, `qemu-user-static` 8.2.2 y `binfmt-support`;
  usuario agregado al grupo `docker`. La sesión del asistente seguía sin el grupo
  (`permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`):
  se usó `sg docker -c "..."` hasta reiniciar la sesión.
- **Contenedor Humble:** `config/docker/humble/Dockerfile` (base `osrf/ros:humble-desktop`, paquetes
  de Humble del robot, usuario `unitree` con uid 1000) y `scripts/sistema/contenedor_humble.sh`.
  Espacios de trabajo aparte, `~/lidar_ws_humble` y `~/lidar_ws_arm64`, clonados en los mismos
  commits: si el contenedor compilara en `~/lidar_ws` pisaría los `build/`/`install/` de Jazzy.
  Imagen x86: 3 min.
- **Tarea 2 — Driver y grabación en Humble:** el driver y las herramientas de `scripts/sensor/`
  compilan **sin cambios** (17 s; herramientas en `build_humble/`). Prueba en vivo con el sensor:
  **pendiente** (no había sensor). Scripts independientes de la distribución: los `source
  /opt/ros/jazzy/setup.bash` de `procesar_grabacion.sh`, `ver_mapa.sh` y `ver_mapa_2d.sh` toman
  `$ROS_DISTRO` (o la distribución de `/opt/ros`). `grabar_lidar.sh`: Humble **no tiene `--topics`**
  en `ros2 bag record`; el script lo detecta con `--help` y avisa si falta MCAP. `--once` y
  `--field` de `ros2 topic echo` existen en Humble. Probado en Humble (236 nubes, 4944 IMU en 20 s) y
  de nuevo en Jazzy (sin cambios), y `procesar_grabacion.sh` en Jazzy (mapa
  `2026-12-23_0932_habitacion_jazzy_ref`).
- **Grabaciones entre distribuciones:** Humble **no** abre las de Jazzy
  (`Exception on parsing info file: yaml-cpp: error at line 15, column 11: bad conversion`;
  al reproducir el `.mcap` suelto: `yaml-cpp: error at line 1, column 12: bad conversion`): Jazzy
  escribe el `metadata.yaml` versión 9 con el QoS como lista con nombres, y Humble entiende la
  versión 5 con el QoS como texto con números. Herramienta nueva
  `scripts/grabacion/grabacion_para_humble.py` (enlaces duros, no ocupa espacio): con la copia,
  Humble la reproduce (12,0 Hz / 250 Hz) y `revisar_grabacion.py` da lo mismo. Jazzy **sí** abre y
  reproduce las de Humble sin cambios (el caso del robot: grabar en la Jetson, procesar en la PC).
- Problemas del contenedor resueltos: (1) el `ros2` de Humble usaba el daemon de Jazzy de la PC
  (`xmlrpc.client.ResponseError: ResponseError("unknown tag 'rclpy.type_hash.TypeHash'")`), porque
  con `--net=host` comparten el puerto local; `contenedor_humble.sh` hace `ros2 daemon stop` con
  Jazzy antes de abrir. (2) Contenedor en UTC: carpetas con 3 h de diferencia y falso aviso de
  `revisar_grabacion.py` ("no llegaron datos durante los últimos 10800 s"); se monta
  `/etc/localtime`. (3) Un `pkill -f "[r]os2 bag play"` del asistente volvió a cortar su propia
  línea de comandos (la contenía literalmente); se cerró la reproducción por PID.
- **Python 3.10:** todos los `.py` del repositorio compilan con el Python 3.10.12 de Humble y no
  usan funciones de 3.11+.
- Documento nuevo: `docs/robot/pasos/07_humble_en_la_pc.md` (R07).
- **Tarea 3 — Point-LIO en Humble:** compila sin cambios (56 s, 2,6 GB de memoria). Mapa de la
  habitación en Humble: 1 102 546 puntos, **idéntico punto por punto** al mapa original de Jazzy
  del 2026-11-12 (herramienta nueva `scripts/mapas/comparar_mapas.py`). Las primeras corridas de
  Jazzy de hoy daban otro mapa, estable entre corridas (1 098 193 puntos, cierre 0,067–0,072 m,
  trayectoria hasta 0,32 m distinta). Causa: `procesar_grabacion.sh` empezaba a reproducir antes de
  que Point-LIO estuviera suscripto y se perdía la primera nube (no se actualizó ningún paquete de
  ROS desde el 2026-11-12; sí `libc6` el 17/11 y el núcleo el 13/11). Corregido con
  `ros2 bag play -d 2`: Jazzy volvió a 1 102 546 puntos, idéntico a Humble. El error de cierre
  varía 1–2 cm con el mismo mapa (lo mide `registrar_trayectoria.py` con el reloj de la PC). Paso
  05 actualizado (nota). Se dejaron en `mapas/` tres corridas de prueba (ver `docs/mapas.md`).
- **Tarea 4 — Navegación en Humble:** `config/navegacion/nav2_lidar_humble.yaml` (desde el
  `nav2_params.yaml` de `ros-humble-nav2-bringup` 1.1.20, con los cambios del proyecto y las
  diferencias de versión marcadas `HUMBLE`); `navegacion.launch.py` elige el archivo por
  `$ROS_DISTRO`. Errores resueltos: (1) modo obstáculos en Humble, `Waiting for service
  obstaculos/costmap/get_state...`: el ejecutable `nav2_costmap_2d` fuerza el nombre
  `/costmap/costmap`; parámetros bajo `costmap: costmap:` y tópicos renombrados a `/obstaculos/...`.
  (2) `[ZonaLenta]: Error while getting polygon parameters: parameter 'ZonaLenta.points' has invalid
  type`: en Humble es una lista plana de números. (3) Con Fast DDS, una corrida del modo navegación
  se colgó en `Configuring map_server`; con CycloneDDS arranca completa. (4) Al cerrar, en Humble
  `RCLError: failed to initialize wait set: the given context is not valid` en `filtro_cuerpo.py`:
  corregido el manejo del cierre en los 5 nodos propios (en Jazzy ahora también cierran sin el
  "process has died" de `base_nivelada.py`). Resultados (mismas grabaciones, mismo día):
  localización 0,126 m (Fast DDS) y 0,101 m (CycloneDDS) contra 0,136 m de Jazzy hoy (0,121 m el
  20/11); pose equivocada corregida a los 36,0 s (Jazzy hoy 34,6 s); obstáculos con el mismo patrón
  cualitativo, con mucha variación entre corridas también en Jazzy; puente `--simular` idéntico.
  Pila completa (modo navegación, destino y puente simulado): los 8 servidores activos, destino
  aceptado, recuperaciones y `/cmd_vel` hasta el puente; el planificador no encuentra camino porque
  la trayectoria de la grabación pasa siempre por celdas ocupadas (sensor en la mano sobre los
  muebles): **el seguimiento de un camino por MPPI en Humble queda A VERIFICAR**. Jazzy vuelto a
  probar después de los cambios (localización, obstáculos).
- **Tarea 6 — Entorno de ROS 2 compartido:** `config/robot/entorno_ros_robot.sh` (se carga con
  `source`): CycloneDDS, `ROS_DOMAIN_ID=1` (otro con `DOMINIO_LIDAR`), modo `local`
  (`ROS_LOCALHOST_ONLY=1` en Humble, `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` en Jazzy) para la fase 1
  y modo `red` (`CYCLONEDDS_URI` con la interfaz `ROBOT_IFACE`, por defecto `eth10`, A VERIFICAR).
  Todos los valores **A ACORDAR con el equipo de movilidad**. Probado en el contenedor Humble: el
  mismo entorno recibe, un nodo en el dominio 0 no; el modo red funciona con otra interfaz y avisa
  si `eth10` no existe. R01 4.7 reescrita (proponía `ROS_AUTOMATIC_DISCOVERY_RANGE`, opción de
  Jazzy): cada equipo en su dominio, el puente R06 habla con el robot por el SDK (dominio 0) y
  recibe `/cmd_vel` en el 1, `domain_bridge` si hay que compartir algún tópico.
- **Tarea 5 — Compilación aarch64 con QEMU:** imagen `lidar-humble:arm64` (base
  `ros:humble-ros-base`, 13 min 24 s). Driver (2 min 51 s, con `lib/aarch64/libunilidar_sdk2.a`) y
  herramientas del sensor (37 s) compilan sin cambios. Point-LIO: primero
  `Could NOT find OpenSSL ... (missing: OPENSSL_CRYPTO_LIBRARY)` (falta `libssl-dev` en ros-base;
  agregado a la imagen y a la lista de la Jetson); con él instalado seguía igual y después
  `Could NOT find FLANN (missing: FLANN_LIBRARY)`: bajo QEMU, CMake no encuentra librerías en
  `/usr/lib/aarch64-linux-gnu` y sí por `/lib/aarch64-linux-gnu` (misma carpeta; un proyecto mínimo
  falla igual; `CMAKE_LIBRARY_PATH` no alcanzó). Con las tres rutas explícitas compila (7 min 49 s,
  3,1 GB, `MP_PROC_NUM=1`). Binarios `ARM aarch64`; emulados, Point-LIO arranca y el driver abre el
  puerto 6201. R07 sección 8.
- **Tarea 7 — Documentación del robot:** R01 reescrito: sección 4 con **Humble nativo** como camino
  principal (Docker con Jazzy y Foxy descartados, con el porqué: la Jetson ya tiene Humble y el
  equipo de movilidad lo usa; una segunda distribución no se comunica de forma confiable y duplica
  recursos en una máquina compartida), tabla de lo verificado y datos de la Jetson al día; 3.1
  alimentación con los datos de la batería (6000 mAh, ~194–199 Wh, 9S, 32,4/33,12 V nominales, 37,8 V
  cargada), XT30 de 24 V, cadena con fusible lento 1–2 A y DC-DC de entrada amplia, consumo
  (~0,5–0,6 A desde 24 V, 3–4 min de autonomía) y qué verificar (prueba previa con fuente de 24 V);
  3.2 red compartida (switch obligatorio, plan de IPs `.62` / `.51` / `.2` A ACORDAR); sección nueva
  5 "Convivencia con la teleoperación" (marcha de alto nivel y modo debug no a la vez; dominios; la
  Jetson solo graba en la fase 1; medir con `tegrastats` y `htop`); secciones 6–9 renumeradas y con
  comandos de Humble. R02: sección 5 con los paquetes de Humble para la Jetson (sin Gazebo). R03,
  R04, R06: `$ROS_DISTRO` y notas para Humble; R05: solo Jazzy. README y CLAUDE.md (decisión
  Jazzy en la PC / Humble en el robot, estado, etapa 4 corregida). El PDF del documento 2 **no** se
  regeneró (decisión del usuario).
- **Tarea 8 — Lista del día del robot:** `docs/robot/checklist_dia_del_robot.md`. Antes del día:
  relevamiento por el equipo de movilidad, acuerdos, respaldo del NVMe coordinado con ellos (la
  Jetson ya no tiene la imagen de fábrica), compras, prueba de la alimentación con fuente de 24 V,
  red del sensor. El día: seguridad, respaldo, relevamiento, red, alimentación (XT30 y parada de
  emergencia), datos del sensor, instalación, driver, recursos, grabación de prueba (procesada en la
  PC con Jazzy) y puente (`--simular`, después el robot en su soporte).

**Pendiente** (del robot o del equipo de movilidad): relevamiento de la Jetson; acuerdos de RMW,
dominio, IPs e interfaz; respaldo del NVMe; todo lo de la lista del día del robot. Sin robot:
prueba en vivo con el sensor en Humble (driver, `estado_lidar`, por Ethernet y por USB), ensayo de
`cambiar_ip_lidar` con el sensor (R01, 2.3) y seguimiento de un camino por MPPI en Humble.

## 2026-12-23 (continuación) — Disco, SDK de Unitree en el puente y grabación "como el robot"

El usuario aprobó el cambio de `procesar_grabacion.sh` (espera de 2 s).

- **Disco:** Docker ocupaba 9,6 GB (`docker system df -v`). Con la confirmación del usuario se
  borraron `lidar-humble:arm64`, `ros:humble-ros-base`, dos imágenes viejas sin nombre (arm64 antes
  de `libssl-dev` y x86 antes de reconstruirla), `~/lidar_ws_arm64` y `scripts/sensor/build_arm64`.
  Quedan `lidar-humble:x86` (5,09 GB) y su base `osrf/ros:humble-desktop` (comparten capas): Docker
  en 5,1 GB, `/` de 13 a 17 GB libres. La estimación previa (6,5–7 GB) fue alta por las capas
  compartidas. R07 8 indica cómo regenerar la imagen aarch64.
- **Puente con el SDK real, sin robot:** `unitree_sdk2_python` commit `814556d` (1.0.1) y
  `cyclonedds==0.10.2` en el contenedor Humble. Hallazgos del SDK: `unitree_sdk2py/r1` no tiene
  `__init__.py` y `pip install .` no incluye el módulo del R1 (`No module named
  'unitree_sdk2py.r1'`); `pip install --user -e .` falló con el pip 22 (`setup.py develop` quiso
  escribir en `/usr/local`): se usa desde el código fuente por `PYTHONPATH`, que ahora agrega
  `entorno_ros_robot.sh`. No hay rueda de `cyclonedds==0.10.2` para aarch64: se probó compilarla
  contra la CycloneDDS de ROS (prefijo de enlaces, `CYCLONEDDS_HOME`). La API del R1 coincide con
  la del puente (`LocoClient`, servicio `sport`; `Move` = `SetVelocity(..., duración 1 s)`).
  Herramienta nueva `scripts/navegacion/robot_r1_falso.py` (servidor del SDK que atiende el
  servicio de marcha). **El SDK y rclpy conviven en el mismo proceso** (CycloneDDS o Fast DDS en
  ROS, modo local o red, `cyclonedds` con su librería o con la de ROS): 20 órdenes/s limitadas,
  `StopMove` del watchdog y del cierre. No hizo falta separar el puente en dos procesos. Problema
  encontrado: las llamadas del SDK esperan respuesta y, sin robot, cada una bloqueaba 10 s
  (`SetTimeout(10.0)`): el watchdog llegaba ~5 s tarde y el cierre tardaba ~10 s. El puente ahora
  envía desde un hilo aparte (siempre la orden más reciente), con `--timeout-sdk 0.2` y avisos
  `EL ROBOT NO RESPONDE: código 3102/3104`; watchdog a 0,2 s y cierre en 0,1–0,3 s en todos los
  casos. `--simular` vuelto a probar en Humble y Jazzy. R06 sección 3 nueva.
- **Grabación "como el robot" (R08, procedimiento):** `docs/robot/pasos/08_grabacion_como_robot.md`.
  Aclaración: con una grabación no se prueba el lazo cerrado (no obedece las órdenes); se mide que
  el planificador encuentre camino, que MPPI y el `collision_monitor` den órdenes y la coincidencia
  entre la orden y el movimiento real. Sensor **invertido** (como `montaje_robot.yaml`; derecho a
  esa altura no ve nada por debajo), +X adelante, 1,55 m provisorio, persona detrás del soporte,
  0,2–0,3 m/s, ruta A → B por piso libre a ≥ 0,5 m de los obstáculos; grabación de mapa (quieta 5 s
  en B) y grabaciones de ida que empiezan en A con el mismo rumbo. Nuevo: `montaje_prueba_robot.yaml`
  (caja del filtro que incluye a la persona detrás), prueba `navegacion` en
  `probar_con_grabacion.sh` con `evaluar_navegacion.py` (destino `t=<s>`, `fin` o `x,y,yaw`;
  reintenta mientras `bt_navigator` rechaza destinos al activarse en Humble), y en el launch la pose
  inicial de la base desde `trayectoria_limpia.csv` para montajes con el sensor desplazado (con
  `mano` no cambia: Jazzy vuelto a probar, 0,132 m). Prueba de punta a punta en Humble con la
  grabación de la habitación: funciona (los números no sirven con esa grabación). Además, en Humble
  apareció al cerrar `RCLError: failed to shutdown: rcl_shutdown already called` (carrera de
  `rclpy`): los nodos propios ahora ignoran los errores de cierre; queda un `exit code -2` por el
  doble `SIGINT` de Ctrl+C + `ros2 launch`, sin consecuencias.
