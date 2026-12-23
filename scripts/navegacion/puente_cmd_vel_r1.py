#!/usr/bin/env python3
# =============================================================================
# puente_cmd_vel_r1.py — Velocidades de Nav2 (/cmd_vel) hacia la marcha del R1
# -----------------------------------------------------------------------------
# Qué hace:
#   Nav2 pide velocidades en el tópico /cmd_vel (geometry_msgs/Twist): hacia
#   adelante (linear.x), de costado (linear.y) y de giro (angular.z). El R1 no
#   entiende ROS: su marcha se maneja con el SDK de Unitree (LocoClient.Move y
#   LocoClient.StopMove). Este nodo:
#     1. Recibe /cmd_vel y LIMITA cada velocidad a los máximos configurados
#        (nunca manda más que eso, aunque Nav2 lo pida).
#     2. Envía la última velocidad al robot a frecuencia fija (--frecuencia Hz).
#     3. WATCHDOG: si no llega un /cmd_vel en --vigilancia s (Nav2 se colgó, se
#        cortó la red), DETIENE el robot con StopMove() y no vuelve a moverlo hasta
#        que lleguen órdenes nuevas.
#     4. Al cerrarse (Ctrl+C o error) llama a StopMove().
#   Solo usa la marcha de ALTO NIVEL del robot; nunca el control de bajo nivel
#   (rt/lowcmd) ni el de brazos (rt/arm_sdk).
#
#   Modo --simular: no usa el SDK de Unitree; escribe en pantalla lo que enviaría.
#   Sirve para probar límites y watchdog sin el robot (por ejemplo con la
#   simulación de Gazebo o con "ros2 topic pub").
#
#   ESTADO (2026-12-23): el modo --simular está probado. El modo real se probó SIN
#   robot contra robot_r1_falso.py (atiende el mismo servicio del SDK): el SDK
#   (unitree_sdk2py, su propio CycloneDDS en el dominio 0) y rclpy conviven en el
#   mismo proceso, con CycloneDDS o Fast DDS en ROS y en modo local o red. Con el
#   R1 real, A VERIFICAR (respuestas, demoras, estado de marcha).
#
#   Las llamadas del SDK ESPERAN RESPUESTA: sin robot que responda, cada una
#   bloquea hasta --timeout-sdk. Por eso el envío corre en un HILO APARTE (el nodo
#   de ROS nunca se bloquea y el watchdog sigue funcionando) y manda siempre la
#   orden más reciente. Si el robot no responde, se avisa una vez por segundo.
#   Además, cada orden de velocidad vale --duracion s en el robot (1 s, como
#   LocoClient.Move): si el puente se cuelga o se corta la red, el robot se
#   detiene solo después de ese tiempo (A VERIFICAR con el R1).
#
# Requisitos (modo real): unitree_sdk2_python (desde su código fuente: la instalación
#   normal no incluye unitree_sdk2py.r1, ver R06) y cyclonedds==0.10.2; robot en
#   modo de marcha normal (no en modo debug), con la persona a cargo del control
#   remoto lista para detenerlo.
#
# Cómo se usa:
#   ./scripts/navegacion/puente_cmd_vel_r1.py --simular
#   ./scripts/navegacion/puente_cmd_vel_r1.py --interfaz eth0          # robot real (A VERIFICAR)
#   ./scripts/navegacion/puente_cmd_vel_r1.py --interfaz eth0 --vx-max 0.2 --wz-max 0.4
#   Prueba del modo real sin robot: robot_r1_falso.py --interfaz lo  y  --interfaz lo acá
# =============================================================================
import argparse
import sys
import threading
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


class RobotSimulado:
    """Hace de robot: escribe lo que se enviaría, como mucho una vez por segundo."""

    def __init__(self):
        self.ultimo = 0.0

    def mover(self, vx, vy, wz):
        if time.time() - self.ultimo >= 1.0:
            self.ultimo = time.time()
            print(f"[simulado] Move(vx={vx:+.2f} m/s, vy={vy:+.2f} m/s, vyaw={wz:+.2f} rad/s)", flush=True)

    def detener(self):
        print("[simulado] StopMove()", flush=True)

    def cerrar(self):
        self.detener()


class RobotR1:
    """Marcha de alto nivel del R1 con unitree_sdk2_python, enviada desde un hilo aparte.

    mover() y detener() no llaman al SDK: dejan la orden en un "buzón" de un solo
    lugar (la más reciente reemplaza a la anterior) y el hilo de envío la manda.
    Así una llamada lenta o sin respuesta no frena el nodo de ROS 2.
    """

    def __init__(self, interfaz, timeout, duracion, log):
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient   # verificado en el SDK (2026-12-23)
        ChannelFactoryInitialize(0, interfaz)          # DDS dominio 0 de Unitree
        self.cliente = LocoClient()
        self.cliente.SetTimeout(timeout)               # cada llamada espera como mucho esto
        self.cliente.Init()
        self.duracion, self.log = duracion, log
        self.buzon = None                              # ("mover", vx, vy, wz) | ("detener",)
        self.hay_orden = threading.Condition()
        self.fin = False
        self.fallas, self.ultimo_aviso = 0, 0.0
        self.hilo = threading.Thread(target=self._enviar_en_hilo, daemon=True)
        self.hilo.start()

    def mover(self, vx, vy, wz):
        self._dejar(("mover", vx, vy, wz))

    def detener(self):
        self._dejar(("detener",))

    def _dejar(self, orden):
        with self.hay_orden:
            self.buzon = orden
            self.hay_orden.notify()

    def _mandar(self, orden):
        """Una llamada al SDK. SetVelocity es lo que hacen Move y StopMove, pero devuelve el código."""
        if orden[0] == "mover":
            return self.cliente.SetVelocity(orden[1], orden[2], orden[3], self.duracion)
        return self.cliente.SetVelocity(0.0, 0.0, 0.0, 1.0)            # = StopMove()

    def _enviar_en_hilo(self):
        while True:
            with self.hay_orden:
                while self.buzon is None and not self.fin:
                    self.hay_orden.wait()
                if self.fin:
                    return
                orden, self.buzon = self.buzon, None
            codigo = self._mandar(orden)
            self._informar(codigo)

    def _informar(self, codigo):
        if codigo == 0:
            if self.fallas:
                self.log.info(f"el robot vuelve a responder (después de {self.fallas} órdenes sin respuesta)")
            self.fallas = 0
            return
        self.fallas += 1
        if time.monotonic() - self.ultimo_aviso >= 1.0:
            self.ultimo_aviso = time.monotonic()
            causa = {3102: "no se pudo enviar: nadie atiende el servicio",
                     3104: "sin respuesta a tiempo"}.get(codigo, "error del SDK")
            self.log.warn(f"EL ROBOT NO RESPONDE: código {codigo} ({causa}); {self.fallas} órdenes seguidas")

    def cerrar(self):
        """Detiene el hilo y manda StopMove() directamente (espera la respuesta)."""
        with self.hay_orden:
            self.fin = True
            self.hay_orden.notify()
        self.hilo.join(timeout=2.0)
        codigo = self._mandar(("detener",))
        print(f"StopMove() al cerrar: código {codigo}{' (ok)' if codigo == 0 else ' (SIN RESPUESTA)'}", flush=True)


