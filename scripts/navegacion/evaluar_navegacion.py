#!/usr/bin/env python3
# =============================================================================
# evaluar_navegacion.py — Planificador y controlador (MPPI) con una grabación
# -----------------------------------------------------------------------------
# Qué hace:
#   Con navegacion.launch.py modo:=navegacion y una grabación, le pide a Nav2 que
#   vaya a un destino (acción /navigate_to_pose) y mide:
#     1. Si el planificador encuentra camino (/plan): cuántos, largo y cuánto
#        tiempo hubo un camino reciente (menos de 2 s).
#     2. Si salen órdenes del controlador hacia el robot (/cmd_vel, después del
#        velocity_smoother y del collision_monitor).
#     3. COINCIDENCIA entre la orden y el movimiento real de la grabación: en cada
#        /cmd_vel, el ángulo entre la velocidad pedida (vx, vy) y la velocidad que
#        tenía de verdad la base (/odom, de base_nivelada.py), mientras la base se
#        mueve. Si la persona caminó por donde Nav2 planifica, la orden de MPPI
#        apunta hacia donde se movía la grabación.
#   Una grabación NO obedece las órdenes (el sensor se movió por donde lo llevó la
#   persona): esto no es una prueba de lazo cerrado. Sirve para ver, en Humble y
#   con datos reales, que planificador, MPPI y collision_monitor funcionan y que
#   sus órdenes son coherentes con un recorrido real. El lazo cerrado se prueba en
#   Gazebo (R05) o con el robot (R06).
#
# Destino (--destino):
#   x,y,yaw     en el marco del mapa (m, m, rad);
#   t=<s>       la pose de la grabación con la que se hizo el mapa a los <s> segundos
#               (de <mapa>/trayectoria_limpia.csv): sirve cuando la grabación
#               reproducida es la misma del mapa (por ejemplo, donde la persona se
#               detuvo al final de la ida).
#   fin         la última pose de esa trayectoria.
#   La pose del sensor se pasa a la de la base con el montaje (--montaje).
#
# Requisitos: navegacion.launch.py modo:=navegacion bag:=... (lo lanza
#   probar_con_grabacion.sh navegacion ...) y use_sim_time.
#
# Cómo se usa (normalmente lo corre probar_con_grabacion.sh navegacion ...):
#   ./scripts/navegacion/evaluar_navegacion.py --mapa mapas/<carpeta> --destino t=40 \
#       --montaje prueba_robot --duracion 60 --ros-args -p use_sim_time:=true
# =============================================================================
import argparse
import math
import os
import sys
import time

import numpy as np
import rclpy
import yaml
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped, Twist
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry, Path
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", ".."))
ESTADOS = {1: "ACEPTADO", 2: "EN CURSO", 3: "CANCELANDO", 4: "LOGRADO", 5: "CANCELADO", 6: "ABORTADO"}


def ruta(texto):
    texto = os.path.expanduser(texto)
    return texto if os.path.isabs(texto) else os.path.join(REPO, texto)


def destino_de(texto, carpeta_mapa, montaje):
    """(x, y, yaw) de la BASE en el marco del mapa."""
    if texto not in ("fin",) and not texto.startswith("t="):
        x, y, yaw = (float(v) for v in texto.split(","))
        return x, y, yaw
    archivo = os.path.join(carpeta_mapa, "trayectoria_limpia.csv")
    if not os.path.isfile(archivo):
        raise SystemExit(f"ERROR: --destino {texto} necesita {archivo} (paso 07, limpiar_mapa.py)")
    d = np.genfromtxt(archivo, delimiter=",", names=True)
    t = d["t"] - d["t"][0]
    i = len(t) - 1 if texto == "fin" else int(np.argmin(np.abs(t - float(texto[2:]))))
    qx, qy, qz, qw = d["qx"][i], d["qy"][i], d["qz"][i], d["qw"][i]
    # Rumbo = eje +X del sensor proyectado en el plano (vale para el sensor derecho o
    # invertido; el montaje prueba_robot y robot tienen el +X del sensor adelante).
    r00 = 1 - 2 * (qy * qy + qz * qz)
    r10 = 2 * (qx * qy + qz * qw)
    yaw = math.atan2(r10, r00)
    mx, my = montaje[0], montaje[1]
    x = d["x"][i] - (math.cos(yaw) * mx - math.sin(yaw) * my)
    y = d["y"][i] - (math.sin(yaw) * mx + math.cos(yaw) * my)
    return x, y, yaw


