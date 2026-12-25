#!/bin/bash
# Τρέξε το από τον φάκελο που έχει τα .sdf, με το Gazebo ανοιχτό
ros2 run ros_gz_sim create -file "$PWD/cube.sdf" -name cube -x 0.157 -y -0.122 -z 0.011 -Y -0.85
ros2 run ros_gz_sim create -file "$PWD/target.sdf" -name target -x 0.157 -y 0.122 -z 0.001 -Y 0.75
