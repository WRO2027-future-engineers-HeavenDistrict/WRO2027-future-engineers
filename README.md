# WRO2027-future-engineers
WRO2027 repository

> ## 🇹🇷 [Türkçe simülasyon rehberi: docs/SIMULASYON.md](docs/SIMULASYON.md)
> Takım arkadaşları için kurulumdan çalıştırmaya kadar adım adım anlatım. Ön bilgi gerekmez.

Team repository for the **WRO 2027 Future Engineers** category (Advanced, smart warehouse).

![Simulated field](docs/images/mission1_angled.jpg)

## Status

| Part | State |
|---|---|
| Field simulation (ROS 2 Jazzy + Gazebo Harmonic) | working, both missions |
| Robot model | **not started, there is no robot in the simulation yet** |
| Autonomous software | not started |

## Quick start

Ubuntu 24.04 with ROS 2 Jazzy, `ros-dev-tools` and `ros-jazzy-ros-gz` installed:

```bash
mkdir -p ~/wro_ws/src
cd ~/wro_ws/src
git clone https://github.com/WRO2027-future-engineers-HeavenDistrict/WRO2027-future-engineers.git
cd ~/wro_ws
source /opt/ros/jazzy/setup.bash
colcon build
source ~/wro_ws/install/setup.bash
ros2 launch wro_smart_warehouse field.launch.py mission:=1 seed:=5
```

`mission` is 1 or 2, `seed` picks the random layout.

## Contents

- [docs/SIMULASYON.md](docs/SIMULASYON.md): beginner's guide in Turkish
- [wro_smart_warehouse/](wro_smart_warehouse/README.md): the field package; technical reference in English

## Use of AI

The field package, its tests and this documentation were written with Claude, an AI assistant
by Anthropic, at the team's request. Details are in the
[guide](docs/SIMULASYON.md#yapay-zekâ-kullanımı).

## License

The code is under the [MIT License](LICENSE). The license does **not** cover the game mat
artwork (`wro_smart_warehouse/media/warehouse_mat.png`, also visible in the screenshots).
It belongs to WRO and is included only to simulate the field.
