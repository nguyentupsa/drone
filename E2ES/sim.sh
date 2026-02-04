#!/bin/bash
set -e

# ===== Gazebo Model/Resource Paths (office_small, permanent) =====
export GAZEBO_MODEL_PATH=${GAZEBO_MODEL_PATH}:/root/e2es_ws/src/E2ES/gazebo/models_office_small:/root/e2es_ws/src/E2ES/gazebo/models
export GAZEBO_RESOURCE_PATH=${GAZEBO_RESOURCE_PATH}:/root/e2es_ws/src/E2ES/gazebo/media
# ================================================================

# ===== Ensure ROS master is up (avoid XmlRpc connection refused) =====
export ROS_MASTER_URI=${ROS_MASTER_URI:-http://localhost:11311}
unset ROS_IP
unset ROS_HOSTNAME

if ! ss -lntp 2>/dev/null | grep -q ':11311'; then
  echo "[sim.sh] starting roscore..."
  (roscore >/tmp/roscore.log 2>&1 &)
  sleep 1
fi
# =====================================================================

pkill -9 gzserver 2>/dev/null || true

pkill -9 gzclient 2>/dev/null || true

pkill -9 gazebo   2>/dev/null || true


launch_type=$1
launchfile=""

cd ~/PX4-Autopilot
DONT_RUN=1 make px4_sitl_default gazebo
source ~/e2es_ws/devel/setup.bash    # (optional)
source Tools/setup_gazebo.bash $(pwd) $(pwd)/build/px4_sitl_default
export ROS_PACKAGE_PATH=$ROS_PACKAGE_PATH:$(pwd)
export ROS_PACKAGE_PATH=$ROS_PACKAGE_PATH:$(pwd)/Tools/sitl_gazebo
export GAZEBO_RESOURCE_PATH=${GAZEBO_RESOURCE_PATH}:/root/e2es_ws/src/E2ES/gazebo/media
export GAZEBO_MODEL_PATH=${GAZEBO_MODEL_PATH}:/root/e2es_ws/src/E2ES/gazebo/models_office_small:/root/e2es_ws/src/E2ES/gazebo/models
export GAZEBO_PLUGIN_PATH=$GAZEBO_PLUGIN_PATH:~/e2es_ws/devel/lib
echo $GAZEBO_RESOURCE_PATH
echo $GAZEBO_MODEL_PATH
echo $GAZEBO_PLUGIN_PATH
# roslaunch e2es rviz.launch &
# sleep 2

if [ "$launch_type" == "map" ]; then
    launchfile="iris_d435_indoor"
elif [ "$launch_type" == "single" ]; then
    launchfile="vanilla"
elif [ "$launch_type" == "swarm" ]; then
    launchfile="swarm"
else
    echo "PLEASE CHECK YOUR INPUT!"
    exit 1
fi

roslaunch e2es $launchfile.launch pause:=false