class Evaluador(Node):
    def __init__(self, a, destino):
        super().__init__("evaluar_navegacion")
        self.a, self.destino = a, destino
        self.arranque = time.monotonic()
        self.ultima_llegada = None
        self.planes = []                 # (t, largo)
        self.ordenes = []                # (t, vx, vy, wz, vx_real, vy_real, wz_real)
        self.odom = None
        self.pose = None
        self.estado = None
        self.objetivo_enviado = None
        self.rechazos = 0
        self.t_inicio = None             # primer instante del reloj de la grabación
        self.cliente = ActionClient(self, NavigateToPose, "navigate_to_pose")
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(Path, "/plan", self.al_plan, 10)
        self.create_subscription(Twist, "/cmd_vel", self.al_orden, 10)
        self.create_subscription(Odometry, "/odom", self.al_odom, 10)
        self.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", self.al_pose, latched)
        self.create_timer(0.5, self.revisar)
        self.fin = False

    def ahora(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def relativo(self):
        """Segundos desde el primer instante visto del reloj de la grabación."""
        t = self.ahora()
        if self.t_inicio is None and t > 0:
            self.t_inicio = t
        return t - (self.t_inicio or t)

    def al_odom(self, m):
        self.odom = m

    def al_pose(self, m):
        self.pose = m.pose.pose

    def al_plan(self, m):
        p = np.array([[s.pose.position.x, s.pose.position.y] for s in m.poses]) if m.poses else np.zeros((0, 2))
        largo = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.0
        self.planes.append((self.ahora(), largo))
        self.ultima_llegada = time.monotonic()

    def al_orden(self, m):
        real = (self.odom.twist.twist.linear.x, self.odom.twist.twist.linear.y,
                self.odom.twist.twist.angular.z) if self.odom else (math.nan,) * 3
        self.ordenes.append((self.ahora(), m.linear.x, m.linear.y, m.angular.z) + real)
        self.ultima_llegada = time.monotonic()

    def revisar(self):
        self.relativo()
        if self.objetivo_enviado is None:
            if self.pose is not None and self.cliente.server_is_ready() and self.relativo() >= self.a.enviar_a:
                self.enviar()
            elif time.monotonic() - self.arranque > self.a.espera_max:
                print(f"ERROR: en {self.a.espera_max:.0f} s no hubo pose de AMCL o servidor de navegación.", flush=True)
                self.fin = True
            return
        fuera = self.ahora() - self.objetivo_enviado > self.a.duracion
        quieto = self.ultima_llegada is not None and time.monotonic() - self.ultima_llegada > self.a.inactividad
        if self.estado in (4, 5, 6) or fuera or quieto:
            self.fin = True

    def enviar(self):
        x, y, yaw = self.destino
        g = NavigateToPose.Goal()
        g.pose = PoseStamped()
        g.pose.header.frame_id = "map"
        g.pose.header.stamp = self.get_clock().now().to_msg()
        g.pose.pose.position.x, g.pose.pose.position.y = x, y
        g.pose.pose.orientation.z, g.pose.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        p = self.pose.position
        if self.rechazos == 0:
            print(f"Destino enviado a los {self.relativo():.1f} s de la grabación: ({x:.2f}, {y:.2f}, "
                  f"{math.degrees(yaw):.0f}°); AMCL ubica a la base en ({p.x:.2f}, {p.y:.2f}), a "
                  f"{math.hypot(x - p.x, y - p.y):.2f} m", flush=True)
        self.objetivo_enviado = self.ahora()
        futuro = self.cliente.send_goal_async(g)
        futuro.add_done_callback(self.al_aceptar)

    def al_aceptar(self, futuro):
        h = futuro.result()
        if not h.accepted:
            # En Humble, bt_navigator rechaza los destinos mientras no está activo
            # (el servidor de la acción existe desde que se configura): reintentar.
            self.rechazos += 1
            if time.monotonic() - self.arranque > self.a.espera_max:
                print(f"Nav2 RECHAZÓ el destino ({self.rechazos} intentos).", flush=True)
                self.estado = 6
            else:
                self.objetivo_enviado = None
            return
        if self.rechazos:
            print(f"(Nav2 lo rechazó {self.rechazos} veces mientras se activaba)", flush=True)
        print("Nav2 aceptó el destino.", flush=True)
        h.get_result_async().add_done_callback(self.al_resultado)

    def al_resultado(self, futuro):
        self.estado = futuro.result().status
        print(f"Resultado de Nav2: {ESTADOS.get(self.estado, self.estado)}", flush=True)

    def resumen(self):
        t0 = self.objetivo_enviado or 0.0
        print("\nResumen")
        print(f"  resultado de Nav2: {ESTADOS.get(self.estado, 'sin terminar (fin de la evaluación)')}")
        if self.planes:
            tp = np.array([p[0] for p in self.planes])
            t_fin = max(self.ahora(), tp[-1])
            grilla = np.arange(t0, t_fin, 0.1)
            cubierto = np.mean([np.any((tp <= tt) & (tp > tt - 2.0)) for tt in grilla]) if len(grilla) else 0.0
            largos = [p[1] for p in self.planes]
            print(f"  caminos del planificador: {len(self.planes)}; largo del primero {largos[0]:.2f} m, "
                  f"del último {largos[-1]:.2f} m; {100 * cubierto:.0f} % del tiempo con un camino reciente (< 2 s)")
        else:
            print("  caminos del planificador: NINGUNO (¿inicio o destino en zona ocupada?)")
        if not self.ordenes:
            print("  órdenes a /cmd_vel: NINGUNA")
            return
        o = np.array(self.ordenes)
        print(f"  órdenes a /cmd_vel: {len(o)} ({len(o) / max(o[-1, 0] - o[0, 0], 1e-6):.1f} por segundo)")
        v_ord = np.hypot(o[:, 1], o[:, 2])
        v_real = np.hypot(o[:, 4], o[:, 5])
        mov = (v_ord > 0.02) & (v_real > self.a.v_min) & np.isfinite(v_real)
        print(f"  velocidad pedida: media {np.nanmean(v_ord):.2f} m/s, máx. {np.nanmax(v_ord):.2f} m/s; "
              f"velocidad real de la grabación: media {np.nanmean(v_real):.2f} m/s")
        if mov.sum() < 5:
            print(f"  coincidencia orden/movimiento: no se puede medir ({mov.sum()} muestras con la base y la orden en movimiento)")
        else:
            ang = np.degrees(np.abs(np.arctan2(np.sin(np.arctan2(o[mov, 2], o[mov, 1]) - np.arctan2(o[mov, 5], o[mov, 4])),
                                               np.cos(np.arctan2(o[mov, 2], o[mov, 1]) - np.arctan2(o[mov, 5], o[mov, 4])))))
            giro = (np.abs(o[mov, 3]) > 0.05) & (np.abs(o[mov, 6]) > 0.05)
            mismo_giro = np.mean(np.sign(o[mov, 3][giro]) == np.sign(o[mov, 6][giro])) if giro.any() else math.nan
            print(f"  coincidencia orden/movimiento ({mov.sum()} muestras en movimiento): ángulo entre la "
                  f"velocidad pedida y la real: mediana {np.median(ang):.0f}°, {100 * np.mean(ang < 30):.0f} % bajo 30°")
            if giro.any():
                print(f"  sentido del giro pedido igual al real: {100 * mismo_giro:.0f} % ({giro.sum()} muestras girando)")
        if self.a.csv:
            np.savetxt(self.a.csv, o, delimiter=",", fmt="%.4f",
                       header="t,vx_pedida,vy_pedida,wz_pedida,vx_real,vy_real,wz_real", comments="")
            print(f"  detalle guardado en {self.a.csv}")


def main():
    p = argparse.ArgumentParser(description="Planificador y MPPI con una grabación")
    p.add_argument("--mapa", required=True, help="carpeta del mapa")
    p.add_argument("--destino", default="fin", help="x,y,yaw | t=<s> | fin")
    p.add_argument("--montaje", default="prueba_robot", help="config/navegacion/montaje_<montaje>.yaml")
    p.add_argument("--enviar-a", type=float, default=0.0,
                   help="enviar el destino a los <s> segundos de la grabación (desde que se ve su reloj); 0: apenas se pueda")
    p.add_argument("--duracion", type=float, default=60.0, help="s de grabación a evaluar desde el envío")
    p.add_argument("--v-min", type=float, default=0.05, help="m/s: debajo, la base se considera quieta")
    p.add_argument("--espera-max", type=float, default=120.0, help="s (reloj de la PC) esperando a Nav2")
    p.add_argument("--inactividad", type=float, default=30.0, help="s (reloj de la PC) sin mensajes para terminar")
    p.add_argument("--csv", default="", help="guardar el detalle de las órdenes")
    a = p.parse_args(rclpy.utilities.remove_ros_args(sys.argv)[1:])

    carpeta = ruta(a.mapa)
    montaje = yaml.safe_load(open(os.path.join(REPO, "config", "navegacion", f"montaje_{a.montaje}.yaml")))
    mxyz = montaje["base_nivelada"]["ros__parameters"]["montaje_xyz"]
    destino = destino_de(a.destino, carpeta, mxyz)

    rclpy.init()
    nodo = Evaluador(a, destino)
    print("Esperando a AMCL y a Nav2...", flush=True)
    if a.enviar_a <= 0:
        a.enviar_a = 0.0
    try:
        while rclpy.ok() and not nodo.fin:
            rclpy.spin_once(nodo, timeout_sec=0.2)
    except KeyboardInterrupt:
        pass
    nodo.resumen()
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
