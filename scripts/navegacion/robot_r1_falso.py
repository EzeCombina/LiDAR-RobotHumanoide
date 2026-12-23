#!/usr/bin/env python3
# =============================================================================
# robot_r1_falso.py — Hace de "R1" para probar el puente con el SDK real, sin robot
# -----------------------------------------------------------------------------
# Qué hace:
#   Atiende, con unitree_sdk2_python (sin ROS), el servicio de marcha de alto
#   nivel del R1 ("sport", el que usa LocoClient), en el DDS de Unitree
#   (dominio 0, CycloneDDS), como lo haría la computadora de movimiento del robot:
#     - API 7105 (SetVelocity, la que usan Move y StopMove): anota la velocidad y
#       la duración pedidas;
#     - API 7101 (SetFsmId) y 7001 (GetFsmId): anota el pedido y responde "ok".
#   Escribe un resumen por segundo: cuántas órdenes llegaron y la última. Así se
#   comprueba, sin el robot, que puente_cmd_vel_r1.py (modo real) manda lo que
#   tiene que mandar, con los límites y el watchdog, a través del SDK.
#
#   NO reemplaza la prueba con el robot: el R1 real puede responder distinto
#   (códigos de error, demoras, estados de la máquina de estados). A VERIFICAR.
#
# Requisitos: unitree_sdk2_python y cyclonedds==0.10.2 (docs/robot/pasos/06_puente_robot.md).
#
# Cómo se usa (en una terminal SIN el entorno de ROS del proyecto; no usa ROS):
#   python3 scripts/navegacion/robot_r1_falso.py --interfaz lo
#   python3 scripts/navegacion/robot_r1_falso.py --interfaz lo --demora 0.05   # responde a los 50 ms
#   En otra terminal: puente_cmd_vel_r1.py --interfaz lo  (y órdenes en /cmd_vel)
# =============================================================================
import argparse
import json
import signal
import sys
import threading
import time

from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.rpc.server import Server

SERVICIO = "sport"           # LOCO_SERVICE_NAME de unitree_sdk2py/r1/loco/r1_loco_api.py
VERSION_API = "1.0.0.0"      # LOCO_API_VERSION
API_GET_FSM, API_SET_FSM, API_SET_VELOCITY = 7001, 7101, 7105


class R1Falso(Server):
    def __init__(self, demora):
        super().__init__(SERVICIO)
        self.demora = demora
        self.cerrojo = threading.Lock()
        self.cuenta = 0
        self.ultima = None
        self.fsm = 0

    def Init(self):
        self._SetApiVersion(VERSION_API)
        self._RegistHandler(API_SET_VELOCITY, self.set_velocity, False)
        self._RegistHandler(API_SET_FSM, self.set_fsm, False)
        self._RegistHandler(API_GET_FSM, self.get_fsm, False)

    def set_velocity(self, parametro):
        p = json.loads(parametro)
        if self.demora:
            time.sleep(self.demora)
        with self.cerrojo:
            self.cuenta += 1
            self.ultima = (p.get("velocity"), p.get("duration"))
        return 0, ""

    def set_fsm(self, parametro):
        self.fsm = json.loads(parametro).get("data")
        print(f"[R1 falso] SetFsmId({self.fsm})", flush=True)
        return 0, ""

    def get_fsm(self, parametro):
        return 0, json.dumps({"data": self.fsm})


def main():
    ap = argparse.ArgumentParser(description="R1 falso: atiende el servicio de marcha del SDK")
    ap.add_argument("--interfaz", default="lo", help="interfaz de red para el DDS de Unitree (lo para pruebas)")
    ap.add_argument("--demora", type=float, default=0.0, help="s de demora en cada respuesta (0)")
    a = ap.parse_args()

    ChannelFactoryInitialize(0, a.interfaz)
    r1 = R1Falso(a.demora)
    r1.Init()
    r1.Start(False)
    print(f"[R1 falso] atendiendo '{SERVICIO}' en el dominio 0 por {a.interfaz} (demora {a.demora} s)", flush=True)

    fin = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: fin.set())
    signal.signal(signal.SIGTERM, lambda *_: fin.set())
    anterior = 0
    while not fin.wait(1.0):
        with r1.cerrojo:
            cuenta, ultima = r1.cuenta, r1.ultima
        if cuenta != anterior:
            vel, dur = ultima
            print(f"[R1 falso] {cuenta - anterior:3d} órdenes/s | última SetVelocity(vx={vel[0]:+.2f}, "
                  f"vy={vel[1]:+.2f}, vyaw={vel[2]:+.2f}, duración={dur} s)", flush=True)
            anterior = cuenta
    print(f"[R1 falso] fin: {r1.cuenta} órdenes recibidas", flush=True)
    sys.exit(0)


if __name__ == "__main__":
    main()
