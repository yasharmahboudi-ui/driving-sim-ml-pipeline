"""Channel mapping: raw column name -> standardized channel name.

The raw names below are generic examples. Edit the keys to match the column
names of your own recordings; keep the standardized names (values) unchanged.
"""
COLUMN_MAPPING = {
    "Sim.Output.vehicle_speed": "vehicle_speed",
    "Sim.Output.horizontal_velocity_road": "horizontal_velocity_road",
    "Sim.Output.lateral_acceleration_road": "lateral_acceleration_road",
    "Sim.Output.lateral_displacement": "lateral_displacement",
    "Sim.Output.lateral_velocity_road": "lateral_velocity_road",
    "Sim.Output.longitudinal_acceleration_road": "longitudinal_acceleration_road",
    "Sim.Output.longitudinal_displacement": "longitudinal_displacement",
    "Sim.Output.longitudinal_velocity_road": "longitudinal_velocity_road",
    "Sim.Output.pitch_angle": "pitch_angle",
    "Sim.Output.pitch_angular_acceleration_road": "pitch_angular_acceleration_road",
    "Sim.Output.pitch_angular_velocity_road": "pitch_angular_velocity_road",
    "Sim.Output.roll_angle": "roll_angle",
    "Sim.Output.roll_angular_acceleration_road": "roll_angular_acceleration_road",
    "Sim.Output.roll_angular_velocity_road": "roll_angular_velocity_road",
    "Sim.Output.side_slip": "side_slip",
    "Sim.Output.vertical_acceleration_road": "vertical_acceleration_road",
    "Sim.Output.vertical_displacement": "vertical_displacement",
    "Sim.Output.vertical_velocity_road": "vertical_velocity_road",
    "Sim.Output.yaw_angle": "yaw_angle",
    "Sim.Output.yaw_angular_acceleration_road": "yaw_angular_acceleration_road",
    "Sim.Output.yaw_angular_velocity_road": "yaw_angular_velocity_road",
    "Sim.Input.steering_wheel_angle": "steering_wheel_angle",
    "Sim.Input.throttle": "throttle",
    "Sim.Input.brake": "brake",
}
