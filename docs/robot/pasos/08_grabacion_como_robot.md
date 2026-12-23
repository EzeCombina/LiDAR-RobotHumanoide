# Paso R08 — Grabación "como el robot" para probar el planificador y MPPI (sin el robot)

## Objetivo

Grabar con el sensor montado **como va a ir en el R1** (fijo, a la altura y con la orientación del
soporte previsto) y recorrer un lugar **por el piso libre**, a la velocidad del robot. Con esa
grabación, en Humble, se prueba lo que no se pudo con las grabaciones en la mano (R07, 7.3): que el
**planificador encuentre camino** y que las órdenes de **MPPI** sean coherentes con el recorrido.

**Estado (2026-12-23):** procedimiento y herramientas listos (`probar_con_grabacion.sh navegacion`,
`evaluar_navegacion.py`, `config/navegacion/montaje_prueba_robot.yaml`), probados de punta a punta en
Humble con una grabación vieja. **Falta la grabación** (la hace el usuario cuando tenga el sensor).

!!! importante "Qué prueba y qué no"
    Una grabación **no obedece** las órdenes: el sensor se mueve por donde lo lleva la persona, no
    por donde lo manda MPPI. Por eso esto **no** es una prueba de lazo cerrado. Lo que sí mide:

    1. Que el planificador encuentre camino desde la pose real hasta el destino, durante todo el recorrido.
    2. Que MPPI y el `collision_monitor` den órdenes a `/cmd_vel` sin interrupciones.
    3. **Coincidencia entre la orden y el movimiento**: si la persona camina por donde planifica
       Nav2, la velocidad que pide MPPI apunta hacia donde se movía la grabación (ángulo entre las
       dos velocidades).

    El lazo cerrado se probó en Gazebo (R05, Jazzy) y se prueba con el robot (R06, sección 4).

## Requisitos

- El sensor, la PC (Jazzy) con el driver (paso 03) y el contenedor Humble de R07.
- Un **soporte** para el sensor (sección 1): pie de micrófono, trípode de luz o un palo fijado a un
  carrito, que lo sostenga **firme** a ~1,5–1,8 m.
- Un lugar **despejado**: un pasillo o una sala con al menos ~4 × 3 m de piso libre, con paredes y
  muebles **alrededor** (AMCL los necesita para ubicarse), y una ruta que pase a **0,5 m o más** de
  cualquier obstáculo (radio del robot 0,26 m + parte del inflado).
- Cinta de papel para marcar los puntos A y B en el piso, una cinta métrica y, si se puede, una
  segunda persona para manejar la PC.

## 1. Montaje del sensor en el soporte

Igual que el montaje provisorio del robot (`config/navegacion/montaje_robot.yaml`, R01 3.4):

| Qué | Cómo | Por qué |
|---|---|---|
| Orientación | **Invertido**: cúpula hacia abajo | Derecho, a esa altura, no ve nada por debajo de 1,5 m: ni el piso ni los obstáculos |
| Hacia dónde | El **+X del sensor hacia adelante**: la salida del cable hacia atrás (manual del L2: +X es el lado opuesto al cable) | `base_nivelada.py` toma "adelante" del +X del sensor |
| Altura | La del soporte del R1: **1,55 m** provisorio (el robot con el sensor mide algo menos de 1,8 m). Si el diseño del soporte la cambia, usar la nueva | Que el sensor vea lo mismo que va a ver en el robot |
| Fijación | Con los 4 tornillos M3 a una placa; el soporte no tiene que bambolearse | Las vibraciones y oscilaciones ensucian la IMU (Point-LIO) |
| Persona | Camina **detrás** del soporte (empujando el carrito o llevando el pie delante suyo), sin taparle al sensor el frente ni los costados | El robot ve hacia adelante; atrás, `montaje_prueba_robot.yaml` quita a la persona de la nube |
| Cables | Ethernet o USB hacia atrás, a la notebook (en una mochila) o con un cable largo | Que no cuelguen delante del sensor |

**Medir** la altura del sensor sobre el piso (hasta la cara inferior del sensor, que con el sensor
invertido queda arriba; el origen de la nube está en el centro de esa cara) y anotarla en
`config/navegacion/montaje_prueba_robot.yaml` (`montaje_xyz: [0.20, 0.0, <altura>]`) y en la
descripción de la grabación.