def limitar(v, maximo, minimo=None):
    minimo = -maximo if minimo is None else minimo
    return max(minimo, min(maximo, v))


class Puente(Node):
    def __init__(self, a, robot):
        super().__init__("puente_cmd_vel_r1")
        self.a, self.robot = a, robot
        self.orden = (0.0, 0.0, 0.0)
        self.ultima_orden = None       # hora (reloj de la PC) del último /cmd_vel
        self.detenido = True
        self.create_subscription(Twist, a.topico, self.al_recibir, 10)
        self.create_timer(1.0 / a.frecuencia, self.enviar)
        self.get_logger().info(
            f"límites: vx {a.vx_min}..{a.vx_max} m/s, |vy| <= {a.vy_max} m/s, |wz| <= {a.wz_max} rad/s; "
            f"watchdog {a.vigilancia} s; {'SIMULADO' if a.simular else 'ROBOT REAL'}")

    def al_recibir(self, m):
        self.orden = (limitar(m.linear.x, self.a.vx_max, self.a.vx_min),
                      limitar(m.linear.y, self.a.vy_max),
                      limitar(m.angular.z, self.a.wz_max))
        self.ultima_orden = time.monotonic()

    def enviar(self):
        sin_ordenes = self.ultima_orden is None or time.monotonic() - self.ultima_orden > self.a.vigilancia
        if sin_ordenes:
            if not self.detenido:
                self.get_logger().warn(f"WATCHDOG: sin /cmd_vel hace más de {self.a.vigilancia} s -> StopMove()")
                self.robot.detener()
                self.detenido = True
            return
        self.detenido = False
        self.robot.mover(*self.orden)



def cerrar_ros():
    """rclpy.try_shutdown() sin errores: en Humble, si Ctrl+C llega justo al cerrar, el
    manejador de señales de rclpy puede cerrar el contexto al mismo tiempo y aparece
    "RCLError: failed to shutdown: rcl_shutdown already called" (2026-12-23)."""
    try:
        rclpy.try_shutdown()
    except Exception:
        pass

def main():
    p = argparse.ArgumentParser(description="Puente /cmd_vel -> marcha del R1 con límites y watchdog.")
    p.add_argument("--simular", action="store_true", help="no usar el SDK: escribir lo que se enviaría")
    p.add_argument("--interfaz", default="eth0", help="interfaz de red del robot para el SDK (A VERIFICAR)")
    p.add_argument("--topico", default="/cmd_vel")
    p.add_argument("--frecuencia", type=float, default=20.0, help="Hz de envío al robot (20)")
    p.add_argument("--vigilancia", type=float, default=0.5, help="s sin órdenes para detener (0.5)")
    p.add_argument("--vx-max", type=float, default=0.30)
    p.add_argument("--vx-min", type=float, default=-0.10)
    p.add_argument("--vy-max", type=float, default=0.10)
    p.add_argument("--wz-max", type=float, default=0.60)
    p.add_argument("--timeout-sdk", type=float, default=0.2,
                   help="s de espera de cada respuesta del robot (0.2; A VERIFICAR con el R1)")
    p.add_argument("--duracion", type=float, default=1.0,
                   help="s que vale cada orden de velocidad en el robot (1.0, como LocoClient.Move)")
    a = p.parse_args(rclpy.utilities.remove_ros_args(sys.argv)[1:])

    rclpy.init()
    if a.simular:
        robot = RobotSimulado()
    else:
        robot = RobotR1(a.interfaz, a.timeout_sdk, a.duracion, rclpy.logging.get_logger("puente_cmd_vel_r1"))
    nodo = Puente(a, robot)
    try:
        rclpy.spin(nodo)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception as e:
        # Humble: al recibir Ctrl+C, rclpy cierra el contexto y spin() puede fallar con
        # RCLError ("the given context is not valid") o InvalidHandle en lugar de
        # ExternalShutdownException. Si ROS ya se cerró, o es uno de esos errores de
        # cierre, es un cierre normal.
        if rclpy.ok() and type(e).__name__ not in ("RCLError", "InvalidHandle"):
            raise
    finally:
        robot.cerrar()             # siempre detener al salir
        cerrar_ros()


if __name__ == "__main__":
    main()
