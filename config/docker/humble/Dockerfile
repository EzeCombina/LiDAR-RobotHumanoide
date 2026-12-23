# =============================================================================
# Dockerfile — Entorno ROS 2 Humble para probar en la PC lo que corre en el robot
# -----------------------------------------------------------------------------
# Qué es:
#   La Jetson del R1 tiene Ubuntu 22.04 + ROS 2 Humble; la PC del proyecto,
#   Ubuntu 24.04 + Jazzy. Esta imagen reproduce en la PC el entorno de la Jetson
#   (mismos paquetes de Humble, sin Gazebo) para compilar y probar el driver, la
#   grabación, Point-LIO y la navegación antes de tener el robot.
#
#   - Imagen base x86 (PC):       osrf/ros:humble-desktop   (incluye RViz)
#   - Imagen base aarch64 (QEMU): ros:humble-ros-base       (como la Jetson, sin GUI)
#   - Usuario "unitree" con el mismo uid/gid que el usuario de la PC (1000), para
#     que los archivos que se crean en las carpetas montadas sigan siendo del
#     usuario de la PC. El nombre "unitree" es el mismo que en la Jetson, así las
#     rutas (~/LiDAR-RobotHumanoide, ~/lidar_ws) son idénticas.
#
# Cómo se usa: con scripts/sistema/contenedor_humble.sh (construye la imagen y
#   abre el contenedor). Procedimiento manual: docs/robot/pasos/07_humble_en_la_pc.md.
#
#   docker build -t lidar-humble:x86 config/docker/humble
#   docker build -t lidar-humble:arm64 --platform linux/arm64 \
#       --build-arg BASE=ros:humble-ros-base config/docker/humble
# =============================================================================
ARG BASE=osrf/ros:humble-desktop
FROM ${BASE}

ARG DEBIAN_FRONTEND=noninteractive
# Paquetes de Humble que usa el proyecto en el robot (lista de R02, sin Gazebo).
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-humble-pcl-ros ros-humble-pcl-conversions libpcl-dev libeigen3-dev \
        ros-humble-rosbag2 ros-humble-rosbag2-storage-mcap \
        ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-nav2-map-server \
        ros-humble-nav2-util ros-humble-pointcloud-to-laserscan \
        ros-humble-rmw-cyclonedds-cpp \
        python3-colcon-common-extensions python3-numpy python3-scipy python3-yaml \
        python3-pil python3-pip \
        build-essential cmake git tmux rsync iproute2 iputils-ping sudo time \
    && rm -rf /var/lib/apt/lists/*

# libssl-dev: Point-LIO genera mensajes propios y CMake busca Fast DDS, que pide
# OpenSSL de desarrollo. osrf/ros:humble-desktop ya lo trae; ros:humble-ros-base
# (y quizás la Jetson) no: "Could NOT find OpenSSL ... (missing: OPENSSL_CRYPTO_LIBRARY)".
RUN apt-get update && apt-get install -y --no-install-recommends libssl-dev \
    && rm -rf /var/lib/apt/lists/*

ARG UID=1000
ARG GID=1000
RUN groupadd -g ${GID} unitree && useradd -m -u ${UID} -g ${GID} -s /bin/bash unitree \
    && echo "unitree ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/unitree \
    && echo "source /opt/ros/humble/setup.bash" >> /home/unitree/.bashrc

USER unitree
WORKDIR /home/unitree
CMD ["bash"]