`montaje_prueba_robot.yaml` es igual a `montaje_robot.yaml` (base 0,20 m por detrás del sensor,
sensor invertido), con una caja de filtro más grande hacia atrás: `[-0.90, 0.30, -0.35, 0.35, -0.05,
1.90]`, que quita el soporte y a la persona que camina detrás.

## 2. Ruta y forma de caminar

1. Marcar en el piso **A** (inicio) y **B** (destino), a 4–8 m, con **un giro** en el medio
   (por ejemplo, una L o la vuelta a un mueble), siempre por piso libre a 0,5 m o más de los
   obstáculos. **No** pasar por encima ni por debajo de muebles: el robot no puede.
2. Marcar en A hacia dónde mira el sensor al arrancar (una flecha de cinta): las dos grabaciones
   tienen que empezar **igual**, en el mismo lugar y con el mismo rumbo.
3. Velocidad del robot: **0,2–0,3 m/s** (un paso corto cada 1,5–2 s; el límite del R1 en Nav2 es
   0,30 m/s). Giros suaves: **90° en 3 s o más** (≤ 0,5 rad/s), sin girar en el lugar de golpe.
4. Llevar el soporte **vertical** y a altura constante (sin levantarlo ni inclinarlo).
5. Quieto **10 s** al empezar (Point-LIO mide la gravedad) y 10 s al terminar.

## 3. Grabaciones

Con el driver corriendo en la PC (paso 03, Jazzy; o en el contenedor Humble, R07 4):

**Grabación 1 — mapa** (`robot_mapa`):

```bash
./scripts/grabacion/grabar_lidar.sh robot_mapa "" "Soporte como el robot, sensor invertido a <altura> m; mapa: A, ruta a B (quieto 5 s), resto del lugar, vuelta a A"
```

1. Soporte apoyado en A, rumbo marcado, quieto 10 s.
2. Ir a B por la ruta, a velocidad de robot. En B, **quieto 5 s**. Anotar la hora del reloj al
   llegar a B (sirve de ayuda; el segundo exacto se busca después en la trayectoria, sección 4).
3. Recorrer el resto del lugar por zonas libres, para que el mapa tenga todas las paredes.
4. Volver a A con el mismo rumbo, quieto 10 s, Ctrl+C.

**Grabación 2 — navegación** (`robot_ida`, una o varias):

```bash
./scripts/grabacion/grabar_lidar.sh robot_ida "" "Soporte como el robot; A -> B por la ruta marcada a ~0,25 m/s"
```

1. Soporte en A, **mismo rumbo** que la grabación 1, quieto 10 s.
2. A → B por la ruta, a velocidad de robot, y quieto 10 s en B. Ctrl+C.
3. Opcional: otra ida a otra velocidad (0,15 m/s) y una con un **obstáculo nuevo** en la ruta
   (una caja) que se esquiva por el costado, como haría el robot.

Revisar cada una con `./scripts/grabacion/revisar_grabacion.py bags/<carpeta>` (arranque quieto,
sin huecos). Anotarlas en `docs/grabaciones.md`.

## 4. Mapa (en la PC, Jazzy)

Como en los pasos 05 y 07, con la grabación 1:

```bash
./scripts/mapas/procesar_grabacion.sh bags/<fecha>_robot_mapa robot_mapa
./scripts/mapas/limpiar_mapa.py mapas/<fecha>_robot_mapa
./scripts/mapas/generar_mapa_2d.py mapas/<fecha>_robot_mapa
```

- Con el sensor invertido **no se ve el techo**: `limpiar_mapa.py` toma la horizontal del plano más
  grande, que acá es el piso. Si el control final de inclinación avisa, probar `--orientacion piso`
  (paso 07).
- Revisar el mapa 2D: la ruta A → B tiene que quedar **libre** (blanco) y con al menos 0,5 m de
  margen; si no, el planificador no va a encontrar camino.
- Ubicar B en el mapa: el segundo en que la grabación 1 estuvo quieta en B se ve en
  `trayectoria_limpia.csv` (columna `t`, velocidad ~0). Ese segundo, medido desde el inicio, es el
  `t=<s>` del destino.

## 5. Prueba en Humble

En el contenedor Humble (R07), con CycloneDDS (R07, 7.1):

