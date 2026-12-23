# Paso R06 — Puente hacia la marcha del R1 (cmd_vel → LocoClient)

## Objetivo

Llevar las velocidades que calcula Nav2 (`/cmd_vel`) a la marcha de alto nivel del R1, con límites
de velocidad y un **watchdog** que detiene el robot si dejan de llegar órdenes.

**Estado (2026-11-20; 2026-12-23):** límites y watchdog **verificados** en modo simulado, en
Jazzy y en **Humble** (misma salida; R07, 7.2), y recibiendo el `/cmd_vel` de Nav2 en Humble
(R07, 7.3). **Modo real con el SDK de Unitree verificado sin robot** contra un R1 falso (sección 3):
el SDK y ROS 2 conviven en el mismo proceso. Con el R1 real, **pendiente**. El envío al R1 real
está **sin probar**: los nombres del SDK de Unitree para el R1 son **A VERIFICAR**.

## Requisitos

- Paso R02. Para el modo real: `unitree_sdk2_python` y `cyclonedds==0.10.2` (sección 3), y el robot
  en modo de marcha normal.

## 1. Qué hace

`scripts/navegacion/puente_cmd_vel_r1.py`:

1. Recibe `/cmd_vel` (velocidad hacia adelante `linear.x`, de costado `linear.y` y de giro
   `angular.z`) y **limita** cada una: por defecto −0,10 a 0,30 m/s, ±0,10 m/s y ±0,60 rad/s.
2. Envía la última orden a 20 Hz con el SDK de Unitree: `LocoClient.SetVelocity(vx, vy, vyaw,
   duración)`, que es lo que hace `LocoClient.Move` (verificado en el código del SDK). Cada orden
   vale **1 s** en el robot (`--duracion`): si el puente se cuelga o se corta la red, el robot se
   detiene solo pasado ese tiempo (A VERIFICAR con el R1).
   El envío corre en un **hilo aparte** (sección 3.3).
3. **Watchdog:** si no llega un `/cmd_vel` en 0,5 s, llama a `StopMove()` y no vuelve a mover el
   robot hasta que lleguen órdenes nuevas.
4. Al cerrarse (Ctrl+C o error), llama a `StopMove()` y espera la respuesta (informa el código).
5. Usa solo la marcha de **alto nivel**; nunca el control de bajo nivel (`rt/lowcmd`) ni el de
   brazos (`rt/arm_sdk`, que según la referencia del R1 puede bloquear la locomoción).

## 2. Prueba sin el robot (modo simulado)

```bash
source /opt/ros/$ROS_DISTRO/setup.bash        # jazzy en la PC; humble en la Jetson o en el contenedor (R07)
cd ~/Documentos/LiDAR-RobotHumanoide
./scripts/navegacion/puente_cmd_vel_r1.py --simular &
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist \
    "{linear: {x: 0.8, y: -0.5}, angular: {z: 2.0}}"      # cortar con Ctrl+C a los 4 s
```

**Salida obtenida** (2026-11-20):

```text
[INFO] [puente_cmd_vel_r1]: límites: vx -0.1..0.3 m/s, |vy| <= 0.1 m/s, |wz| <= 0.6 rad/s; watchdog 0.5 s; SIMULADO
[simulado] Move(vx=+0.30 m/s, vy=-0.10 m/s, vyaw=+0.60 rad/s)
[simulado] Move(vx=+0.30 m/s, vy=-0.10 m/s, vyaw=+0.60 rad/s)
[simulado] Move(vx=+0.30 m/s, vy=-0.10 m/s, vyaw=+0.60 rad/s)
[simulado] Move(vx=+0.30 m/s, vy=-0.10 m/s, vyaw=+0.60 rad/s)
[WARN] [puente_cmd_vel_r1]: WATCHDOG: sin /cmd_vel hace más de 0.5 s -> StopMove()
[simulado] StopMove()
```

Se pidió 0,8 m/s, −0,5 m/s y 2,0 rad/s: el puente envió 0,30, −0,10 y 0,60 (los límites). Al cortar
las órdenes, el watchdog detuvo el robot. (En modo simulado escribe como mucho una línea por
segundo, aunque envíe a 20 Hz.)

