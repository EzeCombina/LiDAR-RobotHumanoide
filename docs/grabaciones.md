# Registro de grabaciones

Las grabaciones (`rosbag2`, formato MCAP) **no se suben a git** por su tamaño. Este archivo indica
qué grabaciones existen y dónde están guardadas. Cada grabación tiene además un `descripcion.txt` en
su carpeta (lo genera `scripts/grabacion/grabar_lidar.sh`).

Ubicación por defecto: `bags/` dentro del repositorio, en la PC `eze-laptop`.

| Carpeta | Fecha | Duración | Tamaño | Tópicos | Descripción | Dónde está |
|---|---|---|---|---|---|---|
| `2026-11-12_1016_sala_quieta` | 2026-11-12 10:16 | 89,45 s | 184 MB | cloud 1071 (11,97/s), imu 22409 (250,5/s) | Grabación de referencia 1, sensor quieto (detalle de la escena: A CONFIRMAR; en `descripcion.txt` quedó "...") | `bags/` en `eze-laptop` |
| `2026-11-12_1028_persona_caminando` | 2026-11-12 10:28 | 59,47 s | 123 MB | cloud 712 (11,97/s), imu 14882 (250,2/s) | Grabación de referencia 2, sensor fijo con una persona caminando alrededor (detalle de la escena: A CONFIRMAR; en `descripcion.txt` quedó "...") | `bags/` en `eze-laptop` |
| `2026-11-12_1333_departamento_vertical` | 2026-11-12 13:33 | 135,10 s | 243 MB | cloud 1621 (12,0/s, intervalo máx. 84,5 ms), imu 33884 (250,8/s) | Recorrido con el sensor **vertical**, cúpula hacia adelante, en una habitación del departamento del usuario (confirmado: no se salió de la habitación) | `bags/` en `eze-laptop` |
| `2026-11-12_1432_habitacion_vertical_rapido` | 2026-11-12 14:32 | 271 s (datos solo 15 s) | 26 MB | cloud 181, imu 3793 | **INCOMPLETA, no usar.** Se desconectó el sensor a los 16 s creyendo que la grabación ya estaba cortada (Ctrl+C mal apretado); además el arranque fue en movimiento | `bags/` en `eze-laptop` |
| `2026-11-12_1442_habitacion_vertical_rapido` | 2026-11-12 14:42 | 74 s | — | cloud 874 (12,01/s), imu 18297 (251,1/s), sin huecos, datos hasta el final | Habitación, recorrido más rápido, sensor vertical; **arranque apoyado y quieto** (horizontal sobre una superficie, giróscopo 0,04–0,05 rad/s) | `bags/` en `eze-laptop` |
| `2026-11-17_1014_Oficina_1` | 2026-11-17 10:14 | 110 s | 205 MB | cloud 1307 (11,99/s), imu 27351 (250,7/s), sin huecos, datos hasta el final | Oficina con computadoras (grabación del usuario); arranque quieto (giróscopo 0,06–0,07 rad/s) | `bags/` en `eze-laptop` |
| `2026-11-12_1442_habitacion_vertical_rapido_humble` | 2026-12-23 | 74 s | 0 MB extra (enlace duro) | igual a la original | **Copia para Humble** de la grabación de la habitación: mismo `.mcap`, `metadata.yaml` en formato de Humble (versión 5), hecha con `grabacion_para_humble.py` (R07, 5.2) | `bags/` en `eze-laptop` |
| `2026-11-12_1028_persona_caminando_humble`, `2026-11-12_1016_sala_quieta_humble` | 2026-12-23 | — | 0 MB extra (enlaces duros) | iguales a las originales | **Copias para Humble** (R07, 5.2) de las grabaciones de referencia, para las pruebas de obstáculos (R04) en Humble | `bags/` en `eze-laptop` |
| `2026-12-23_0942_prueba_humble` | 2026-12-23 09:42 | 20 s | 35 MB | cloud 236 (12,05/s), imu 4944 (251,0/s), sin huecos | **Prueba de `grabar_lidar.sh` en Humble** (contenedor), con la grabación de la habitación reproducida como si fuera el sensor. Formato de Humble: sirve para probar que Jazzy abre grabaciones de Humble (R07, 5.3) | `bags/` en `eze-laptop` |
