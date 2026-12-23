# Lista para el día del robot

Qué medir, qué correr y en qué orden cuando el R1 esté disponible. Cada paso remite al documento que
lo explica. Lo que es **A ACORDAR** se resuelve con el equipo de movilidad (comparten el robot: R01,
sección 5). Marcar cada casilla y anotar los resultados en `docs/versiones.md` (sección "Jetson del
robot") y en `docs/bitacora.md`.

**Reglas de todo el día:** el robot en su soporte o con una persona con el control remoto en la mano
y la parada de emergencia al alcance; nada con `sudo` en la Jetson sin acordarlo; no tocar la
configuración de red de la `192.168.123.164`; no hacer `apt upgrade`; procesos largos en `tmux`.

---

## A. Antes del día (sin el robot)

- [ ] **Relevamiento de la Jetson por el equipo de movilidad.** Pedirles que corran, en la terminal
      que usan a diario, `scripts/sistema/relevar_jetson.sh` (solo lectura, sin `sudo`) y nos
      manden el `.txt` (R01, 4.1):
      `./relevar_jetson.sh > relevamiento_jetson_$(date +%Y-%m-%d).txt 2>&1`
- [ ] Con el relevamiento: JetPack/L4T, interfaz con la `.164` (¿`eth10`?), RMW y dominio que usan,
      `CYCLONEDDS_URI`, paquetes de Humble ya instalados, `unitree_sdk2py`, disco libre (más de
      20 GB para grabaciones), RAM. Registrar en `docs/versiones.md`.
- [ ] **Acordar con el equipo de movilidad** (R01, 3.2 y 4.7; `config/robot/entorno_ros_robot.sh`):
      plan de IPs (sensor `.62`, PC del LiDAR `.51`, PC de teleoperación `.2`?), RMW
      (CycloneDDS), dominio del proyecto (1), interfaz, horarios de uso del robot, quién tiene el
      control remoto.
- [ ] **Respaldo del NVMe de la Jetson** (lo recomienda Unitree). La Jetson ya no tiene la imagen de
      fábrica: **coordinarlo con el equipo de movilidad**, que es quien la instaló. Acordar qué se
      respalda (disco completo o al menos `~/`, `/etc` y la lista de paquetes), con qué método
      (por ejemplo, NVMe retirado y copiado en una PC con un adaptador USB, o la herramienta que
      ellos usen), dónde se guarda y quién lo hace. **No instalar nada antes del respaldo.**
- [ ] Comprar o conseguir: **switch** Ethernet no administrable de 5 puertos (gigabit), **conversor
      DC-DC** reductor de entrada amplia (9–40 V) a 12 V ≥ 2 A con protecciones, **fusible lento**
      de 1–2 A con portafusible, **XT30 macho**, plug **DC 3,5 × 1,35**, cables y precintos (R01, 3.1).
- [ ] **Probar la cadena de alimentación con una fuente de laboratorio de 24 V** (limitación de
      corriente ~1 A): medir 12 V a la salida del conversor y la polaridad del plug **antes** de
      conectar el sensor; después, con el sensor, medir la corriente desde 24 V (esperado
      ~0,5–0,6 A, más al calentarse).
- [ ] **Red del sensor para el robot** (R01, 2.3; se hace en la PC): `cambiar_ip_lidar
      192.168.123.62 192.168.123.164`, apagar y prender, comprobar con el driver. Pegarle al sensor
      una etiqueta con la red nueva. Dejarlo en **modo Ethernet** (paso 02).
- [ ] Software probado en Humble en la PC (R07): contenedor x86 al día (`git pull`), y el
      repositorio y `~/lidar_ws` listos para copiar.
- [ ] Soporte del sensor diseñado e impreso (4 × M3); medir en el CAD la posición y orientación
      del sensor para `config/navegacion/montaje_robot.yaml` (R01, 3.4).

## B. El día del robot

### 1. Seguridad y estado del robot

- [ ] Robot en su soporte (patas libres) o en el piso con una persona a cargo del control remoto y
      de la parada de emergencia; área despejada.
- [ ] Confirmar con el equipo de movilidad en qué modo está el robot (modo normal de marcha, sin
      modo debug ni teleoperación de brazos activos) (R01, 5.1).

### 2. Respaldo

- [ ] Respaldo hecho según lo acordado (A.4). Sin respaldo, no seguir con el punto 7 (instalar).

### 3. Relevamiento (solo lectura)

- [ ] Conectar la PC del LiDAR al switch, con el perfil `r1` (`192.168.123.51/24`) (R01, 3.3):
      `ping -c 3 192.168.123.164`.
- [ ] `ssh unitree@192.168.123.164` (con la clave o la contraseña que indique el equipo de
      movilidad; no cambiarla sin acordarlo).
- [ ] `./relevar_jetson.sh` (si no se hizo en A.1, o para comparar) y guardarlo.
- [ ] `nmap -sn 192.168.123.0/24` desde la PC: anotar los equipos presentes y comprobar que `.62`,
      `.51` (y `.2`) estén libres.

### 4. Red

- [ ] Plan de IPs sin repetir (R01, 3.2): sensor, PC del LiDAR, PC de teleoperación.
- [ ] Firewall de la Jetson (`systemctl is-active ufw`; si está activo, abrir 6201/udp en la
      interfaz cableada, **con permiso**) (R01, 4.4).

### 5. Alimentación (robot encendido, sensor **desconectado**)

- [ ] Tensión y polaridad de los dos XT30 con el multímetro (esperado: ~24 V y ~30–37,8 V).
- [ ] ¿Están siempre activos? ¿Se cortan con la **parada de emergencia física**? (Probarlo con el
      multímetro conectado.)
- [ ] Conectar la cadena (XT30 → fusible → DC-DC → plug), medir 12 V y polaridad en el plug, y
      recién después conectar el sensor. Asegurar el XT30 (no tiene traba).
- [ ] El sensor arranca (LED; en frío tarda en entregar puntos hasta calentarse).

### 6. Datos del sensor en la Jetson

- [ ] Sensor al switch. Desde la Jetson: `ping -c 3 192.168.123.62` y
      `sudo tcpdump -i eth10 udp port 6201 -c 10` (con permiso; interfaz real del relevamiento).

### 7. Instalar y compilar (con permiso y coordinado)

- [ ] Copiar el repositorio y los fuentes desde la PC con `rsync` (R01, 4.2).
- [ ] Instalar solo los paquetes que falten (R02, sección 5; R01, 4.3.1). Registrar versiones.
- [ ] Compilar el driver, `scripts/sensor/` y Point-LIO (R01, 4.3.1). Anotar los tiempos (con QEMU
      en la PC: R07, 8).

### 8. Driver

- [ ] Con el driver detenido: `./scripts/sensor/build/estado_lidar udp 10 192.168.123.62
      192.168.123.164` — motores, temperaturas, tensiones.
- [ ] En `tmux`: `source ~/LiDAR-RobotHumanoide/config/robot/entorno_ros_robot.sh` y el driver con
      `lidar_ip:=192.168.123.62 local_ip:=192.168.123.164` (R01, 6.1).
- [ ] `ros2 topic hz /unilidar/cloud` (~12 Hz) y `/unilidar/imu` (~250 Hz).
- [ ] Comprobar que los nodos del equipo de movilidad **no** ven nuestros tópicos (dominio 1, modo
      local) y que su teleoperación sigue igual.

### 9. Recursos de la Jetson

- [ ] `tegrastats --interval 1000` y `htop`: en reposo, con la teleoperación, con el driver +
      grabación (R01, 5.3). Anotar CPU, memoria y temperatura.

### 10. Grabación de prueba

- [ ] Robot quieto, 60 s: `grabar_lidar.sh robot_quieto 60 "..."` (R01, 6.2).
- [ ] Recorrido corto con el control remoto (quieto 5–10 s al empezar y al terminar, despacio,
      volver al punto de partida).
- [ ] Copiar a la PC con `rsync`, `revisar_grabacion.py` y `procesar_grabacion.sh` **en la PC con
      Jazzy** (R01, 6.3). Revisar el error de cierre y el mapa.
- [ ] Si se va a navegar: medir de nuevo la carga con Point-LIO corriendo a bordo (R01, 5.3).

### 11. Puente hacia la marcha (R06)

- [ ] En la Jetson, con el entorno del proyecto: `puente_cmd_vel_r1.py --simular` y `ros2 topic pub`
      (R06, 2), y el modo real contra `robot_r1_falso.py --interfaz lo` (R06, 3.2).
- [ ] `python3 -c "from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient"` (lo informa también
      `relevar_jetson.sh`). Si no existe, revisar el SDK que usa el equipo de movilidad.
- [ ] **Robot en su soporte, patas libres**, velocidades mínimas (`--vx-max 0.15 --wz-max 0.3`):
      órdenes a mano muy lentas, sentido de cada eje, que el watchdog lo detiene al cortar
      `ros2 topic pub` y al cerrar el puente, y que se detiene solo ~1 s después de **desenchufar
      el cable de red** con órdenes en curso (duración de cada orden) (R06, 4).
- [ ] Recién después, en el piso con el control remoto en la mano. Nav2 completo, otro día (R01, 7).

### 12. Al terminar

- [ ] Sensor en modo Ethernet con la red del robot (etiquetado). Desconectar la alimentación.
- [ ] Registrar todo en `docs/versiones.md` y en la bitácora; quitar los "A VERIFICAR" que se hayan
      resuelto en R01, R02, R06 y R07.