## 3. Modo real con el SDK de Unitree, sin robot (2026-12-23)

Objetivo: comprobar, antes de tener el robot, que el SDK de Unitree (`unitree_sdk2_python`, con su
propio CycloneDDS en el **dominio 0**) y ROS 2 (`rclpy`, dominio 1 del proyecto) **conviven en el
mismo proceso**, y que el puente manda lo que tiene que mandar. Se probó en el contenedor Humble de
R07, contra un **R1 falso**.

### 3.1 Instalación del SDK

| Componente | Versión |
|---|---|
| `unitree_sdk2_python` | `https://github.com/unitreerobotics/unitree_sdk2_python`, commit `814556d15970dd2ecf1c9984e845ca02ab07e206` (2026-09-21), paquete 1.0.1 |
| `cyclonedds` (Python) | 0.10.2 (la que pide el SDK) |
| CycloneDDS de ROS (`ros-humble-cyclonedds`) | 0.10.5 |

```bash
cd ~/lidar_ws          # en la PC: ~/lidar_ws_humble, que el contenedor ve como ~/lidar_ws
git clone https://github.com/unitreerobotics/unitree_sdk2_python
git -C unitree_sdk2_python checkout 814556d15970dd2ecf1c9984e845ca02ab07e206
pip3 install --user cyclonedds==0.10.2
```

- **El SDK se usa desde su código fuente**, no instalado: en el commit indicado, la carpeta
  `unitree_sdk2py/r1` no tiene `__init__.py`, así que `pip install .` **no incluye el módulo del
  R1** (`ModuleNotFoundError: No module named 'unitree_sdk2py.r1'`). Lo que propone el README del
  SDK (`pip3 install -e .`) sí funciona, porque usa la carpeta fuente; con el `pip` 22 de
  Ubuntu 22.04 y `--user`, `-e` falló (`setup.py develop` quiso escribir en `/usr/local`). Lo más
  simple: agregar la carpeta a `PYTHONPATH`. **`config/robot/entorno_ros_robot.sh` ya lo hace** si
  encuentra `~/lidar_ws/unitree_sdk2_python` o `~/unitree_sdk2_python` (otra ubicación:
  `UNITREE_SDK2PY=...`).
- No se instalan las otras dependencias del SDK (`opencv-python`): el puente no las usa, y `pip`
  podría actualizar NumPy y romper ROS (NumPy 1.21 en Humble).
- En la PC (x86) `pip` baja una rueda de `cyclonedds` 0.10.2 que trae su propia librería
  (`cyclonedds.libs/libddsc-62ba48e6.so.0.11.0`, con nombre cambiado: no choca con la de ROS).
- **En la Jetson (aarch64) no hay rueda** (`ERROR: No matching distribution found for
  cyclonedds==0.10.2` con `--platform manylinux2014_aarch64`): `pip` lo compila y necesita una
  CycloneDDS de C. Se probó en x86 compilarlo contra la de ROS, con un prefijo de enlaces (el
  instalador busca `$CYCLONEDDS_HOME/lib`, y ROS la tiene en `lib/<arquitectura>`):

  ```bash
  P=~/lidar_ws/cyclonedds_de_ros; A=$(uname -m)-linux-gnu
  mkdir -p $P && ln -sfn /opt/ros/humble/include $P/include \
      && ln -sfn /opt/ros/humble/lib/$A $P/lib && ln -sfn /opt/ros/humble/bin $P/bin
  source /opt/ros/humble/setup.bash
  CYCLONEDDS_HOME=$P pip3 install --user --no-binary cyclonedds cyclonedds==0.10.2
  ```

  Así el SDK y `rmw_cyclonedds` usan **la misma** `libddsc.so.0` (0.10.5) en el proceso, y las
  pruebas de 3.2 dieron lo mismo. Alternativa del README del SDK: compilar CycloneDDS
  `releases/0.10.x` aparte. **Primero revisar si el equipo de movilidad ya lo tiene instalado**
  (`relevar_jetson.sh` lo muestra) y usar esa instalación.

### 3.2 R1 falso y pruebas

