import os
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    description_share = get_package_share_directory("so101_description")
    bringup_share = get_package_share_directory("so101_bringup")
    ros_gz_sim_share = get_package_share_directory("ros_gz_sim")

    model = LaunchConfiguration("model")
    world = LaunchConfiguration("world")
    gui = LaunchConfiguration("gui")
    variant = LaunchConfiguration("variant")
    controllers_file = LaunchConfiguration("controllers_file")

    robot_description = ParameterValue(
        Command(
            [
                "xacro ",
                model,
                " variant:=",
                variant,
                " use_ros2_control:=true",
                " hardware_type:=gz",
                " ros2_controllers_file:=",
                controllers_file,
            ]
        ),
        value_type=str,
    )

    gazebo_resource_path = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=[
            str(Path(description_share).parent.resolve()),
            os.pathsep,
            str(Path(bringup_share).parent.resolve()),
        ],
    )

    gz_args = [
        PythonExpression(["'-r -s ' if '", gui, "' == 'false' else '-r '"])
    ]
    gz_args.append(PathJoinSubstitution([FindPackageShare("so101_bringup"), "worlds", world]))
    gz_args.append(" -v 4")

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_share, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={"gz_args": gz_args, "on_exit_shutdown": "true"}.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description,
                "use_sim_time": True,
            }
        ],
    )

    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-topic",
            "robot_description",
            "-name",
            "so101",
            "-allow_renaming",
            "true",
        ],
    )

    clock_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="clock_bridge",
        output="screen",
        arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"],
    )

    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster", "--controller-manager", "/controller_manager"],
        output="screen",
    )

    arm_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["arm_controller", "--controller-manager", "/controller_manager"],
        output="screen",
    )

    gripper_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["gripper_controller", "--controller-manager", "/controller_manager"],
        output="screen",
    )

    controller_spawners = TimerAction(
        period=4.0,
        actions=[
            joint_state_broadcaster_spawner,
            arm_controller_spawner,
            gripper_controller_spawner,
        ],
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "model",
                default_value=os.path.join(description_share, "urdf", "so101_arm.urdf.xacro"),
            ),
            DeclareLaunchArgument("world", default_value="empty.sdf"),
            DeclareLaunchArgument("gui", default_value="true"),
            DeclareLaunchArgument("variant", default_value="follower"),
            DeclareLaunchArgument(
                "controllers_file",
                default_value=os.path.join(bringup_share, "config", "ros2_controllers.yaml"),
            ),
            gazebo_resource_path,
            robot_state_publisher,
            gazebo,
            spawn_robot,
            clock_bridge,
            controller_spawners,
        ]
    )