```bash
# En la PC (una vez por grabación): copia legible por Humble
./scripts/grabacion/grabacion_para_humble.py bags/<fecha>_robot_mapa
./scripts/grabacion/grabacion_para_humble.py bags/<fecha>_robot_ida
# En el contenedor
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
source ~/lidar_ws/point_lio_ws/install/setup.bash
# (a) La misma grabación del mapa, con destino B (t = segundo en que estuvo quieta en B)
./scripts/navegacion/probar_con_grabacion.sh navegacion \
    bags/<fecha>_robot_mapa_humble mapas/<fecha>_robot_mapa 60 t=<s_B> prueba_robot
# (b) La grabación de navegación (empieza en A con el mismo rumbo: vale inicio=mapa)
./scripts/navegacion/probar_con_grabacion.sh navegacion \
    bags/<fecha>_robot_ida_humble mapas/<fecha>_robot_mapa 60 t=<s_B> prueba_robot
```

Argumentos: grabación, mapa, segundos a evaluar desde que se envía el destino, destino (`t=<s>`,
`fin` o `x,y,yaw` en el mapa) y montaje. El launch arranca AMCL en la pose de la **base** al comienzo
de la grabación del mapa (sensor menos 0,20 m) y con la altura del mapa; el evaluador manda el
destino a Nav2 apenas AMCL y `bt_navigator` están listos (en Humble, `bt_navigator` rechaza destinos
mientras se activa: el evaluador reintenta).

Resultados en `resultados/<fecha>_navegacion_<grabación>/`: `evaluacion.txt`, `ordenes.csv`
(orden pedida y velocidad real en cada `/cmd_vel`) y `launch.log`.

### 5.1 Qué esperar (criterios orientativos, A VERIFICAR con la primera grabación)

| Medida (`evaluacion.txt`) | Bien | Problema |
|---|---|---|
| `caminos del planificador` | Muchos, largo del primero ≈ largo de la ruta A → B, > 90 % del tiempo con camino reciente | `NINGUNO`: inicio o destino en zona ocupada; revisar el mapa 2D y la ruta |
| `órdenes a /cmd_vel` | ~10 por segundo (controlador a 10 Hz) durante el recorrido | Ninguna o cortadas: revisar `launch.log` (`collision_monitor`, `Failed to make progress`) |
| `ángulo entre la velocidad pedida y la real` | Mediana baja (≲ 30°), la mayoría bajo 30° | Mediana ~90° o más: la ruta caminada no es la que planifica Nav2, o el rumbo de la base está mal (sensor con el +X hacia atrás) |
| `sentido del giro pedido igual al real` | Alto en el giro de la ruta | Bajo: ídem |
| `resultado de Nav2` | `LOGRADO` si la grabación termina dentro de la tolerancia (0,25 m) de B; si no, `ABORTADO` o sin terminar (no es necesariamente un error: el "robot" no obedece) | — |

Prueba de punta a punta de las herramientas (2026-12-23, Humble, CycloneDDS) con la grabación vieja
de la habitación (sensor en la mano, ruta sobre los muebles): el destino se aceptó después de 4
rechazos mientras Nav2 se activaba, hubo 5 caminos de 0,02 m (inicio en zona ocupada), 268 órdenes
(9,4/s) y coincidencia orden/movimiento mediana de 106°: lo esperable para esa grabación, que no
sirve para esta prueba. En el registro aparecieron algunos `Transform data too old when converting
from map to odom` (AMCL): revisarlos en la prueba real.

## 6. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `caminos del planificador: NINGUNO` | La pose o B caen en celdas ocupadas o infladas del mapa 2D | Ruta más lejos de los obstáculos; revisar el mapa 2D |
| AMCL arranca girado o corrido | La grabación 2 no empezó en A con el mismo rumbo, o el +X del sensor no apunta adelante | Repetir el arranque en A; o `inicio:=x,y,yaw` en el launch (R03) |
| El mapa queda inclinado | El soporte no estaba quieto o vertical al empezar | Quieto 10 s, soporte apoyado; `--orientacion piso` |
| La persona aparece como obstáculo | Caminó más de 0,9 m detrás o al costado del soporte | Caminar pegada detrás; ampliar la caja en `montaje_prueba_robot.yaml` |
| Al cerrar: `process has died [... exit code -2 ...]` en los nodos de Python | Ctrl+C llega a todo el grupo de procesos y `ros2 launch` reenvía otro `SIGINT`: el segundo encuentra a `rclpy` ya cerrado | Sin consecuencias: ocurre después del Ctrl+C. Los `Traceback` de cierre de Humble (`RCLError`, `failed to shutdown: rcl_shutdown already called`) ya se atajan en los nodos propios |
