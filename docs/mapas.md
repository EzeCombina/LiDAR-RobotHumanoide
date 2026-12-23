# Registro de mapas

Cada mapa está en su propia carpeta, `mapas/<fecha>_<nombre>/`, generada con
`scripts/mapas/procesar_grabacion.sh`:

| Archivo | Contenido | En git |
|---|---|---|
| `mapa.pcd` | Mapa 3D (decenas o cientos de MB) | No |
| `resumen.txt` | Datos del mapa y de la trayectoria (error de cierre) | Sí |
| `trayectoria.csv` | Posición estimada del sensor cada 0,1 s | Sí |
| `pointlio.log` | Registro de Point-LIO | No |

Los `.pcd` se pueden regenerar a partir de la grabación de origen (ver `docs/grabaciones.md`).
SLAM de todos los mapas: Point-LIO `dfloreaa/point_lio_ros2` commit `a8e2d0d`. Inclinaciones medidas con
`analizar_mapa.py` versión 2026-11-13 (con reajuste de planos).

Si se corrieron `limpiar_mapa.py` y `generar_mapa_2d.py` (paso 07), la carpeta tiene además
`mapa_limpio.pcd` (fuera de git), `trayectoria_limpia.csv`, `transformacion.txt`, `limpieza.txt`
y `mapa_2d.pgm` / `mapa_2d.yaml` / `mapa_2d.png` (en git).

| Carpeta | Grabación de origen | Puntos | Tamaño | Cierre | Inclinación piso/techo | Observaciones | Dónde está |
|---|---|---|---|---|---|---|---|
| `2026-11-12_1413_sala_quieta` | `2026-11-12_1016_sala_quieta` | 1.735.865 | 53 MB | 8,6 cm | 0,7° | Sensor quieto, horizontal, en el piso; ~8 × 6 × 2,85 m | `mapas/` en `eze-laptop` |
| `2026-11-12_1412_persona_caminando` | `2026-11-12_1028_persona_caminando` | 1.128.052 | 35 MB | 5,2 cm | — | Sensor fijo, persona caminando alrededor | `mapas/` en `eze-laptop` |
| `2026-11-12_1339_departamento_vertical` | `2026-11-12_1333_departamento_vertical` | 2.247.488 | 69 MB | 1,06 m | **13,5°** | Sensor vertical en la mano, una sola habitación (confirmado). Mapa "bastante bueno" según el usuario, pero **inclinado**: arranque con el sensor en movimiento. Altura entre planos 2,75 m. Pendiente: si se volvió al punto de partida | `mapas/` en `eze-laptop` |
| `2026-11-12_1403_departamento_vertical` | `2026-11-12_1333_departamento_vertical` | 2.247.073 | 69 MB | 0,83 m | — | Segunda corrida de la misma grabación (la hizo el usuario con `--rviz`). El cierre varía entre corridas (0,83 m contra 1,06 m) | `mapas/` en `eze-laptop` |
| `2026-11-12_1445_habitacion_vertical_rapido` | `2026-11-12_1442_habitacion_vertical_rapido` | 1.102.546 | 34 MB | **10,5 cm** | 1,9° (limpio: piso 0,5°, techo 0,0°) | Arranque apoyado y quieto: confirma que la inclinación anterior se debía al arranque en la mano. **Productos de la etapa 3** (paso 07): `mapa_limpio.pcd` (5,4 MB) y `mapa_2d.pgm/.yaml/.png` (4,25 × 9,00 m, 5 cm). Zona recorrida 1,77 × 1,55 × 1,00 m; extensión útil 6,8 × 6,6 × 3,0 m | `mapas/` en `eze-laptop` |
| `2026-11-17_1019_Oficina_1` | `2026-11-17_1014_Oficina_1` | 1.996.673 | 61 MB | 0,45 m | 1,4° (limpio: piso 1,3°, techo 0,0°) | Oficina con computadoras (grabación del usuario). Recorrido corto (zona 0,78 × 1,09 m, el sensor subió y bajó 1,2 m); vuelta al punto de partida: A CONFIRMAR. Mapa ~8 × 9,1 × 3 m (algunos reflejos hasta 36 m). Limpio: 8,4 MB; mapa 2D 14,15 × 12,60 m, 80 % desconocido (se vio poco piso). Reveló el problema de nivelar con el piso (ver bitácora 2026-11-17) | `mapas/` en `eze-laptop` |
| `2026-12-23_0950_habitacion_jazzy_1` | `2026-11-12_1442_habitacion_vertical_rapido` | 1.098.193 | 34 MB | 6,8 cm | — | **Prueba (R07):** Jazzy, `procesar_grabacion.sh` **sin** la espera de 2 s: se perdió la primera nube (mismo resultado en 3 corridas). Trayectoria hasta 0,32 m distinta del mapa original | `mapas/` en `eze-laptop` |
| `2026-12-23_0956_habitacion_humble_3` | `2026-11-12_1442_habitacion_vertical_rapido_humble` | 1.102.546 | 34 MB | 10,9 cm | — | **Prueba (R07):** Point-LIO en **Humble** (contenedor x86). Idéntico punto por punto al mapa original de Jazzy (`2026-11-12_1445_...`) y a `jazzy_3` | `mapas/` en `eze-laptop` |
| `2026-12-23_0957_habitacion_jazzy_3` | `2026-11-12_1442_habitacion_vertical_rapido` | 1.102.546 | 34 MB | 11,9 cm | — | **Prueba (R07):** Jazzy con la espera de 2 s. Idéntico punto por punto a `humble_3` (el cierre varía 1–2 cm por el registro de la trayectoria, no por el mapa) | `mapas/` en `eze-laptop` |

> Los mapas anteriores a la reorganización (`2026-11-12_1049_persona_caminando_pointlio.pcd` y
> `2026-11-12_1051_sala_quieta_pointlio.pcd`, sin trayectoria) se borraron y se reemplazaron por
> las carpetas `1412` y `1413`, generadas de las mismas grabaciones.