`scripts/navegacion/robot_r1_falso.py` atiende, con el SDK y sin ROS, el servicio de marcha del R1
(`sport`, API 7105 `SetVelocity`, 7101 `SetFsmId`) en el dominio 0, como la computadora de
movimiento, y escribe cuántas órdenes llegan por segundo y la última. Prueba (interfaz `lo`):

```bash
# Terminal 1: el R1 falso (no usa ROS)
python3 scripts/navegacion/robot_r1_falso.py --interfaz lo
# Terminal 2: el puente en modo real, con el entorno del proyecto
source config/robot/entorno_ros_robot.sh local
./scripts/navegacion/puente_cmd_vel_r1.py --interfaz lo
# Terminal 3 (mismo source): órdenes que exceden los límites, unos segundos
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.8, y: -0.5}, angular: {z: 2.0}}"
```

**Salida obtenida** (2026-12-23, terminal 1):

```text
[R1 falso] atendiendo 'sport' en el dominio 0 por lo (demora 0.0 s)
[R1 falso]   7 órdenes/s | última SetVelocity(vx=+0.30, vy=-0.10, vyaw=+0.60, duración=1 s)
[R1 falso]  20 órdenes/s | última SetVelocity(vx=+0.30, vy=-0.10, vyaw=+0.60, duración=1 s)
...
[R1 falso]   6 órdenes/s | última SetVelocity(vx=+0.00, vy=+0.00, vyaw=+0.00, duración=1.0 s)   <- watchdog
[R1 falso]   1 órdenes/s | última SetVelocity(vx=+0.00, vy=+0.00, vyaw=+0.00, duración=1.0 s)   <- cierre
```

| Prueba | Resultado |
|---|---|
| ROS con CycloneDDS, modo `local` | Conviven: 20 órdenes/s limitadas, `StopMove` del watchdog y del cierre |
| ROS con CycloneDDS, modo `red` (`CYCLONEDDS_URI` con una interfaz) | Igual |
| ROS con Fast DDS | Igual |
| `cyclonedds` compilado contra la librería de ROS (caso de la Jetson) | Igual |

**Conclusión: el SDK y `rclpy` conviven en el mismo proceso. No hace falta separar el puente en
dos procesos.** Con el R1 real queda A VERIFICAR (otra máquina, otra red, la máquina de estados del
robot).

### 3.3 Lo que sí había que cambiar: las llamadas del SDK esperan respuesta

Cada llamada del SDK es un pedido que **espera la respuesta** del robot. Medido con el R1 falso:
~1–2 ms. **Sin nadie que responda** (robot apagado, red cortada, servicio caído), cada llamada
bloquea hasta el tiempo de espera, que la versión anterior del puente fijaba en 10 s
(`Move tardó 10.132 s`). Como el envío corría en el mismo hilo que ROS, el nodo dejaba de atender
`/cmd_vel` y el watchdog: el aviso del watchdog llegó ~5 s tarde, y el cierre tardaba ~10 s.

Cambios en `puente_cmd_vel_r1.py`:

- El envío al SDK corre en un **hilo aparte**, con un "buzón" de un solo lugar: se manda siempre
  la orden más reciente (si el robot responde lento, las intermedias se descartan; un
  `StopMove` posterior reemplaza a cualquier orden anterior).
- Tiempo de espera de cada llamada: `--timeout-sdk 0.2` s (A VERIFICAR con el R1).
- Se usa `SetVelocity` (lo mismo que `Move`/`StopMove`) para conocer el código de respuesta: si el
  robot no responde, avisa una vez por segundo (`EL ROBOT NO RESPONDE: código 3102 (no se pudo
  enviar: nadie atiende el servicio)`, o `3104` si la respuesta no llega a tiempo).
- Al cerrar: detiene el hilo y manda `StopMove()` esperando la respuesta, e informa el código.

| Caso (R1 falso) | Watchdog después de la última orden | Cierre | Qué llega al "robot" |
|---|---|---|---|
| Responde | 0,2 s | 0,12 s, `StopMove() al cerrar: código 0 (ok)` | 20 órdenes/s |
| No hay robot | 0,2 s (antes ~5 s tarde) | 0,31 s (antes ~10 s) | Aviso una vez por segundo |
| Responde lento (0,3 s; `--demora 0.3`) | 0,2 s | 0,30 s | La orden más reciente (~3/s) y el `StopMove` final |

