"""Start the field:  ros2 launch wro_smart_warehouse field.launch.py mission:=1 seed:=5"""

import random
import tempfile
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            IncludeLaunchDescription, LogInfo, OpaqueFunction,
                            SetEnvironmentVariable)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from wro_smart_warehouse.layout import make_layout
from wro_smart_warehouse.world import load_config, write_world


def start(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)

    mission = int(arg('mission'))
    seed = random.randrange(1_000_000) if arg('seed') == 'random' else int(arg('seed'))
    out_dir = arg('out_dir') or (
        Path(tempfile.gettempdir()) / 'wro_smart_warehouse' / f'mission{mission}_seed{seed}')

    share = Path(get_package_share_directory('wro_smart_warehouse'))
    layout = make_layout(mission, seed)
    world = write_world(load_config(share / 'config' / 'field.yaml'), layout, out_dir)

    # -r: start running at once.  -s: server only, no window.
    gz_args = f'-r "{world}"' if arg('gui') == 'true' else f'-r -s --headless-rendering "{world}"'
    gazebo = Path(get_package_share_directory('ros_gz_sim')) / 'launch' / 'gz_sim.launch.py'
    # On laptops with two graphics cards the window otherwise runs on the slower one.
    use_nvidia = arg('nvidia') == 'true' or (
        arg('nvidia') == 'auto' and Path('/proc/driver/nvidia/version').exists())
    gpu = [SetEnvironmentVariable('__NV_PRIME_RENDER_OFFLOAD', '1'),
           SetEnvironmentVariable('__GLX_VENDOR_LIBRARY_NAME', 'nvidia')] if use_nvidia else []

    return gpu + [
        LogInfo(msg=f"mission {mission}, seed {seed}, start station: {layout['start_station']}"),
        LogInfo(msg=f'world: {world}'),
        # Lets Gazebo find model://wro_smart_warehouse/... without any .bashrc line.
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', str(share.parent)),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(gazebo)),
            launch_arguments={'gz_args': gz_args, 'on_exit_shutdown': 'true'}.items()),
        Node(package='ros_gz_bridge', executable='parameter_bridge', output='screen',
             arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock']),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mission', default_value='1', choices=['1', '2']),
        DeclareLaunchArgument('seed', default_value='1', description='0, 1, 2, ... or "random"'),
        DeclareLaunchArgument('gui', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('nvidia', default_value='auto', choices=['auto', 'true', 'false'],
                              description='draw on the NVIDIA card'),
        DeclareLaunchArgument('out_dir', default_value='', description='where the world is written'),
        OpaqueFunction(function=start),
    ])