## 4. Con el robot (A VERIFICAR)

!!! peligro "Primeras pruebas"
    Robot en su soporte o con una persona con el control remoto en la mano, lista para detenerlo;
    parada de emergencia externa cableada; área despejada; velocidades mínimas. Nunca mover el
    robot por Wi-Fi sin el watchdog.

```bash
# En la Jetson (o en la PC conectada por cable a la red del robot, con Humble)
source ~/LiDAR-RobotHumanoide/config/robot/entorno_ros_robot.sh     # Humble, CycloneDDS, dominio 1
./scripts/navegacion/puente_cmd_vel_r1.py --interfaz <interfaz con 192.168.123.x> --vx-max 0.15 --wz-max 0.3
# Primera prueba: órdenes a mano, unos segundos
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1}}"
```

Orden sugerido:

1. Robot en el soporte, patas libres: órdenes a mano muy lentas; comprobar el sentido de cada eje y
   que el watchdog lo detiene al cortar `ros2 topic pub`.
2. Robot en el piso, con el control remoto en la mano: órdenes a mano.
3. Nav2 completo (R01, sección 7) con velocidades mínimas, en un lugar despejado y mapeado con el
   robot.

Puntos **A VERIFICAR** con el robot:

- Que el R1 real atienda `LocoClient` (servicio `sport`, API 7105) como en el SDK (verificado en el
  código del SDK y contra el R1 falso, no con el robot): códigos de respuesta y demora.
- Que el robot se detenga solo cuando vence la `duración` de la última orden (1 s), por ejemplo al
  cortar el cable de red con el robot en su soporte.
- `--timeout-sdk` adecuado (0,2 s propuesto) según la demora real de las respuestas.
- Si el robot necesita estar en un estado de marcha determinado (FSM 811, "start" en el ejemplo
  del SDK) para aceptar velocidades. El puente **no** cambia el estado: lo hace la persona con el
  control remoto.
- Conviven en el mismo proceso (sección 3.2): confirmarlo en la Jetson.
- Las velocidades máximas reales de la marcha del R1 y su respuesta (retardo) a las órdenes.
- Que el robot esté en el **modo normal de marcha**: si el equipo de movilidad lo pone en modo debug
  (teleoperación de bajo nivel), la marcha de alto nivel se apaga y el puente no lo mueve (R01, 5.1).
- `unitree_sdk2_python` en la Jetson: si ya lo instaló el equipo de movilidad (lo muestra
  `relevar_jetson.sh`), usar esa instalación.

## Verificación final

- [ ] En modo simulado, los valores enviados respetan los límites.
- [ ] El watchdog escribe `StopMove()` a los 0,5 s de cortar las órdenes.
- [ ] Modo real contra `robot_r1_falso.py`: 20 órdenes/s limitadas, `StopMove` del watchdog y del
      cierre (`código 0 (ok)`).
- [ ] (Robot) El robot se detiene al cortar las órdenes y al cerrar el puente.

## Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `ModuleNotFoundError: unitree_sdk2py` | SDK de Unitree no instalado o fuera de `PYTHONPATH` | Sección 3.1; `source config/robot/entorno_ros_robot.sh` lo agrega |
| `No module named 'unitree_sdk2py.r1'` | SDK instalado con `pip install .` (no incluye `r1`) | Usarlo desde el código fuente (sección 3.1) |
| `ERROR: No matching distribution found for cyclonedds==0.10.2` (Jetson) | No hay rueda para aarch64 | Compilarlo contra la CycloneDDS de ROS (sección 3.1) |
| `EL ROBOT NO RESPONDE: código 3102` | Nadie atiende el servicio: robot apagado, otra interfaz u otra red | Revisar `--interfaz` y la red; el robot encendido |
| `EL ROBOT NO RESPONDE: código 3104` | Respuesta más lenta que `--timeout-sdk` | Revisar la red; subir `--timeout-sdk` |
| El robot no responde | Interfaz equivocada o robot fuera del modo de marcha | Revisar `--interfaz` (la que tiene la red 192.168.123.x) y el modo del robot |
